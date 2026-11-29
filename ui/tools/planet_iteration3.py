"""Generate, compare and archive interaction references separately from the original gallery."""
import argparse
import concurrent.futures
import os
import json
from pathlib import Path

import planet_generate as gen
import planet_review as review

BASE = gen.UI / "art-direction" / "interaction-r3"
COMMON = """用上传的三张图作为同一个产品的参考：第一张是手机版首页，决定字重层级、材质、按钮边缘、留白和图标语言；第二、三张共同限定小龙身份与造型。设计这一应用的真实手机竖屏截图，2160×3840，一张只呈现一个首屏。不画手机外壳、设计说明或样机背景。真实中文内容优先，使用首页的品牌关系，允许构图和细节发挥，不引入其他产品的品牌。核心动作清晰，装饰不挤压触控区域。底部用首页四个目的地夹中央圆形加号，中央加号永远无文字。"""
PAGES = {
    "compose": """从首页轻触下面中央加号，已弹出悬浮的发布选择层。能辨认出背后的首页，蒙层安静；浮层靠近拇指，为两种平级创作入口留足空间。标题“发布”，两项只写“发布作品”“写文章”，另有直观的关闭动作。不画额外入口、功能说明、积分、福利、营销口号。分别为两种内容创作设计有辨识度的同系列小图标：作品的几何立体物与文章的纸页笔画；不要让每个项目成为另一张套卡。小龙可借用极小的视觉细节，而非摆张新海报。考虑短屏时两个选项仍然能一次看全。""",
    "search": """用户来找校园 AI 作品，搜索输入已聚焦并键入“石迹”，可看到清除键与提交“搜索”，显示一条真实结果“石迹”。上一层返回、页标题、筛选入口仍可辨认。整条搜索工具在输入状态像一件完整的精制组件，仅有温和圆润的一重焦点边界；不要在文字输入区再套原生方框。图标、光线、按钮触感与首页一致；留出手指点按和足够正文排版空间。搜索后内容比装饰重要。避免把每一栏都做成胶囊、避免宣传标语、无关功能以及伪键盘。""",
}
ICONS = """这不是UI截图，它是交付前端的独立美术资源。参考第四张发布菜单第2方案上两个横向创作入口的图标；参考二、三是同一吉祥物的四视图及动作。输出一张竖向2160×3840原画画布；正中央同一水平线上摆放恰好两个小型3D图标，两个图标中心分别位于宽度25%、75%，每个不超过画布宽度38%，间距和四周留足白。左为小蓝龙从立体作品照片框后方探头、藏一角温暖高光；右为纸页与蓝色笔，顶边可有小龙爪，不要又画一张作品框。乳白蓝紫、精制软陶、高光克制、边缘清晰、有厚度，适合在小于45px时辨认。纯白无缝背景，没有任何字、数字、按钮底座、面板、分隔线、标签、其他物件和地面投影。"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cmd", choices=["generate", "sheet"])
    parser.add_argument("groups", nargs="*", metavar="GROUP")
    args = parser.parse_args()
    gen.OUT = review.ROOT = BASE
    BASE.mkdir(parents=True, exist_ok=True)
    if args.cmd == "generate":
        key = os.environ["SHYFAI_API_KEY"]
        refs = gen.upload()
        groups = args.groups or list(PAGES)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = []
            for name in groups:
                if name == 'compose-icons':
                    approved = BASE / "compose-v1/2.png"
                    with gen.session() as client:
                        reply = client.post(gen.PROXY + "/api/upload", data=approved.read_bytes(), headers={"Content-Type":"image/png"},timeout=(5,60))
                        reply.raise_for_status()
                        ref = dict(name="approved-compose.png", mime="image/png",uploadId=reply.json()["id"])
                    jobs.append(pool.submit(gen.generate,name,ICONS,key,[*refs,ref]))
                else:
                    jobs.append(pool.submit(gen.generate, name, COMMON + "\n" + PAGES[name], key, refs))
            results = [f.result() for f in concurrent.futures.as_completed(jobs)]
            print(json.dumps(results))
            if any(s not in ("ready", "existing") for _, s in results):
                raise SystemExit(1)
    else:
        groups = [next(p.name for p in sorted(BASE.glob(n + "-v*"), reverse=True) if gen.valid_group(p)) for n in PAGES]
        review.sheet(groups, BASE / "comparison.jpg")


if __name__ == "__main__":
    main()
