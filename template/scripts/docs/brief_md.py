"""도구가 읽던 모양으로 되돌리는 normalize와, 흐름도 블록 검사 section_problems.

기획서(brief/*.md)를 읽는 도구(check-briefs · build-overview-brief ·
build-brief-slides · export-policy-sheet)는 파일을 읽은 뒤 normalize()를 거칩니다. 옛 모양 기획서는 그대로 돌려줍니다.

normalize가 하는 일
- 문서 끝 「개정 이력」 접는 상자를 통째로 뗌
- 세부 기능 탭의 「규칙 원문」(`**진입 동작**` · `**이탈 동작 · 묶음**` · `**정책 · 묶음**` 굵은 줄 아래)을 옛 진입 동작 · 이탈 동작 · 정책 장으로 다시 모음 · 규칙 원문을 문서 맨 아래 `## 📜 정책` 장(`### 탭 이름` 아래 같은 굵은 줄)으로 모은 기획서도 같게 읽음
- 노출 블록 안 `# 제목` 다음 `> 설명` 줄(markcont 1.18.2)은 떼어 블록 위 굵은 줄 `**제목** — 설명`으로 되돌림
- 노출 블록 나무 안 그림 줄(markcont 1.18 · `![설명|폭](경로)`만 있는 줄)은 나무에서 떼어, 그 블록 위 제목 줄(`**제목** — …`) 바로 위에 `**화면 구성**` 표 행으로 넣음
- 세부 기능 탭의 `**화면 구성**` · `**화면 상세(앱이 기준)**` 표와 탭 위 `**화면 공통**` 목록을 옛 화면 구성 · 화면 상세 장으로 다시 모음
- 맨 위 문서 정보(`---` 사이 `이름: 값`)를 H1 아래 머리 목록(`- 이름: 값`)으로 되돌림(정본 ID는 `` ` `` 로 감쌈)
- `#` · `##` 제목 앞 이모지를 뗌 · `###` 소제목을 `**소제목**`으로
- 단락 사이 구분선(`---`)과 접는 구역의 `<details>` · `<summary>` 줄을 뗌
- 알림 상자(`> [!NOTE]` 등)의 첫 줄을 떼고 안의 `> `를 벗김 · `> [!INFO]`는 보는 사람용 안내라 통째로 뗌
- 흐름도 블록(```` ```flow ```` · 옛 블록의 바로 위 「흐름도:」 주석)을 뗌 — 흐름도는 노드 자료를 그린 것이라 도구가 읽지 않음
- 문서 정보의 markcont 보기 옵션(`배지` · `뷰어`)은 머리 목록에 넣지 않음
- ```` ```노출 ```` 블록은 울타리만 떼어 들여 쓴 목록으로 ·```` ```데이터 ```` 블록은 카드마다 `**이름**` + 일반 표로
- `::: tabs` 블록은 `::: tabs` · `== 이름` · `:::` 줄만 뗌(탭 안 내용은 그대로 이어짐) · 세부 기능 장의 `== 기능`은 `**기능**` 소제목으로 남김
"""
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote
import os
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import project  # noqa: E402  안 쓰는 부분을 뺐는지
FRONT_KEYS_CODE = {'정본 ID'}
VIEW_KEYS = {'배지', '뷰어'}  # markcont 보기 옵션 — 기획서 내용이 아니라 머리 목록에 넣지 않음
BOX_HEAD_KEYS = ('앱 대조의 기준', '대조하지 않는 것', '앱이 정본인 것', '앱을 따르는 것')  # 정책 접힌 상자 안에 `> - 이름: 값`으로 둠(옛 이름 「앱이 정본인 것」 · 「앱을 따르는 것」도 읽음)
FLOW_MARK = '<!-- 흐름도:'
EMOJI_HEAD = re.compile(r'^(#{1,2})\s+[^\w\s\[(「`*]+\s+')
CALLOUT = re.compile(r'^>\s*\[!([A-Za-z]+)\][+-]?.*$')


def is_markcont(text):
    return text.replace('\r\n', '\n').startswith('---\n')


BRIEF_NUM = re.compile(r'^\d{2}(?:-\d+)*_')  # 세 단계 번호(`02-1-1_account.md`)도 뗌
_BRIEF_NUM_OLD = re.compile(r'^\d{2}(?:-\d+)?_')  # 화면 및 UI 정의의 단계 순서 번호(`05-1_notice.md` · `00_overview.md`)


def brief_key(stem):
    """파일 이름(확장자 뺀 것) → 번호를 뗀 기획서 키. `05-1_notice` → `notice`(번호가 없으면 그대로)."""
    return BRIEF_NUM.sub('', stem)


def brief_file(folder, key):
    """기획서 키(번호 있음 · 없음 모두) → 그 폴더의 기획서 파일. 없으면 `{key}.md` 자리를 돌려줌."""
    folder = Path(folder)
    direct = folder / f'{key}.md'
    if direct.exists():
        return direct
    hits = [p for p in folder.glob('*.md') if brief_key(p.stem) == brief_key(key)]
    return hits[0] if len(hits) == 1 else direct


# 정책 행 — 기획서 검사 · 로드맵 검사 · 화면 임시 항목(scripts/hub/hub.py)이 같은 기준으로 읽음
POLICY_ID = re.compile(r'^[A-Z]{2,6}-(?:P|IN|OUT)\d{2}$')
_PAREN = r'\((?:[^()]|\([^()]*\))*\)'
_STATUS_PART = re.compile(r'(?<![가-힣])(확정|승인 전|미결|개발 위임|운영 위임)(?![가-힣])\s*(' + _PAREN + r')?|(따름)(?![가-힣])|' + _PAREN)
_CELL = re.compile(r'(?<!\\)\|')
_INLINE = re.compile(r'`[^`\n]*`')
_BLANK = re.compile(r'\{[^{}\n]+\}|YYYY-MM-DD')
BLANK_HINT = '(양식의 빈칸이 아니라 글자로 쓴 것이면 백틱으로 감쌈)'
# `[글](주소)`의 주소 쪽 — `<주소>` · 괄호가 든 주소 · `"설명"`까지
LINK_URL = r'(?:<[^<>\n]*>|(?:[^()\s]|\([^()\s]*\))*)'
LINK_TARGET = r'\(\s*' + LINK_URL + r'(?:\s+"[^"\n]*")?\s*\)'
_CONFLICT = re.compile(r'^(?:<{7}|>{7}|\|{7})(?: .*)?$', re.M)
_CONFLICT_MIDDLE = re.compile(r'^={7}$', re.M)       # 코드 블록 안에서는 글자일 수 있어 밖에서만 봄


