"""Atomically publish a verified frontend ZIP; keep review data and old assets intact."""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, content, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        temporary.chmod(mode)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def deploy(archive, expected_archive, expected_entry, label):
    site = Path("/opt/opc-team-review/site")
    ops = Path("/root/opc-review-ops")
    state = Path("/var/lib/opc-team-review/.page-harness/review.json")
    if not re.fullmatch(r"[a-z0-9-]+", label):
        raise ValueError("Invalid release label")
    archive = archive.resolve(strict=True)
    if archive.parent != ops or digest(archive.read_bytes()) != expected_archive:
        raise ValueError("Archive identity mismatch")
    entry = site / "index.html"
    before = entry.read_bytes()
    if digest(before) != expected_entry:
        raise ValueError("Live entry has changed; inspect before deploying")
    with ZipFile(archive) as zipped:
        names = zipped.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive entry")
        if any(name != "index.html" and not re.fullmatch(r"assets/[0-9a-f]{64}\.[a-z0-9]+", name)
               for name in names):
            raise ValueError("Unexpected archive path")
        files = {name: zipped.read(name) for name in names}
    if b"data-team-review-modal" not in files["index.html"]:
        raise ValueError("Required modal review adapter missing")
    for name, content in files.items():
        if name != "index.html" and Path(name).stem != digest(content):
            raise ValueError("Asset digest mismatch")
    review = state.read_bytes()
    review_data = json.loads(review)
    snapshot = ops / "snapshots" / (label + "-" + expected_archive[:8])
    snapshot.mkdir(mode=0o700)
    atomic_write(snapshot / "old-index.html", before, 0o600)
    atomic_write(snapshot / "review-before.json", review, 0o600)
    shutil.copyfile(archive, snapshot / "release.zip")
    (snapshot / "release.zip").chmod(0o600)
    for name, content in files.items():
        if name == "index.html":
            continue
        destination = site / name
        if destination.exists():
            if destination.read_bytes() != content:
                raise ValueError("Existing immutable asset differs")
        else:
            atomic_write(destination, content)
    # Check once more immediately before the only visible change.
    if entry.read_bytes() != before:
        raise ValueError("Live entry changed during staging")
    atomic_write(entry, files["index.html"])
    receipt = {
        "release": snapshot.name,
        "archive_sha256": expected_archive,
        "old_index_sha256": digest(before),
        "new_index_sha256": digest(files["index.html"]),
        "files_verified": len(files),
        "review_count_before": len(review_data["items"]),
        "review_snapshot": str(snapshot / "review-before.json"),
        "rollback_entry": str(snapshot / "old-index.html"),
        "services_restarted": False,
    }
    atomic_write(snapshot / "receipt.json",
                 (json.dumps(receipt, indent=2) + "\n").encode(), 0o600)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("archive_sha256")
    parser.add_argument("old_index_sha256")
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    deploy(args.archive, args.archive_sha256, args.old_index_sha256, args.label)
