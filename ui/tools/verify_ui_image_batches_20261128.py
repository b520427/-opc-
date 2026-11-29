"""Validate downloaded UI candidates and make separate inspection previews.

This script never requests a network resource or changes source images/receipts.
Only batches whose receipt phase is ``received`` can pass. It writes atomic JSON
reports and, for complete valid batches, 540px-wide WebP previews plus a three-
column JPEG comparison. Re-run safely while other batches are downloading.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from typing import Any
import warnings

from PIL import Image


PROJECT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = PROJECT / "output/imagegen/20261128-ui-refresh/run-01"
EXPECTED_SIZE = (2160, 3840)
PREVIEW_WIDTH = 540
ALLOWED_FORMATS = {"PNG", "WEBP", "JPEG"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    contents = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    temp_path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def atomic_image(image: Image.Image, path: Path, image_format: str, **options: Any) -> None:
    temp_path: Path | None = None
    try:
        with NamedTemporaryFile(
            dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temp_path = Path(stream.name)
        image.save(temp_path, format=image_format, **options)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def file_signature(path: Path) -> tuple[int, int, int]:
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ino


def rgb_preview(image: Image.Image) -> Image.Image:
    """Downsample only a new copy; transparent inputs get a neutral preview matte."""
    rgba = image.convert("RGBA")
    width, height = image.size
    preview_height = round(height * PREVIEW_WIDTH / width)
    resized = rgba.resize((PREVIEW_WIDTH, preview_height), Image.Resampling.LANCZOS)
    rgba.close()
    matte = Image.new("RGB", resized.size, "white")
    matte.paste(resized, mask=resized.getchannel("A"))
    resized.close()
    return matte


def inspect_candidate(path: Path, number: int) -> tuple[dict[str, Any], Image.Image | None, tuple[int, int, int] | None]:
    record: dict[str, Any] = {
        "candidate": number,
        "file": path.name,
        "decoded": False,
        "is4kPortrait": False,
        "errors": [],
    }
    try:
        before = file_signature(path)
        data = path.read_bytes()
        record.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as probe:
                record.update(
                    format=probe.format,
                    size=list(probe.size),
                    frames=getattr(probe, "n_frames", 1),
                )
                probe.verify()
            with Image.open(BytesIO(data)) as image:
                image.load()  # Verify actual pixel decoding, not just the header.
                record["decoded"] = True
                record["is4kPortrait"] = image.size == EXPECTED_SIZE
                if not record["is4kPortrait"]:
                    record["errors"].append("unexpected_dimensions")
                if record["format"] not in ALLOWED_FORMATS:
                    record["errors"].append("unsupported_raster_format")
                if record["frames"] != 1:
                    record["errors"].append("not_a_single_static_image")
                preview = None if record["errors"] else rgb_preview(image)
        after = file_signature(path)
        if before != after or len(data) != after[0]:
            if preview is not None:
                preview.close()
            record["errors"].append("source_changed_during_read")
            return record, None, None
        return record, preview, after
    except FileNotFoundError:
        record["errors"].append("missing_file")
    except Exception as exc:
        # Do not echo file contents, URLs, receipt data, or arbitrary exception text.
        record["errors"].append(f"decode_or_read_error:{type(exc).__name__}")
    return record, None, None


def validate_batch(receipt_path: Path, root: Path) -> dict[str, Any]:
    folder = receipt_path.parent
    relative = folder.relative_to(root).as_posix()
    report: dict[str, Any] = {
        "checkedAt": utc_now(),
        "batch": relative,
        "phase": None,
        "status": "skipped",
        "passed": False,
        "expectedSize": list(EXPECTED_SIZE),
        "expectedCandidates": 3,
        "previewWidth": PREVIEW_WIDTH,
        "items": [],
        "errors": [],
        "previewsGenerated": False,
    }
    previews: list[Image.Image] = []
    try:
        receipt_bytes = receipt_path.read_bytes()
        receipt = json.loads(receipt_bytes.decode("utf-8-sig"))
        if not isinstance(receipt, dict):
            raise ValueError("receipt is not an object")
        report["phase"] = receipt.get("phase")
        if report["phase"] != "received":
            report["reason"] = "receipt_not_received"
        else:
            report["status"] = "failed"
            signatures: dict[Path, tuple[int, int, int]] = {}
            for candidate in (1, 2, 3):
                source = folder / f"{candidate}.png"
                record, preview, signature = inspect_candidate(source, candidate)
                report["items"].append(record)
                if preview is not None:
                    previews.append(preview)
                if signature is not None:
                    signatures[source] = signature
            hashes = [item.get("sha256") for item in report["items"]]
            report["distinct"] = len(set(hashes)) == 3 and all(hashes)
            if not report["distinct"]:
                report["errors"].append("candidate_sha256_not_three_distinct_values")
            if any(item["errors"] for item in report["items"]):
                report["errors"].append("one_or_more_candidates_invalid")

            # A receipt can be replaced by the downloader during inspection.
            changed = receipt_path.read_bytes() != receipt_bytes
            for source, signature in signatures.items():
                if not source.exists() or file_signature(source) != signature:
                    changed = True
            if changed:
                report["status"] = "skipped"
                report["reason"] = "batch_changed_during_validation"
            elif not report["errors"] and len(previews) == 3:
                for candidate, preview in enumerate(previews, 1):
                    atomic_image(preview, folder / f"preview-{candidate}.webp", "WEBP", quality=90, method=6)
                comparison = Image.new("RGB", (PREVIEW_WIDTH * 3, previews[0].height), "white")
                try:
                    for index, preview in enumerate(previews):
                        comparison.paste(preview, (PREVIEW_WIDTH * index, 0))
                    atomic_image(comparison, folder / "comparison.jpg", "JPEG", quality=92, subsampling=0)
                finally:
                    comparison.close()
                report.update(status="passed", passed=True, previewsGenerated=True)
                report["previewFiles"] = [f"preview-{candidate}.webp" for candidate in (1, 2, 3)]
                report["comparisonFile"] = "comparison.jpg"
    except Exception as exc:
        report["status"] = "failed"
        report["errors"].append(f"validation_error:{type(exc).__name__}")
    finally:
        for preview in previews:
            preview.close()
    atomic_json(folder / "validation.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=DEFAULT_ROOT,
                        help="生成批次根目录；默认使用项目 output/imagegen/20261128-ui-refresh/run-01")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"根目录不存在：{root}")
    receipts = sorted(root.rglob("receipt.json"), key=lambda path: path.as_posix())
    batches: list[dict[str, Any]] = []
    write_errors: list[dict[str, str]] = []
    for receipt in receipts:
        try:
            report = validate_batch(receipt, root)
            batches.append({
                "batch": report["batch"],
                "phase": report["phase"],
                "status": report["status"],
                "passed": report["passed"],
                "validation": (receipt.parent / "validation.json").relative_to(root).as_posix(),
                "reason": report.get("reason"),
                "errors": report["errors"],
            })
            print(f"{report['status']}: {report['batch']}", flush=True)
        except Exception as exc:
            entry = {"batch": receipt.parent.relative_to(root).as_posix(), "error": type(exc).__name__}
            write_errors.append(entry)
            print(f"failed_to_write: {entry['batch']} ({entry['error']})", flush=True)
    counts = {status: sum(batch["status"] == status for batch in batches) for status in ("passed", "failed", "skipped")}
    summary = {
        "checkedAt": utc_now(),
        "root": root.as_posix(),
        "expectedSize": list(EXPECTED_SIZE),
        "previewWidth": PREVIEW_WIDTH,
        "receiptCount": len(receipts),
        "counts": counts,
        "allReceivedBatchesPassed": bool(counts["passed"]) and not counts["failed"] and not write_errors,
        "allBatchesPassed": bool(batches) and counts["passed"] == len(receipts) and not write_errors,
        "batches": batches,
        "reportWriteErrors": write_errors,
    }
    atomic_json(root / "validation-summary.json", summary)
    print(f"Summary: {counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped, {len(write_errors)} report errors", flush=True)
    return 1 if counts["failed"] or write_errors else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
