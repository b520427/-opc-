"""Run the browser suites on the same HTML and record provenance for each run."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / 'ui/tools'
OUT = ROOT / 'ui/previews/planet-release/regression'
HTML = ROOT / '灵感星球-首页预览.html'
SUITES = {
    'home': ['verify_planet.py'],
    'account': ['verify_planet_account.py'],
    'reading': ['verify_planet_reading.py'],
    'studio': ['verify_studio.py'],
    'community': ['verify_planet_community.py', '--output', 'ui/previews/planet-release'],
    'loader': ['verify_planet_loader.py'],
    'navigation': ['verify_planet_navigation.py'],
    'interaction': ['verify_planet_interaction.py'],
    'spacing': ['verify_planet_spacing.py'],
    'timeline': ['verify_planet_timeline.py',str(HTML),'--out','ui/previews/planet-forum-timeline/after'],
    'scrollnav': ['verify_planet_scrollnav.py','--report','ui/previews/planet-interaction/scrollnav.json'],
    'search-input': ['verify_planet_search.py'],
    'compose': ['verify_planet_compose.py','--output','ui/previews/planet-compose'],
    'dock-stability': ['verify_planet_dock_stability.py','--report','ui/previews/planet-interaction/dock-stability.json'],
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(names):
    OUT.mkdir(parents=True, exist_ok=True)
    sha = digest(HTML)
    assert sha == digest(ROOT / '见作-手机交互预览.html'), 'Standalone copies do not match'
    for name in names:
        print('Running:', name, flush=True)
        script, *options = SUITES[name]
        start = time.monotonic()
        cmd = [sys.executable, str(TOOLS / script), *options]
        run = subprocess.run(cmd, cwd=ROOT, encoding='utf-8', errors='replace',
                             capture_output=True, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        output = run.stdout + run.stderr
        assert sha == digest(HTML), 'Build changed during regression'
        record = dict(suite=name, script=script, html_sha256=sha, status='failed' if run.returncode else 'passed',
                      checked_at=datetime.now(timezone.utc).isoformat(), seconds=round(time.monotonic()-start, 1),
                      exit_code=run.returncode)
        if name == 'studio':
            record['checks'] = [line.removeprefix('PASS ') for line in output.splitlines() if line.startswith('PASS ')]
        if run.returncode:
            record['diagnostic'] = output[-1500:]
        dest = OUT / (name + '.json')
        tmp = dest.with_suffix('.tmp')
        tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(dest)
        print(name, record['status'], record['seconds'], 's', flush=True)
        if run.returncode:
            print(record['diagnostic'], flush=True)
            return run.returncode
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suites', nargs='*', metavar='SUITE', help=', '.join(SUITES))
    args = parser.parse_args()
    if any(name not in SUITES for name in args.suites):
        parser.error('Unknown browser suite')
    sys.exit(check(args.suites or SUITES))
