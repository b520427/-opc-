"""Build a compact, interactive preview of the current Planet UI.

The source preview embeds every screen, font subset, and artwork. This utility
keeps the live application logic while reducing the presentation payload enough
for the Codex visualization surface.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image


KEPT_FONT_FAMILIES = {
    "Planet Display",
    "Planet Round",
    "Planet Figures",
}


def optimize_data_uri(uri: str, max_side: int, quality: int) -> str:
    match = re.fullmatch(r"data:image/[^;]+;base64,(.+)", uri, re.DOTALL)
    if not match:
        return uri

    try:
        image = Image.open(io.BytesIO(base64.b64decode(match.group(1))))
    except Exception:
        return uri

    image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    if image.mode == "RGBA":
        alpha = image.getchannel("A")
        if alpha.getextrema() == (255, 255):
            image = image.convert("RGB")
    elif image.mode not in {"RGB", "L"}:
        image = image.convert("RGB")

    output = io.BytesIO()
    image.save(output, "WEBP", quality=quality, method=6)
    payload = base64.b64encode(output.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{payload}"


def transform_images(value: Any, max_side: int, quality: int) -> Any:
    if isinstance(value, dict):
        return {
            key: transform_images(child, max_side, quality)
            for key, child in value.items()
        }
    if isinstance(value, list):
        return [transform_images(child, max_side, quality) for child in value]
    if isinstance(value, str) and value.startswith("data:image/"):
        return optimize_data_uri(value, max_side, quality)
    return value


def trim_font_faces(style: str) -> str:
    def replace_face(match: re.Match[str]) -> str:
        block = match.group(0)
        family = re.search(r"font-family:'([^']+)'", block)
        return block if family and family.group(1) in KEPT_FONT_FAMILIES else ""

    return re.sub(r"@font-face\{.*?\}", replace_face, style, flags=re.DOTALL)


def optimize_json_block(
    source: str,
    block_id: str,
    max_side: int,
    quality: int,
) -> str:
    pattern = re.compile(
        rf'(<script type="application/json" id="{re.escape(block_id)}">)'
        r"(.*?)"
        r"(</script>)",
        re.DOTALL,
    )

    def replace(match: re.Match[str]) -> str:
        data = json.loads(match.group(2))
        data = transform_images(data, max_side=max_side, quality=quality)
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        return match.group(1) + payload + match.group(3)

    return pattern.sub(replace, source)


def build(source_path: Path, output_path: Path, reuse_assets: bool = False) -> None:
    source = source_path.read_text(encoding="utf-8")
    if reuse_assets:
        previous = output_path.read_text(encoding="utf-8")
        cached = re.search(
            r'<script type="application/json" id="current-planet-ui__document">(.*?)</script>',
            previous,
            re.DOTALL,
        )
        if cached:
            previous = json.loads(cached.group(1))
        for block_id in ("jz-art", "planet-assets-data"):
            pattern = re.compile(
                rf'<script type="application/json" id="{block_id}">.*?</script>',
                re.DOTALL,
            )
            saved = pattern.search(previous)
            if not saved:
                raise ValueError(f"No compressed assets were found for {block_id}")
            source = pattern.sub(lambda match: saved.group(0), source)

    style_match = re.search(r"<style>(.*?)</style>", source, re.DOTALL)
    body_match = re.search(r"<body>(.*?)</body>", source, re.DOTALL)
    if not style_match or not body_match:
        raise ValueError("Expected a complete standalone application document")

    style = trim_font_faces(style_match.group(1))
    body = body_match.group(1)
    style = re.sub(r"/\*.*?\*/", "", style, flags=re.DOTALL)
    if not reuse_assets:
        body = optimize_json_block(body, "jz-art", max_side=400, quality=44)
        body = optimize_json_block(
            body,
            "planet-assets-data",
            max_side=600,
            quality=44,
        )
    body = re.sub(
        r'<script type="application/json" id="jz-font-license">.*?</script>',
        "",
        body,
        flags=re.DOTALL,
    )

    fragment = f"""
<div id="current-planet-ui">
  <style>{style}</style>
  {body}
  <script>
    (() => {{
      const preview = document.getElementById("current-planet-ui");
      if (!preview) return;
      const submit = (form, submitter) => {{
        if (!form.reportValidity()) return;
        form.dispatchEvent(new SubmitEvent("submit", {{
          bubbles: true, cancelable: true, submitter
        }}));
      }};
      preview.addEventListener("click", event => {{
        const control = event.target.closest("button,input");
        if (!control || control.type !== "submit" ||
            !control.form?.matches("form[data-form]")) return;
        event.preventDefault();
        submit(control.form, control);
      }}, true);
      preview.addEventListener("keydown", event => {{
        const field = event.target;
        if (event.key !== "Enter" || event.isComposing ||
            !field.matches("input") ||
            !field.form?.matches("form[data-form]")) return;
        event.preventDefault();
        submit(field.form, field.form.querySelector('button[type="submit"]'));
      }}, true);
    }})();
  </script>
  <style>
    #current-planet-ui {{
      width: min(390px, 100%);
      height: 844px;
      margin-inline: auto;
      overflow: hidden;
      color: var(--ink);
      font-family: var(--font);
      font-size: var(--text);
      font-weight: var(--regular);
      line-height: 1.5;
    }}
    #current-planet-ui #jz-pocket-062.planet-app {{
      width: 100%;
      height: 100%;
      max-width: none;
      margin: 0;
      box-shadow: none;
    }}
    #current-planet-ui #jz-pocket-062.planet-app > .app {{
      height: 100%;
      min-height: 0;
    }}
    @media (max-width: 430px) {{
      #current-planet-ui {{
        height: 820px;
      }}
    }}
  </style>
</div>
""".strip()

    size = len(fragment.encode("utf-8"))
    if size >= 1_000_000:
        raise ValueError(f"Preview is {size} bytes; expected less than 1 MB")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(fragment, encoding="utf-8")
    print(f"{output_path} ({size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reuse-assets", action="store_true")
    args = parser.parse_args()
    build(args.source, args.output, reuse_assets=args.reuse_assets)


if __name__ == "__main__":
    main()
