"""Submit three independent, simultaneous image edits with a shared set of reference images."""
import base64
import concurrent.futures
import hashlib
import json
import os
import uuid
from io import BytesIO
from urllib.parse import urlsplit

from PIL import Image
import planet_generate as gen
from planet_iteration3 import BASE, COMMON, PAGES


def main():
    key = os.environ['SHYFAI_API_KEY']
    folder = BASE / 'search-v3'
    folder.mkdir()  # no duplicate charges on accidental invocation
    variants = [
        '设计A：克制的工作台，紧凑共用标题栏：返回、居中“AI 搜索”、右侧小龙；标题下完整搜索工具。留出纵向浏览空间。',
        '设计B：将输入栏作为第一视觉焦点。结果/空搜索共用标题栏与输入位置，类别栏、横向作品小卡和简洁作者署名。',
        '设计C：突出文字的编辑和清除体验。页首标题与小龙微图标共存；输入区占满内容宽，弱化边框密度。'
    ]
    prompt = COMMON + '\n' + PAGES['search'] + '\n实际结果标题“石迹手记”。结果页只呈现搜索所需功能；不用另写一句营销文案。'
    (folder/'prompt.txt').write_text(prompt+'\n\n'+'\n'.join(variants),'utf8')
    refs = [{'image_url': 'data:image/jpeg;base64,'+base64.b64encode(
        (gen.UI.parent/'.mimosa/planet-home/api-inputs'/f'{n}.jpg').read_bytes()).decode()} for n in gen.REFS]

    def one(i, v):
        job = str(uuid.uuid4())
        def record(**kw):
            gen.atomic(folder/f'request-{i}.json',json.dumps(dict(at=gen.stamp(),idempotency=job,n=1,**kw),ensure_ascii=False).encode())
        record(phase='submitting')
        try:
            with gen.session() as sess:
                response=sess.post(gen.ORIGIN+'/v1/images/edits',headers={'Authorization':'Bearer '+key,'Idempotency-Key':job},
                   json=dict(model=gen.MODEL,prompt=prompt+'\n'+v,size=gen.SIZE,n=1,images=refs,output_format='png',response_format='url'),
                   timeout=(25,890),allow_redirects=False)
                response.raise_for_status()
                item=response.json()['data'][0]
                if 'b64_json' in item: data=base64.b64decode(item['b64_json'], validate=True)
                else:
                    url=urlsplit(item['url'])
                    if url.scheme not in ('https','http') or not url.hostname: raise ValueError('invalid asset')
                    media=sess.get(url._replace(scheme='https').geturl(),timeout=(18,120))
                    media.raise_for_status()
                    data=media.content
                with Image.open(BytesIO(data)) as im:
                    assert im.size==(2160,3840) and im.n_frames==1
                    im.verify()
                gen.atomic(folder/f'{i}.png',data)
                record(phase='received',sha256=hashlib.sha256(data).hexdigest())
                return True
        except Exception as e:
            stat=getattr(getattr(e,'response',None),'status_code',None)
            record(phase='error',error=type(e).__name__,status=stat)
            return False

    gen.receipt(folder,phase='submitting',submission='3 concurrent edits × n=1')
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(one,i,v) for i,v in enumerate(variants,1)]
        count=sum(j.result() for j in jobs)
    gen.receipt(folder,phase='received',items=count,submission='3 concurrent edits × n=1')
    print('Returned:',count,'/ 3')
    return 0 if gen.valid_group(folder) else 1


if __name__=='__main__':
    raise SystemExit(main())