def shown(path):
    """저장소 루트에서 본 경로(문제를 알릴 때 씀)."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def read(path):
    """기획 문서 읽기(UTF-8 · 앞에 붙은 BOM은 뗌). 다른 인코딩이면 어느 파일인지 알리고 멈춤."""
    try:
        return Path(path).read_text(encoding='utf-8-sig')
    except UnicodeDecodeError:
        raise SystemExit('%s: UTF-8 파일이 아니어서 읽을 수 없습니다 — 편집기에서 인코딩을 UTF-8로 바꿔 다시 저장합니다' % shown(path))


_INDENT = re.compile(r'^[ \t\u00a0\u3000]+')
SHAPED = ('요약흐름', '노출', '데이터', 'flow')   # 기획서 내용을 담는 블록(그 밖의 코드 블록은 예시 글)


def fences(text):
    """`~~~` 코드 블록을 백틱 블록으로, 탭 · 붙여 넣은 특수 빈칸으로 들여 쓴 줄을 빈칸으로 — 아래 검사와 normalize가 한 모양만 보게.
    예시 코드 블록 안의 글은 그대로 둠."""
    out, fence, sample = [], '', False
    for ln in re.sub(r'^( *)(~{3,})', lambda m: m.group(1) + '`' * len(m.group(2)), text.replace('\r\n', '\n'), flags=re.M).split('\n'):
        m = re.match(r'^\s*(`{3,})\s*(\S*)', ln)
        if m and not fence:
            fence, sample = m.group(1), m.group(2) not in SHAPED
        elif m and len(m.group(1)) >= len(fence) and not m.group(2):
            fence, sample = '', False
        elif not sample:
            ln = _INDENT.sub(lambda s: s.group(0).replace('\t', '  ').replace('\u3000', '  ').replace('\u00a0', ' '), ln)
        out.append(ln)
    return '\n'.join(out)


def block_problems(raw):
    """노출 블록에서 도구가 읽지 못하는 줄 · 노출과 요약 흐름도를 탭으로 들여 쓴 줄."""
    out, kind = [], ''
    for n, ln in enumerate(raw.replace('\r\n', '\n').split('\n'), 1):
        m = re.match(r'^(?:`{3,}|~{3,})\s*(\S*)', ln)
        if m:
            kind = '' if kind else m.group(1) or '글'
            continue
        if kind not in ('노출', '요약흐름') or not ln.strip():
            continue
        if _INDENT.match(ln) and _INDENT.match(ln).group(0).strip(' '):
            out.append('%d번째 줄: %s 블록을 탭이나 특수 빈칸으로 들여 씀 — 한 단에 빈칸 둘로 바꿈' % (n, kind))
        elif kind == '노출' and not re.match(r'^\s*(?:- \S|# \S|>|@|!\[)', ln):
            out.append('%d번째 줄: 노출 블록에서 읽을 수 없는 줄 — 줄마다 `- `로 시작함(제목은 `# `, 설명은 `> `): %s' % (n, ln.strip()[:30]))
    return out


def conflict_problem(raw):
    """브랜치를 합치다 남은 충돌 표시(`<<<<<<<` · `=======` · `>>>>>>>`)가 있으면 까닭 한 줄(없으면 '')."""
    text = raw.replace('\r\n', '\n')
    m = _CONFLICT.search(text)
    if not m:
        text = re.sub(r'^(`{3,})[^\n]*\n.*?^\1`*[ \t]*$', lambda b: '\n' * b.group(0).count('\n'), fences(text), flags=re.S | re.M)     # 줄 번호는 지킴
        m = _CONFLICT_MIDDLE.search(text)
    return '%d번째 줄에 합치기 충돌 표시(`%s`)가 남음 — 두 쪽을 견줘 하나로 고치고 표시 줄을 지움' % (text.count('\n', 0, m.start()) + 1, m.group(0)[:7]) if m else ''


def history_problem(raw):
    """「개정 이력」 접는 상자를 닫지 않았으면 까닭 한 줄(없으면 ''). 닫지 않으면 도구가 이력을 본문으로 읽음."""
    raw = raw.replace('\r\n', '\n')
    if re.search('^' + re.escape(HISTORY_SUMMARY) + r'\s*$', raw, re.M) and not HISTORY_BLOCK.search(raw):
        return '「개정 이력」 상자의 모양이 다름 — `<details>` 바로 다음 줄에 `%s`, 상자 끝에 `</details>` 줄을 둠' % HISTORY_SUMMARY
    return ''


def history_days(raw):
    """「개정 이력」 줄 앞의 날짜(위에서부터)."""
    box = HISTORY_BLOCK.search(raw.replace('\r\n', '\n'))
    return re.findall(r'^- (\d{4}-\d{1,2}-\d{1,2})', box.group(0), re.M) if box else []


def history_day_problems(raw):
    return ['「개정 이력」의 날짜가 실제 날짜가 아님: %s — YYYY-MM-DD로 씀' % d for d in dict.fromkeys(history_days(raw)) if not valid_date(d)]


def shape_problem(raw):
    """도구가 기획서로 읽을 수 없는 모양이면 까닭 한 줄(없으면 ''). 이 문제가 있으면 뒤의 장 · 정책을 잘못 읽게 되어 먼저 봄."""
    if not raw.strip():
        return '빈 문서임'
    if conflict_problem(raw):
        return conflict_problem(raw)
    lines, start = fences(raw).split('\n'), 0
    if lines[0] != '---' and (lines[0].strip() == '---' or any(re.match(r'^\s*(?:정본 ID|배지|뷰어)\s*:', ln) for ln in lines[:12])):
        return '파일의 첫 줄이 `---`가 아님 — 문서 정보 위의 빈 줄 · 빈칸을 지우고 맨 첫 줄에 `---`만 둠'
    if lines[0].strip() == '---':
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == '---'), None)
        if end is None or any(ln.startswith('#') for ln in lines[1:end]):
            return '맨 위 문서 정보를 닫는 `---` 줄이 없음'
        start = end + 1
    fence, tabs, title = None, 0, False
    for n, ln in enumerate(lines[start:], start + 1):
        m = re.match(r'^(`{3,})\s*(.*)$', ln)
        if fence:
            if m and len(m.group(1)) >= len(fence[0]):
                if m.group(2).strip():
                    break                 # 닫기 전에 다른 블록이 열림
                fence = None
            continue
        if m:
            fence = (m.group(1), m.group(2).strip(), n)
        elif re.match(r'^:::\s*(tabs|탭)\s*$', ln.strip()):
            tabs = n
        elif ln.strip() == ':::':
            tabs = 0
        elif ln.startswith('## ') and tabs:
            break
        elif ln.startswith('# '):
            title = True
    if fence:
        return '%d번째 줄에서 연 %s%s 블록을 닫는 줄이 없음' % (fence[2], fence[0], fence[1])
    if tabs:
        return '%d번째 줄 `::: tabs`를 닫는 `:::` 줄이 없음' % tabs
    return history_problem(raw) if title else '맨 위 제목(`# {기능} 기획서`)이 없음'


def brief_text(path):
    """기획서 원문. 읽을 수 없는 모양이면 어느 기획서가 왜인지 알리고 멈춤."""
    raw = read(path)
    if shape_problem(raw):
        raise SystemExit('%s: %s' % (shown(path), shape_problem(raw)))
    return raw


def cells(line):
    """표 한 줄 → 칸. `\\|`는 칸 나눔이 아니라 글자. 줄 끝 `|`가 없어도 읽음."""
    parts = [c.strip() for c in _CELL.split(line.strip())]
    if parts[0] == '':
        parts = parts[1:]
    if len(parts) > 1 and parts[-1] == '':
        parts = parts[:-1]
    return parts or ['']


def is_rule(cs):
    """표의 구분 줄(`|---|---|`)인가."""
    return bool(cs) and all(re.fullmatch(r':?-+:?', c) for c in cs)


def valid_date(text):
    """`YYYY-MM-DD`로 시작하는 실제 날짜인가."""
    try:
        return bool(re.match(r'\d{4}-\d{2}-\d{2}', text) and date.fromisoformat(text[:10]))
    except ValueError:
        return False


def table_problems(raw):
    """칸 수가 머리와 다른 표 줄 · 구분 줄이 없는 표(빈 줄 때문에 앞 표에서 떨어진 줄) · `|`로 시작하지 않는 표 줄.
    칸이 밀리면 도구가 다른 칸을 정책이나 상태로 읽고, 떨어진 줄은 아예 읽지 못하므로 막음."""
    out, fence, kind, head, at, last = [], None, '', 0, 0, 0

    def close():                    # 표가 끝남 — 구분 줄 없이 한 줄뿐이면 앞 표에서 떨어진 줄
        if head > 0 and last == at:
            out.append('%d번째 줄: 표의 머리 아래 구분 줄(`|---|`)이 없음 — 앞 표의 줄이면 사이의 빈 줄을 지움' % at)

    def compare(n, cs):
        if len(cs) != head:
            how = '글 안의 `|`는 `\\|`로 씀' if len(cs) > head else '빠진 칸을 채움(없으면 `—`)'
            out.append('%d번째 줄: 표의 칸 수가 머리와 다름(머리 %d칸 · 이 줄 %d칸) — %s' % (n, head, len(cs), how))
    for n, ln in enumerate(fences(raw).split('\n') + [''], 1):
        m = re.match(r'^(`{3,})\s*(\S*)', ln)
        if fence:
            if m and ln.strip() == fence:
                fence, head = None, 0
            elif kind == '데이터' and ln.strip() and not ln.strip().startswith('>'):
                if ln.strip().startswith('# '):
                    head = 0
                elif not head:
                    head = len(cells(ln))
                else:
                    compare(n, cells(ln))
            continue
        if m:
            close()
            fence, kind, head = m.group(1), m.group(2), 0
            continue
        if not ln.startswith('|'):
            if head and re.match(r'^ +\|', ln):
                out.append('%d번째 줄: 표 줄 앞에 빈칸이 있어 도구가 읽지 못함 — 빈칸을 지움' % n)
                last = n
                continue
            if head and _CELL.search(_INLINE.sub('', ln)) and not re.match(r'^\s*(?:[-*>#=:<]|\d+\.)', ln):
                out.append('%d번째 줄: 표 줄이 `|`로 시작하지 않아 도구가 읽지 못함 — 맨 앞에 `|`를 붙임' % n)
                last = n
                continue
            close()
            head = 0
            continue
        cs, last = cells(ln), n
        if not head:
            head, at = len(cs), n
        elif n == at + 1 and not is_rule(cs):
            out.append('%d번째 줄: 표의 머리 아래 구분 줄(`|---|`)이 없음 — 앞 표의 줄이면 사이의 빈 줄을 지움' % at)
            head = -1
        elif head > 0:
            compare(n, cs)
    return out


_LINK = re.compile(r'\]\(\s*(<[^<>\n]+>|[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)(?:\s+"[^"\n]*")?\s*\)')


def real_case(path):
    """저장소 안 파일의 실제 이름이 적은 것과 대소문자까지 같은가 — macOS · Windows에서는 달라도 열리지만 GitHub에서는 열리지 않음."""
    try:
        parts = Path(os.path.normpath(path)).relative_to(ROOT).parts
    except ValueError:
        return True
    at = ROOT
    for part in parts:
        if unicodedata.normalize('NFC', part) not in {unicodedata.normalize('NFC', n) for n in os.listdir(at)}:
            return False
        at = at / part
    return True


def dropped_links(path, text):
    """빼고 쓰는 부분(README.md 「안 쓰는 부분 빼기」)의 파일을 가리키는 링크 → 그 부분의 이름."""
    return link_problems(path, text, dropped=True)


def link_problems(path, text, dropped=False):
    """없는 파일이나 없는 제목(`#…`)을 가리키는 상대 링크. 코드 블록 · 백틱 · 주석 안과 양식의 `{…}`는 뺌. `%20`처럼 바꿔 쓴 주소도 읽음.
    안 쓰는 부분을 통째로 뺐으면 그 파일을 가리키는 링크는 문제가 아님(dropped면 그것만 부분 이름으로)."""
    body = re.sub(r'<!--.*?-->', '', fences(text), flags=re.S)
    body = re.sub(r'^(`{3,})[^\n]*\n.*?^\1`*[ \t]*$', '', body, flags=re.S | re.M)
    out = []
    for link in _LINK.findall(_INLINE.sub('', body)):
        target, _, spot = unquote(link.strip('<>')).partition('#')
        if '{' in target + spot or re.match(r'^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)', target):
            continue
        file = Path(path).parent / target if target else Path(path)
        part = '' if file.exists() else project.dropped(file)
        if dropped or part:
            out += [part] if dropped and part else []
        elif not file.exists():
            out.append('없는 파일을 가리킴: ' + link)
        elif not real_case(file):
            out.append('파일 이름의 대소문자가 다름(GitHub에서 열리지 않음): ' + link)
        elif spot and file.suffix == '.md' and file.is_file() and not has_spot(read(file), spot):
            out.append('없는 제목을 가리킴: ' + link)
    return list(dict.fromkeys(out))


def has_spot(text, spot):
    """`#제목`이 가리키는 제목(탭 · 접는 상자 · 굵은 줄 · id 포함)이 있는가. 뷰어마다 기호를 바꾸는 법이 달라 글자만 견줌."""
    def bare(s):
        return re.sub(r'[\W_]+', '', s).lower()
    names = re.findall(r'^(?:#{1,6}|==)\s+(.+)$|^\*\*(.+)\*\*|<summary>(.*?)</summary>|\bid="([^"]+)"', fences(text), re.M)
    want = bare(spot)
    return not want or bool(re.fullmatch(r'l\d+(?:l?\d+)?', want)) or any(want == bare(n) or re.fullmatch(re.escape(bare(n)) + r'\d{1,2}', want) for hit in names for n in hit if n and bare(n))


def brief_name(arg):
    """명령에 적은 기획서 → 이름. `brief/01_notice.md` · `01_notice.md` · `01_notice` · `notice` 모두 받음."""
    return re.sub(r'\.md$', '', str(arg).replace('\\', '/').rstrip('/').split('/')[-1])


def tight(name):
    return re.sub(r'\s+(?=\()', '', name.strip())


def screen_name(text, names=()):
    """화면 이름 뒤의 괄호 설명을 뗌. 화면 목록(names)에 괄호째 있는 이름(「설정 화면(웹)」)은 목록의 이름 그대로 돌려줌."""
    known, text = {tight(n): n for n in names or ()}, text.replace('`', '').strip()
    while True:
        if tight(text) in known:
            return known[tight(text)]
        cut = re.sub(r'\s*\((?:[^()]|\([^()]*\))*\)\s*$', '', text)
        if cut == text or not cut:
            return text
        text = cut


def split_out(text, sep):
    """괄호 밖의 sep(정규식)에서만 나눔. 겹친 괄호도 읽고, 짝이 없는 괄호는 글자로 봄."""
    inside, opened = set(), []
    for i, ch in enumerate(text):
        if ch == '(':
            opened.append(i)
        elif ch == ')' and opened:
            inside.update(range(opened.pop(), i + 1))
    out, at = [], 0
    for m in re.finditer(sep, text):
        if m.start() not in inside:
            out.append(text[at:m.start()])
            at = m.end()
    return out + [text[at:]]


def names_in(text, names=(), split=r' · '):
    """「{하는 일} → {화면} · {화면}(설명)」 → 화면 이름들. 괄호 안의 「→」 · 「 · 」에서는 나누지 않음."""
    return [n for n in (screen_name(x, names) for x in split_out(split_out(text, '→')[-1], split)) if n]


def screen_names(path):
    """화면 및 UI 정의의 화면 이름(`###` · `####` 제목). 문서가 없으면 None."""
    if not Path(path).is_file():
        return None
    names = {m.group(1).replace('`', '').strip() for m in re.finditer(r'^#{3,4} (.+)$', read(path), re.M)}
    return {n for n in names if not re.match(r'\d+\. ', n)}


FLOW_ROLES = ('운영', '유저', '시스템')


def summary_flow_problems(raw):
    """개요의 요약 흐름도 — 모르는 역할, `↪`가 가리키는 칸이 없음."""
    out = []
    for block in re.findall(r'^```요약흐름[^\n]*\n(.*?)^```\s*$', raw.replace('\r\n', '\n'), re.S | re.M):
        titles, jumps, lines = set(), [], block.split('\n')
        for n, ln in enumerate(lines):
            bare = re.match(r'^(\s*)- ([^\[\]→]+)$', ln)     # 역할 없는 칸 — 「갈래」 · 「나란히」와, 아래에 칸을 거느린 갈래 이름은 뺌
            child = next((x for x in lines[n + 1:] if re.match(r'^\s*- ', x)), '')
            if bare and bare.group(2).strip() not in ('갈래', '나란히') and len(child) - len(child.lstrip()) <= len(bare.group(1)):
                out.append('요약 흐름도의 칸에 역할이 없음: %s — `- [유저] 제목`처럼 %s 가운데 하나를 앞에 씀' % (bare.group(2).strip()[:30], ' · '.join(FLOW_ROLES)))
            m = re.match(r'^\s*- (?:[^\[\]→]*→\s*)?\[([^\]]+)\]\s*(.+?)\s*$', ln)
            if m:
                titles.add(m.group(2))
                if m.group(1) not in FLOW_ROLES:
                    out.append('요약 흐름도의 역할이 %s 중 하나가 아님: [%s] %s' % (' · '.join(FLOW_ROLES), m.group(1), m.group(2)[:30]))
            jumps += [j.strip() for j in re.findall(r'↪\s*([^|]+)', ln)]
        out += ['요약 흐름도의 `↪`가 가리키는 칸이 없음: %s(칸 제목을 그대로 씀)' % j for j in jumps if j not in titles]
    return out


def status_parts(cell):
    """상태 칸 → [(상태, 괄호 안 글)]. 낱말 단위로 읽어 「미확정」을 「확정」으로 보지 않음. 괄호 안에 적은 까닭은 상태로 세지 않음."""
    return [(m.group(1) or m.group(3), (m.group(2) or '')[1:-1]) for m in _STATUS_PART.finditer(re.sub('[*`]', '', cell)) if m.group(1) or m.group(3)]     # `**확정**(날짜)`처럼 굵게 써도 읽음


def status_problem(cell):
    """상태 칸의 문제 한 줄(없으면 '')."""
    parts = status_parts(cell)
    if not parts:
        return '상태 칸을 알 수 없음 — %s' % (cell[:40] or '빈칸')
    for note in (note for s, note in parts if s == '확정'):
        if not re.match(r'\d{4}-\d{2}-\d{2}', note):
            return '확정한 날짜가 없음 — `확정(YYYY-MM-DD)`로 씀'
        if not valid_date(note):
            return '확정한 날짜가 실제 날짜가 아님 — %s' % note[:10]
        if date.fromisoformat(note[:10]) > date.today() + timedelta(days=1):   # 하루는 시간대가 다른 사람을 위해
            return '확정한 날짜가 오늘보다 뒤임 — %s' % note[:10]
    return ''


def policy_table_rows(text):
    """머리 첫 칸이 `ID`인 표의 행 → [(머리, 칸)]. 코드 블록 안은 뺌."""
    out, fence, head = [], False, None
    for ln in fences(text).splitlines():
        if ln.startswith('```'):
            fence = not fence
        if fence or not ln.startswith('|'):
            head = None
            continue
        cs = cells(ln)
        if set(''.join(cs)) <= set('-: '):
            continue
        if cs[0] == 'ID':
            head = cs
        elif head:
            out.append((head, cs))
    return out


def rule_text(head, cs):
    """정책 행의 글 한 줄. `정책`과 `상태` 사이에 역할이나 조건마다 칸을 더 둔 표는 「정책 — 직원: 불가 · 관리자: 가능」으로 이음(`—`인 칸은 뺌)."""
    at = head.index('정책') if '정책' in head[:-1] else 1
    more = ['%s: %s' % (h, c) for i, (h, c) in enumerate(zip(head[:-1], cs)) if i not in (0, at) and c not in ('', '—')]
    return cs[at] + (' — ' + ' · '.join(more) if more else '')


def policy_rows(text):
    """정책 표의 행 → [(ID 칸, 상태 칸)]."""
    return [(cs[0], cs[-1]) for _, cs in policy_table_rows(text)]


_AN_ID = r'(?<![A-Za-z0-9-])[A-Z]{2,6}-(?:P|IN|OUT)\d{2}(?![A-Za-z0-9_])'
_RETIRED = re.compile(r'((?:' + _AN_ID + r'`?\s*(?:(?:[·,]|\\?~)\s*`?)?)+)(?:→\s*`?(' + _AN_ID + r')|(?:을|를|은|는)?\s*(?:뺌|지움|없앰|삭제함?)(?![가-힣]))')


def retired_ids(text):
    """개정 이력에 「{ID} 뺌」 · 「{ID} · {ID} 지움」이나 「{ID} → {새 ID}」로 적은, 더 쓰지 않는 ID → 그렇게 적은 글.
    「순서를 {ID} → {ID}로 바꿈」 · 「{ID} → {ID} 순서로 바꿈」처럼 차례를 적은 화살표는 뺌."""
    box, out = HISTORY_BLOCK.search(text.replace('\r\n', '\n')), {}
    for m in _RETIRED.finditer(box.group(0)) if box else ():
        before, after = re.split(r' · |: |\n', box.group(0)[:m.start()])[-1], box.group(0)[m.end():]
        if not (m.group(2) and (re.search('순서|차례', before) or re.match(r'`?(?:\s*→\s*`?' + _AN_ID + r'`?)*\s*(?:순서|차례)', after))):
            ids = re.findall(_AN_ID, m.group(1))
            for a, b in re.findall('(' + _AN_ID + r')`?\s*\\?~\s*`?(' + _AN_ID + ')', m.group(1)):     # 「ABC-P01 ~ ABC-P04 뺌」은 사이 번호까지
                if a[:-2] == b[:-2]:
                    ids += ['%s%02d' % (a[:-2], n) for n in range(int(a[-2:]) + 1, int(b[-2:]))]
            out.update({i: ' '.join(m.group(0).replace('`', '').split()) for i in ids if i != m.group(2)})
    return out


def bad_ids(text):
    """정책 표에서 ID 모양이 아닌 첫 칸 — 도구가 그 행을 읽지 못하고 지나치게 됨."""
    return [i or '(빈칸)' for i, _ in policy_rows(text) if i != '—' and not POLICY_ID.match(i)]


def blanks(text):
    """양식에서 채우지 않은 칸(`{…}` · 날짜 자리). 백틱 · 주석 · 예시 코드 블록 안의 글과 노출 블록 줄 앞 `{종류}` 표시는 뺌."""
    found, fence, sample = [], '', False
    for ln in re.sub(r'<!--.*?-->', '', fences(text), flags=re.S).splitlines():
        m = re.match(r'^\s*(`{3,})\s*(\S*)', ln)
        if fence:
            if m and len(m.group(1)) >= len(fence) and not m.group(2):
                fence, sample = '', False
                continue
        elif m:
            fence, sample = m.group(1), m.group(2) not in SHAPED  # 기획서 내용을 담는 블록은 봄
            continue
        if sample:
            continue
        found += _BLANK.findall(_INLINE.sub('', re.sub(r'^(\s*-\s*)\{[^}]+\}(?=\s*\S.*→)', r'\1', ln)))
    return list(dict.fromkeys(found))


RULE_MARK = re.compile(r'^\*\*(진입 동작|이탈 동작|정책)(?: · (.+?))?\*\*\s*$')
RULE_CHAPTER = {'진입 동작': '## 🚪 진입 동작', '이탈 동작': '## 🔙 이탈 동작', '정책': '## 📜 정책'}
IMG_SIZE = re.compile(r'!\[([^\]|\\]*?)\s*\\?\|\s*\d{1,5}(?:\s*[x×]\s*\d{1,5})?\]')
CHUNK = '\x00묶음 나눔'  # unfold_rules 안에서만 쓰는 표시(같은 묶음이 여러 탭에 나뉜 자리)
SCREEN_MARK = re.compile(r'^\*\*(화면 구성|화면 상세|화면 공통)(?:\(앱이 기준\))?\*\*\s*$')


TREE_BR = re.compile(r'\s*<br\s*/?>\s*', re.I)  # markcont 1.18.1 노출 블록 줄 안 줄바꿈
TREE_IMG = re.compile(r'^\s*(?:[-*+]\s+)?!\[([^\]]*)\]\(\s*<?([^()<>\s]+)>?\s*\)\s*$')


def unwrap_block_desc(lines):
    """markcont 1.18.2 — 노출 블록 안 `# 제목` 바로 다음 `> 설명` 줄(제목이 없으면 맨 앞 `> …` 줄)을 떼어,
    블록 위에 옛 모양의 굵은 제목 줄(`**제목** — 설명` · 설명이 없으면 `**제목**`)로 되돌림.
    블록 위에 이미 굵은 줄이 있으면(옮기기 전 모양) 설명 줄만 떼어 그 줄 뒤에 붙이지 않음 — 옮긴 기획서와 옮기기 전 기획서가 같은 결과."""
    out, k, n = [], 0, len(lines)
    while k < n:
        m = re.match(r'^(`{3,})(\w*)', lines[k])
        if not (m and m.group(2) == '노출'):
            out.append(lines[k])
            k += 1
            continue
        fence = m.group(1)
        j = next((x for x in range(k + 1, n) if lines[x].strip() == fence), n)
        body = lines[k + 1:j]
        title, desc, rest = None, [], body
        i = 0
        if body and re.match(r'^#\s+\S', body[0].strip()):
            title = re.sub(r'^#\s+', '', body[0].strip()).strip()
            i = 1
        while i < len(body) and re.match(r'^\s*>', body[i]):
            t = re.sub(r'^\s*>\s?', '', body[i]).strip()
            if t:
                desc.append(TREE_BR.sub(' ', t))
            i += 1
        if desc or title:
            rest = (body[:1] if title else []) + body[i:]
            at = len(out)
            while at > 0 and not out[at - 1].strip():
                at -= 1
            above = at > 0 and out[at - 1].startswith('**')
            if not above and title:
                out += [f'**{title}**' + (' — ' + ' '.join(desc) if desc else ''), '']
            elif not above and desc:
                out += [' '.join(desc), '']
        out += [lines[k]] + rest + ([lines[j]] if j < n else [])
        k = j + 1
    return out


def lift_tree_images(lines):
    """markcont 1.18 — ```노출 블록 안 그림 줄을 떼어 그 블록의 제목 줄(블록 위 `**…**` 굵은 줄 · 없으면 블록) 바로 위
    `**화면 구성**` 표(「단계 | 캡처」) 행으로. 탭의 다른 화면 구성 표와는 unfold_rules가 하나로 모음."""
    out, k, n = [], 0, len(lines)
    while k < n:
        m = re.match(r'^(`{3,})(\w*)', lines[k])
        if not (m and m.group(2) == '노출'):
            out.append(lines[k])
            k += 1
            continue
        fence, body, imgs = m.group(1), [], []
        j = k + 1
        while j < n and lines[j].strip() != fence:
            im = TREE_IMG.match(lines[j])
            if im:
                imgs.append((im.group(1).strip(), im.group(2)))
            else:
                body.append(lines[j])
            j += 1
        if imgs:
            at = len(out)
            while at > 0 and not out[at - 1].strip():
                at -= 1
            if at > 0 and out[at - 1].startswith('**'):
                at -= 1
            else:
                at = len(out)
            rows = ['**화면 구성**', '', '| 단계 | 캡처 |', '|---|---|'] + [f'| {a} | ![{a}]({p}) |' for a, p in imgs] + ['']
            out[at:at] = rows
        out += [lines[k]] + body + ([lines[j]] if j < n else [])
        k = j + 1
    return out


