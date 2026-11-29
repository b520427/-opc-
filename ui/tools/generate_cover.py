import argparse
import base64
import hashlib
import io
import json
import os
import sys
from pathlib import Path
from urllib import error, request

URL = 'https://agent3.shyfai.cn/v1/images/generations'
PROMPT = ('Editorial archive photograph for a university geology project. A slate specimen with sharply visible folded silver strata, a small brass geological compass and the edge of a khaki field notebook rest on a dark evergreen table in side daylight. Actual stone and paper texture, restrained natural colours, low angle overhead, no gloss. Main subject on the right; quiet dark lower left for a UI title added separately. No text, logos, hands or watermark. Single landscape photograph.')

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def main():
    parser = argparse.ArgumentParser(description='用服务端密钥生成单张作品封面')
    parser.add_argument('--prompt', default=PROMPT)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1]/'assets'/'field-generated.webp')
    parser.add_argument('--ask-local', action='store_true')
    parser.add_argument('--check', action='store_true', help='检查配置，不请求网络、不产生费用')
    args = parser.parse_args()
    if args.check:
        print('SHYFAI_API_KEY: ' + ('已配置' if os.getenv('SHYFAI_API_KEY') else '未配置；未调用服务'))
        return 0
    if args.output.exists():
        print('目标文件已存在，请另选名称。', file=sys.stderr)
        return 2
    key = os.environ.get('SHYFAI_API_KEY', '').strip()
    if args.ask_local and not key:
        import tkinter as tk
        from tkinter import simpledialog
        win = tk.Tk(); win.withdraw(); win.attributes('-topmost', True)
        try:
            key = (simpledialog.askstring('见作 · 单张封面', '输入已轮换的新密钥；仅发送至 agent3.shyfai.cn 一次。', show='*', parent=win) or '').strip()
        finally:
            win.destroy()
    if not key:
        print('没有本机密钥，未发送请求。', file=sys.stderr)
        return 2
    payload = json.dumps({'model':'gpt-image-2','prompt':args.prompt,'size':'1536x1024','n':1,'quality':'auto','output_format':'png','response_format':'b64_json'}, ensure_ascii=False).encode()
    tag = 'jianz-cover-' + hashlib.sha256(payload).hexdigest()[:24]
    req = request.Request(URL, data=payload, headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','Idempotency-Key':tag}, method='POST')
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=420) as resp:
            raw = resp.read(32 * 1024 * 1024 + 1)
        if len(raw)>32*1024*1024:
            raise ValueError('图片超出允许大小')
        data = base64.b64decode(json.loads(raw)['data'][0]['b64_json'],validate=True)
        from PIL import Image
        with Image.open(io.BytesIO(data)) as image:
            if image.width*image.height>20_000_000:
                raise ValueError('像素数过大')
            image.load(); image.thumbnail((1440,1200))
            with args.output.open('xb') as out:
                image.convert('RGB').save(out,'WEBP',quality=88)
    except error.HTTPError as exc:
        print('生图请求未完成，HTTP '+str(exc.code)+'；未自动重试。',file=sys.stderr); return 1
    except (error.URLError,TimeoutError,ValueError,KeyError,IndexError,OSError):
        print('没有取得可验证的图像，不重发请求；请到服务商控制台核对。',file=sys.stderr); return 1
    print('已保存：'+str(args.output)); return 0

if __name__=='__main__':
    sys.exit(main())
