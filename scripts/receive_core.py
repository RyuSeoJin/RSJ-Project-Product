# -*- coding: utf-8 -*-
"""중앙 규칙(rsj-centralized-control)의 새 판을 core/로 받고, 이력을 남기고, PR로 올립니다.

    python3 scripts/receive_core.py         받고 repo-change-log.md에 항목을 더함(커밋은 하지 않음)
    python3 scripts/receive_core.py --pr    커밋해서 PR로 올림(GitHub Actions가 날마다 실행)

받는 일은 core/base/scripts/sync_core.py가 합니다. 새 판이 없으면 아무것도 바꾸지 않습니다.
받은 뒤 core/base/scripts/regen.py로 AGENTS.md의 읽기 게이트를 새 판에 맞춥니다.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'template/scripts'))
sys.dont_write_bytecode = True
from receive import open_pr, reopen_pr, sh  # noqa: E402

RECORD = ROOT / 'core/.source.json'
MARK = '## 변경 이력 (최신이 위)\n'


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='중앙 규칙의 새 판을 받습니다')
    ap.add_argument('--pr', action='store_true', help='커밋해서 PR로 올림')
    ap.add_argument('--from', dest='source', help='중앙 저장소 — 폴더 또는 주소(생략하면 지난번 받은 곳)')
    args = ap.parse_args()
    if sh(ROOT, 'git', 'status', '--porcelain').stdout.strip():
        sys.exit('커밋하지 않은 변경이 있어 멈춥니다. 커밋한 뒤 다시 실행합니다')
    source = args.source or json.loads(RECORD.read_text(encoding='utf-8'))['source']
    base = sh(ROOT, 'git', 'rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    title, intro = 'chore(repo): rsj-centralized-control@%s 새 판 받기', '중앙 규칙의 새 판입니다. 합치면 프로젝트 저장소들이 다음 받기 때 함께 받습니다.\n'
    if args.pr:                                                        # 이 판의 PR이 이미 있으면 받지도 않음
        head = sh(ROOT, 'git', 'ls-remote', source, 'HEAD').stdout.split()
        if head and sh(ROOT, 'git', 'ls-remote', '--heads', 'origin', 'core/' + head[0][:7]).stdout.strip():
            return reopen_pr(ROOT, 'core/' + head[0][:7], base, title % head[0][:7], intro)
    r = subprocess.run([sys.executable, 'core/base/scripts/sync_core.py', '--from', source, '--repo-root', str(ROOT)],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    print(r.stdout + r.stderr)
    if r.returncode:
        return r.returncode
    if not sh(ROOT, 'git', 'status', '--porcelain', '--', 'core', ':!core/.source.json').stdout.strip():
        sh(ROOT, 'git', 'checkout', '--', 'core/.source.json')          # 받은 시각만 바뀐 것은 되돌림
        print('중앙 규칙에 새 판이 없습니다')
        return 0
    gen = subprocess.run([sys.executable, 'core/base/scripts/regen.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                         env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    print(gen.stdout + gen.stderr)
    short = json.loads(RECORD.read_text(encoding='utf-8'))['commit'][:7]
    log = ROOT / 'repo-change-log.md'
    text = log.read_text(encoding='utf-8')
    item = '\n### %s — 중앙 규칙 새 판(%s) 받음\n\n- `core/`를 `rsj-centralized-control@%s`로 맞춤\n- 받는 쪽 할 일: 중앙 저장소 `center-change-log.md`의 새 항목에서 태그를 처리\n' % (
        datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), short, short)
    log.write_text(text.replace(MARK, MARK + item, 1), encoding='utf-8', newline='\n')
    if not args.pr:
        print('받았습니다. 내용을 보고 커밋합니다' + (' · regen.py가 실패했으니 위 내용을 먼저 봅니다' if gen.returncode else ''))
        return 0
    branch, title = 'core/' + short, title % short
    warn = '\n- **실패한 작업:** `python3 core/base/scripts/regen.py` — `AGENTS.md`의 읽기 게이트를 확인합니다\n' if gen.returncode else ''
    sh(ROOT, 'git', 'switch', '-c', branch)
    sh(ROOT, 'git', 'add', '-A')
    sh(ROOT, 'git', 'commit', '-m', title)
    sh(ROOT, 'git', 'push', '-u', 'origin', branch)
    code = open_pr(ROOT, branch, base, title, intro + '\n```text\n%s\n```\n' % r.stdout.strip()[:50000] + warn)
    sh(ROOT, 'git', 'switch', base)
    return code


if __name__ == '__main__':
    sys.exit(main())