def unfold_rules(lines):
    """세부 기능 탭의 「규칙 원문」(`**진입 동작**` · `**이탈 동작 · 묶음**` · `**정책 · 묶음**` 굵은 줄 아래)을
    옛 모양의 진입 동작 · 이탈 동작 · 정책 장으로 다시 모음(전체 기획서 · 기능 정의서 · PPT · 기획서 검사가 그대로 읽게).
    진입 · 이탈은 묶음마다 표 하나로 합쳐 ID 순으로, 정책 묶음은 나온 순서대로. 세부 기능 장이 없으면 그대로 돌려줌."""
    feat = next((k for k, l in enumerate(lines) if re.match(r'^## .*세부 기능\s*$', l)), None)
    if feat is None:
        return lines
    end = next((k for k in range(feat + 1, len(lines)) if lines[k].startswith('## ')), len(lines))
    # 규칙 원문을 문서 맨 아래 「📜 정책」 장(### 탭 이름 · 굵은 줄 · 표)으로 모은 기획서: 그 장을 떼어 같은 규칙 원문으로 읽음
    pol = next((k for k in range(end, len(lines)) if re.match(r'^## .*정책\s*$', lines[k])), None)
    bottom = []
    if pol is not None:
        pol_end = next((k for k in range(pol + 1, len(lines)) if lines[k].startswith('## ')), len(lines))
        bottom = lines[pol:pol_end]
        lines = lines[:pol] + lines[pol_end:]
    keep, buckets, cur = [], {}, None  # buckets: 장 → {묶음: [줄]}
    for l in bottom:
        m = RULE_MARK.match(l.strip())
        if m:
            cur = buckets.setdefault(m.group(1), {}).setdefault(m.group(2) or '', [])
            if cur:
                cur.append(CHUNK)
            continue
        if cur is not None and (l.startswith('### ') or l.strip() == '---'):
            cur = None
        if cur is not None:
            cur.append(l)
    cur = None
    screen, scur, sform, started = {}, None, '', False  # 화면 구성 · 화면 상세 · 화면 공통: 굵은 줄 아래 표 · 목록 하나만
    for l in lines[feat:end]:
        m = RULE_MARK.match(l.strip())
        if m:
            cur, scur = buckets.setdefault(m.group(1), {}).setdefault(m.group(2) or '', []), None
            if cur:
                cur.append(CHUNK)  # 같은 묶음이 다른 탭에 또 나옴
            continue
        m = SCREEN_MARK.match(l.strip())
        if m:
            cur, scur, started = None, screen.setdefault(m.group(1), []), False
            sform = '- ' if m.group(1) == '화면 공통' else '|'
            continue
        if scur is not None:
            if l.startswith(sform):
                scur.append(l)
                started = True
                continue
            if not l.strip() and not started:
                continue
            scur = None
        if cur is not None and (l.strip() in ('</details>', ':::') or l.startswith('== ')):
            cur = None
        if cur is not None:
            cur.append(l)
        else:
            keep.append(l)
    if not buckets and not screen:
        return lines

    def id_num(row):
        m = re.match(r'^\|\s*`?[A-Z]+-(?:IN|OUT|P)(\d+)', row)
        return int(m.group(1)) if m else 10 ** 6

    out = []
    for chap in ('진입 동작', '이탈 동작', '정책'):
        groups = buckets.get(chap)
        if not groups:
            continue
        out += [RULE_CHAPTER[chap], '']
        items = list(groups.items())
        if chap != '정책':  # 묶음은 가장 작은 ID 순 · 여러 탭에 나뉜 묶음은 표를 합쳐 ID 순
            merged = []
            for g, ls in items:
                tbl = [l for l in ls if l.startswith('|')]
                rows = sorted((l for l in tbl if id_num(l) < 10 ** 6), key=id_num)
                if CHUNK not in ls:  # 한 탭에만 있으면 글 그대로(보조 표 · 문장 포함)
                    body = list(ls)
                else:
                    head = tbl[:2]  # 머리줄은 첫 탭 것 하나만
                    extra = [l for l in ls if l != CHUNK and l.strip() and not l.startswith('|')]
                    body = head + rows + ([''] + extra if extra else [])
                while body and not body[-1].strip():
                    body.pop()
                merged.append((min(map(id_num, rows), default=0), g, body))
            for _, g, body in sorted(merged, key=lambda x: x[0]):
                if g:
                    out += [f'### {g}', '']
                out += body + ['']
        else:
            for g, ls in items:
                ls = [l for l in ls if l != CHUNK]
                while ls and not ls[-1].strip():
                    ls.pop()
                out += ([f'### {g}', ''] if g else []) + ls + ['']
        out += ['---', '']
    after = next((k for k in range(end, len(lines)) if re.match(r'^## .*(데이터 정의|구현 필수 정보)\s*$', lines[k])), end)
    # 화면 구성(앱 기준 · 시안 줄 + 탭마다의 표를 하나로) · 화면 상세(나머지 공통 줄 + 표를 하나로) — 옛 자리로
    comp, detail = [], []
    if screen:
        common = screen.get('화면 공통', [])
        top = [l for l in common if l.startswith(('- 앱 기준', '- 시안 기준'))]
        rest = [l for l in common if l not in top]

        def one_table(chunks):
            tbl = [l for l in chunks if l.startswith('|')]
            return tbl[:2] + [l for l in tbl[2:] if not re.match(r'^\|\s*:?-', l) and l != tbl[0]]
        comp = ['## 🧩 화면 구성', ''] + top + [''] + one_table(screen.get('화면 구성', [])) + ['', '---', '']
        detail = ['## 🖼️ 화면 상세', ''] + rest + [''] + one_table(screen.get('화면 상세', [])) + ['', '---', '']
    tail = lines[after:]
    if detail:
        k = next((k for k, l in enumerate(tail) if re.match(r'^## .*(앱 대조|참조 문서)\s*$', l)), len(tail))
        tail = tail[:k] + detail + tail[k:]
    return lines[:feat] + keep + comp + lines[end:after] + out + tail


