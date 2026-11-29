"""Publish a portable review page for this revision without mixing it into previous batches."""
import hashlib
import json
from html import escape
from pathlib import Path
from datetime import datetime, timezone
import planet_review as review

UI = Path(__file__).resolve().parents[1]
OUT = UI / 'art-direction/interaction-r3'
PRE = UI / 'previews'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    review.ROOT = OUT
    valid = {key: next(p for p in OUT.glob(key+'-v*') if (p/'selection.json').exists())
             for key in ('search', 'compose', 'compose-icons')}
    blocks = []
    for name, label in [('search', '搜作品'), ('compose', '选择发布内容'), ('compose-icons', '作品框与纸笔')]:
        group = valid[name]
        selection = json.loads((group/'selection.json').read_text('utf8'))
        assert selection['candidates'] == review.inspect_batch(group)
        index = selection['selected']
        tiles = []
        from PIL import Image
        for i in range(1,4):
            with Image.open(group/f'{i}.png') as im:
                im.thumbnail((380,676))
                im.convert('RGB').save(group/f'thumb-{i}.webp',quality=83)
            tiles.append(f'<a href="{group.name}/{i}.png"><img loading="lazy" src="{group.name}/thumb-{i}.webp" alt="{label}方案 {i}"><span>{"✓ 入选" if i==index else "备选"} · {i}</span></a>')
        blocks.append(f'<section><h2>{label}</h2><p>{escape(selection["reason"])}</p><div class="grid">{"".join(tiles)}</div><p><a href="{group.name}/prompt.txt">完整提示词</a> · <a href="{group.name}/receipt.json">调用回执</a> · <a href="{group.name}/selection.json">核验尺寸与哈希</a></p></section>')
    html_sha = sha(UI.parent/'灵感星球-首页预览.html')
    evidence = {}
    for suite in ('search-input','compose','dock-stability'):
        rec = json.loads((PRE/f'planet-release/regression/{suite}.json').read_text('utf8'))
        assert rec['status']=='passed' and rec['html_sha256']==html_sha
        evidence[suite] = rec['status']
    for folder, name in [('planet-search','before-438'),('planet-search','focus-438'),('planet-search','results-438'),
                         ('planet-compose','compose-438x533'),('planet-compose','compose-438x533-drag'),('planet-compose','compose-438x533-returned')]:
        assert (PRE/f'{folder}/{name}.png').is_file(), name
    report = dict(checked_at=datetime.now(timezone.utc).isoformat(), html_sha256=html_sha,
                  groups={k:v.name for k,v in valid.items()}, reviewed_4k_candidates=9,
                  excluded_groups=['search-v1: only two returned','search-v2: upstream response timeout, no images received'],current_build=evidence)
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>灵感星球 · 搜索、发布与导航验收</title><style>
    *{box-sizing:border-box}body{background:#f3f6fc;color:#172d49;margin:auto;max-width:980px;padding:clamp(16px,4vw,42px);font:16px/1.65 system-ui,sans-serif}h1,h2{line-height:1.2}section{padding:clamp(12px,3vw,25px);background:white;border-radius:18px;margin:18px 0}a{color:#245dac;text-underline-offset:3px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.grid a{background:#f3f6fc;border-radius:8px;overflow:hidden;text-decoration:none;display:grid}.grid img{width:100%;height:auto;display:block}.grid span{padding:4px;text-align:center}p{max-width:68ch}small{color:#596c82}
    </style><h1>搜索、发布与导航</h1><p>同一份首页母版、两张小龙参考，三组独立选稿。点击查看 2160 × 3840 原稿。搜索首批只返回两张，第二批超时未收到图片；两批均未计入。</p>
    <section><h2>438 × 533 实拍</h2><div class="grid">
    <a href="../../previews/planet-search/before-438.png"><img src="../../previews/planet-search/before-438.png" alt="旧搜索"><span>调整前 · 焦点</span></a>
    <a href="../../previews/planet-search/focus-438.png"><img src="../../previews/planet-search/focus-438.png" alt="新搜索"><span>调整后 · 焦点</span></a>
    <a href="../../previews/planet-compose/compose-438x533.png"><img src="../../previews/planet-compose/compose-438x533.png" alt="发布悬浮面板"><span>调整后 · 发布</span></a></div>
    <p><a href="../../previews/planet-search/results-438.png">搜「石迹」后的页面</a> · <a href="../../previews/planet-compose/compose-438x533-drag.png">手指下拖中</a> · <a href="../../previews/planet-compose/compose-438x533-returned.png">松手回弹后</a></p>
    <p><a href="../../previews/planet-search/search.json">输入与键盘验收</a> · <a href="../../previews/planet-compose/compose.json">发布验收</a> · <a href="../../previews/planet-interaction/dock-stability.json">四组屏幕的切换坐标</a></p></section>'''
    (OUT/'index.html').write_text(html+''.join(blocks)+'<p><a href="method.md">设计依据与审查</a> · <a href="audit.json">本轮构建核验</a> · <a href="../../previews/planet-release/index.html">完整验收图册</a></p></html>',encoding='utf8')
    print('Verified revision index:',OUT/'index.html')


if __name__ == '__main__':
    run()
