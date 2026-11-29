"""Resume outstanding 4K design batches through the loopback image workbench.

The key is read from process memory only. No HTTP debug logs, response URLs or
authentication data are written to the project. Each attempt uses a fresh folder.
"""
import argparse
import base64
import concurrent.futures
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
import requests

UI = Path(__file__).resolve().parents[1]
OUT = UI / "art-direction/rendered"
PROXY = "http://127.0.0.1:8788"
ORIGIN = "https://agent3.shyfai.cn"
MODEL = "gpt-image-2.6-cdn"
SIZE = "2160x3840"
REFS = ("homepage-reference", "mascot-turnaround", "mascot-actions")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, contents):
    temp = path.with_suffix(".partial")
    temp.write_bytes(contents)
    temp.replace(path)


def receipt(folder, **kw):
    atomic(folder / "receipt.json", json.dumps(
        dict(at=stamp(), size=SIZE, model=MODEL, n=3, **kw), ensure_ascii=False, indent=2
    ).encode())


def session():
    sess = requests.Session()
    sess.trust_env = False
    return sess


def upload():
    with session() as client:
        images = []
        for name in REFS:
            p = UI.parent / ".mimosa/planet-home/api-inputs" / (name + ".jpg")
            res = client.post(PROXY + "/api/upload", data=p.read_bytes(),
                              headers={"Content-Type": "image/jpeg"}, timeout=(5, 60))
            res.raise_for_status()
            images.append(dict(name=p.name, mime="image/jpeg", uploadId=res.json()["id"]))
        return images


def valid_group(path):
    try:
        record = json.loads((path / "receipt.json").read_text(encoding="utf-8"))
        if record.get("phase") != "received" or record.get("items") != 3:
            return False
        hashes = set()
        for i in (1, 2, 3):
            data = (path / f"{i}.png").read_bytes()
            with Image.open(BytesIO(data)) as im:
                # The provider sometimes returns lossless WebP despite output_format=png.
                # Judge the returned static raster itself before requesting another batch.
                if (im.size != tuple(map(int,SIZE.split("x"))) or
                        im.format not in ("PNG", "WEBP", "JPEG") or im.n_frames != 1):
                    return False
                im.verify()
            hashes.add(hashlib.sha256(data).digest())
        return len(hashes) == 3
    except (OSError, KeyError, ValueError):
        return False


def generate(name, prompt, key, images):
    folders = list(OUT.glob(name + "-v[0-9]*"))
    if any(valid_group(p) for p in folders):
        return name, "existing"
    attempt = max([int(p.name.rsplit("-v", 1)[1]) for p in folders] + [0]) + 1
    folder = OUT / f"{name}-v{attempt}"
    folder.mkdir()
    (folder / "prompt.txt").write_text(prompt, encoding="utf-8")
    receipt(folder, phase="submitting")
    items = 0
    try:
        with session() as client:
            response = client.post(PROXY + "/api/images/edits", json={
                "provider": dict(baseUrl=ORIGIN, apiKey=key, authStyle="bearer", model=MODEL, imageModel=MODEL),
                "params": dict(size=SIZE, n=3, output_format="png", response_format="url"),
                "images": images, "prompt": prompt}, timeout=(5, 815))
            if response.status_code != 200:
                raise ValueError(f"workbench HTTP {response.status_code}")
            result = response.json()
            for i, item in enumerate(result.get("items", []), 1):
                if item["type"] == "url":
                    parts = urlsplit(item["url"])
                    if parts.scheme not in ("http", "https") or not parts.netloc:
                        raise ValueError("invalid asset URL")
                    remote = client.get(parts._replace(scheme="https").geturl(), timeout=(20, 180))
                    if remote.status_code != 200:
                        raise ValueError(f"download HTTP {remote.status_code}")
                    data = remote.content
                else:
                    data = base64.b64decode(item["data"], validate=True)
                with Image.open(BytesIO(data)) as im:
                    im.verify()
                atomic(folder / f"{i}.png", data)
                items += 1
        receipt(folder, phase="received", items=items)
        return name, ("ready" if valid_group(folder) else "incomplete")
    except Exception as exc:
        safe = str(exc) if isinstance(exc, ValueError) and str(exc).startswith(("workbench HTTP", "download HTTP")) else type(exc).__name__
        receipt(folder, phase="error", error=safe, items=items)
        return name, safe


def main(key=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pages", nargs="*")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    specs = json.loads((UI / "art-direction/pages.json").read_text(encoding="utf-8"))
    targets = args.pages or [n for n in specs if n != "home"]
    targets = [n for n in targets if n in specs and n != "home" and
               not any(valid_group(p) for p in OUT.glob(n+"-v[0-9]*"))]
    print("Outstanding groups:", len(targets), flush=True)
    if not targets:
        return
    key = key or os.environ.get("SHYFAI_API_KEY")
    if not key:
        raise SystemExit("Missing SHYFAI_API_KEY")
    refs = upload()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(5,args.workers))) as pool:
        tasks = [pool.submit(generate, n, specs[n]+"\n这是独立的功能页快照，依据本页所列实际内容决定层级；首页参考图只提供品牌与视觉材质。", key, refs) for n in targets]
        for task in concurrent.futures.as_completed(tasks):
            print(*task.result(), flush=True)


if __name__ == "__main__":
    main()