TAB_ROLE = re.compile(r'^\((운영|유저|시스템)\)\s*(.+)$')


def tab_name(raw):
    """세부 기능 탭 이름 앞 역할 표시를 떼고 옛 기능 이름으로(운영 탭은 옛 `이름(운영)`)."""
    raw = raw.strip()
    m = TAB_ROLE.match(raw)
    if not m:
        return raw
    return f'{m.group(2)}(운영)' if m.group(1) == '운영' else m.group(2)


HISTORY_SUMMARY = '<summary>개정 이력</summary>'
HISTORY_BLOCK = re.compile(r'\n*<details>\n' + re.escape(HISTORY_SUMMARY) + r'\n.*?\n</details>\n?', re.S)


def strip_history(text):
    """문서 끝 「개정 이력」 접는 상자를 뗌 — 보는 사람용 이력이라 도구가 읽지 않음."""
    return HISTORY_BLOCK.sub('\n', text).rstrip('\n') + '\n'


def normalize(text):
    text = strip_history(fences(text))
    if not is_markcont(text):
        return text
    text = IMG_SIZE.sub(r'![\1]', text)  # 그림 폭 표시(`![설명\|240](…)`)는 markcont 보기용이라 뗌
    lines = unfold_rules(lift_tree_images(unwrap_block_desc(text.split('\n'))))
    end = lines.index('---', 1)
    while end + 1 < len(lines) and not lines[end + 1].strip():  # 문서 정보 뒤 빈 줄(markcont 1.11 작성 규칙)은 옛 모양에 없음
        del lines[end + 1]
    head = []
    for ln in lines[1:end]:
        if ':' not in ln:
            continue
        k, v = ln.split(':', 1)
        k, v = k.strip(), v.strip()
        if k in VIEW_KEYS:
            continue
        if k in FRONT_KEYS_CODE and not v.startswith('`'):
            v = re.sub(r'^([\w.-]+)', r'`\1`', v)  # 정본 ID 뒤의 괄호 설명은 감싸지 않음
        head.append(f'- {k}: {v}')
    # 정책 접힌 상자로 옮긴 머리 항목(앱 대조의 기준 · 앱을 따르는 것)은 머리 목록으로 되돌림
    moved = re.compile(r'^>\s*- (' + '|'.join(map(re.escape, BOX_HEAD_KEYS)) + r'):\s*(.*)$')
    for ln in lines[end + 1:]:
        m = moved.match(ln)
        if m:
            head.append(f'- {m.group(1)}: {m.group(2).strip()}')
    out, fence, callout, drop, kind, buf, tabs, steps = [], None, False, False, '', [], False, []
    chap = ''  # 지금 장(## 제목) — 세부 기능 장의 탭 이름은 기능 이름이라 소제목으로 남김
    for ln in lines[end + 1:]:
        if fence:
            if ln.strip() == fence:
                fence = None
                if kind == '데이터':
                    out += data_tables(buf)
                    kind, buf = '', []
                    continue
                if kind == '노출':
                    kind = ''
                    continue
                if drop:
                    drop = False
                    continue
            if kind == '데이터':
                buf.append(ln)
            elif kind == '노출':  # markcont 1.14 — 블록 제목 `# 제목`은 굵은 줄로 · `@범례` 줄은 뺌 · 줄 앞 `{종류}`는 뗌
                tm = re.match(r'^#\s+(.+)$', ln.strip())
                if tm:
                    out += [f'**{tm.group(1).strip()}**', '']
                elif not ln.strip().startswith('@범례'):
                    ln = TREE_BR.sub(' ', ln)  # markcont 1.18.1 — 줄 안 줄바꿈은 띄어쓰기로
                    m = re.match(r'^( *)- ', ln)
                    if m:  # 한 단을 빈칸 넷으로 들여 써도 단을 바르게 읽도록 두 칸씩으로 맞춤
                        steps = [s for s in steps if s < len(m.group(1))]
                        ln = '  ' * len(steps) + ln.lstrip()
                        steps.append(len(m.group(1)))
                    out.append(re.sub(r'^(\s*-\s*)\{[^}]+\}\s*', r'\1', ln))
            elif not drop:
                out.append(ln)
            continue
        m = re.match(r'^(`{3,})(\w*)', ln)
        if m:
            fence = m.group(1)
            if m.group(2) == 'flow':
                drop = True
                if out and out[-1].startswith(FLOW_MARK):
                    out.pop()
                continue
            if m.group(2) in ('노출', '데이터'):  # 노출 블록은 들여 쓴 목록 그대로 · 데이터 블록은 카드마다 표로
                kind, steps = m.group(2), []
                continue
            out.append(ln)
            continue
        if re.match(r'^:::\s*(tabs|탭)\s*$', ln.strip()):
            tabs = True
            continue
        if tabs and (ln.strip() == ':::' or ln.startswith('== ')):
            tabs = ln.strip() != ':::'
            if ln.startswith('== ') and '세부 기능' in chap:  # 기능 탭 이름 = 기능 이름(옛 ### 소제목)
                out.append(f'**{tab_name(ln[3:])}**')
            continue
        m = CALLOUT.match(ln)
        if m:
            callout = 'drop' if m.group(1).upper() == 'INFO' else 'keep'
            continue
        if callout:
            if ln.startswith('>'):
                if moved.match(ln) or (ln.strip() == '>' and callout == 'keep' and out and not out[-1].strip()):
                    continue
                if callout == 'keep':
                    out.append(re.sub(r'^>\s?', '', ln))
                continue
            callout = False
            if out and not out[-1].strip() and not ln.strip():
                continue
        if ln.strip() == '---' or re.match(r'^(</?details>|<summary>.*</summary>)$', ln.strip()):
            continue
        if ln.startswith('### '):
            out.append(f'**{ln[4:].strip()}**')
            continue
        ln = EMOJI_HEAD.sub(r'\1 ', ln)
        if ln.strip() == '## 유저가 보는 화면':  # 장 이름 「노출 위치」 → 「유저가 보는 화면」 — 도구는 옛 이름으로 읽음
            ln = '## 노출 위치'
        if ln.startswith('## '):
            chap = ln
        out.append(ln)
        if ln.startswith('# ') and head:
            out += ['', ''] + head
            head = []
    text = '\n'.join(out)
    text = re.sub(r'\n{3,}(?=## )', '\n\n', text)  # 구분선을 뗀 자리의 빈 줄
    return text


