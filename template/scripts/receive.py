# -*- coding: utf-8 -*-
"""틀 저장소(RSJ-Project-Product · RSJ-Project-QA)의 공용 규칙과 도구를 이 프로젝트로 받아 옵니다.

틀 저장소에서 고친 것을 프로젝트마다 손으로 복사하면, 어느 프로젝트에는 빠지고 프로젝트에서 고친 것은 덮여
사라집니다. 이 도구는 받을 때의 파일별 해시를 `.template.json`에 남기고, 다음에 받을 때 그 해시로 이 프로젝트에서
손댄 파일을 가려 멈춥니다. 중앙 규칙(core/)도 틀 저장소가 받은 판이 함께 옵니다.

파일은 두 가지입니다(나누는 기준은 틀 저장소의 `template.json`).
  공용         틀이 정본 — 받을 때마다 틀과 같아집니다. 프로젝트에서 고치지 않습니다
  프로젝트 것  처음에만 복사 — 그 뒤로 건드리지 않고, 틀이 바뀌면 무엇이 바뀌었는지만 알립니다

    python3 scripts/receive.py --check            무엇이 바뀌는지만 봄(작업을 시작할 때 한 번)
    python3 scripts/receive.py                    받음
    python3 scripts/receive.py --local            이 프로젝트에서 손댄 공용 파일만 봄
    python3 scripts/receive.py --discard-local    손댄 공용 파일을 버리고 받음(확인받은 뒤에만)
    python3 scripts/receive.py --add {폴더}       뺐던 공용 부분을 다시 넣음(예: scripts/slides)

    python3 scripts/receive.py --pr               받아서 이 저장소에 PR로 올림(GitHub Actions가 날마다 실행)
    python3 scripts/receive.py --send "제목"      이 프로젝트에서 고친 공용 파일을 정본 저장소에 PR로 보낼 때
                                                  무엇이 나가는지 먼저 보여 주고, --yes를 붙여야 실제로 보냄
                                                  --why "이유"로 까닭을, --with {파일}로 새로 만든 규칙을 함께 보냄

  틀 저장소에서 새 프로젝트를 만들 때(틀 저장소 폴더에서 실행):
    python3 template/scripts/receive.py new {새 폴더} --name {프로젝트 이름} --repo {조직/저장소}

  `--from {폴더 또는 주소}`로 받을 곳을, `--ref {태그 · 브랜치}`로 판을 고릅니다. 생략하면 지난번 받은 곳입니다.
"""
import argparse
import base64
import contextlib
import datetime
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = '.template.json'
SKIP = {'.git', '__pycache__', 'node_modules', '.cache', '.DS_Store'}
ENTRY = re.compile(r'^###\s+(\d{4}-\d{2}-\d{2}.*)$')


def is_url(value):
    return value.startswith(('https://', 'http://', 'git@', 'ssh://', 'file://'))


def lf(data):
    """글 파일의 줄바꿈을 LF로 맞춤. 줄바꿈만 다른 파일을 손댄 것으로 보지 않으려는 것."""
    return data if b'\0' in data else data.replace(b'\r\n', b'\n')


def walk(top):
    for cur, dirs, names in os.walk(top):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            if n not in SKIP and not n.endswith('.pyc'):
                yield Path(cur, n)


# ── 공용 파일 안에서 프로젝트가 채우는 표 ──
def table(lines, title):
    """제목이 title인 절의 첫 표가 있는 줄 범위 (처음, 끝). 코드 블록 안은 보지 않음. 없으면 None."""
    fence = inside = False
    first = None
    for i, line in enumerate(lines + ['# ']):
        if re.match(r'^\s*(```|~~~)', line):
            fence = not fence
        if fence:
            continue
        if first is not None and not line.startswith('|'):
            return first, i
        m = re.match(r'^#{1,6}\s+(.*?)\s*$', line)
        if m:
            inside = m.group(1) == title
        elif inside and first is None and line.startswith('|'):
            first = i
    return None


