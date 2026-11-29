"""Verify a release in portrait on project-owned MuMu instance 1 (already started)."""
import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from verify_release import HERE, PACKAGE, SERIAL, adb, ui_nodes, wait_node


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    Path(tmp.name).replace(path)


def save_json(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, indent=2).encode())


def settings():
    pairs = {"size":"wm size", "density":"wm density", "fixed":"wm fixed-to-user-rotation",
             "rotation":"wm user-rotation", "rawRotation":"settings get system user_rotation",
             "accelerometer":"settings get system accelerometer_rotation", "night":"cmd uimode night"}
    return {k:adb("shell", *cmd.split()) for k,cmd in pairs.items()}


def rect(node):
    return list(map(int,re.fullmatch(r"\[(\d+),(\d+)]\[(\d+),(\d+)]",node.get("bounds")).groups()))


def named(nodes, text):
    return next(n for n in nodes if n.get("text")==text or n.get("content-desc")==text)


def tap(text):
    x,y=wait_node(text,clickable=True)
    adb("shell","input","tap",x,y)


def capture(out, filename):
    data=adb("exec-out","screencap","-p",binary=True)
    with Image.open(io.BytesIO(data)) as im:
        assert im.size==(1080,2340), im.size
        im.verify()
    atomic(out/filename,data)
    return {"file":filename,"pixels":[1080,2340],"sha256":sha(data)}