def data_tables(buf):
    """데이터 블록(`# 이름` · `> 설명` · `필드 | …` 줄)을 카드마다 `**이름**` + 일반 표로(markcont 다른 뷰어용 저장과 같은 모양)."""
    out, head = [], None
    for ln in buf:
        s = ln.strip()
        if not s:
            continue
        if s.startswith('# '):
            out += ['', f'**{s[2:].strip()}**', '']
            head = None
            continue
        if s.startswith('>'):
            out += [s.lstrip('> ').strip(), '']
            continue
        cs = cells(s)
        if head is None:
            head = cs
            out += ['| ' + ' | '.join(cs) + ' |', '|' + '---|' * len(cs)]
            continue
        out.append('| ' + ' | '.join(cs) + ' |')
    return out + ['']


NODE_COLS = ('코드', '구역', '도형', '문구', '나감', '판정 기준')
FLOW_HEAD = re.compile(r'^\*\*워크플로우 노드 · 흐름 (\S+)\*\*')
# markcont 1.11 — 흐름도 블록에는 노드 표 사본을 두지 않고 `@자료 {노드 자료 경로}[#흐름]` 줄로 markcont가 노드 자료를 바로 읽음.
# 기능별 흐름도는 `@보기 {기능}: 코드 …` 줄로 그릴 노드를 고르고, 밖으로 가는 도착은 markcont가 연결자(도착 문구 · 보기 이름 · 「다른 문서」)로 그림.
FLOW_FENCE = re.compile(r'^```flow\n(.*?)^```', re.M | re.S)
DATA_LINE = re.compile(r'^@(?:자료|data)\s+(\S+)', re.I)
VIEW_LINE = re.compile(r'^@(?:보기|view)\s+(.+?)\s*[:：]\s*(.+)$', re.I)
SECTION_LINE = re.compile(r'^#{1,6}\s+(.+?)\s*[:：]\s+(.+)$')


