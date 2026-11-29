"""Check the sources of the release screenshots and publish the verified loader frame."""
import argparse
import hashlib
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
PREVIEWS = ROOT / "ui/previews"
RELEASE = PREVIEWS / "planet-release"
SCREENS = RELEASE / "screens"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish_loader(source, dest):
    if dest.exists():
        backups = Path(tempfile.gettempdir()) / "planet-release-screen-backups"
        backups.mkdir(exist_ok=True)
        backup = backups / f"loading-{digest(dest)}.png"
        if not backup.exists():
            shutil.copy2(dest, backup)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        staged = Path(folder) / dest.name
        shutil.copy2(source, staged)
        if digest(staged) != digest(source):
            raise ValueError("Loader copy differs from the verified capture")
        staged.replace(dest)


def run(check_only):
    html_sha = digest(ROOT / "灵感星球-首页预览.html")
    pages = set(read_json(ROOT / "ui/art-direction/pages.json"))
    reading = read_json(RELEASE / "reading.json")
    community = read_json(RELEASE / "community.json")["runs"]
    loader = PREVIEWS / "planet-loader/loading-390x844.png"
    groups = {
        "account": list(read_json(RELEASE / "account.json")["views"]),
        "reading": list(reading["screens"]),
        "community": next(run["screens"] for run in community if run["width"] == 390 and run["passed"]),
        "loader": ["loading"],
    }
    keys = [key for names in groups.values() for key in names]
    if len(keys) != len(pages) or set(keys) != pages:
        raise ValueError("Every page must have exactly one capture source")
    if reading["standalone_sha256"] != html_sha:
        raise ValueError("Reading screenshots refer to a different build")

    for suite, names in groups.items():
        record = read_json(RELEASE / "regression" / f"{suite}.json")
        if record["status"] != "passed" or record["html_sha256"] != html_sha:
            raise ValueError(f"{suite} has no successful run for the current build")
        finished = datetime.fromisoformat(record["checked_at"]).timestamp()
        for name in names:
            source = loader if suite == "loader" else SCREENS / f"{name}.png"
            # The regression runner records duration rounded to one decimal place.
            if not finished - record["seconds"] - 0.1 <= source.stat().st_mtime <= finished + 0.1:
                raise ValueError(f"{name} was not written during its recorded {suite} run")
            with Image.open(source) as image:
                if image.format != "PNG" or image.size not in ((390, 844), (780, 1688)):
                    raise ValueError(f"Unexpected screenshot format or dimensions for {name}")
                image.verify()
            if suite == "reading" and digest(source) != reading["screens"][name]["sha256"]:
                raise ValueError(f"{name} differs from the recorded reading screenshot")
        print(f"{record['script']} ({len(names)}): {', '.join(names)}")

    dest = SCREENS / "loading.png"
    if not check_only:
        publish_loader(loader, dest)
    if not dest.exists() or digest(dest) != digest(loader):
        raise ValueError("Release loading.png differs from the current loader capture")
    print(f"Verified {len(keys)} screens for HTML {html_sha}; loading.png {digest(loader)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Validate without writing any files")
    run(parser.parse_args().check_only)
