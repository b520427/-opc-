"""Reproduce the two optional roles: home display and code numerals.

Daily UI, titles and metrics now use the complete variable interface family.
Do not regenerate the former static common-Han fallback or rounded/serif UI
faces: that split caused mixed outlines and weights within user content.
"""
import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from subset_type import DIGEST, UI, range_string

OUT = UI / 'assets/type/r7'
ROLES = [
    ('display', 'Planet Display', 500, 'smiley/SmileySans-Oblique.ttf',
     'b447d7e781f08bc95c4c9f23ba71ed2b8ebb639aa7184485c71c4ca5afcd25c4',
     'https://github.com/atelier-anchor/smiley-sans/releases/tag/v2.0.1'),
    ('mono', 'Planet Figures', 600, 'mono.ttf',
     'd3c38e55c78f5b0f28009fddba4834ec503278936a5986032424c9bd2d23aa46',
     'https://github.com/google/fonts/tree/main/ofl/ibmplexmono'),
]


def write_font(font, wanted, family, slug, weight):
    points = set(font.getBestCmap()) & wanted
    options = subset.Options()
    options.recalc_timestamp = False
    options.layout_features = ['kern', 'liga', 'palt', 'tnum']
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17]
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=points)
    subsetter.subset(font)
    if 'fvar' in font:
        font = instantiateVariableFont(font, {'wght': weight}, inplace=True)
    ps = family.replace(' ', '') + '-' + slug
    names = {1: family, 2: 'Regular', 3: ps, 4: family, 6: ps, 16: family, 17: 'Regular'}
    for record in font['name'].names:
        if record.nameID in names:
            record.string = names[record.nameID].encode(record.getEncoding())
    font.flavor = 'woff2'
    target = OUT / (slug + '.woff2')
    font.save(target)
    return dict(file=target.name, family=family, weight=weight, range=range_string(points),
                bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest())


def make(source_dir, sans_archive=None):
    OUT.mkdir(parents=True, exist_ok=True)
    sources, faces = [], []
    roles = {
        'display': '灵感星球发现校园AI 新玩法发布',
        'mono': '0123456789.,:/-+%',
    }
    for role, family, weight, filename, digest, url in ROLES:
        path = source_dir / filename
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, filename
        with TTFont(path, recalcTimestamp=False) as font:
            original = font['name'].getDebugName(1)
            faces.append(write_font(font, set(map(ord, roles[role])), family, role, weight))
        notice = role + '-OFL.txt'
        shutil.copyfile(source_dir / (role+'.txt'), OUT / notice)
        sources.append(dict(role=role, original=original, url=url, sha256=digest, license=notice))

    metadata = dict(sources=sources, dailyUI='Complete variable Jianz Interface in ../faces.json', faces=faces)
    (OUT/'faces.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print(len(faces), 'files;', sum(f['bytes'] for f in faces), 'bytes')


if __name__ == '__main__':
    make(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
