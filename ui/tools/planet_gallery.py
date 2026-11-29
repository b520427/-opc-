"""Validate every selected original and publish a browsable, offline design index."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parents[1] / 'art-direction'
OUT = BASE / 'gallery'


def audit(entry):
    batch = entry.parent
    picked = json.loads(entry.read_text('utf-8'))
    receipt = json.loads((batch / 'receipt.json').read_text('utf-8'))
    key = batch.name.rsplit('-v', 1)[0]
    assert receipt['items'] == 3 and receipt['n'] == 3 and receipt['phase'] == 'received', batch
    assert picked['selected'] in (1,2,3) and picked['reason'] and picked['batch'] == batch.name, batch
    assert len(picked['candidates']) == 3, batch
    hashes = set()
    figures = []
    for i, expected in enumerate(picked['candidates'], 1):
        src = batch / f'{i}.png'
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        with Image.open(src) as im:
            im.load()
            assert digest == expected['sha256'] and i == expected['candidate'], src
            assert im.size == (expected['width'], expected['height']), src
            if not key.startswith('asset-'):
                assert im.size == (2160,3840) and im.format in ('PNG','WEBP','JPEG') and im.n_frames==1, src
            im.thumbnail((220,300), Image.Resampling.LANCZOS)
            thumb = f'{batch.name}-{i}.webp'
            im.save(OUT / thumb, 'WEBP', quality=76)
        hashes.add(digest)
        figures.append(f'<a href="../rendered/{batch.name}/{i}.png"><img src="{thumb}" alt="候选 {i}" loading="lazy"><span>{"✓ 入选 " if picked["selected"] == i else "候选 "}{i}</span></a>')
    assert len(hashes) == 3, batch
    label = titles.get(key, key)
    runtime = '../../previews/planet-release/screens/'+key+'.png'
    screenshot = f' · <a href="{runtime}">浏览器实拍</a>' if (OUT / runtime).is_file() else ''
    block = (f'<article id="{key}"><h2>{escape(label)}</h2><div>{"".join(figures)}</div><p>{escape(picked["reason"])}</p>'
             f'<small>{batch.name} · <a href="../rendered/{batch.name}/prompt.txt">本轮提示词</a> · '
             f'<a href="../rendered/{batch.name}/selection.json">尺寸与 SHA-256</a>{screenshot}</small></article>')
    return key,block,{'key':key,'batch':batch.name,'winner':picked['selected'],'reason':picked['reason'],'candidates':picked['candidates']}


titles = dict(zip('discover publish forum mine home-latest home-rank filters search search-results search-empty detail detail-dossier review experience experience-result experience-android experience-link experience-sample feedback forum-messages forum-activity thread newpost photo inbox chat profile certs cert cert-school cert-company cert-pending mentors mentors-empty guidance project-card edit-work settings preferences password password-change opinion session login loading discover-empty mine-liked mine-saved mine-recent'.split(),
    '作品广场 发布作品 校园论坛 个人中心 最新发布 试用排行 组合筛选 搜索入口 搜索结果 搜索空态 作品详情 版本档案 作品评价 试用输入 试用结果 安卓下载 外部体验 作者样例 反馈与复测 论坛私信 论坛互动 文章详情 写文章 配图大图 收件箱 私信对话 编辑资料 身份认证 学生认证 校方认证 企业认证 待审核 导师候选夹 候选夹空态 导师指导 校内项目卡 编辑作品 设置 通知偏好 设置密码 修改密码 意见反馈 退出确认 本机登录 吐火加载 广场空态 点赞书架 收藏书架 体验足迹'.split(), strict=True))
titles.update({'asset-'+k:v for k,v in zip('hero discussion campus-ai image-studio focus-timer loader scribe reader folder lookup'.split(),'首页小龙 讨论小龙 校园助手封面 图像工坊封面 专注计时封面 吐火八帧 书写小龙 阅读小龙 文件夹小龙 搜索小龙'.split(),strict=True)})


def make():
    OUT.mkdir(exist_ok=True)
    pages = json.loads((BASE/'pages.json').read_text('utf-8'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(audit, sorted((BASE/'rendered').glob('*/selection.json'))))
    indexed = {k:(block,record) for k,block,record in rows}
    expected = [k for k in pages if k!='home']+[k for k in titles if k.startswith('asset-')]
    assert set(indexed) == set(expected) and len(indexed)==len(rows), 'Missing/duplicate selected batches'
    html = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>灵感星球 · 选稿册</title><style>*{box-sizing:border-box}body{margin:auto;max-width:1200px;padding:28px 16px 64px;font:16px/1.55 system-ui,sans-serif;color:#142d54;background:#edf3ff}h1{margin-bottom:4px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,410px),1fr));gap:14px}article{background:white;padding:16px;border-radius:18px;min-width:0}article>div{display:flex;gap:8px}article>div>a{flex:1;min-width:0;text-align:center}img{width:100%;height:clamp(120px,22vw,225px);object-fit:contain;display:block}a{color:#1c5cae}h2{font-size:19px;margin:0 0 8px}small{color:#596a82}nav{margin:16px 0}</style><h1>灵感星球 · 选稿册</h1><p>首页采用上传母版；49 个页面与状态各审核三张 2160 × 3840 原图；10 组独立素材按用途保留原始分辨率。点缩略图查看原稿。</p><nav><a href="../../assets/planet/homepage-reference.png">首页母版</a> · <a href="../../assets/planet/mascot-turnaround.png">角色四视图</a> · <a href="../../assets/planet/mascot-actions.png">动作参考</a> · <a href="../research.md">公开设计依据</a></nav><main>'''
    (OUT/'index.html').write_text(html+''.join(indexed[k][0] for k in expected)+'</main></html>','utf-8')
    (OUT/'audit.json').write_text(json.dumps([indexed[k][1] for k in expected],ensure_ascii=False,indent=2),'utf-8')
    print(f'{len(pages)-1} UI + {len(indexed)-len(pages)+1} asset groups; {3*len(indexed)} original images verified')


if __name__=='__main__':
    make()
