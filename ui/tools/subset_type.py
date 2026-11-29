"""Install the complete, pinned variable interface family as upstream subsets.

The old source-text-only subset could not cover future user titles and names.
Keep upstream Unicode slices and font bytes intact so published web packages can
load just the slices needed by a page, while offline HTML still works in full.
"""
import argparse
import hashlib
import io
import json
import re
import tarfile
from pathlib import Path
from tempfile import NamedTemporaryFile

UI = Path(__file__).resolve().parents[1]
DIGEST = '501f7a249d7b1f20f97a1114ec49b4843761edfbd3301e01e07ce6ab973841a370c122ea4eb74cd92f9ca3249e06a0a45f08740f1a974f46f4c0cae6ce8ac5a5'


def range_string(points):
    runs = []
    for cp in sorted(points):
        if runs and runs[-1][1] + 1 == cp:
            runs[-1][1] = cp
        else:
            runs.append([cp, cp])
    return ','.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in runs)


def make(archive):
    raw = archive.read_bytes()
    if hashlib.sha512(raw).hexdigest() != DIGEST:
        raise ValueError('Expected verified @fontsource-variable/noto-sans-sc 5.3.1 archive')
    output = UI/'assets/type'; output.mkdir(exist_ok=True)
    records, total, staged = [], set(), {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as package:
        css = package.extractfile('package/wght.css').read().decode()
        for block in re.findall(r'@font-face\s*\{([^}]+)\}', css):
            source = re.search(r'url\(\./files/([\w.-]+\.woff2)\)',block).group(1)
            ranges = re.search(r'unicode-range:\s*([^;]+)',block).group(1)
            weight = re.search(r'font-weight:\s*([^;]+)',block).group(1).strip()
            if weight != '100 900' or not re.search(r'font-style:\s*normal\s*;', block):
                raise ValueError(f'Unexpected upstream font axes/style: {source}')
            pairs = [v.strip().upper().removeprefix('U+').split('-') for v in ranges.split(',')]
            spans = [(int(v[0],16),int(v[-1],16)) for v in pairs]
            data = package.extractfile('package/files/'+source).read()
            if not data.startswith(b'wOF2'):
                raise ValueError(f'Invalid upstream WOFF2: {source}')
            filename = f'interface-{len(records):02d}.woff2'
            staged[filename] = data
            records.append(dict(file=filename, family='Jianz Interface', weight=weight,
                                range=ranges.upper(), bytes=len(data),
                                sha256=hashlib.sha256(data).hexdigest(), upstreamFile=source))
            for start, end in spans:
                total.update(range(start, end + 1))
        staged['OFL.txt'] = package.extractfile('package/LICENSE').read()
    assert len(records) == 101, 'Pinned upstream face inventory changed'
    assert {ord(c) for c in '互动作品广场学院筛选见作复制碳酸氢钠0123456789'} <= total
    metadata = dict(source='@fontsource-variable/noto-sans-sc@5.3.1',
                    sourceSHA512=DIGEST, coverage='Complete upstream variable Unicode slices; no source-text subsetting.',
                    internalFamily='Noto Sans SC', faces=records)
    staged['faces.json'] = (json.dumps(metadata, ensure_ascii=False, indent=2)+'\n').encode('utf-8')
    # Publish the manifest last; every referenced file is then present.
    for name, data in staged.items():
        with NamedTemporaryFile(dir=output, suffix='.tmp', delete=False) as tmp:
            pending = Path(tmp.name)
            tmp.write(data)
        try:
            pending.replace(output/name)
        finally:
            pending.unlink(missing_ok=True)
    print(f'{len(records)} complete upstream variable slices; {sum(r["bytes"] for r in records):,} font bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('archive',type=Path); make(parser.parse_args().archive)
