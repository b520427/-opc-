"""Build this center-only release without deploying unrelated pending source work."""
import argparse
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = ROOT / "ui/checkpoints/dock-reference-20261129"
ORIGINAL = ROOT / "ui/checkpoints/ux-flow-20261128/before/src"
EXPECTED_BASE = "a041313d6aa39314d42fee511465e099e438b8aa41f56370d0423d6ccea3c31e"


def build(destination):
    baseline = (CHECKPOINT / "before-html/served.html").read_bytes()
    assert hashlib.sha256(baseline).hexdigest() == EXPECTED_BASE, "Original preview changed"
    newline = "\r\n" if b"\r\n" in baseline else "\n"
    page = baseline.decode("utf-8").replace("\r\n", "\n")
    # Side silhouettes and their original gestures must remain exactly the same.
    original_js = (ORIGINAL / "planet-dock.js").read_text(encoding="utf-8")
    current_js = (ROOT / "ui/src/planet-dock.js").read_text(encoding="utf-8")
    assert original_js == current_js, "A side-navigation implementation changed"
    assert page.count(original_js) == 1, "Original side-navigation module is missing"

    for name, source in (
        ("planet-dock.css", ORIGINAL),
        ("planet-compose.js", CHECKPOINT / "before/src"),
    ):
        before = (source / name).read_text(encoding="utf-8")
        after = (ROOT / "ui/src" / name).read_text(encoding="utf-8")
        assert page.count(before) == 1, f"Expected one original {name}"
        page = page.replace(before, after, 1)
    # Original HTML already has only the plus icon inside the publish trigger.
    assert '<span>发布</span></button>' not in page
    payload = page.replace("\n", newline).encode("utf-8")
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("灵感星球-首页预览.html", "见作-手机交互预览.html"):
        with NamedTemporaryFile(dir=destination, delete=False, suffix=".tmp") as temporary:
            temporary.write(payload)
            temp_path = temporary.name
        os.replace(temp_path, destination / name)
    print(f"Center-only release: {len(payload)} bytes; SHA256 {hashlib.sha256(payload).hexdigest()}")
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
