"""Build an offline acceptance index from the finished Planet captures. Never writes to screens/."""

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from html import escape
from io import BytesIO
from pathlib import Path

from PIL import Image

from planet_gallery import titles


UI = Path(__file__).resolve().parents[1]
ART = UI / "art-direction"
OUT = UI / "previews/planet-release"
SCREENS = OUT / "screens"
LOOP = UI.parent / ".mimosa/planet-home/approved-loader-loop.webp"
ATLAS = UI / "assets/planet/generated/loader.webp"
GALLERY = ART / "gallery/index.html"
R6 = UI / "previews/planet-polish-r6/index.html"
R7 = UI / "previews/planet-polish-r7/index.html"
CORE = ("home", "discover", "forum", "mine")
GROUPS = {
    "01": ("首页与发现", "home home-latest home-rank discover discover-empty filters search search-results search-empty"),
    "02": ("作品与体验", "detail detail-dossier review experience experience-result experience-android experience-link experience-sample feedback publish edit-work"),
    "03": ("论坛与消息", "forum forum-messages forum-activity thread newpost photo inbox chat"),
    "04": ("我的与校内", "mine mine-liked mine-saved mine-recent profile certs cert cert-school cert-company cert-pending mentors mentors-empty guidance project-card"),
    "05": ("设置与状态", "settings preferences password password-change opinion session login loading"),
}
REPORT_NAMES = {
    "account": "账号与个人中心", "community": "社区、发帖与私信", "navigation": "手势、返回与焦点",
    "reading": "作品阅读与体验", "directory": "作品目录与筛选", "android": "安卓安装与启动",
    "coverage": "页面覆盖记录", "pwa": "PWA 验证", "release": "发布检查",
    "screens": "截图映射", "capture": "截图生成记录", "smoke": "发布冒烟验证",
    "loader": "小龙加载", "studio": "发布工作台", "android-signature": "安卓签名",
    "home": "推荐首页", "summary": "回归汇总",
    "interaction":"首页切换、按压与取消","spacing":"封面与简介避让","scrollnav":"真实触摸收放底栏","timeline":"论坛时间线密度与回复",
    "search-input":"搜索焦点与中文输入","compose":"发布选择与下拖回弹","dock-stability":"切页与栏目定位",
}


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"))


def url(path):
    return escape(os.path.relpath(path, OUT).replace(os.sep, "/"), quote=True)


