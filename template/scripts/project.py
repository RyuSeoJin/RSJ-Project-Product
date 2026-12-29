"""프로젝트마다 다른 값을 저장소 루트의 project.json에서 읽습니다.

도구 코드에는 프로젝트 이름 · 저장소 · 주소를 적지 않습니다. 새 프로젝트를 시작할 때 project.json만 채웁니다.
칸마다의 뜻은 README.md 「project.json에 채우는 값」에 있습니다. 빈칸이면 그 값이 꼭 필요한 도구만 멈춥니다.
안 쓰는 부분을 빼고 쓰는지(PARTS)와 도구가 함께 쓰는 출력 · 명령 읽기도 여기에 있습니다.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'project.json'

# 쓰지 않으면 지워도 되는 부분(README.md 「안 쓰는 부분 빼기」) — 이름 → (모두 있거나 모두 없어야 하는 것, 그 부분을 뺐으면 남지 않아야 하는 것)
PARTS = {
    '화면 시안': (('scripts/screens', 'scripts/hub'), ('screen-bundles', 'roadmap/temp-items.md')),
    '토큰': (('standards/tokens',), ()),
    '기준 자료 목차': (('standards/README.md',), ()),
    '로드맵': (('roadmap/README.md', 'rules/roadmap-workflow.md', 'templates/roadmap-item.md'), ('roadmap/planning', 'roadmap/ready', 'roadmap/applied')),
    '스펙 드리프트 기록': (('roadmap/spec-drift-log.md',), ()),
    '변경 검토': (('change-review', 'scripts/change-review'), ()),
    '기획서 PPT': (('scripts/slides',), ()),
    '정책 시트': (('scripts/sheet',), ()),
    'markcont 문서 스타일': (('assets/markcont',), ()),
    '디자인 스킬': (('.claude/skills',), ()),
}

# 늘 있어야 하는 파일과, 쓰는 부분의 폴더 안에 있어야 하는 파일 — 빠지면 build.py와 기획서 검사가 알림(CLAUDE.md는 안내만)
CORE = ('README.md', 'AGENTS.md', 'change-log.md', 'remaining-work.md', 'project.json', '.gitignore', '.gitattributes',
        'rules/brief-writing.md', 'rules/management.md', 'rules/system-documents.md', 'rules/dictionary.md', 'templates/brief.md',
        'brief/README.md', 'brief/00-1_screen-ui.md', 'scripts/build.py',
        'scripts/docs/brief_md.py', 'scripts/docs/build-overview-brief.py', 'scripts/docs/check-briefs.py', 'scripts/docs/doc_checks.py', 'scripts/docs/roadmap_index.py')
INSIDE = {
    '화면 시안': ('scripts/github.py', *('scripts/hub/' + n for n in ('README.md', 'config.json', 'hub.py', 'test_hub.py')),
              *('scripts/screens/' + n for n in ('README.md', 'build_screen_site.py', 'check_screens.py', 'new_screen.py', 'set_status.py', 'temp.py',
                                                 'template/README.md', 'template/meta.json', 'template/source.json', 'template/spec.json', 'template/temp.json'))),
    '토큰': ('standards/tokens/README.md', 'standards/tokens/tokens.json'),
    '변경 검토': ('scripts/github.py', 'change-review/README.md', 'change-review/pending.md', 'change-review/check-procedure.md', 'scripts/change-review/commits.py'),
    '기획서 PPT': tuple('scripts/slides/' + n for n in ('build-brief-slides.py', 'slide_parts.py', 'slidekit.py')),
    '정책 시트': ('scripts/sheet/export-policy-sheet.py',),
    'markcont 문서 스타일': ('assets/markcont/brief-style.css',),
}


def missing():
    """늘 있어야 하는데 없는 파일. 통째로 뺀 부분과 반만 남은 부분(part_problems가 알림)의 것은 뺌."""
    want = [*CORE, *(p for name, files in INSIDE.items() if part_state(name)[0] == '씀' for p in files)]
    return [p for p in dict.fromkeys(want) if not (ROOT / p).is_file()]


def missing_problems():
    lost = missing()
    return ['있어야 하는 파일이 없음: %s — 지웠거나 이름을 바꿨으면 되돌림(빼도 되는 것은 README.md 「안 쓰는 부분 빼기」에 있는 것뿐)' % ' · '.join(lost)] if lost else []


def there(path):
    """그 자리에 파일이 있는가. 파일을 모두 지운 빈 폴더는 없는 것으로 봄(git도 빈 폴더를 남기지 않음)."""
    at = ROOT / path
    return at.is_file() or at.is_dir() and any(p.is_file() and '__pycache__' not in p.parts for p in at.rglob('*'))


def part_state(name):
    """부분 하나 → (`씀` · `뺌` · `반만`, 없는 것, 남은 것)."""
    must, rest = PARTS[name]
    lost = [p for p in must if not there(p)]
    left = [p for p in must + (rest if lost else ()) if there(p)]
    return ('씀' if not lost else '반만' if left else '뺌'), lost, left


def uses(name):
    """그 부분을 쓰는가(반만 지웠으면 쓰는 것으로 보고, 무엇이 모자란지는 기획서 검사가 알림)."""
    return part_state(name)[0] != '뺌'


def dropped(path):
    """뺀 부분에 있던 파일이면 그 부분의 이름, 아니면 ''."""
    try:
        rel = Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return ''
    return next((n for n, (must, rest) in PARTS.items() if any(rel == p or rel.startswith(p + '/') for p in must + rest) and not uses(n)), '')


def part_problems():
    """반만 지운 부분."""
    out = []
    for name in PARTS:
        state, lost, left = part_state(name)
        if state == '반만':
            out.append('「%s」이(가) 반만 남음 — 없는 것: %s · 남은 것: %s. 쓰지 않으면 남은 것도 지우고, 쓰면 없는 것을 되돌림(README.md 「안 쓰는 부분 빼기」)' % (name, ' · '.join(lost), ' · '.join(left)))
    return out


def josa(word, pair):
    """낱말 뒤에 받침에 맞는 조사를 붙임. pair는 `이가` · `은는` · `을를` · `과와`. 숫자와 영문은 읽는 소리로 봄."""
    last = next((c for c in reversed(word) if c.isalnum()), '').lower()
    closed = (ord(last) - 0xAC00) % 28 > 0 if '가' <= last <= '힣' else last in tuple('013678lmnr')
    return word + pair[0 if closed else 1]


def utf8_output():
    """출력을 파일이나 다른 프로그램으로 넘길 때 UTF-8로 씁니다 — 한국어 Windows(cp949)에서 「—」 같은 글자 때문에 멈추지 않게.
    파일을 읽거나 쓰지 못한 오류는 어느 파일이 왜인지 한 줄로 알립니다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure') and not stream.isatty():
            stream.reconfigure(encoding='utf-8', errors='replace')
    sys.excepthook = file_error