def digest(data, titles=()):
    """해시. 프로젝트가 채우는 표는 비우고 셈."""
    data = lf(data)
    if titles:
        lines = data.decode('utf-8').split('\n')
        for t in titles:
            at = table(lines, t)
            if at:
                lines[at[0]:at[1]] = ['[표]']
        data = '\n'.join(lines).encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def merged(theirs, mine, titles):
    """틀의 새 판에 프로젝트가 채운 표를 그대로 옮겨 넣음."""
    lines, own = lf(theirs).decode('utf-8').split('\n'), lf(mine).decode('utf-8').split('\n')
    for t in titles:
        a, b = table(lines, t), table(own, t)
        if a and b:
            lines[a[0]:a[1]] = own[b[0]:b[1]]
    return '\n'.join(lines).encode('utf-8')


# ── 틀 저장소 ──
class Source:
    def __init__(self, top, where):
        self.top, self.where = Path(top), where
        conf = self.top / 'template.json'
        if not conf.is_file() or not (self.top / 'template').is_dir():
            sys.exit('틀 저장소가 아닙니다 — template.json과 template/이 없습니다: %s' % where)
        self.conf = json.loads(conf.read_text(encoding='utf-8'))
        self.files = {p.relative_to(self.top / 'template').as_posix(): p for p in walk(self.top / 'template')}
        self.files.update({p.relative_to(self.top).as_posix(): p for p in walk(self.top / 'core')} if (self.top / 'core').is_dir() else {})
        self.commit = self.git('rev-parse', 'HEAD')
        self.dirty = bool(self.git('status', '--porcelain', '--', 'template', 'core', 'template.json'))

    def git(self, *args):
        try:
            r = subprocess.run(['git', '-C', str(self.top), *args], capture_output=True, text=True, encoding='utf-8')
        except OSError:
            return ''
        return r.stdout.strip() if r.returncode == 0 else ''

    def is_mine(self, rel):
        return any(fnmatch.fnmatchcase(rel, pat) for pat in self.conf['mine'])

    def keep(self, rel):
        return self.conf.get('keep', {}).get(rel, [])

    def shared(self):
        return {r: digest(p.read_bytes(), self.keep(r)) for r, p in self.files.items() if not self.is_mine(r)}

    def mine(self):
        return {r: digest(p.read_bytes()) for r, p in self.files.items() if self.is_mine(r)}

    def entries(self):
        log = self.top / 'repo-change-log.md'
        text = log.read_text(encoding='utf-8') if log.is_file() else ''
        return [m.group(1).strip() for m in map(ENTRY.match, text.splitlines()) if m]


def clone_env():
    """비공개 틀을 GitHub Actions에서 받을 때 쓰는 토큰(TEMPLATE_TOKEN). 없으면 이 컴퓨터의 로그인을 씀."""
    env, token = dict(os.environ), os.environ.get('TEMPLATE_TOKEN', '')
    if token:
        basic = base64.b64encode(('x-access-token:' + token).encode()).decode()
        env.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.https://github.com/.extraheader', GIT_CONFIG_VALUE_0='AUTHORIZATION: basic ' + basic)
    return env


def open_source(where, ref, full=False):
    if not is_url(where):
        if ref:
            sys.exit('--ref는 주소로 받을 때만 씁니다')
        if not Path(where).is_dir():
            sys.exit('틀 저장소 폴더가 이 컴퓨터에 없습니다: %s\n--from {폴더 또는 주소}로 다시 실행합니다' % where)
        return Source(Path(where).resolve(), str(Path(where).resolve())), None
    tmp = tempfile.mkdtemp(prefix='template-')
    r = subprocess.run(['git', 'clone', '--quiet', *([] if full else ['--depth', '1']), *(['--branch', ref] if ref else []), where, tmp],
                       capture_output=True, text=True, encoding='utf-8', env=clone_env())
    if r.returncode:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.exit('틀 저장소를 받지 못했습니다: %s\n%s\n비공개 저장소면 이 컴퓨터에서 GitHub에 로그인되어 있는지 봅니다(gh auth login)' % (where, r.stderr.strip()))
    return Source(tmp, where), tmp


# ── 프로젝트 ──
def read_record(root):
    p = root / RECORD
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}


