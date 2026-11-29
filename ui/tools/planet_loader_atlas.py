"""Register the eight poses from the approved 1536×1024 production sheet."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


CELL_SIZE = 320
RENDERED = Path(__file__).resolve().parents[1] / "art-direction" / "rendered"
ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "planet" / "generated"


def extract_pose(cell):
    rgb = np.asarray(cell.convert("RGB")).astype(np.float32)
    ink = 255 - rgb.min(axis=2)
    # Only key out nearly white pixels reachable from the edge.
    # The scarf and toes enclose white material that must stay opaque.
    outside = ~ndimage.binary_fill_holes(ink > 6)
    foreground = ~outside
    groups, n_groups = ndimage.label(foreground)
    areas = np.bincount(groups.ravel(), minlength=n_groups + 1)
    foreground = (groups != 0) & (areas[groups] >= 20)
    # Recover the soft studio shadow without baking white into its edge.
    distance = ndimage.distance_transform_edt(foreground)
    alpha = np.where(foreground, np.clip(distance / 2.0, 0.0, 1.0), 0.0)
    recovered = (rgb - (1 - alpha[:, :, None]) * 255) / np.maximum(0.01, alpha[:, :, None])
    rgba = np.dstack([np.clip(recovered, 0, 255), 255 * alpha]).astype("uint8")

    blue_body = (rgb[:, :, 2] - rgb[:, :, 0] > 45) & (rgb[:, :, 0] < 195)
    blue_y, _ = np.nonzero(blue_body)
    base_y = int(blue_y.max())
    # Position the body using ankles and soles, excluding tail, sparks and ground shadow.
    ankle_y, ankle_x = np.nonzero(blue_body & (np.indices(blue_body.shape)[0] >= base_y - 12))
    anchor_x = round((int(ankle_x.min()) + int(ankle_x.max())) / 2)
    feet = foreground[:, max(0, anchor_x - 75):anchor_x + 75]
    occupied_rows = np.count_nonzero(feet, axis=1)
    baseline = int(np.flatnonzero(occupied_rows > 35)[-1])
    return Image.fromarray(rgba), (anchor_x, baseline)


def bake():
    batch = RENDERED / "asset-loader-v2"
    selected = batch / "2.png"
    poses = []
    with Image.open(selected) as source:
        if source.size != (1536, 1024):
            raise ValueError("该图集需使用 asset-loader-v2 的已审核第 2 张原图")
        # The flame crosses the nominal 384 px divider in row two.
        rows = [(0, 512, (0, 384, 768, 1152, 1536)), (512, 1024, (0, 409, 799, 1167, 1536))]
        for top, bottom, edges in rows:
            for left, right in zip(edges, edges[1:]):
                cutout, (ax, ay) = extract_pose(source.crop((left, top, right, bottom)))
                cell = Image.new("RGBA", (512, 512))
                cell.alpha_composite(cutout, (229 - ax, 460 - ay))
                poses.append(cell.resize((CELL_SIZE, CELL_SIZE), Image.Resampling.LANCZOS))
    atlas = Image.new("RGBA", (CELL_SIZE * len(poses), CELL_SIZE))
    for i, pose in enumerate(poses):
        atlas.paste(pose, (i * CELL_SIZE, 0))
    assets = []
    for path in sorted(batch.glob("*.png")):
        with Image.open(path) as candidate:
            assets.append({"candidate": int(path.stem), "width": candidate.width,
                           "height": candidate.height, "format": candidate.format,
                           "frames": candidate.n_frames, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    if len({item["sha256"] for item in assets}) != 3:
        raise ValueError("需有三份互不相同的原始返回图")
    record = {"batch": batch.name, "selected": 2, "requested": "2048x1024",
              "reason": "第二张八格的握拳、吸气与松手有清晰的预备和收尾动作；实际返回 1536×1024，各帧尺寸足够覆盖加载界面。",
              "candidates": assets, "frame_count": 8, "frame_size": [CELL_SIZE, CELL_SIZE]}
    atlas.save(ASSET_DIR / "loader.webp", "WEBP", quality=93, alpha_quality=100, method=6)
    (batch / "selection.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return poses


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="可选的验收用动画路径")
    args = parser.parse_args()
    frames = bake()
    if args.preview:
        frames[0].save(args.preview, format="WEBP", quality=90, save_all=True,
                       append_images=frames[1:], duration=[480, 180, 220, 120, 180, 180, 160, 400], loop=0)