def shown(path):
    """저장소 루트에서 본 경로."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def file_error(kind, e, trace):
    """파일 오류는 한국어 한 줄로, 그 밖의 오류는 그대로."""
    if issubclass(kind, KeyboardInterrupt):
        print('멈췄습니다', file=sys.stderr)
    elif issubclass(kind, OSError) and e.filename:
        why = ('파일이 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다' if issubclass(kind, FileNotFoundError)
               else '읽거나 쓸 권한이 없습니다 — 파일 권한과, 다른 프로그램이 열어 두었는지를 봅니다' if issubclass(kind, PermissionError)
               else '폴더 자리에 파일이 있거나 파일 자리에 폴더가 있습니다' if issubclass(kind, (IsADirectoryError, NotADirectoryError, FileExistsError))
               else '읽거나 쓸 수 없습니다 — %s' % (e.strerror or kind.__name__))
        print('오류  %s: %s' % (shown(e.filename), why), file=sys.stderr)
    else:
        sys.__excepthook__(kind, e, trace)


class Parser(argparse.ArgumentParser):
    """명령을 잘못 썼을 때 한국어로 알리는 argparse."""
    KO = ((r'^the following arguments are required: (.+)$', r'빠진 값이 있습니다: \1'), (r'^unrecognized arguments: (.+)$', r'모르는 값입니다: \1'),
          (r'^argument ([^:]+): ', r'\1 — '), (r"invalid choice: (.+?) \(choose from (.+)\)", r'\1은(는) 쓸 수 없습니다 · \2 가운데서 고릅니다'),
          (r'expected one argument', '뒤에 값을 하나 적습니다'), (r'expected at least one argument', '뒤에 값을 적습니다'),
          (r'^ambiguous option: (\S+) could match (.+)$', r'\1이(가) 무엇인지 알 수 없습니다 — \2 가운데서 씁니다'))
    HELP = (('usage: ', '쓰는 법: '), ('positional arguments:', '값:'), ('optional arguments:', '덧붙이는 값:'), ('options:', '덧붙이는 값:'), ('show this help message and exit', '이 안내를 봅니다'))

    def error(self, message):
        for old, new in self.KO:
            message = re.sub(old, new, message)
        self.exit(2, '오류  %s\n%s' % (message, self.format_usage()))

    def korean(self, text):
        for old, new in self.HELP:
            text = text.replace(old, new)
        return text

    def format_usage(self):
        return self.korean(super().format_usage())

    def format_help(self):
        return self.korean(super().format_help())


def json_problem(e):
    """JSON 파일을 읽지 못한 까닭과 고칠 곳."""
    if isinstance(e, json.JSONDecodeError):
        return f'{e.lineno}번째 줄 {e.colno}번째 글자 근처의 모양이 다름 — 바로 앞줄 끝의 쉼표와 따옴표 · 괄호의 짝을 봄({e.msg})'
    if isinstance(e, UnicodeDecodeError):
        return 'UTF-8 파일이 아님 — 편집기에서 인코딩을 UTF-8로 바꿔 다시 저장함'
    if isinstance(e, FileNotFoundError):
        return '파일이 없음'
    return '읽을 권한이 없음' if isinstance(e, PermissionError) else str(e)


def load():
    """project.json 전체. 없거나 잘못 적었으면 어디를 고칠지 알리고 멈춥니다."""
    try:
        data = json.loads(FILE.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise SystemExit('저장소 루트에 project.json이 없습니다 — 도구가 읽는 프로젝트 값입니다(README.md 「project.json에 채우는 값」).')
    except UnicodeDecodeError:
        raise SystemExit('project.json이 UTF-8 파일이 아닙니다 — 편집기에서 인코딩을 UTF-8로 바꿔 다시 저장합니다.')
    except json.JSONDecodeError as e:
        raise SystemExit(f'project.json을 읽을 수 없습니다 — {e.lineno}번째 줄 {e.colno}번째 글자 근처({e.msg}). 바로 앞줄 끝의 쉼표와 따옴표 · 괄호의 짝을 봅니다.')
    if not isinstance(data, dict):
        raise SystemExit('project.json은 `{ … }` 모양이어야 합니다(README.md 「project.json에 채우는 값」).')
    return data


def value(key, default=''):
    """`a.b`처럼 점으로 이은 이름의 값. 비어 있으면 default."""
    cur = load()
    for part in key.split('.'):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    if cur in ('', None):
        return default
    if isinstance(default, str) and not isinstance(cur, str):
        raise SystemExit(f'project.json의 `{key}`는 따옴표로 감싼 글자로 적습니다(지금 {json.dumps(cur, ensure_ascii=False)}).')
    return cur


def apps():
    """바라볼 구현 저장소 목록. 모양이 다르면 어떻게 적는지 알리고 멈춥니다."""
    got = value('apps', [])
    if not isinstance(got, list) or not all(isinstance(t, dict) for t in got):
        raise SystemExit('project.json의 `apps`는 `[{"app": "iOS", "repo": "조직/저장소", "branch": "develop"}]`처럼 대괄호 안에 저장소마다 한 줄로 적습니다.')
    return got


def repo_problems():
    """project.json의 저장소 칸 — `조직/저장소` 모양이 아니거나, apps에 같은 이름이 두 번 있음."""
    out, names = [], []
    for where, repo in [(k, value(k)) for k in ('repo', 'assets_repo')] + [('apps[].repo', t.get('repo') or '') for t in apps()]:
        if repo and not re.fullmatch(r'[\w.-]+/[\w.-]+', str(repo).strip()):
            out.append('project.json: `%s`은(는) `조직/저장소` 모양으로 씀 — 지금 `%s`(주소 앞의 `https://github.com/`과 끝의 `.git`은 뺌)' % (where, repo))
    for t in apps():
        names.append(t.get('app') or str(t.get('repo') or '').split('/')[-1])
    out += ['project.json: apps에 같은 이름이 두 번 있음(%s) — 변경 검토가 이름으로 나누므로 `iOS` · `iOS 베타`처럼 다르게 지음' % n for n in dict.fromkeys(names) if n and names.count(n) > 1]
    return out


def devices():
    """화면을 보는 기기(크기) 목록. 모양이 다르면 어떻게 적는지 알리고 멈춥니다."""
    got = value('devices', [])
    if not isinstance(got, list) or not all(
            isinstance(d, dict) and isinstance(d.get('id'), str) and d['id'] and isinstance(d.get('name', ''), str)
            and all(isinstance(d.get(k), (int, float)) and not isinstance(d.get(k), bool) and d[k] > 0 for k in ('width', 'height')) for d in got):
        raise SystemExit('project.json의 `devices`는 `[{"id": "phone", "name": "휴대폰", "width": 402, "height": 874}]`처럼 대괄호 안에 기기마다 한 줄로 적습니다'
                         '(id는 글자 · width와 height는 따옴표 없는 숫자).')
    twice = sorted({d['id'] for d in got if [x['id'] for x in got].count(d['id']) > 1})
    if twice:
        raise SystemExit(f"project.json의 `devices`에 같은 id가 두 번 있습니다({' · '.join(twice)}).")
    return got


def require(key, why):
    """꼭 필요한 값. 비어 있으면 무엇을 채울지 알리고 멈춥니다."""
    got = value(key)
    if got in ('', [], {}):
        raise SystemExit(f'project.json의 `{key}`가 비어 있습니다 — {why}')
    return got
