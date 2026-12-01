"""Encode an approved illustration as a standalone, web-ready planet asset."""
import argparse
import base64
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageOps


ASSET_NAMES = ("hero", "discussion", "campus-ai", "image-studio", "focus-timer", "loader", "scribe", "reader","folder","lookup")
ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "planet" / "generated"
COMPOSE_ASSETS = {"compose-work":"work.webp", "compose-article":"article.webp"}
POSES = ("guide","wave","listen","cheer","login-welcome","empty-works","mine-companion","empty-search")
BACKGROUNDS = ("mine-banner","page-aura")
ICONS3D = ("mentors","cert","inbox","liked","saved","recent","what","who","gain","cert-badge-3d","cert-student","cert-school","cert-company")
AVATARS = tuple(f"avatar-{index}" for index in range(1, 7))


def load_embedded_assets(directory):
    """Validate every required file before either standalone preview can be replaced."""
    result = {}
    failures = []
    paths = {name: directory / f"{name}.webp" for name in ASSET_NAMES}
    paths.update({name: directory.parent / "compose" / file for name,file in COMPOSE_ASSETS.items()})
    paths.update({'pose-'+pose: directory.parent / 'poses' / (pose+'.webp') for pose in POSES})
    paths.update({'bg-'+name: directory.parent / 'backgrounds' / (name+'.webp') for name in BACKGROUNDS})
    paths.update({'icon3d-'+name: directory.parent / 'icons3d' / (name+'.webp') for name in ICONS3D})
    paths.update({name: directory.parent / 'avatars' / f'{name}.webp' for name in AVATARS})
    for name, path in paths.items():
        try:
            data = path.read_bytes()
            with Image.open(BytesIO(data)) as image:
                if image.format != "WEBP":
                    raise ValueError("文件内容不是 WebP")
                for frame_index in range(image.n_frames):
                    image.seek(frame_index)
                    image.load()
            result[name] = "data:image/webp;base64," + base64.b64encode(data).decode("ascii")
        except FileNotFoundError:
            failures.append(f"{path}（缺失）")
        except (OSError, ValueError) as error:
            failures.append(f"{path}（无法作为 WebP 解码：{error}）")
    if failures:
        raise ValueError("首页素材未就绪，已保留原预览：\n" + "\n".join(failures))
    return result


def optimize(source, destination, max_edge, quality):
    if source.resolve() == destination.resolve():
        raise ValueError("请提供独立的源文件，不能覆盖原图")
    with Image.open(source) as image:
        frame_count = getattr(image, "n_frames", 1)
        loop = image.info.get("loop", 0)
        profile = image.info.get("icc_profile") if image.mode in ("RGB", "RGBA") else None
        frames, durations = [], []
        for index in range(frame_count):
            image.seek(index)
            # Some animated decoders only expose this frame's duration after load().
            image.load()
            durations.append(image.info.get("duration", 100))
            frame = ImageOps.exif_transpose(image).convert("RGBA")
            frame.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
            frames.append(frame)

    options = {"quality": quality, "method": 6, "alpha_quality": 100}
    if profile:
        options["icc_profile"] = profile
    if frame_count > 1:
        options.update(save_all=True, append_images=frames[1:], duration=durations, loop=loop)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        frames[0].save(temp_path, format="WEBP", **options)
        temp_path.replace(destination)
    finally:
        temp_path.unlink(missing_ok=True)
    return frames[0].size, frame_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=ASSET_NAMES)
    parser.add_argument("source", type=Path, help="独立插画或动画文件")
    parser.add_argument("--max-edge", type=int, default=1024, help="最长边上限，保留比例")
    parser.add_argument("--quality", type=int, default=90)
    args = parser.parse_args()
    if args.max_edge < 1 or not 1 <= args.quality <= 100:
        parser.error("max-edge 至少为 1；quality 须在 1–100 之间")
    destination = ASSET_DIR / f"{args.name}.webp"
    try:
        (width, height), frame_count = optimize(args.source, destination, args.max_edge, args.quality)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"{destination}  {width}×{height}  {frame_count} 帧  {destination.stat().st_size:,} 字节")


if __name__ == "__main__":
    main()
