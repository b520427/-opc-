import base64
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from planet_assets import load_embedded_assets

ui = Path(__file__).resolve().parents[1]
src = ui / 'src'

def read(name):
    return (src/name).read_text(encoding='utf-8')

def inline(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')

def build(output_dir=None):
    planet_assets = load_embedded_assets(ui / 'assets' / 'planet' / 'generated')
    catalog = json.loads(read('catalog.json'))
    covers = {}
    for work in catalog:
        key = work['art']
        path = ui/'assets'/(key+'.webp')
        generated = ui/'assets'/(key+'-generated.webp')
        if generated.is_file():
            path = generated
        covers[key] = 'data:image/webp;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')
    route_modules = ('planet-directory','planet-community','planet-reading','planet-account','planet-message-media','planet-share','planet-loader','planet-scrollnav','planet-announcements','planet-interaction','planet-compose','planet-surfaces','planet-pickers','planet-dock')
    css = '\n'.join(read(n) for n in ('design.css','showcase.css','edition.css','planet.css','planet-shell.css',*(name+'.css' for name in route_modules),'planet-feed-r6.css','planet-glyph-r7.css','planet-type-r7.css','planet-insets-r7.css','ux-detail.css','ux-search.css'))
    font_dir = ui/'assets/type'
    font_manifest = json.loads((font_dir/'faces.json').read_text(encoding='utf-8'))
    roles_dir = font_dir / 'r7'
    roles = json.loads((roles_dir/'faces.json').read_text(encoding='utf8'))
    faces = []
    for folder, entries in ((roles_dir, roles['faces']), (font_dir, font_manifest['faces'])):
        for face in entries:
            data = base64.b64encode((folder/face['file']).read_bytes()).decode('ascii')
            family = face.get('family', 'Jianz Interface')
            weight = face.get('weight', '100 900')
            faces.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};font-display:fallback;src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{face['range']}}}")
    css = '\n'.join([*faces, css])
    licenses = {'Noto Sans SC': (font_dir/'OFL.txt').read_text(encoding='utf-8-sig')}
    for source in roles['sources']:
        licenses[source['original']] = (roles_dir/source['license']).read_text(encoding='utf-8-sig')
    font_notice = '<script type="application/json" id="jz-font-license">'+inline(licenses)+'</script>'
    js = '\n'.join(read(n) for n in ('app.js','views.js','motion.js','controls.js','showcase.js','studio.js','search.js','social.js','planet.js',*(name+'.js' for name in route_modules),'planet-work-links.js','ux-detail.js','events.js'))
    assert not re.search(r'</script',js,re.I)
    page = '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content"><meta name="color-scheme" content="light dark"><title>见作 · 校园 AI 作品与交流</title><style>'''+css+'''</style></head><body><div id="jz-pocket-062" lang="zh-CN"><div class="app"><main aria-label="校园作品内容"></main><div class="actionbar" id="jz-actions" hidden></div><div class="dockarea"><nav class="dock" aria-label="主导航"><div class="track"><div class="marker" aria-hidden="true"><i class="gel"></i></div></div></nav></div></div><dialog id="jz-filters" aria-label="筛选作品"></dialog><p class="visually" role="status" aria-live="polite"></p></div><script type="application/json" id="jz-authors">'''+inline(json.loads(read('authors.json')))+'''</script><script type="application/json" id="jz-catalog">'''+inline(catalog)+'''</script><script type="application/json" id="jz-art">'''+inline(covers)+'''</script><script>(()=>{'use strict';\n'''+js+'''\n})();</script></body></html>'''
    page = page.replace('<div class="app"><main', '''<div class="app"><aside class="side-rail"><p class="side-label">发现</p><nav id="jz-side-nav" aria-label="桌面主导航"></nav><div class="side-footer"></div></aside><header class="workbar"><div class="workbar-location"><span class="campus-pin"></span> 河北地质大学 <span class="workbar-divider">/</span> <span id="jz-location">校园发现</span></div><div class="workbar-actions" id="jz-top-controls"></div></header><main''')
    page = page.replace('<p class="visually" role="status"', '<div id="jz-toast" class="workspace-toast" aria-live="polite" hidden></div><p class="visually" role="status"')
    page = page.replace('<script>(()=>', '<script type="application/json" id="planet-assets-data">'+inline(planet_assets)+'</script><script>(()=>')
    page = page.replace('<title>见作 · 校园 AI 作品与交流</title>','<title>灵感星球 · 校园 AI 创作社区</title>')
    if font_notice:
        page = page.replace('</body>',font_notice+'</body>')
    destination=Path(output_dir) if output_dir else ui.parent
    target=destination/'见作-手机交互预览.html'
    with NamedTemporaryFile(mode='w',encoding='utf-8',dir=target.parent,delete=False,suffix='.tmp') as tmp:
        tmp.write(page)
    Path(tmp.name).replace(target)
    alias=destination/'灵感星球-首页预览.html'
    with NamedTemporaryFile(mode='w',encoding='utf-8',dir=alias.parent,delete=False,suffix='.tmp') as tmp:
        tmp.write(page)
    Path(tmp.name).replace(alias)
    print(f'{target}: {target.stat().st_size:,} bytes; {len(covers)} catalog covers, {len(planet_assets)} planet assets')

if __name__=='__main__':
    try:
        build()
    except ValueError as error:
        raise SystemExit(str(error)) from error