def write_record(root, src, record=None):
    last = src.entries()
    record = {
        '_설명': '틀 저장소에서 받은 기록 — 손으로 고치지 않습니다(scripts/receive.py가 씀)',
        'source': src.conf.get('repo') or src.where,
        'commit': src.commit, 'received': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'last_entry': last[0] if last else None,
        'keep': src.conf.get('keep', {}), 'shared': src.shared(), 'mine': src.mine(),
    }
    (root / RECORD).write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def same_source(rec, src):
    """다른 틀을 받으면 멈춤 — 받은 기록이 하나라, 섞어 받으면 먼저 받은 틀의 파일을 지움."""
    if rec and is_url(rec.get('source', '')):
        name = rec['source'].rstrip('/').removesuffix('.git').split('/')[-1]
        if name != src.conf['name']:
            sys.exit('이 저장소는 %s의 새 판을 받는 곳이라 %s의 것은 받지 않습니다.\n기획과 QA는 저장소를 나눠 받습니다. 새 저장소는 그 틀 저장소에서 new로 만듭니다' % (name, src.conf['name']))


def touched(root, rec):
    """받은 뒤 이 프로젝트에서 고친 공용 파일."""
    keep = rec.get('keep', {})
    return [r for r, h in sorted(rec.get('shared', {}).items()) if (root / r).is_file() and digest((root / r).read_bytes(), keep.get(r, [])) != h]


def left_out(root, rec, rel):
    """프로젝트에서 일부러 뺀 자리의 파일인가 — 받은 적이 있는데 지금 없거나, 그 폴더의 받은 파일이 모두 없음."""
    had = rec.get('shared', {})
    if rel in had:
        return not (root / rel).is_file()
    for parent in list(Path(rel).parents)[:-1]:
        inside = [r for r in had if r.startswith(parent.as_posix() + '/')]
        if inside:
            return not any((root / r).is_file() for r in inside)
    return False


def put(src, rel, root):
    dst = root / rel
    data = lf(src.files[rel].read_bytes())
    if dst.is_file() and src.keep(rel):
        data = merged(data, dst.read_bytes(), src.keep(rel))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    shutil.copymode(src.files[rel], dst)


def show(label, items, limit=40):
    if items:
        print('%s %d개' % (label, len(items)))
        for r in items[:limit]:
            print('   ' + r)
        if len(items) > limit:
            print('   … 외 %d개' % (len(items) - limit))


def new(src, args):
    root = Path(args.target).resolve()
    if root.exists() and any(p.name not in ('.git', 'README.md', '.gitignore', 'LICENSE') for p in root.iterdir()):
        sys.exit('비어 있지 않은 폴더입니다: %s\n이미 있는 프로젝트는 그 폴더에서 scripts/receive.py로 받습니다' % root)
    root.mkdir(parents=True, exist_ok=True)
    for rel in src.files:
        put(src, rel, root)
    today = datetime.date.today().isoformat()
    words = {'{프로젝트 이름}': args.name, '{저장소 이름}': args.repo.split('/')[-1], '{조직/저장소}': args.repo,
             '{틀을 둔 곳}': '%s@%s' % (src.conf['name'], src.commit[:7] or '커밋 없음')}
    for rel in src.conf.get('fill', []):
        text = (root / rel).read_text(encoding='utf-8')
        for a, b in {**words, **({'YYYY-MM-DD': today} if rel == 'change-log.md' else {})}.items():
            text = text.replace(a, b)
        (root / rel).write_text(text, encoding='utf-8', newline='\n')
    conf = root / 'project.json'
    data = json.loads(conf.read_text(encoding='utf-8'))
    if any(data.get(k) == '' for k in ('name', 'repo')):
        text = conf.read_text(encoding='utf-8')
        for k, v in (('name', args.name), ('repo', args.repo)):
            text = re.sub(r'^(  "%s": )""' % k, lambda m: m.group(1) + json.dumps(v, ensure_ascii=False), text, count=1, flags=re.M)
        conf.write_text(text, encoding='utf-8', newline='\n')
    write_record(root, src)
    print('만들었습니다: %s · 파일 %d개' % (root, len(src.files)))
    print('다음 — 그 폴더에서 README.md 「새 프로젝트를 시작할 때」를 이어서 합니다')
    return 0