def inputs():
    if not R6.is_file():
        raise ValueError("缺少第六轮离线验收页：planet-polish-r6/index.html")
    if not R7.is_file():
        raise ValueError("缺少第七轮离线验收页：planet-polish-r7/index.html")
    pages = read_json(ART / "pages.json")
    ordered_keys = [k for _, keys in GROUPS.values() for k in keys.split()]
    if len(pages) != 50 or len(ordered_keys) != 50 or set(pages) != set(ordered_keys):
        raise ValueError("分组与 pages.json 的 50 个页面不匹配")
    rows = [r for r in read_json(ART / "gallery/audit.json") if r["key"] in pages]
    audit = {row["key"]: row for row in rows}
    if len(rows) != len(audit) or set(pages) - {"home"} != set(audit):
        raise ValueError("49 个页面的入选记录缺失或重复")
    missing = [k for k in ordered_keys if not (SCREENS / f"{k}.png").is_file()]
    if missing:
        raise ValueError(f"缺少 {len(missing)} 张实拍：{', '.join(missing)}")
    gallery = GALLERY.read_text("utf-8")
    cards = {}
    for key in ordered_keys:
        capture = SCREENS / f"{key}.png"
        with Image.open(capture) as image:
            if image.format != "PNG" or image.n_frames != 1:
                raise ValueError(f"无效 PNG：{capture}")
            image.load()
            size = image.size
        if key == "home":
            original = UI / "assets/planet/homepage-reference.png"
            name, reason, audit_url = "推荐首页", "首页直接采用提供的首页母版。", None
        else:
            row = audit[key]
            if row["winner"] not in (1, 2, 3) or not row["reason"] or f'id="{key}"' not in gallery:
                raise ValueError(f"无效入选说明：{key}")
            original = ART / "rendered" / row["batch"] / f"{row['winner']}.png"
            name, reason, audit_url = titles[key], row["reason"], f"{url(GALLERY)}#{key}"
        if key == "search":
            rev = ART / "interaction-r3"
            revision = read_json(rev / "audit.json")
            batch = rev / revision["groups"]["search"]
            selected = read_json(batch / "selection.json")
            original = batch / f'{selected["selected"]}.png'
            reason, audit_url = selected["reason"], url(rev / "index.html")
        if not original.is_file():
            raise ValueError(f"缺少入选原图：{original}")
        cards[key] = (name, size, url(capture), url(original), reason, audit_url)
    with Image.open(LOOP) as loop:
        if loop.format != "WEBP" or loop.n_frames != 8:
            raise ValueError("批准的 WebP 预览应包含 8 帧")
        for index in range(8):
            loop.seek(index)
            loop.load()
    with Image.open(ATLAS) as atlas:
        if atlas.width != atlas.height * 8:
            raise ValueError("加载图集应为横排八帧")
    reports = [
        ("首页母版核对", UI / "previews/planet-home/verification.json"),
        ("八帧加载与减少动态效果", UI / "previews/planet-loader/verification.json"),
    ]
    reports.extend((REPORT_NAMES.get(p.stem, p.stem), p) for p in sorted(OUT.glob("*.json")))
    reports.extend((f"回归 · {REPORT_NAMES.get(p.stem, p.stem)}", p)
                   for p in sorted((OUT / "regression").glob("*.json")))
    for _, path in reports:
        read_json(path)
    return cards, reports


def overview():
    """Tile the four unmodified captures at a common width, keeping their aspect ratios."""
    with BytesIO() as buf:
        columns = []
        width, gap = 390, 12
        for key in CORE:
            with Image.open(SCREENS / f"{key}.png") as src:
                img = src.convert("RGB")
                columns.append(img.resize((width, round(img.height * width / img.width)), Image.Resampling.LANCZOS))
        canvas = Image.new("RGB", (len(columns) * (width + gap) - gap, max(i.height for i in columns)), "#e8edf5")
        for i, img in enumerate(columns):
            canvas.paste(img, (i * (width + gap), 0))
        canvas.save(buf, format="PNG", optimize=True)
        return buf.getvalue()