def node_rows(node_path, flow=None):
    """노드 자료의 노드 표에서 흐름도에 쓰는 칸만 골라 줄 목록으로. flow가 있으면 「**워크플로우 노드 · 흐름 {flow}**」 아래 표, 없으면 첫 표."""
    node_path = Path(node_path)
    if not node_path.exists():
        return []
    rows, idx, on = [], None, flow is None
    for ln in read(node_path).splitlines():
        m = FLOW_HEAD.match(ln)
        if m and flow is not None:
            if on and idx is not None:
                break
            on = m.group(1) == flow
            continue
        if not on:
            continue
        if not ln.startswith('|'):
            if idx is not None and rows:
                break
            continue
        cs = cells(ln)
        if idx is None:
            if cs[0] == '코드':
                idx = [cs.index(c) for c in NODE_COLS if c in cs]
            continue
        if set(''.join(cs)) <= set('-: '):
            continue
        rows.append('| ' + ' | '.join(cs[i] for i in idx) + ' |')
    return rows


def split_ref(ref):
    """`../nodes/x.md#J` → ('../nodes/x.md', 'J') · `#` 없으면 흐름 None(첫 표)."""
    rel, _, flow = ref.partition('#')
    return rel, (flow or None)


def ref_rows(path, ref):
    rel, flow = split_ref(ref)
    return node_rows((Path(path).parent / rel).resolve(), flow)