def receive(src, args):
    root, rec = ROOT, read_record(ROOT)
    same_source(rec, src)
    had, theirs, keep = rec.get('shared', {}), src.shared(), src.conf.get('keep', {})
    now = {r: digest((root / r).read_bytes(), keep.get(r, [])) for r in {*theirs, *had} if (root / r).is_file()}
    edited = set(touched(root, rec))
    add, change, out, clash = [], [], [], []
    for r, h in sorted(theirs.items()):
        wanted = any(r == a or r.startswith(a + '/') for a in args.add)
        if r not in now:
            (add if wanted or not left_out(root, rec, r) else out).append(r)
        elif now[r] != h:
            change.append(r)
            if r in edited or r not in had:
                clash.append(r)
    gone = [r for r in sorted(had) if r not in theirs and r in now]
    clash += [r for r in gone if r in edited]
    before = rec.get('mine', {})
    fresh = [r for r in src.mine() if r not in before and not (root / r).is_file()] if rec else []
    look = [r for r, h in sorted(src.mine().items()) if r in before and before[r] != h and (root / r).is_file()]

    print('틀 저장소  %s@%s%s' % (src.conf['name'], src.commit[:7] or '커밋 없음', ' · 커밋 안 된 변경 있음' if src.dirty else ''))
    print('받은 기록  %s' % ('%s · %s' % (rec['commit'][:7], rec['received']) if rec else '없음 — 이 도구로 처음 받습니다'))
    titles = src.entries()
    news = titles[:titles.index(rec['last_entry'])] if rec.get('last_entry') in titles else titles if rec else []
    show('새 이력 항목(틀 저장소 repo-change-log.md — 「받는 쪽 할 일」을 처리)', news)
    show('더함', add + fresh)
    show('바뀜', change)
    show('지움', gone)
    show('틀에서 바뀐 프로젝트 것 — 덮어쓰지 않음 · 필요한 것만 손으로 맞춤', look)
    if look and rec.get('commit') and src.commit and is_url(rec['source']):
        print('   견주기: %s/compare/%s...%s' % (rec['source'].removesuffix('.git'), rec['commit'][:7], src.commit[:7]))
    if out:
        print('이 프로젝트에서 뺀 공용 파일 %d개는 다시 넣지 않음(넣으려면 --add {폴더})' % len(out))
    if not (add or fresh or change or gone):
        print('공용 규칙 · 도구 최신')
    if clash and not args.discard_local:
        print()
        show('이 프로젝트에서 손댄 공용 파일이 있어 멈춥니다 — 받으면 사라집니다', clash)
        print('모든 프로젝트에 맞는 수정이면 틀 저장소에 먼저 올리고, 이 프로젝트만의 것이면 프로젝트 파일로 옮긴 뒤 다시 받습니다.\n버려도 된다는 확인을 받았으면 --discard-local로 받습니다.')
        return 1
    if args.check:
        return 0
    for r in gone:
        (root / r).unlink()
        for parent in list((root / r).parents):
            if parent == root or any(parent.iterdir()):
                break
            parent.rmdir()
    for r in add + fresh + change:
        put(src, r, root)
    write_record(root, src)
    after = src.conf.get('after', [])
    print('\n받았습니다.' + (' 다음 — ' + ' · '.join(after) + '를 돌리고 change-log.md에 받은 커밋을 적습니다.' if after else ''))
    return 0


# ── PR ──
def sh(cwd, *cmd, check=True, **kw):
    r = subprocess.run([str(c) for c in cmd], cwd=str(cwd), capture_output=True, text=True, encoding='utf-8', **kw)
    if check and r.returncode:
        sys.exit('실패: %s\n%s' % (' '.join(map(str, cmd[:3])), (r.stderr or r.stdout).strip()))
    return r


def open_pr(cwd, branch, base, title, body):
    """올린 브랜치로 PR을 염. gh가 없으면 여는 주소를 알려 줌."""
    if shutil.which('gh'):
        r = sh(cwd, 'gh', 'pr', 'create', '--head', branch, '--base', base, '--title', title, '--body', body, check=False)
        if r.returncode == 0:
            print('PR을 열었습니다: ' + r.stdout.strip())
            return 0
        print('PR을 열지 못했습니다: ' + r.stderr.strip())
        if os.environ.get('GITHUB_ACTIONS'):
            print('저장소 Settings → Actions → General → Workflow permissions에서 「Allow GitHub Actions to create and approve pull requests」를 켰는지 봅니다.')
            return 1
    url = sh(cwd, 'git', 'remote', 'get-url', 'origin').stdout.strip().removesuffix('.git')
    print('브랜치는 올렸습니다. 이 주소에서 PR을 엽니다: %s/compare/%s...%s?expand=1' % (url, base, branch))
    return 0