def search_keyboard(out, home_button):
    def ime_visible():
        return "mInputShown=true" in adb("shell", "dumpsys", "input_method")

    tap("搜索作品、作者或说出你的需求")
    wait_node("AI 搜索")
    edit = next(n for n in ui_nodes() if n.get("class") == "android.widget.EditText")
    left,top,right,bottom = rect(edit)
    adb("shell","input","tap",(left+right)//2,(top+bottom)//2)
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline and not ime_visible():
        time.sleep(.2)
    record = {"inputMethod":adb("shell","settings","get","secure","default_input_method"),
              "imeShown":ime_visible(), "homeButtonBefore":home_button}
    assert record["imeShown"], "System input method did not activate on tapped search input"
    if record["imeShown"]:
        # A MuMu hardware keyboard can report an active IME with a zero-height soft panel.
        frame = None
        deadline = time.monotonic()+3
        while time.monotonic()<deadline:
            display = adb("shell","dumpsys","window","displays")
            match = re.search(r"InsetsSource type=ITYPE_IME frame=\[(\d+),(\d+)\]\[(\d+),(\d+)\] visible=true",display)
            if match:
                frame = list(map(int, match.groups()))
                if frame[3] > frame[1]: break
            time.sleep(.25)
        record["visibleSystemImeFramePx"] = frame
        record["softPanelHeightPx"] = frame[3] - frame[1] if frame else None
        record["softPanelVisible"] = bool(frame and frame[3]>frame[1])
        if not record["softPanelVisible"]:
            record["scope"] = "系统输入法已激活，模拟器未显示占屏软键盘；无法据此验证实体手机的软键盘遮挡。"
        adb("shell","input","text","AI")
        nodes = ui_nodes()
        assert any(n.get("class") == "android.widget.EditText" and n.get("text") == "AI" for n in nodes), "Input did not reach search field"
        record["enteredText"] = "AI"
        record["screenshot"] = capture(out, "android-portrait-search-ime.png")
        for node in nodes:
            if node.get("class") == "android.webkit.WebView":
                record["webViewWhileTyping"] = rect(node)
            if "首页" in (node.get("text"), node.get("content-desc")) and node.get("clickable") == "true":
                record["homeButtonWhileTyping"] = rect(node)
        adb("shell","input","keyevent","KEYCODE_BACK")
        wait_node("AI 搜索")
        assert not ime_visible(), "First Back did not close the system keyboard"
        record["firstBackClosedKeyboardOnSearch"] = True
        record["homeButtonAfterKeyboardClosed"] = rect(named(ui_nodes(),"首页"))
        assert record["homeButtonAfterKeyboardClosed"] == home_button
    adb("shell","input","keyevent","KEYCODE_BACK")
    wait_node("探索精选作品", clickable=True)
    record["returnedToHomepage"] = True
    return record


def verify(expected_sha,out):
    source=HERE.parent/"见作-手机交互预览.html"
    alias=HERE.parent/"灵感星球-首页预览.html"
    apk=HERE/"out/见作-安卓预览.apk"
    assert sha(source.read_bytes())==sha(alias.read_bytes())==expected_sha
    assert adb("get-serialno")==SERIAL and adb("shell","getprop","sys.boot_completed")=="1"
    with tempfile.TemporaryDirectory(prefix="planet-portrait-") as staging:
        copy=Path(staging)/"installed.apk"
        path=adb("shell","pm","path",PACKAGE).splitlines()[0].removeprefix("package:")
        adb("pull",path,str(copy))
        apk_sha=sha(copy.read_bytes())
        assert apk_sha==sha(apk.read_bytes())
        with zipfile.ZipFile(copy) as archive:
            assert archive.testzip() is None
            assert archive.read("assets/index.html")==source.read_bytes()
        command=["E:/Java/bin/java.exe","-jar","E:/android-sdk/build-tools/34.0.0/lib/apksigner.jar",
                 "verify","--verbose","--print-certs",str(copy)]
        sig=subprocess.run(command,text=True,check=True,capture_output=True).stdout
        schemes={k:s=="true" for k,s in re.findall(r"Verified using (v[\d.]+) scheme [^\n]+: (true|false)",sig)}
        assert schemes.get("v2") and schemes.get("v3")
        signature={"apkSHA256":apk_sha,"kind":"本机预览调试证书","schemes":schemes,
            "signers":int(re.search(r"Number of signers: (\d+)",sig)[1]),
            "certificateDN":re.search(r"certificate DN: ([^\n]+)",sig)[1],
            "certificateSHA256":re.search(r"certificate SHA-256 digest: ([a-f0-9]+)",sig)[1],
            "keyAlgorithm":re.search(r"key algorithm: ([^\n]+)",sig)[1],
            "keyBits":int(re.search(r"key size \(bits\): (\d+)",sig)[1]),
            "sourceStamp":"Verified for SourceStamp: true" in sig,
            "rootPages":{p.name:expected_sha for p in [source,alias]},
            "embeddedSHA256":expected_sha,"installedEmbeddedSHA256":expected_sha}
        save_json(out/"android-signature.json",signature)
    orig=settings()
    try:
        adb("shell","wm","size","1080x2340"); adb("shell","wm","density","420")
        adb("shell","wm","fixed-to-user-rotation","enabled"); adb("shell","wm","user-rotation","lock","0")
        adb("shell","am","force-stop",PACKAGE)
        startup=adb("shell","am","start","-W","-n",PACKAGE+"/.MainActivity")
        assert "Status: ok" in startup and "LaunchState: COLD" in startup
        wait_node("查看校园智能助手",clickable=True); wait_node("探索精选作品",clickable=True)
        nodes=ui_nodes()
        shot=capture(out,"android-portrait.png")
        dock={k:rect(named(nodes,k)) for k in ["首页","作品广场","选择发布内容","社区论坛","个人中心"]}
        assert all(named(nodes,k).get("clickable")=="true" for k in dock)
        assert all(0<=x1<x2<=1080 and 63<=y1<y2<=2340 for x1,y1,x2,y2 in dock.values())
        bottom=2340-max(r[3] for r in dock.values())
        # The 411 CSS px viewport at 420 dpi uses the 32 CSS px bottom band.
        # Accessibility nodes may include a one-pixel border; verify the physical band too.
        assert abs(bottom-32*420/160)<=4, ("bottom clearance",bottom,dock)
        with Image.open(out/shot["file"]) as screen:
            band=screen.convert("RGB")
            assert band.getpixel((540,2336))!=band.getpixel((30,dock["首页"][1]+18)), "Bar and bottom band indistinguishable"
        frames=adb("shell","dumpsys","window","displays"); assert "DisplayFrames w=1080 h=2340 r=0" in frames
        sources=re.findall(r"InsetsSource type=(\w+) frame=(\[\d+,\d+\]\[\d+,\d+\]) visible=(true|false)",frames)
        insets={k:v for k,v,vis in sources if vis=="true"}
        web=rect(next(n for n in nodes if n.get("class")=="android.webkit.WebView"))
        assert web==[0,63,1080,2340] and insets.get("ITYPE_STATUS_BAR")=="[0,0][1080,63]"
        assert "ITYPE_NAVIGATION_BAR" not in insets
        viewport=rect(named(nodes,"校园作品内容")); assert viewport[3]<=dock["首页"][1]
        brand=rect(named(nodes,"灵感星球首页")); assert brand[1]>=web[1]
        cta=rect(named(nodes,"探索精选作品"))
        # The round upper lip paints outside the accessibility rectangle for its slot.
        # Tap a blue pixel above the bar, without scrolling the underlying document.
        px=(dock["选择发布内容"][0]+dock["选择发布内容"][2])//2
        py=dock["首页"][1]-round(8*420/160)
        with Image.open(out/shot["file"]) as screen:
            blue=screen.convert("RGB").getpixel((px,py))
        assert blue[2]-blue[0]>75 and viewport[3]<=py<dock["首页"][1],(blue,py,dock)
        adb("shell","input","tap",px,py); wait_node("发布作品",clickable=True); wait_node("写文章",clickable=True)
        adb("shell","input","keyevent","KEYCODE_BACK"); wait_node("探索精选作品",clickable=True)
        tap("探索精选作品")
        wait_node("作品排序")
        tap("首页"); wait_node("探索精选作品",clickable=True)
        tap("筛选"); wait_node("筛选作品")
        tap("艺术学院"); wait_node("查看 2 件作品",clickable=True)
        filtershot=capture(out,"android-portrait-filter.png")
        adb("shell","input","keyevent","KEYCODE_BACK"); wait_node("探索精选作品",clickable=True)
        tap("作品广场"); wait_node("首页",clickable=True)
        assert any(n.get("text")=="作品广场" and n.get("clickable")!="true" for n in ui_nodes())
        tap("首页"); wait_node("探索精选作品",clickable=True)
        tap("查看校园智能助手"); wait_node("作品详情"); wait_node("校园智能助手")
        detail=capture(out,"android-portrait-detail.png")
        adb("shell","input","keyevent","KEYCODE_BACK"); wait_node("探索精选作品",clickable=True)
        tap("社区论坛"); wait_node("校园论坛"); wait_node("发文章",clickable=True)
        forum=capture(out,"android-portrait-forum.png")
        tap("首页"); wait_node("探索精选作品",clickable=True)
        keyboard=search_keyboard(out,dock["首页"])
        # The card's own action may be below the fold. Exercise that action, not a header proxy.
        for attempt in range(5):
            now=ui_nodes()
            area=rect(named(now,"校园作品内容"))
            actions=[rect(n) for n in now if (n.get("text")=="试用" or n.get("content-desc")=="试用") and n.get("clickable")=="true"]
            target=next(((l+r>>1,t+b>>1) for l,t,r,b in actions if r>l and b>t and area[1]<=(t+b)/2<area[3]),None)
            if target: break
            adb("shell","input","swipe",400,1550,400,1000,320)
        else: raise AssertionError("Card trial button not reachable by scrolling")
        adb("shell","input","tap",*target)
        wait_node("运行样例",clickable=True)
        tap("运行样例"); wait_node("体验结果")
    finally:
        for name,key in [("density","density"),("size","size")]:
            prev=re.search(r"Override (?:density|size): ([^\n]+)",orig[key])
            adb("shell","wm",name,prev[1] if prev else "reset")
        adb("shell","wm","user-rotation","lock",orig["rawRotation"])
        adb("shell","wm","fixed-to-user-rotation",orig["fixed"])
        adb("shell","wm","user-rotation",*orig["rotation"].split())
        restored=settings(); assert restored==orig, (restored,orig)
    result={"at":datetime.now(timezone.utc).isoformat(),"status":"passed","package":PACKAGE,"device":SERIAL,
            "emulator":"MuMu Android 12, instance 1","api":adb("shell","getprop","ro.build.version.sdk"),
            "apkSHA256":apk_sha,"installedApkMatchesLocal":True,"installedEmbeddedSHA256":expected_sha,
            "coldLaunch":True,"orientation":"portrait","densityDpi":420,"rotation":0,"screenshot":shot,
            "detailScreenshot":detail,"forumScreenshot":forum,"visibleSystemInsets":insets,
            "webViewBounds":web,"mainViewportBounds":viewport,"topHomeButtonBounds":brand,
            "exploreCtaBounds":cta,"exploreCtaOpenedDirectory":True,
            "raisedPublish":{"tapPx":[px,py],"rgb":blue,"barSlotTopPx":dock["首页"][1],
                             "openedBothChoices":True,"androidBackReturnedHome":True},
            "homeCardTrial":{"tapPx":target,"ranSample":True,"observedResult":"体验结果"},
            "filterDraft":{"choice":"艺术学院","matches":2,"backCancelledToHome":True,"screenshot":filtershot},
            "systemBottomNavigationInsetPx":0,"dockButtons":dock,"minimumButtonBottomClearancePx":bottom,
            "testedNavigation":["首页 → 底栏作品广场 → 首页","首页 → 校园智能助手详情 → Android 系统返回 → 首页","首页 → 校园论坛 → 首页"],
            "searchKeyboard":keyboard,
            "safeAreaScope":"本实例未显示底部系统导航栏；该项为零底部系统导航区上的实测。",
            "environmentRestored":restored}
    save_json(out/"android-portrait.json",result)
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html_sha256")
    parser.add_argument("--out",type=Path,default=HERE.parent/"ui/previews/planet-release")
    args=parser.parse_args()
    verify(args.html_sha256,args.out)