def codes_of(words):
    return [c.strip('`') for c in re.split(r'[\s,，]+', words.strip()) if c]


def flow_blocks(text):
    """흐름도 블록마다 {'ref': @자료 경로 또는 None, 'views': [(이름, [코드])], 'sections': [(이름, [코드])], 'rows': 블록 안 노드 줄 수}."""
    out = []
    for m in FLOW_FENCE.finditer(text.replace('\r\n', '\n')):
        b = {'ref': None, 'views': [], 'sections': [], 'rows': 0}
        for ln in m.group(1).split('\n'):
            s = ln.strip()
            if (d := DATA_LINE.match(s)):
                b['ref'] = d.group(1)
            elif (v := VIEW_LINE.match(s)):
                b['views'].append((v.group(1).strip(), codes_of(v.group(2))))
            elif (c := SECTION_LINE.match(s)):
                b['sections'].append((c.group(1).strip(), codes_of(c.group(2))))
            elif s.startswith('|') and not re.match(r'^\|\s*(코드|code)\s*\|', s) and not set(s) <= set('|-: '):
                b['rows'] += 1
        out.append(b)
    return out


def section_problems(path):
    """흐름도 블록 검사 — @자료 없음 · 노드 표 사본이 남음 · 노드 자료를 찾지 못함 · @보기 · 섹션 줄 코드가 노드 자료에 없음 ·
    한 블록에 두 번 든 코드 · @보기로 나눈 노드 자료에서 어느 @보기에도 없는 노드."""
    path = Path(path)
    text = read(path)
    out, covered = [], {}
    for b in flow_blocks(text):
        if not b['ref']:
            out.append('흐름도 블록에 @자료 줄이 없음(노드 자료를 @자료로 읽음)')
            continue
        if b['rows']:
            out.append(f'흐름도 블록에 노드 표 사본이 남음(@자료로 읽으므로 지움): {b["ref"]}')
        rows = ref_rows(path, b['ref'])
        if not rows:
            out.append(f'흐름도 블록의 노드 표를 찾지 못함: {b["ref"]}')
            continue
        codes = {r.split('|')[1].strip() for r in rows}
        seen = set()
        for _, cs in b['views'] + b['sections']:
            for c in cs:
                if c not in codes:
                    out.append(f'흐름도가 고른 코드가 노드 자료에 없음: {c} ({b["ref"]})')
                elif c in seen:
                    out.append(f'흐름도 한 블록에 두 번 든 코드: {c} ({b["ref"]})')
                seen.add(c)
        if b['views']:
            cov = covered.setdefault(b['ref'], [codes, set()])
            for _, cs in b['views']:
                cov[1].update(cs)
    for ref, (codes, got) in sorted(covered.items()):
        miss = sorted(codes - got, key=lambda c: (re.sub(r'\d+', '', c), int(re.sub(r'\D', '', c) or 0)))
        if miss:
            out.append(f'@보기 어디에도 없는 노드: {" ".join(miss)} ({ref})')
    return out
