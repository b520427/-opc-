"""Validate three original renders and make labelled contact sheets for human review."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1] / 'art-direction' / 'rendered'


def inspect_batch(folder):
    receipt = json.loads((folder / 'receipt.json').read_text(encoding='utf-8'))
    expected = tuple(map(int, receipt['size'].split('x')))
    if receipt.get('phase') != 'received' or receipt.get('items') != 3:
        raise ValueError(f'{folder.name}: batch has not returned three images')
    entries = []
    for index in (1, 2, 3):
        path = folder / f'{index}.png'
        with Image.open(path) as image:
            image.load()
            if image.size != expected:
                raise ValueError(f'{path}: requested {expected}, received {image.size}')
            entries.append({'candidate': index, 'width': image.width, 'height': image.height,
                            'mode': image.mode, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    if len({entry['sha256'] for entry in entries}) != 3:
        raise ValueError(f'{folder.name}: duplicate candidates')
    return entries


def sheet(names, out):
    width, height, caption = 265, 398, 22
    canvas = Image.new('RGB', (width * 3, (height + caption) * len(names)), '#dce4ee')
    pen = ImageDraw.Draw(canvas)
    for row, name in enumerate(names):
        folder = ROOT / name
        inspect_batch(folder)
        for col in range(3):
            with Image.open(folder / f'{col + 1}.png') as image:
                thumb = ImageOps.contain(image.convert('RGBA'), (width - 6, height - 2))
                x = col * width + (width - thumb.width) // 2
                y = row * (height + caption) + (height - thumb.height) // 2
                canvas.paste(thumb, (x, y), thumb)
            pen.text((col * width + 8, (row + 1) * (height + caption) - caption + 4),
                     f'{name}   /   {col + 1}', fill='#142849')
    out.parent.mkdir(exist_ok=True, parents=True)
    canvas.save(out, quality=91)


def select(name, index, reason):
    folder = ROOT / name
    entries = inspect_batch(folder)
    record = {'batch': name, 'selected': index, 'reason': reason, 'candidates': entries}
    path = folder / 'selection.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)
    return folder / f'{index}.png'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    layout = sub.add_parser('sheet')
    layout.add_argument('output', type=Path)
    layout.add_argument('names', nargs='+')
    choice = sub.add_parser('select')
    choice.add_argument('name')
    choice.add_argument('index', type=int, choices=(1, 2, 3))
    choice.add_argument('reason')
    args = parser.parse_args()
    if args.command == 'select':
        print(select(args.name, args.index, args.reason))
    else:
        sheet(args.names, args.output)