def replace(path, data):
    old = path.read_bytes() if path.exists() else None
    if old == data:
        return
    if old is not None:
        backup = Path(tempfile.gettempdir()) / "planet-release-index-backups"
        backup.mkdir(exist_ok=True)
        previous = backup / f"{path.stem}-{hashlib.sha256(old).hexdigest()[:16]}{path.suffix}"
        if not previous.exists():
            shutil.copy2(path, previous)
        print(f"原文件备份：{previous}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
        except BaseException:
            handle.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


STYLE = """
:root{color-scheme:light;--ink:#192745;--sub:#4e6078;--line:#d6dfe9;--blue:#194b99;--paper:#f4f7fa}
*{box-sizing:border-box}html{scroll-padding-top:1rem}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,"Microsoft YaHei",sans-serif}
a{color:var(--blue);text-underline-offset:3px}button,a{touch-action:manipulation}:focus-visible{outline:3px solid #b35c00;outline-offset:3px}
header,main,footer{max-width:1240px;margin:auto;padding:0 clamp(16px,4vw,52px)}header{padding-top:clamp(32px,7vw,80px);padding-bottom:24px}
.kicker,.number{font:700 .73rem/1.5 ui-monospace,Consolas,monospace;letter-spacing:.12em;color:var(--blue)}
h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(2.1rem,5vw,4.4rem);letter-spacing:-.06em;line-height:1.12;margin:12px 0}h2{font-size:clamp(1.4rem,3vw,2.35rem);letter-spacing:-.04em}
.intro,.note,figcaption,footer{color:var(--sub)}.intro{max-width:46rem}nav,.reports{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}
nav a,.reports a,button{font:inherit;font-size:.86rem;font-weight:650;background:white;border:1px solid var(--line);border-radius:100px;padding:7px 13px;color:var(--blue);text-decoration:none}
nav a:hover,.reports a:hover,button:hover{background:#e5eefc}button{cursor:pointer}[hidden]{display:none!important}
.overview,.motion,.group,.report{margin:0 0 32px}.overview{background:#e8edf5;border-radius:18px;overflow:hidden;border:1px solid var(--line)}.overview img{display:block;width:100%;height:auto}
.overview figcaption{padding:10px 16px;background:#fff}.head{border-top:1px solid var(--line);padding-top:16px;margin:0 0 14px;display:flex;align-items:baseline;justify-content:space-between;gap:10px}.head small{color:var(--sub)}
.players{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}.players figure{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px;display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap}
.stage,.loadshot{width:clamp(80px,16vw,155px);height:clamp(105px,23vw,200px);display:grid;place-items:center}.stage{height:auto;aspect-ratio:1}
.stage img,.loadshot img{max-width:100%;max-height:100%;display:block}.still{width:100%;aspect-ratio:1;background-size:800% 100%;background-repeat:no-repeat}
figcaption h3{font-size:1rem;color:var(--ink)}.players figcaption p{font-size:.84rem;margin:4px 0 9px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(175px,100%),1fr));gap:12px}.card{min-width:0;border:1px solid var(--line);background:white;border-radius:13px;overflow:hidden;align-self:start}
.shot{background:#e9eef5;padding:10px;display:grid;place-items:center}.shot img{display:block;width:100%;height:clamp(170px,20vw,230px);object-fit:contain}
.cardbody{padding:12px}.cardbody h3{font-size:1rem}.meta{color:var(--sub);font-size:.7rem;overflow-wrap:anywhere;margin:2px 0 8px}.links{font-size:.8rem;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
details{font-size:.79rem;margin-top:6px;color:var(--sub)}summary{cursor:pointer;color:var(--blue)}details p{margin:5px 0}.report p{font-size:.9rem}.reports{margin-top:10px}footer{padding-bottom:32px;font-size:.81rem}
@media(max-width:550px){.cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.shot{padding:5px}.shot img{height:150px}.players{grid-template-columns:1fr}.players figure{justify-content:flex-start}.cardbody{padding:9px}.group,.report,.motion{margin-bottom:25px}}
"""


def render(cards, reports):
    nav = "".join(f'<a href="#g{n}">{label}</a>' for n, (label, _) in GROUPS.items())
    sections = []
    for n, (group, keys) in GROUPS.items():
        articles = []
        for key in keys.split():
            name, (w, h), shot, original, reason, design = cards[key]
            proof = f'<a href="{design}">比较三份候选</a>' if design else ""
            articles.append(f"""<article id="{key}" class="card">
<a class="shot" href="{shot}" aria-label="查看{name}实拍原图"><img src="{shot}" width="{w}" height="{h}" loading="lazy" alt="{name}页面实拍"></a>
<div class="cardbody"><h3>{name}</h3><p class="meta">{key} · {w} × {h}</p><div class="links"><a href="{shot}">实拍原图</a><a href="{original}">{'首页母版' if key=='home' else '入选原稿'}</a></div>
<details><summary>选稿说明</summary><p>{escape(reason)}</p>{proof}</details></div></article>""")
        sections.append(f'<section class="group" id="g{n}"><div class="head"><div><span class="number">目录 / {n}</span><h2>{group}</h2></div><small>{len(articles)} 屏</small></div><div class="cards">{"".join(articles)}</div></section>')
    links = "".join(f'<a href="{url(path)}">{escape(label)}</a>' for label, path in reports)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>灵感星球 · 离线验收图册</title><style>{STYLE}</style></head>
<body><header id="top"><div class="kicker">PLANET / 界面验收图册</div><h1>灵感星球</h1><p class="intro">50 个页面与状态的浏览器实拍。点开实拍查看原尺寸，或对照入选原稿和选稿理由。</p>
<nav aria-label="本页导航"><a href="{url(R7)}">第七轮 · 手机导航与文字</a><a href="{url(R6)}">第六轮 · 底栏与作品双列</a><a href="#polish">历次对照</a>{nav}<a href="#motion">加载动效</a><a href="#reports">验证报告</a></nav></header><main>
<figure class="overview"><a href="overview.png"><img src="overview.png" alt="推荐首页、作品广场、校园论坛、个人中心四屏实拍并列"></a><figcaption>从左至右：推荐首页、作品广场、校园论坛、个人中心。 <a href="overview.png">打开四屏总图</a></figcaption></figure>
<section id="polish" class="motion"><div class="head"><h2>底栏动效与作品双列</h2><small>第六轮</small></div><div class="reports"><a href="{url(R6)}">看底栏实录、双列作品和逐帧对照</a></div><div class="head"><h2>搜索、发布与导航</h2><small>第三轮</small></div><div class="reports"><a href="../../art-direction/interaction-r3/index.html">本轮稿件、实拍与交互验证</a></div><div class="head"><h2>滑动与阅读</h2><small>第二轮</small></div><div class="reports"><a href="../planet-interaction/home-comparison.webp">首页调整前后</a><a href="../planet-interaction/forum-comparison.webp">论坛调整前后</a><a href="../planet-interaction/interaction.mp4">播放真实手势录屏</a></div></section>
<section id="motion" class="motion"><div class="head"><h2>加载中的小龙</h2><small>8 帧循环</small></div><div class="players">
<figure><a class="loadshot" href="screens/loading.png"><img src="screens/loading.png" alt="小龙加载页面实拍"></a><figcaption><h3>加载页面</h3><p>查看小龙在页面中的位置和比例。</p><a href="screens/loading.png">打开整屏实拍</a></figcaption></figure>
<figure><div class="stage"><div class="still" id="still" role="img" aria-label="小龙起始姿势" style="background-image:url('{url(ATLAS)}')"></div><img id="loop" alt="小龙吐火的八帧循环" hidden></div><figcaption><h3>小龙吐火</h3><p>按需播放，可随时停止。</p><button type="button" id="play" aria-pressed="false" hidden>播放动图</button><noscript><a href="approved-loader-loop.webp">播放动图</a></noscript></figcaption></figure>
</div></section>{"".join(sections)}
<section id="reports" class="report"><div class="head"><h2>验证报告</h2></div><p class="note">打开原始记录查看检查范围、运行条件与结果。</p><div class="reports">{links}<a href="{url(GALLERY)}">全部候选与选稿说明</a></div></section>
</main><footer><a href="#top">回到页首 ↑</a></footer><script>
const play=document.getElementById("play"),loop=document.getElementById("loop"),still=document.getElementById("still");play.hidden=false;
play.addEventListener("click",()=>{{const on=play.getAttribute("aria-pressed")!=="true";if(on)loop.src="approved-loader-loop.webp";else loop.removeAttribute("src");loop.hidden=!on;still.hidden=on;play.setAttribute("aria-pressed",String(on));play.textContent=on?"停止动图":"播放动图";}});
</script></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Validate the inputs without writing files.")
    args = parser.parse_args()
    try:
        cards, reports = inputs()
        print(f"已校验 {len(cards)} 个页面、{len(reports)} 份 JSON 记录和 8 帧小龙预览。")
        if not args.check_only:
            html = render(cards, reports).encode("utf-8")
            replace(OUT / "overview.png", overview())
            replace(OUT / "approved-loader-loop.webp", LOOP.read_bytes())
            replace(OUT / "index.html", html)
            print(OUT / "index.html")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