def reopen_pr(cwd, branch, base, title, body):
    """이미 올린 브랜치의 PR을 봄. 연 적이 없으면(PR 만들기 권한이 꺼져 실패한 경우) 다시 엶."""
    if shutil.which('gh'):
        r = sh(cwd, 'gh', 'pr', 'list', '--state', 'all', '--head', branch, '--json', 'number', check=False)
        if r.returncode == 0 and json.loads(r.stdout or '[]') == []:
            print('브랜치만 있고 PR이 없어 다시 엽니다: ' + branch)
            return open_pr(cwd, branch, base, title, body)
    print('이 판의 PR 브랜치가 이미 있습니다: ' + branch)
    return 0


def close_old(branch):
    """합치지 않은 지난 판의 PR은 닫음(브랜치는 남김)."""
    if not shutil.which('gh'):
        return
    old = sh(ROOT, 'gh', 'pr', 'list', '--state', 'open', '--json', 'number,headRefName', check=False)
    for pr in json.loads(old.stdout or '[]') if old.returncode == 0 else []:
        if pr['headRefName'].startswith('template/') and pr['headRefName'] != branch:
            sh(ROOT, 'gh', 'pr', 'close', pr['number'], '--comment', '더 새로운 판의 PR(%s)이 있어 닫습니다.' % branch, check=False)


def receive_pr(src, args):
    """새 판을 받아 이 저장소에 PR로 올림. 같은 판의 PR을 이미 열었으면 아무것도 하지 않음."""
    if sh(ROOT, 'git', 'status', '--porcelain').stdout.strip():
        sys.exit('커밋하지 않은 변경이 있어 멈춥니다. 커밋한 뒤 다시 실행합니다')
    rec, name = read_record(ROOT), src.conf['name']
    if not src.commit:
        sys.exit('틀 저장소의 커밋을 알 수 없습니다')
    same_source(rec, src)
    if rec.get('shared') == src.shared() and rec.get('mine') == src.mine():
        print('새 판이 없습니다 — %s@%s' % (name, src.commit[:7]))
        return 0
    branch, base = 'template/' + src.commit[:7], sh(ROOT, 'git', 'rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    title = 'chore(repo): %s@%s 새 판 받기' % (name, src.commit[:7])
    if sh(ROOT, 'git', 'ls-remote', '--heads', 'origin', branch).stdout.strip():
        code = reopen_pr(ROOT, branch, base, title, '%s의 새 판입니다. 프로젝트가 쓴 내용은 바꾸지 않습니다.\n\n틀 저장소 `repo-change-log.md`의 새 항목에서 「받는 쪽 할 일」을 확인합니다.\n' % name)
        if code == 0:
            close_old(branch)
        return code
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = receive(src, args)
    print(said.getvalue())
    if code:
        return code
    failed = []
    for cmd in src.conf.get('after', []):
        r = sh(ROOT, *[sys.executable if w == 'python3' else w for w in cmd.split()], check=False)
        print(r.stdout[-2000:])
        if r.returncode:
            failed.append(cmd)
    body = '%s의 새 판입니다. 프로젝트가 쓴 내용은 바꾸지 않습니다.\n\n```text\n%s\n```\n' % (name, said.getvalue().split('\n받았습니다.')[0].strip()[:50000])
    body += '\n**확인할 것**\n- 새 이력 항목의 「받는 쪽 할 일」\n- 「틀에서 바뀐 프로젝트 것」이 있으면 필요한 것만 손으로 맞춤\n'
    body += ''.join('- **실패한 검사:** `%s`\n' % c for c in failed)
    sh(ROOT, 'git', 'switch', '-c', branch)
    sh(ROOT, 'git', 'add', '-A')
    sh(ROOT, 'git', 'commit', '-m', title)
    sh(ROOT, 'git', 'push', '-u', 'origin', branch)
    code = open_pr(ROOT, branch, base, title, body)
    sh(ROOT, 'git', 'switch', base)
    if code == 0:
        close_old(branch)
    return code


def secret_words():
    """정본에 나가면 안 되는 이 프로젝트의 이름들."""
    out = set()
    for f, keys in (('project.json', ('name', 'service_name', 'company', 'repo')), ('workspace.json', ('name',))):
        p = ROOT / f
        data = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}
        for k in keys:
            v = data.get(k)
            if isinstance(v, str):
                out |= {v, v.split('/')[-1]}
    return sorted(w for w in out if len(w) >= 2)


