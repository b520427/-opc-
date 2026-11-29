"""Add the modal adapter to the team review distribution only."""
from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED


def package(source, target):
    if source.resolve() == target.resolve():
        raise ValueError("Keep the input release intact")
    bridge = Path(__file__).with_name('modal-review.js').read_bytes()
    name = 'assets/' + sha256(bridge).hexdigest() + '.js'
    tag = f'<script defer src="{name}" data-team-review-modal></script>'.encode()
    with ZipFile(source) as src:
        html = src.read('index.html')
        if html.count(b'</head>') != 1 or b'data-team-review-modal' in html:
            raise ValueError('Expected the unmodified frontend entry point')
        with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
            stage = Path(tmp.name)
        try:
            with ZipFile(stage, 'w', ZIP_DEFLATED) as out:
                for info in src.infolist():
                    out.writestr(copy(info), src.read(info) if info.filename != 'index.html'
                                 else html.replace(b'</head>', tag + b'</head>'))
                out.writestr(name, bridge)
            with ZipFile(stage) as result:
                assert not result.testzip()
                assert set(result.namelist()) == {*src.namelist(), name}
                assert all(src.read(i) == result.read(i) for i in src.namelist() if i != 'index.html')
            stage.replace(target)
        finally:
            stage.unlink(missing_ok=True)
    print('Added', name, 'to the review index; all original assets unchanged.')
    print('Release SHA-256:', sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    package(args.source, args.target)
