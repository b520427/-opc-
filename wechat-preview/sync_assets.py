"""Refresh the offline WeChat catalog; missing artwork uses a text-only layout."""
from pathlib import Path
import json
import re
from io import BytesIO

ROOT = Path(__file__).resolve().parent
UI = ROOT.parent / 'ui'
MINI = ROOT / 'mini'


def sync():
    works = json.loads((UI / 'src/catalog.json').read_text(encoding='utf-8-sig'))
    authors = json.loads((UI / 'src/authors.json').read_text(encoding='utf-8'))
    covers = 0
    for index, work in enumerate(works, 1):
        work['authorName'], work['authorRole'] = authors[work['author']][:2]
        work['displayDate'] = work['date'][5:].replace('-', '.')
        name = work['art']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
            raise ValueError(f'Invalid artwork key: {name}')
        src = UI / 'assets' / (name + '.webp')
        generated = UI / 'assets' / (name + '-generated.webp')
        if generated.is_file():
            src = generated
        dest = MINI / 'assets' / (name + '.jpg')
        work.update(number=f'{index:02}', cover='')
        if src.is_file():
            from PIL import Image, ImageOps
            with Image.open(src) as image:
                image = ImageOps.exif_transpose(image).convert('RGB')
                image.thumbnail((960, 960), Image.Resampling.LANCZOS)
                for quality in (82, 72, 62, 52, 42):
                    buf = BytesIO()
                    image.save(buf, 'JPEG', quality=quality, optimize=True)
                    if buf.tell() <= 180 * 1024:
                        break
                else:
                    image.thumbnail((640, 640), Image.Resampling.LANCZOS)
                    buf = BytesIO()
                    image.save(buf, 'JPEG', quality=45, optimize=True)
                dest.write_bytes(buf.getvalue())
            work['cover'] = '/assets/' + dest.name
            covers += 1
        elif dest.exists():
            dest.unlink()
    (MINI / 'data/works.js').write_text('module.exports = ' + json.dumps(works, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'{len(works)} works, {covers} local JPEG covers')


if __name__ == '__main__':
    sync()