def send(args):
    """고친 공용 파일을 정본 저장소의 최신 판 위에 얹어 PR로 보냄."""
    rec = read_record(ROOT)
    if not rec:
        sys.exit('받은 기록(%s)이 없습니다' % RECORD)
    extra = [w.replace('\\', '/').strip('/') for w in args.with_file]
    for w in extra:
        if not (ROOT / w).is_file():
            sys.exit('파일이 없습니다: ' + w)
    files = sorted({*touched(ROOT, rec), *extra})
    if not files:
        print('손댄 공용 파일이 없습니다. 새로 만든 규칙을 보내려면 --with {파일}을 붙입니다')
        return 0
    core = json.loads((ROOT / 'core/.source.json').read_text(encoding='utf-8')) if (ROOT / 'core/.source.json').is_file() else {}
    groups = [(args.source or rec['source'], rec['commit'], 'template/', [f for f in files if not f.startswith('core/')]),
              (args.core_source or core.get('source', ''), core.get('commit', ''), '', [f for f in files if f.startswith('core/')])]
    words, code = secret_words(), 0
    for where, commit, prefix, mine in groups:
        if not mine:
            continue
        if not where:
            sys.exit('정본 저장소의 주소를 알 수 없습니다: ' + ' · '.join(mine))
        tmp = tempfile.mkdtemp(prefix='send-')
        try:
            r = subprocess.run(['git', 'clone', '--quiet', where, tmp], capture_output=True, text=True, encoding='utf-8', env=clone_env())
            if r.returncode:
                sys.exit('정본 저장소를 받지 못했습니다: %s\n%s' % (where, r.stderr.strip()))
            top, clash = Path(tmp), []
            base = sh(top, 'git', 'rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
            for f in mine:
                dst, data = top / (prefix + f), lf((ROOT / f).read_bytes())
                old = subprocess.run(['git', '-C', tmp, 'show', '%s:%s' % (commit, prefix + f)], capture_output=True)
                now = lf(dst.read_bytes()) if dst.is_file() else None
                keep = rec.get('keep', {}).get(f, [])
                if keep and now is not None:                              # 프로젝트가 채운 표는 보내지 않음
                    data = merged(data, now, keep)
                if now is not None and old.returncode == 0 and lf(old.stdout) != now:
                    with tempfile.TemporaryDirectory() as d:              # 그동안 정본도 바뀌었으면 셋을 견주어 합침
                        a, o, b = Path(d, 'mine'), Path(d, 'old'), Path(d, 'now')
                        a.write_bytes(data), o.write_bytes(lf(old.stdout)), b.write_bytes(now)
                        m = subprocess.run(['git', 'merge-file', '-p', str(b), str(o), str(a)], capture_output=True)
                        if m.returncode:
                            clash.append(f)
                        data = m.stdout
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
            if clash:
                show('정본에서도 같은 자리가 바뀌어 자동으로 합치지 못했습니다', clash)
                print('정본 저장소에서 직접 고칩니다: ' + where)
                return 1
            now = datetime.datetime.now()
            log = top / 'repo-change-log.md'
            if prefix and log.is_file():
                mark, text = '## 변경 이력 (최신이 위)\n', log.read_text(encoding='utf-8')
                item = '\n### %s — %s\n\n- %s\n- 받는 쪽 할 일: 없음\n' % (now.strftime('%Y-%m-%d %H:%M'), args.send, args.why or '프로젝트에서 써 보고 고친 것')
                if mark in text:
                    log.write_text(text.replace(mark, mark + item, 1), encoding='utf-8', newline='\n')
            sh(top, 'git', 'add', '-A')
            diff = sh(top, 'git', 'diff', '--cached').stdout
            if not diff:
                print('정본에 이미 반영된 내용입니다: ' + where)
                continue
            added = [line[1:] for line in diff.splitlines() if line.startswith('+') and not line.startswith('+++')]
            leaks = ['「%s」 — %s' % (w, line.strip()[:120]) for line in added for w in words if w in line]
            print('보낼 곳  ' + where)
            show('보낼 파일', [prefix + f for f in mine])
            if not args.yes:
                print('\n' + diff[:20000] + ('\n… 뒤는 줄임' if len(diff) > 20000 else ''))
            if leaks:
                print()
                show('이 프로젝트의 이름이 들어 있습니다 — 지우고 다시 보냅니다', leaks)
                return 1
            if not args.yes:
                print('\n아직 보내지 않았습니다. 내용이 맞으면 같은 명령에 --yes를 붙입니다.')
                continue
            branch = 'propose/' + now.strftime('%Y%m%d-%H%M%S')
            for k in ('user.name', 'user.email'):
                v = sh(ROOT, 'git', 'config', k, check=False).stdout.strip()
                if v:
                    sh(top, 'git', 'config', k, v)
            title = 'feat(%s): %s' % ('template' if prefix else 'center', args.send)
            sh(top, 'git', 'switch', '-c', branch)
            sh(top, 'git', 'commit', '-m', title)
            sh(top, 'git', 'push', '-u', 'origin', branch)
            body = '%s\n\n바꾼 파일\n%s\n' % (args.why or '프로젝트에서 써 보고 고친 규칙입니다.', '\n'.join('- `%s`' % (prefix + f) for f in mine))
            body += '' if prefix else '\n합치기 전에 `center-change-log.md`에 항목과 태그를 더합니다.\n'
            code = open_pr(top, branch, base, title, body) or code
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return code


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='틀 저장소의 공용 규칙과 도구를 받습니다', add_help=True)
    ap.add_argument('command', nargs='?', choices=['new'], help='새 프로젝트 만들기(틀 저장소에서)')
    ap.add_argument('target', nargs='?', help='새 프로젝트 폴더')
    ap.add_argument('--name', help='프로젝트 이름')
    ap.add_argument('--repo', help='새 프로젝트의 GitHub 자리(조직/저장소)')
    ap.add_argument('--from', dest='source', help='틀 저장소 — 폴더 또는 주소')
    ap.add_argument('--ref', help='주소로 받을 때 태그 · 브랜치')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--discard-local', action='store_true')
    ap.add_argument('--add', action='append', default=[], metavar='폴더')
    ap.add_argument('--pr', action='store_true', help='받아서 이 저장소에 PR로 올림')
    ap.add_argument('--send', metavar='제목', help='고친 공용 파일을 정본 저장소에 PR로 보냄')
    ap.add_argument('--why', help='--send의 까닭')
    ap.add_argument('--with', dest='with_file', action='append', default=[], metavar='파일', help='--send에 새로 만든 파일을 함께 보냄')
    ap.add_argument('--yes', action='store_true', help='--send를 실제로 보냄')
    ap.add_argument('--core-from', dest='core_source', help='--send에서 core/의 정본 저장소')
    args = ap.parse_args()
    args.add = [a.strip('/') for a in args.add]
    in_source = (ROOT.parent / 'template.json').is_file() and ROOT.name == 'template'

    if args.command == 'new':
        if not (args.target and args.name and args.repo and '/' in args.repo):
            sys.exit('사용: python3 template/scripts/receive.py new {새 폴더} --name {프로젝트 이름} --repo {조직/저장소}')
        src, tmp = open_source(args.source or (str(ROOT.parent) if in_source else read_record(ROOT).get('source', '')), args.ref)
    else:
        if in_source:
            sys.exit('여기는 틀 저장소입니다. 새 프로젝트는 new로 만들고, 받기는 프로젝트 폴더에서 합니다')
        rec = read_record(ROOT)
        if args.local:
            if not rec:
                sys.exit('받은 기록(%s)이 없습니다' % RECORD)
            hit = touched(ROOT, rec)
            show('손댄 공용 파일', hit)
            if not hit:
                print('손댄 공용 파일 없음')
            return 1 if hit else 0
        if args.send:
            return send(args)
        where = args.source or rec.get('source')
        if not where:
            sys.exit('--from {틀 저장소 폴더 또는 주소}가 필요합니다 — 받은 기록이 없습니다')
        src, tmp = open_source(where, args.ref)
    try:
        return new(src, args) if args.command == 'new' else receive_pr(src, args) if args.pr else receive(src, args)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
