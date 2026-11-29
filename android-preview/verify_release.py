"""Verify the packaged offline page on the project's dedicated MuMu Android 12 instance."""
import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
VM_CONFIG = Path("E:/MuMuPlayer/vms/MuMuPlayer-12.0-1/configs/vm_config.json")
MANAGER = Path("E:/MuMuPlayer/nx_main/MuMuManager.exe")


def instance_serial():
    configured = int(json.loads(VM_CONFIG.read_text(encoding="utf-8-sig"))["vm"]["nat"]["port_forward"]["adb"]["host_port"])
    info = json.loads(subprocess.check_output([str(MANAGER), "info", "-v", "1"], timeout=15).decode("utf-8-sig"))
    if not (str(info.get("index")) == "1" and info.get("is_android_started") is True
            and info.get("adb_host_ip") == "127.0.0.1" and int(info["adb_port"]) == configured
            and 0 < configured <= 65535):
        raise RuntimeError("MuMu instance 1 did not confirm its configured loopback ADB endpoint")
    return f"127.0.0.1:{configured}"


SERIAL = instance_serial()
PACKAGE = "campus.jianz.preview"


def adb(*args, binary=False):
    result = subprocess.run(["adb", "-s", SERIAL, *map(str, args)], check=True,
                            capture_output=True, timeout=30)
    return result.stdout if binary else result.stdout.decode("utf8").strip()


def ui_nodes():
    data = adb("exec-out", "uiautomator", "dump", "/dev/tty", binary=True)
    start, end = data.find(b"<?xml"), data.rfind(b"</hierarchy>")
    if start < 0 or end < start:
        return []
    return list(ET.fromstring(data[start:end + len(b"</hierarchy>")]).iter("node"))


def wait_node(text, clickable=False):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        for node in ui_nodes():
            if node.get("text") != text and node.get("content-desc") != text:
                continue
            if clickable and node.get("clickable") != "true":
                continue
            if bounds := re.fullmatch(r"\[(\d+),(\d+)]\[(\d+),(\d+)]", node.get("bounds", "")):
                left, top, right, bottom = map(int, bounds.groups())
                if right > left and bottom > top:
                    return (left+right)//2, (top+bottom)//2
    raise AssertionError(f"Visible Android view missing: {text}")


def bars(mode, report_dir):
    adb("shell", "cmd", "uimode", "night", mode)
    assert adb("shell", "cmd", "uimode", "night").endswith(mode)
    wait_node("作品广场", clickable=True)
    windows = adb("shell", "dumpsys", "window", "windows")
    match = re.search(r"(?m)^\s*Window #\d+ Window\{[^\n]*campus\.jianz\.preview/[^\n]*:\s*$", windows)
    if not match:
        raise AssertionError("Active preview window missing")
    this_window = re.split(r"(?m)^\s*Window #\d+ Window\{", windows[match.end():], maxsplit=1)[0]
    assert re.search(r"LIGHT_STATUS_BARS?\b", this_window) and re.search(r"LIGHT_NAVIGATION_BARS?\b", this_window)
    data = adb("exec-out", "screencap", "-p", binary=True)
    label = "night" if mode == "yes" else "day"
    (report_dir / f"android-{label}.png").write_bytes(data)
    with Image.open(io.BytesIO(data)) as bitmap:
        image = bitmap.convert("RGB")
        width, height = image.size
        top = image.getpixel((width//2, 2))
        assert top == (230, 238, 252), (label, top)
        # Inspect the actual composited page, beneath Android's status bar.
        small = image.resize((40, 80))
        light = sum(min(small.getpixel((x, y))) > 168 for x in range(40) for y in range(80)) / (40*80)
        assert light > .65, (label, light)
        return {"nightMode": mode, "capture": f"android-{label}.png", "size": [width, height],
                "statusBarRGB": list(top), "lightPixelFraction": round(light, 3),
                "statusAndNavigationDarkIconFlags": True}


def verify(apk, page, report_dir):
    report_dir.mkdir(parents=True, exist_ok=True)
    assert instance_serial() == SERIAL
    assert adb("get-serialno") == SERIAL and adb("shell", "getprop", "sys.boot_completed") == "1"
    with zipfile.ZipFile(apk) as archive:
        embedded = archive.read("assets/index.html")
        assert embedded == page.read_bytes() and archive.testzip() is None
    # Some Windows build tools fail on non-ASCII workspace paths.
    with tempfile.TemporaryDirectory(prefix="planet-device-") as staging:
        copy = Path(staging) / "preview.apk"
        shutil.copy2(apk, copy)
        assert "Success" in adb("install", "-r", str(copy))
    baseline = adb("shell", "cmd", "uimode", "night").rsplit(" ", 1)[-1]
    rotation = adb("shell", "wm", "user-rotation").split()
    assert baseline in {"auto", "no", "yes", "custom"} and rotation[0] in {"free", "lock"}
    try:
        adb("shell", "wm", "user-rotation", "lock", "0")
        adb("shell", "am", "force-stop", PACKAGE)
        launch = adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")
        assert "Status: ok" in launch
        modes = [bars(mode, report_dir) for mode in ["no", "yes"]]
        wait_node("探索精选作品", clickable=True)
        def tap(name):
            x, y = wait_node(name, clickable=True)
            adb("shell", "input", "tap", x, y)
        tap("选择发布内容")
        wait_node("发布作品", clickable=True)
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        wait_node("探索精选作品", clickable=True)
        tap("选择发布内容")
        tap("发布作品")
        wait_node("作品名称")
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        wait_node("探索精选作品", clickable=True)
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            focus = next((line for line in adb("shell", "dumpsys", "window").splitlines()
                          if "mCurrentFocus=" in line), "")
            if focus and PACKAGE not in focus and "null" not in focus:
                break
            time.sleep(.25)
        else:
            raise AssertionError("Back from homepage did not leave the preview")
    finally:
        adb("shell", "cmd", "uimode", "night", baseline)
        adb("shell", "wm", "user-rotation", *rotation)
    record = {"at": datetime.now(timezone.utc).isoformat(), "apk": apk.name, "size": apk.stat().st_size,
              "apkSHA256": hashlib.sha256(apk.read_bytes()).hexdigest(), "embeddedBytes": len(embedded),
              "embeddedSHA256": hashlib.sha256(embedded).hexdigest(), "exactPageMatch": True,
              "package": PACKAGE, "androidApi": adb("shell", "getprop", "ro.build.version.sdk"),
              "emulator": "MuMu Android 12, instance 1", "serial": SERIAL, "brand": "灵感星球",
              "coldLaunch": True, "backTest": ["发布选择 → 首页", "发布选择 → 作品编辑 → 首页", "首页 → 退出预览"], "appearances": modes,
              "restoredNightMode": baseline, "restoredOrientation": rotation}
    with tempfile.NamedTemporaryFile("w", dir=report_dir, encoding="utf8", delete=False) as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    Path(f.name).replace(report_dir / "android.json")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path, default=HERE / "out/见作-安卓预览.apk")
    parser.add_argument("--page", type=Path, default=HERE.parent / "见作-手机交互预览.html")
    parser.add_argument("--reports", type=Path, default=HERE.parent / "ui/previews/planet-release")
    args = parser.parse_args()
    verify(args.apk, args.page, args.reports)
