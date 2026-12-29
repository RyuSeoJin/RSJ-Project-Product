"""사용: python3 scripts/docs/check-briefs.py [--src brief] [기획서 …]   (기획서는 `01_notice` · `brief/01_notice.md` · `notice` 모두 됨 · 주지 않으면 src의 기획서 모두)
- 도구가 읽을 수 있는 모양인가 — 문서 정보 · 블록 · 탭 · 개정 이력 상자를 닫았는가 · 맨 위 제목이 있는가 · 합치기 충돌 표시가 없는가(문제가 있으면 그 기획서는 이것만 알림)
- 표의 칸 수가 머리와 같은가(글 안의 `|`를 `\\|`로 쓰지 않으면 칸이 밀림)
- 문서 정보의 정본 ID가 제 것인가(다른 기획서의 것이면 목차 「기획서별 책임 범위」에 함께 적혀 있는가) · 요약 흐름도의 역할과 `↪`가 맞는가
- 문서 끝에 「개정 이력」 접는 상자가 있고 CHANGELOG 주석이 남지 않았는가
- 노출 블록에 읽을 수 없는 줄이나 탭 들여쓰기가 없는가
- 장이 모두 있고 이름과 순서가 맞는가 · 정하지 않은 장이나 두 번 나온 장이 없는가(rules/brief-writing.md 「장 순서」 · 진입 동작과 이탈 동작은 행이 있을 때만)
- 양식의 `{…}`나 날짜 자리(YYYY-MM-DD)가 채워지지 않은 채 남지 않았는가
- 정책 표의 ID가 모양에 맞는가(맞지 않으면 다른 도구가 그 행을 빠뜨림)
- 세부 기능 탭에 역할이 있는가 · 정책 장의 소제목이 탭 이름과 같은가 · 정책 표의 머리가 `ID` … `상태`인가
- 앱 대조의 판정이 정한 말인가 · 같은 정책이 두 줄에 있지 않은가 · 확정 정책과 다르면 드리프트나 버그 번호가 있는가 · 적은 드리프트 번호가 기록에 있는가 · 정책이나 드리프트의 상태가 바뀌었는데 판정이 옛것으로 남지 않았는가
- 노드 ID 표시(`[A1-03 → A1-04]` 등)가 남아 있지 않은가
- 정책 · 진입 · 이탈 ID가 그 파일의 접두어(작성 규칙 「정책 ID」 표)를 쓰고, 정의 표 안에서 겹치지 않는가
- 정의 표의 상태 칸에 확정 · 승인 전 · 미결 · 개발 위임 · 운영 위임 · 「…를 따름」 중 하나가 있고 확정에는 오늘까지의 실제 날짜가 있는가(섞이면 나눠 적음) · 데이터 정의 필드의 상태도 같은 기준으로 봄 · 까닭 없는 「승인 전」은 안내만 함
- 다른 곳에서 가리킨 ID(예: SHOP-P03)가 어느 기획서나 시스템 문서(standards/)엔가 정의되어 있는가(「이전 {ID}」 · 「{ID}에서 옮김」처럼 적은 뺀 ID와 `{저장소}@{커밋} {ID}`로 적은 다른 저장소의 ID는 제외) · 로드맵 항목 · 화면 목록 · 변경 검토 · 드리프트 기록이 가리킨 ID도 봄
- 개정 이력에 뺐다고 적은 ID를 다시 쓰지 않았는가 · git 이력에 있던 ID를 적지 않고 지우지 않았는가(git이 없거나 이력이 잘린 사본이면 건너뜀) · 서로 「따름」만 적어 값이 정해지지 않은 정책이 없는가
- 범위 표에 「하지 않음」 행이 없는가
- 버튼 표기 `[이름]` 바로 뒤의 괄호가 링크로 읽히지 않는가
- 상대 링크 · 그림이 실제 파일을, `#제목`이 있는 제목을 가리키는가
- 목차(brief/README.md)의 「기능별 목차」와 「기획서별 책임 범위」가 기획서를 빠짐없이 바르게 가리키고 번호가 파일 번호와 같은가 · 목차와 화면 및 UI 정의의 링크가 맞는가 · 「정책 ID」 표의 파일이 있는가
- 시스템 문서 · 충돌 표시 · 문서 링크와 표 · 변경 검토와 드리프트의 목록과 카드(doc_checks.py)
- 늘 있어야 하는 파일이 있는가 · project.json의 저장소 칸이 `조직/저장소` 모양인가
- 화면 이름(안내) — 유저가 보는 화면 · 메시지 · 진입과 이탈 표 · 화면 사이 이동 · 여는 곳 · `ready/`의 「영향 화면」에 적은 이름이 화면 목록에 있는가
- 빠뜨리기 쉬운 것(안내) — 본문에 쓴 정책 ID · 행이 없는 정책 표 · 정책을 고치고 남기지 않은 개정 이력 · 일부 플랫폼에만 적용한 항목을 기획서에 반영했는가
- 로드맵(roadmap/README.md)의 목록 · 순서와 항목 파일이 맞는가 · 항목(roadmap/planning · ready · applied)의 문서 상태가 폴더와 같은가 · ready/ 파일이 넘길 기준을 채웠는가(roadmap_index.py)
문제가 하나라도 있으면 끝에서 실패(종료 코드 1)합니다. 「안내」는 알리기만 합니다.
"""
from pathlib import Path
from types import SimpleNamespace
import difflib, re, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brief_md import (BLANK_HINT, EMOJI_HEAD, HISTORY_BLOCK, HISTORY_SUMMARY, LINK_TARGET, bad_ids, blanks, block_problems, brief_file, brief_key, brief_name, cells,  # noqa: E402
                      fences, history_day_problems, is_markcont, is_rule, link_problems, names_in, normalize, policy_rows, policy_table_rows, read, retired_ids, screen_name,
                      screen_names, section_problems, shape_problem, split_out, status_parts, status_problem, strip_history, summary_flow_problems, table_problems, tight, valid_date)
import doc_checks  # noqa: E402  시스템 문서 · 링크 · 목록과 카드 검사
import roadmap_index  # noqa: E402  로드맵 항목 검사

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project  # noqa: E402  project.json

project.utf8_output()

PROJECT = Path(__file__).resolve().parents[2]
RULE = PROJECT / 'rules/brief-writing.md'
SECTIONS_OLD = ['개요', '노출 위치', '진입 동작', '이탈 동작', '목표·의도', '정책', '구현 필수 정보', '흐름', '화면', '앱 대조', '참조 문서']
# 새 순서(전체 구조 → 컴포넌트별 규칙) — 데이터 정의는 데이터가 있는 기획서만. 옮기는 동안 「화면 구성」 장이 있으면 새 순서로 봄
SECTIONS_NEW = ['개요', '목표 및 의도', '노출 위치', '흐름도', '화면 구성', '진입 동작', '이탈 동작', '정책', '데이터 정의', '구현 필수 정보',
                '화면 상세', '앱 대조', '참조 문서']
OPTIONAL = {'데이터 정의'}
# 기획서에 적는 장 이름과 순서(rules/brief-writing.md 「장 순서」)
CHAPTERS = ('개요', '목표 및 의도', '유저가 보는 화면', '메시지', '세부 기능', '데이터 정의', '구현 필수 정보', '앱 대조', '참조 문서', '정책', '알아야 할 사항')
AS_NEEDED = ('메시지', '데이터 정의', '알아야 할 사항')     # 필요할 때만 두는 장
DEF_SECTIONS = {'진입 동작', '이탈 동작', '정책'}
ID = re.compile(r'(?<![A-Za-z0-9_-])([A-Z]{2,6})-(P|IN|OUT)(\d{2})(?![A-Za-z0-9_])')  # 한글은 글자로 보아 `\b`로는 「ABC-P01을」을 놓침
_ID = r'[A-Z]{2,6}-(?:P|IN|OUT)\d{2}'
GONE_BEFORE = re.compile(r'이전\s+(?:ID\s*)?(?:[`(「]*' + _ID + r'[`)」]*\s*[·,]\s*)*[`(「]*$')              # 「이전 ABC-P01 · ABC-P02」
ELSEWHERE = re.compile(r'[\w.-]+@[0-9a-f]{7,40}[`)」]*\s+(?:[`(「]*' + _ID + r'[`)」]*\s*[·,]\s*)*[`(「]*$')                    # 「hub-server@0a1b2c3 API-P03」 — 다른 저장소의 ID
GONE_AFTER = re.compile(r'^[`)」]*\s*(?:(?:에서|을|를|은|는)?\s*(?:옮[김긴겨]|뺌|지움|없앰)(?![가-힣])|→[^|]*옮김)')  # 「ABC-P01에서 옮김」 · 「ABC-P01 → SHOP-P01로 옮김」
VERDICT = re.compile(r'(?<![가-힣])(일치|다름|앱에 없음|확인 불가|기록|정책에 없음|정책 후보|대조 전)(?![가-힣])')
TICKET = re.compile(r'DRIFT-\d{3,4}|(?<![A-Za-z0-9-])[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z]+)*-\d+|#\d+|/issues/\d+')  # 드리프트 · 버그 번호
DRIFT = re.compile(r'(?<![A-Za-z0-9-])DRIFT-\d{3,4}(?!\d)')
NODE_TAG = re.compile(r'`\[[A-Z][A-Z0-9]*(?:-\d+)?[a-z]?(?:\s*[→·,/]\s*[A-Z0-9-]+)*\]`')
# 도구가 읽는 옛 장 이름 → 기획서에 적는 장 이름(문제를 알릴 때 씀)
SHOWN = {'노출 위치': '유저가 보는 화면', '목표·의도': '목표 및 의도'}
SHOWN_BACK = {v: k for k, v in SHOWN.items()}


def prefixes(src):
    """작성 규칙 「정책 ID」 표의 파일 → 접두어(기획서 · 시스템 문서), 없앤 기획서의 접두어, 표의 문제. 파일 칸은 백틱 · 링크 · `brief/` · 확장자가 있어도 없어도 읽음."""
    out, system, gone, bad, inside = {}, {}, {}, [], False
    for line in read(RULE).splitlines():
        if not line.startswith('|'):
            inside = False
            continue
        c = cells(line)
        if c == ['기획서', '파일', '접두어']:
            inside = True
            continue
        if not inside or len(c) != 3 or set(''.join(c)) <= set('-: ') or all(x in ('', '—') for x in c):
            continue
        name = re.sub(r'^\[[^\]]*\]\(([^)]+)\)$', r'\1', c[1].strip('`')).strip('`')
        stem = re.sub(r'\.md$', '', name.split('/')[-1])
        code = c[2].strip('`')
        folder, into = (doc_checks.STANDARDS, system) if 'standards/' in name else (src, out)
        ended = re.match(r'^없앰\s*\(([^()]*)\)$', name)       # 없앤 기획서 — 접두어를 다시 쓰지 않으려고 줄을 남김
        if ended and not valid_date(ended.group(1)):
            bad.append('「정책 ID」 표의 없앤 날짜가 YYYY-MM-DD가 아님: %s(%s)' % (c[1], c[0]))
        elif not ended and not (folder / (stem + '.md')).is_file():
            bad.append('「정책 ID」 표의 파일이 없음: %s — 이름을 바꿨으면 새 이름으로, 없앤 기획서면 파일 칸을 `없앰(YYYY-MM-DD)`으로 고침(접두어를 다시 쓰지 않으려고 줄은 남김)' % c[1])
        elif not re.fullmatch(r'[A-Z]{2,6}', code):
            bad.append('「정책 ID」 표의 접두어는 영문 대문자 2 ~ 6자: %s(%s)' % (c[2] or '빈칸', c[0] if ended else stem))
        elif code in gone or ended and code in [*out.values(), *system.values()]:
            bad.append('「정책 ID」 표의 접두어 %s 없앤 기획서가 쓰던 것이라 다시 쓰지 않음(%s) — 새 접두어를 정함' % (project.josa(code, '은는'), c[0] if not ended else next(k for k, v in [*out.items(), *system.items()] if v == code) if code not in gone else gone[code]))
        elif code in [*out.values(), *system.values()]:
            bad.append('「정책 ID」 표의 접두어가 겹침: %s(%s)' % (code, stem))
        elif ended:
            gone[code] = c[0]
        else:
            into[stem] = code
    return out, system, gone, ['rules/brief-writing.md: ' + b for b in bad]


def shared_specs(src):
    """목차 「기획서별 책임 범위」의 정본 ID → 그 줄의 기획서 칸."""
    index = src / 'README.md'
    owned = doc_checks.rows(doc_checks.parts(read(index)).get('기획서별 책임 범위', [])) if index.is_file() else []
    return {r.get('정본 ID', '').strip('` '): r.get('기획서', '') for r in owned}


def index_problems(src, files):
    """목차(README.md)의 문제."""
    out, seen = [], []
    index = src / 'README.md'
    if index.is_file():
        for line in read(index).splitlines():
            m = re.match(r'^ *(\d+)\. \*\*(.+?)\*\*(.*)$', line)
            link = re.search(r'\]\(([\w-]+)\.md\)', m.group(3)) if m else None
            if not link:
                continue
            stem = link.group(1)
            if stem in seen:
                out.append('README.md: 목차에 %s.md가 두 번 나옴' % stem)
            seen.append(stem)
            num = re.match(r'^(\d{2}(?:-\d+)*)_', stem)
            if num and int(num.group(1).split('-')[-1]) != int(m.group(1)):
                out.append('README.md: 「%s」의 목차 번호 %s 파일 번호 %s의 끝자리와 다름' % (m.group(2), project.josa(m.group(1), '이가'), num.group(1)))
        owned = doc_checks.rows(doc_checks.parts(read(index)).get('기획서별 책임 범위', []))
        owners, specs = str(owned), {'spec-' + brief_key(p.stem) for p in files}
        for r in owned:
            for lost in re.findall(r'spec-[a-z0-9-]+', r.get('정본 ID', '') + ' ' + r.get('부모 정본', '')):
                if lost not in specs:
                    out.append('README.md: 「기획서별 책임 범위」에 적은 %s에 맞는 기획서가 없음' % lost)
        for p in files:
            if p.stem not in seen:
                out.append('README.md: 「기능별 목차」에 %s.md가 없음' % p.stem)
        for p in [*files, *(doc_checks.standard_docs() if files else [])]:
            if p.name not in owners and not any(r.get('정본 ID', '').strip('` ') == 'spec-' + brief_key(p.stem) for r in owned):
                out.append('README.md: 「기획서별 책임 범위」에 %s 줄이 없음' % p.name)
    return ['brief/' + o for o in dict.fromkeys(out)]


def split_sections(text):
    """`## 제목` → 그 아래 줄. 코드 블록 안의 `## `는 제목이 아님."""
    secs, cur = {}, None
    order, fence = [], ''
    for line in text.splitlines():
        tick = re.match(r'^(`{3,})\s*(\S*)', line)
        if tick and not fence:
            fence = tick.group(1)
        elif tick and len(tick.group(1)) >= len(fence) and not tick.group(2):
            fence = ''
        m = None if fence else re.match(r'^## (.+)$', line)
        if m:
            cur = m.group(1).strip()
            order.append(cur)
            secs[cur] = []
        elif cur:
            secs[cur].append(line)
    return order, secs


def chapter_problems(raw, order):
    """장 이름 · 빠진 장 · 순서. order: 도구가 읽은 장 이름(규칙 원문을 탭 안에 둔 기획서는 정책 장이 여기에만 나옴)."""
    names = [EMOJI_HEAD.sub(r'\1 ', '## ' + n)[3:].strip() for n in split_sections(fences(strip_history(raw)))[0]]
    out, good, typo = [], [n for n in names if n in CHAPTERS], {}
    old = {'진입 동작', '이탈 동작', '화면 구성', '화면 상세'}     # 옛 모양 기획서의 장
    for n in names:
        if n not in CHAPTERS and n not in old:
            near = next((c for c in CHAPTERS if re.sub(r'\W', '', c) == re.sub(r'\W', '', n)), '') or ''.join(difflib.get_close_matches(n, [c for c in CHAPTERS if c not in names], 1, 0.6))
            typo[near] = n
            out.append('장 이름이 규칙과 다름: 「%s」 — %s' % (n, '맞는 이름은 「%s」' % near if near else '전체 기획서에 들어가지 않음 · 장 이름은 작성 규칙 「장 순서」에서 고르고, 참고할 내용은 「알아야 할 사항」에 둠'))
    out += ['장이 두 번 나옴: ' + n for n in dict.fromkeys(names) if names.count(n) > 1]
    have = {*names, *order, *typo}
    lost = [c for c in CHAPTERS if c not in have and c not in AS_NEEDED and SHOWN_BACK.get(c, c) not in have]
    if lost:
        out.append('없는 장: ' + ' · '.join(lost))
    good = list(dict.fromkeys(good))
    if good != [c for c in CHAPTERS if c in good]:
        out.append('장 순서가 다름: %s — 맞는 순서는 %s' % (' → '.join(good), ' → '.join(c for c in CHAPTERS if c in good)))
    return out


def data_problems(lines):
    """데이터 정의의 필드마다 상태 칸이 정한 말인가. lines: 카드마다 표로 되돌린 장."""
    out, card, head = [], '', None
    for ln in lines:
        name = re.match(r'^\*\*(.+)\*\*$', ln)
        if name:
            card, head = name.group(1), None
        if not ln.startswith('|'):
            continue
        cs = cells(ln)
        if head is None:
            head = cs
            if head[0] == '필드' and head[-1] != '상태':
                out.append('데이터 정의 「%s」: 칸은 `필드 | 형식 | 필수 | 설명 | 상태`로 씀 — 마지막 칸이 「%s」' % (card, head[-1]))
        elif head[0] == '필드' and head[-1] == '상태' and not is_rule(cs) and len(cs) == len(head) and status_problem(cs[-1]):
            out.append('데이터 정의 「%s」의 %s: %s' % (card, cs[0], status_problem(cs[-1])))
    return out


def gone_ids(known, docs, planned):
    """git 이력에서 지운 정책 행 가운데 지금은 정의가 없고, 개정 이력이나 change-log에도 지웠다고 적지 않은 ID → [ID].
    git이 없거나 이력이 없으면 []. 없앤 기획서의 ID는 뺌."""
    row = r'^\|[[:space:]]*[A-Z]{2,6}-(P|IN|OUT)[0-9]{2}[[:space:]]*\|'
    diff = ''.join(roadmap_index.git(PROJECT, *cmd, '-p', '--unified=0', '--no-color', '--no-ext-diff', '-G', row, '--', 'brief', 'standards') or ''
                   for cmd in (('log', '--format='), ('diff', 'HEAD')))
    gone = set(re.findall(r'^-\|\s*([A-Z]{2,6}-(?:P|IN|OUT)\d{2})\s*\|', diff, re.M)) - known.ids - set(known.retired) - planned
    log = PROJECT / 'change-log.md'
    notes = [ln for t in [m.group(0) for d in docs for m in HISTORY_BLOCK.finditer(fences(read(d)))] + [read(log) if log.is_file() else '']
             for ln in t.split('\n') if re.search('뺌|뺐|지움|지웠|없앰|없앴|삭제|옮|합침|합쳤|나눔|나눴|→', ln)]
    noted = set(re.findall(r'(?<![A-Za-z0-9-])[A-Z]{2,6}-(?:P|IN|OUT)\d{2}(?!\d)', '\n'.join(notes)))
    return sorted(i for i in gone - noted if i.split('-')[0] in known.active)


def front(raw):
    """맨 위 문서 정보의 `이름: 값`."""
    if not is_markcont(raw):
        return {}
    pairs = (ln.partition(':') for ln in raw.replace('\r\n', '\n').split('\n---', 1)[0].split('\n')[1:])
    return {k.strip(): v.strip() for k, sep, v in pairs if sep}


def undefined_ids(text, defined_all, known):
    """가리킨 ID 가운데 정의되지 않은 것. `ISBN-P13`처럼 정책 ID가 아닌 말은 백틱으로 감싸면 뺌(아는 접두어는 백틱 안도 봄).
    「이전 {ID}」 · 「{ID}에서 옮김」처럼 지금은 없다고 밝힌 ID와, `{저장소}@{커밋} {ID}`로 적은 다른 저장소의 ID도 뺌."""
    out = []
    for line in re.sub(r'\]' + LINK_TARGET + r'|<?\bhttps?://[^\s|)>]+', lambda m: ' ' * len(m.group(0)), text).splitlines():    # 주소 안의 글은 정책 ID가 아님
        quoted = [m.span() for m in re.finditer(r'`[^`]*`', line)]
        for m in ID.finditer(line):
            if m.group(0) in defined_all or ELSEWHERE.search(line[:m.start()]) or GONE_BEFORE.search(line[:m.start()]) or GONE_AFTER.search(line[m.end():]):
                continue
            if m.group(1) in known:
                out.append('정의되지 않은 ID를 가리킴: %s(지금은 없는 ID를 일부러 적은 것이면 「이전 %s」로 씀)' % (m.group(0), m.group(0)))
            elif not any(a < m.start() < b for a, b in quoted):
                out.append('정의되지 않은 ID를 가리킴: %s(정책 ID가 아닌 말이면 백틱으로 감쌈)' % m.group(0))
    return out


def samples_out(text):
    """예시 코드 블록(요약 흐름도 말고)을 뺀 글."""
    return re.sub(r'^(`{3,})(?!요약흐름)[^\n]*\n.*?^\1`*[ \t]*$', '', text, flags=re.S | re.M)


def chapter(raw, name):
    """기획서 원문에서 `## … {이름}` 장의 줄."""
    m = re.search(r'^## [^\n]*' + name + r'[ \t]*\n(.*?)(?=^## |\Z)', fences(raw), re.S | re.M)
    return m.group(1).split('\n') if m else []


def tree_lines(raw, name):
    """그 장의 노출 블록에 적은 줄 → [(들여 쓴 횟수, 글)]."""
    out = []
    for block in re.findall(r'^```노출[^\n]*\n(.*?)^```', '\n'.join(chapter(raw, name)), re.S | re.M):
        steps = []
        for ln in block.split('\n'):
            item = re.match(r'^(\s*)- (.+)$', ln)
            if item:
                steps = [s for s in steps if s < len(item.group(1))]
                out.append((len(steps), item.group(2).strip()))
                steps.append(len(item.group(1)))
    return out


KIND_END = re.compile(r'(?:화면|탭|창|섹션|바텀시트|팝업|메뉴|토스트|웹뷰|메시지|명령어|목록|상세)$')
SOME_PLACE = re.compile(r'^(?:들어온|들어오기|이전|직전|열려|열었던|열린|원래|보던|있던|머물던|같은|그|해당|바로|앞|뒤|모든|어느|각|여러|아무|다른|앱 안|앱의|우리)(?:\s|$)')     # 어느 화면인지 정해 두지 않은 말
ANY_PLACE = re.compile(SOME_PLACE.pattern + r'|\s(?:모든|어느|아무) |^(?:디바이스|휴대폰|컴퓨터|브라우저|바탕)(?:\s|$)|(?:종료|닫힘|닫음|그대로|돌아감|나감|머무름|확인|경우|때)$')
WHEN = re.compile(r'^.*(?:면|때|경우|뒤|후|동안)(?:에는|에|,)?\s+(?=\S)')                                 # 「쓰던 글이 있으면 나가기 확인 팝업」의 앞쪽


def no_name(n):
    """화면 이름이 아니라 빈칸이거나, 아직 정하지 않았거나, 어느 화면인지 정해 두지 않은 말."""
    return not n.strip('— -') or n in ('미결', '없음') or bool(SOME_PLACE.search(n))


def looks_lost(n, names):
    """글일 수도 있는 칸의 말 — 화면 이름처럼 끝나거나 목록의 이름과 거의 같은데 목록에 없으면 (이름, 비슷한 이름), 아니면 None."""
    n = n if n in names else screen_name(WHEN.sub('', n), names)
    if n in names or no_name(n) or ANY_PLACE.search(n):
        return None
    near = close_names(n, names)
    return (n, near) if near or (KIND_END.search(n) and len(n) <= 20) else None


def close_names(n, names):
    return sorted([x for x in names if tight(x).startswith(n + '(')] or difflib.get_close_matches(n, names, 1, 0.8))


def told(lost):
    """[(이름, 비슷한 이름)] → 알릴 글."""
    return ' · '.join(n + ('(목록에는 %s)' % ' · '.join('「%s」' % x for x in near) if near else '') for n, near in lost)


def unlisted(raw, names):
    """기획서에 적은 화면 이름 가운데 화면 목록에 없는 것 → [(이름, 목록의 비슷한 이름)].
    노출 블록과 메시지 표의 이름은 모두 보고, 진입 · 이탈 표의 칸은 글일 수 있어 화면 이름처럼 끝나거나 목록의 이름과 거의 같은 것만 봄."""
    found = [n for _, ln in tree_lines(raw, '유저가 보는 화면') if '웹뷰 랜딩' not in ln for n in names_in(ln, names)]
    found += [n for r in doc_checks.rows(chapter(raw, '메시지')) for n in names_in(r.get('메시지', ''), names)]
    maybe = [n for head, cs in policy_table_rows('\n'.join(chapter(raw, '정책'))) for h, c in zip(head, cs) if h in ('들어오는 곳', '들어온 곳', '도착')
             for n in names_in(c, names, r' · | / |, ')]
    out = {n: close_names(n, names) for n in found if n not in names and not no_name(n)}
    for n in maybe:
        hit = looks_lost(n, names)
        if hit:
            out.setdefault(*hit)
    return list(out.items())


def place_names(names):
    """화면 목록 문서가 스스로 적은 「여는 곳」 · 개요의 「시작 화면」 · 「앱 종료 · 나가기」 가운데 목록에 없는 화면 이름 → [(이름, 비슷한 이름)]."""
    text = doc_checks.no_code(strip_history(read(PROJECT / 'brief/00-1_screen-ui.md')))
    said = re.findall(r'^여는 곳:[ \t]*(.+)$', text, re.M)
    said += [r.get(k, '') for lines in doc_checks.parts(text).values() for r in doc_checks.rows(lines) for k in ('시작 화면', '있는 곳', '도착')]
    hits = [looks_lost(screen_name(x, names), names) for s in said for x in split_out(s, r' · | / |, |→')]
    return list({h[0]: h for h in hits if h}.values())


def item_names(item, names):
    """로드맵 항목의 「영향 화면」 가운데 목록에 없는 이름. 새로 만드는 화면은 이름 뒤에 「(새 화면)」을 붙여 둠."""
    parts = [x for x in split_out(item['summary'].get('영향 화면', ''), r' · | / |, ') if '(새 화면' not in x]
    return [(n, close_names(n, names)) for n in dict.fromkeys(screen_name(x, names) for x in parts) if n not in names and not no_name(n)]


BODY = ('개요', '목표 및 의도', '유저가 보는 화면', '메시지', '세부 기능', '데이터 정의', '구현 필수 정보')


def body_ids(raw, prefixes):
    """정책 ID를 쓰지 않는 본문 장에 적은 ID → [(ID, 장)]."""
    return list({m.group(0): (m.group(0), name) for name in BODY for m in ID.finditer('\n'.join(chapter(raw, name))) if m.group(1) in prefixes}.values())


def empty_tables(raw):
    """「정책」 장에서 행이 하나도 없는 표가 놓인 굵은 줄."""
    out, title, table = [], '', []
    for ln in chapter(raw, '정책') + ['']:
        if ln.startswith('|'):
            table.append(cells(ln))
            continue
        if table and all(set(''.join(r)) <= set('-: —') for r in table[1:]):
            out.append(title or '제목 없는 표')
        table = []
        title = ln.strip('*# ') if ln.startswith(('**', '#')) else title
    return out


def quiet_edits(docs):
    """커밋하지 않은 수정 가운데 정책 행을 고쳤는데 「개정 이력」은 그대로인 문서. git이 없으면 []."""
    out = []
    changed = (roadmap_index.git(PROJECT, '-c', 'core.quotepath=off', 'diff', '--name-only', '--relative', 'HEAD', '--', 'brief', 'standards') or '').split('\n')
    for p in docs:
        rel = p.relative_to(PROJECT).as_posix()
        old = roadmap_index.git(PROJECT, 'show', 'HEAD:./' + rel) if rel in changed else None
        if old is None:
            continue
        old, new = fences(old), fences(read(p))
        box = [[m.group(0).strip() for m in HISTORY_BLOCK.finditer(t)] for t in (old, new)]
        if box[0] == box[1] and policy_table_rows(old) != policy_table_rows(new):
            out.append(rel)
    return out


BACKSTAGE = {'백엔드', '서버', '디자인', '운영', 'QA', '기획', '인프라'}     # 적용해도 유저에게 바로 열리지 않는 영역
ONLY_HERE = re.compile(r'\(지금은 [^()\n]*적용[^()\n]*\)')


def partly_open(items, files):
    """일부 플랫폼에만 적용한 `ready/` 항목인데, 원래 기획서에 「(지금은 …에만 적용)」이 없는 것."""
    out = []
    for it in items:
        done, rest = ([r['area'] for r in it['requests'] if (r['status'] == '적용') == want and not roadmap_index.areas(r['area']) <= BACKSTAGE] for want in (True, False))
        if it['folder'] != 'ready' or not done or not rest:
            continue
        home = [p for p in files if p.name in it['meta'].get('원래 기획서', '')] or files
        if not any(ONLY_HERE.search(normalize(read(p))) for p in home if not shape_problem(read(p))):
            out.append('roadmap/ready/%s.md: %s에만 적용했는데 원래 기획서에 「(지금은 %s에만 적용)」이 없음 — 처음 열린 때 정책을 기획서에 반영하고 그 말을 붙임' % (it['stem'], ' · '.join(done), ' · '.join(done)))
    return out


def moved_only(names):
    """화면 목록의 「화면 사이 이동」에는 있는데 화면 장에는 없는 이름."""
    path = PROJECT / 'brief/00-1_screen-ui.md'
    found = [n for _, ln in tree_lines(read(path), '화면 사이 이동') for n in names_in(ln, names) if not ANY_PLACE.search(n) and '웹뷰 랜딩' not in ln]
    return [n for n in dict.fromkeys(found) if n not in names]


def tab_problems(raw):
    """세부 기능 탭의 역할 · 정책 장 소제목과 탭 이름 · 정책 표의 머리."""
    out = []
    tabs = [ln[3:].strip() for ln in chapter(raw, '세부 기능') if ln.startswith('== ')]
    out += ['세부 기능 탭에 역할이 없음: %s — `== (유저) 이름`처럼 운영 · 유저 · 시스템 가운데 하나를 앞에 씀' % t for t in tabs
            if not re.match(r'\((운영|유저|시스템)\)\s*\S', t)]
    head = None
    for ln in chapter(raw, '정책'):
        if ln.startswith('### ') and tabs and ln[4:].strip() not in tabs:
            out.append('정책 장의 소제목이 세부 기능 탭 이름과 다름: %s(탭: %s)' % (ln[4:].strip(), ' · '.join(tabs)))
        if not ln.startswith('|'):
            head = None
        elif head is None:
            head = cells(ln)
        elif ID.fullmatch(cells(ln)[0]) and (head[0] != 'ID' or head[-1] != '상태'):
            out.append('정책 표의 머리는 첫 칸이 `ID`, 마지막 칸이 `상태`여야 함 — 지금 %s' % ' · '.join(h or '빈칸' for h in head))
    return out


def compare_problems(lines, status, solved=()):
    """앱 대조 표의 판정 — 정한 말인가, 같은 정책이 두 번 나오지 않는가, 확정 정책과 다르면 번호가 있는가, 정책을 확정하거나 드리프트를 해결한 뒤 옛 판정이 남지 않았는가.
    status: 정책 ID → 상태 칸 · solved: 「해결」한 드리프트."""
    out, head, seen = [], None, []
    for ln in lines:
        if not ln.startswith('|'):
            head, seen = None, []
            continue
        c = cells(ln)
        if head is None:
            head = c
            continue
        ids = [m.group(0) for m in ID.finditer(c[0])]
        if not ID.sub('', c[0]).strip(' ·,`'):                  # 「ABC-P01(iOS)」처럼 나눠 적은 줄은 뺌
            out += ['앱 대조: %s 두 줄에 있음 — 한 줄로 모음(플랫폼마다 다르면 판정 칸에 `일치(Android) · 다름(iOS)`처럼 나눠 적음)' % project.josa(i, '이가') for i in ids if i in seen]
            seen += ids
        if '판정' not in head or len(c) != len(head) or set(''.join(c)) <= set('-: —'):
            continue
        word = c[head.index('판정')]
        found = {m.group(1) for m in VERDICT.finditer(word)}
        if not found:
            out.append('앱 대조: %s의 판정이 정한 말이 아님(%s) — 일치 · 다름 · 다름(승인 전) · 앱에 없음 · 확인 불가(서버) · 기록(미결) · 정책에 없음(정책 후보) · 대조 전' % (c[0], word or '빈칸'))
            continue
        states = [{s for s, _ in status_parts(status.get(m.group(0), ''))} for m in ID.finditer(c[0])]
        settled = ['확정' in s and not s & {'승인 전', '미결'} for s in states]
        drifts = DRIFT.findall(ln)
        if settled and all(settled) and ('기록' in found or re.search('승인 전|미결', word)):
            out.append('앱 대조: %s 확정 정책인데 판정이 「%s」 — 정책을 확정하기 전의 판정이면 「일치」나 「다름」(번호와 함께)으로 고침' % (project.josa(c[0], '은는'), word))
        elif found & {'다름', '앱에 없음'} and drifts and set(drifts) <= set(solved) and len(TICKET.findall(ln)) == len(drifts):
            out.append('앱 대조: %s의 판정이 「%s」인데 %s 「해결」 — 판정을 「일치」로 고침(아직 다르면 드리프트의 상태를 고침)' % (c[0], word, project.josa(' · '.join(drifts), '은는')))
        elif found & {'다름', '앱에 없음'} and not re.search('승인 전|미결', word) and not TICKET.search(ln):
            if any(settled):
                out.append('앱 대조: %s 확정 정책인데 「%s」에 번호가 없음 — 드리프트(`DRIFT-NNN`)나 버그 번호를 함께 적음' % (project.josa(c[0], '은는'), word))
    return out


def missing_drifts(text, drifts):
    return ['스펙 드리프트 기록에 없는 번호를 가리킴: ' + n for n in dict.fromkeys(DRIFT.findall(text)) if n not in drifts]


def circles(status):
    """「{ID}를 따름」만 적은 정책이 서로를 가리켜 값이 정해지지 않은 고리."""
    follow = {i: [m.group(0) for m in ID.finditer(cell)] for i, cell in status.items() if {s for s, _ in status_parts(cell)} == {'따름'}}
    out = set()
    for start in follow:
        path, at = [start], start
        while len(follow.get(at, [])) == 1:
            at = follow[at][0]
            if at in path:
                ring = path[path.index(at):]
                low = ring.index(min(ring))
                out.add(' → '.join(ring[low:] + ring[:low] + [min(ring)]))
                break
            path.append(at)
    return ['서로 따르기만 하여 정한 값이 없음: %s — 한쪽에 값을 정함' % r for r in sorted(out)]


def check(path, prefix, known):
    """기획서 하나의 문제와 정의한 ID. known: 저장소 전체에서 모은 것(ids · prefixes · specs · status · drifts · retired)."""
    raw = read(path)
    if shape_problem(raw):
        return [shape_problem(raw)], []
    text = normalize(raw)
    problems = table_problems(raw) + block_problems(raw) + summary_flow_problems(raw) + tab_problems(raw)
    info = front(raw)
    if info:
        spec = re.match(r'`?([^\s`(]*)', info.get('정본 ID', '')).group(1)
        if spec in known.specs and spec != 'spec-' + brief_key(path.stem) and path.name not in known.shared.get(spec, ''):
            problems.append('문서 정보의 정본 ID가 다른 기획서의 것임(%s) — 복사한 뒤 고치지 않은 것이면 `spec-%s`로 고침 · 한 책임을 나눠 맡은 것이면 목차 「기획서별 책임 범위」의 %s 줄에 %s도 적음' % (spec, brief_key(path.stem), spec, path.name))
        elif spec not in known.specs:
            problems.append('문서 정보의 정본 ID가 `spec-%s`가 아님(%s)' % (brief_key(path.stem), spec or '없음'))
    if HISTORY_SUMMARY not in raw:  # 맨 위 CHANGELOG 주석 대신 문서 끝 「개정 이력」 접는 상자
        problems.append('문서 끝에 「개정 이력」 상자가 없음')
    problems += history_day_problems(raw)
    if re.search(r'^<!-- CHANGELOG', raw, re.M):
        problems.append('CHANGELOG 주석이 남음 — 문서 끝 「개정 이력」 상자로 옮김')
    order, secs = split_sections(text)
    if is_markcont(raw):
        problems += chapter_problems(raw, order)
    else:  # 문서 정보를 `---` 사이에 두지 않은 옛 모양 기획서
        SECTIONS = SECTIONS_NEW if '화면 구성' in order or '세부 기능' in order else SECTIONS_OLD
        optional = set(OPTIONAL)
        if '세부 기능' in order:
            SECTIONS = ['세부 기능' if s == '흐름도' else s for s in SECTIONS]
            optional |= {'진입 동작', '이탈 동작', '화면 구성', '화면 상세'}
        missing = [s for s in SECTIONS if s not in order and s not in optional]
        if missing:
            problems.append('없는 장: ' + ' · '.join(SHOWN.get(s, s) for s in missing))
        seen = [s for s in order if s in SECTIONS]
        if seen != [s for s in SECTIONS if s in seen]:
            problems.append('장 순서가 다름: ' + ' → '.join(SHOWN.get(s, s) for s in seen))
    problems += data_problems(secs.get('데이터 정의', []))
    for m in NODE_TAG.finditer(text):
        problems.append('노드 ID 표시가 남음: ' + m.group(0))
    defined = []
    for name in DEF_SECTIONS:
        for line in secs.get(name, []):
            if not line.startswith('|'):
                continue
            c = cells(line)
            m = ID.fullmatch(c[0]) if c else None
            if not m:
                continue
            defined.append(c[0])
            if m.group(1) != prefix:
                problems.append('%s: 접두어가 %s 아님' % (c[0], project.josa(prefix, '이가')))
            if status_problem(c[-1]):
                problems.append('%s: %s' % (c[0], status_problem(c[-1])))
    for pid in bad_ids(raw):
        problems.append('ID 모양이 아님: %s(`%s-P01`처럼 접두어 · 종류(P · IN · OUT) · 두 자리 번호)' % (pid, prefix))
    left = blanks(raw)
    if left:
        problems.append('채우지 않은 칸이 남음: ' + ' · '.join(left[:5]) + (' 밖에 %d개' % (len(left) - 5) if len(left) > 5 else '') + BLANK_HINT)
    dup = sorted({i for i in defined if defined.count(i) > 1})
    if dup:
        problems.append('정의가 겹치는 ID: ' + ' · '.join(dup))
    for pid in sorted(set(known.retired) & set(defined)):
        problems.append('지운 번호를 다시 씀: %s — 개정 이력에 「%s」으로 적혀 있음 · 새 번호를 붙임(되살렸거나 지운 것이 아니면 그 줄을 고침)' % (pid, known.retired[pid]))
    problems += compare_problems(secs.get('앱 대조', []), known.status, known.solved) + missing_drifts(text, known.drifts)
    for line in secs.get('개요', []):
        if line.startswith('|') and cells(line)[0] == '하지 않음':
            problems.append('범위 표에 「하지 않음」 행이 있음')
    body = samples_out(re.sub(r'<!--.*?-->', '', text, flags=re.S))
    problems += undefined_ids(body, known.ids, known.prefixes)
    for m in re.finditer(r'(?<!!)\[[^\]\n]+\]\(([^)\n]*)\)', body):  # 버튼 표기 뒤 괄호가 링크로 읽히는 곳
        target = m.group(1)
        if not (target.startswith(('http://', 'https://', '#', 'mailto:', './', '../', '<')) or re.search(r'\.(md|png|jpe?g|svg|gif|json|html)\b', target)):
            problems.append('버튼 표기 뒤 괄호가 링크로 읽힘(한 칸 띄움): ' + m.group(0)[:40])
    problems += link_problems(path, text)
    if is_markcont(raw):  # markcont 방식 기획서 · 흐름도는 @자료 · @보기
        problems += section_problems(path)
    return sorted(set(problems)), defined


def main():
    args = sys.argv[1:]
    src = PROJECT / 'brief'
    if args[:1] == ['--src'] and len(args) > 1:
        src = (PROJECT / args[1]).resolve()
        args = args[2:]
    if any(a.startswith('-') for a in args):
        raise SystemExit(__doc__.split('\n')[0])
    pre, system, ended, table_bad = prefixes(src)
    files = sorted(p for p in src.glob('*.md') if brief_key(p.stem) not in ('README', 'overview', 'screen-ui'))  # overview는 생성물(전체 기획서)
    known = SimpleNamespace(ids=set(), active={*pre.values(), *system.values()}, prefixes={*pre.values(), *system.values(), *ended}, specs={'spec-' + brief_key(p.stem) for p in files},
                            shared=shared_specs(src), status={}, retired={}, drifts=doc_checks.ledger_numbers('roadmap/spec-drift-log.md', 'DRIFT'), solved=doc_checks.solved_drifts())
    for p in doc_checks.standard_docs():
        known.status.update((i, s) for i, s in policy_rows(read(p)) if ID.fullmatch(i))
        known.retired.update(retired_ids(read(p)))
    unread = set()  # 모양이 깨져 읽지 못한 기획서의 접두어 — 이 ID를 가리킨 다른 기획서까지 틀렸다고 하지 않음
    for p in files:  # 1회차: 모든 정의 ID 모으기
        raw = read(p)
        if shape_problem(raw):
            unread.add(pre.get(p.stem))
            continue
        known.retired.update(retired_ids(raw))
        _, secs = split_sections(normalize(raw))
        for name in DEF_SECTIONS:
            for line in secs.get(name, []):
                if line.startswith('|') and ID.fullmatch(cells(line)[0] or ''):
                    known.status[cells(line)[0]] = cells(line)[-1]
    known.ids = set(known.status)

    def readable(problem):  # 읽지 못한 기획서의 ID를 가리킨 것까지 틀렸다고 하지 않음
        m = ID.search(problem) if '정의되지 않은 ID' in problem else None
        return not (m and m.group(1) in unread)
    keys = [brief_file(src, brief_name(a)).stem for a in args] or [p.stem for p in files]
    bad = 0
    for key in keys:
        path = src / (key + '.md')
        if not path.is_file():
            print('%s: 그런 기획서가 없음 — %s의 파일 이름을 씀(예: `01_notice`)' % (key, project.shown(src)))
            bad += 1
            continue
        if key not in pre:
            print('%s: 작성 규칙 「정책 ID」 표에 접두어가 없음' % key)
            bad += 1
            continue
        problems, defined = check(path, pre[key], known)
        problems = [p for p in problems if readable(p)]
        print('%-16s 정의 ID %3d · 문제 %d' % (key, len(defined), len(problems)))
        for p in problems:
            print('   - ' + p)
        bad += bool(problems)
    print('검사한 기획서 %d개 · 문제 있는 기획서 %d개' % (len(keys), bad))
    if src == PROJECT / 'brief' and not args:  # 기획서 전부를 볼 때만 목차와 로드맵 항목도 봄
        shared = project.missing_problems() + project.part_problems() + project.repo_problems() + table_bad + index_problems(src, files)
        for p in shared:
            print('   - ' + p)
        print('파일 · 설정 · 목차 · 정책 ID 표 문제 %d개' % len(shared))
        docs = []
        for p in doc_checks.standard_docs():
            docs += ['standards/%s: %s' % (p.name, x) for x in doc_checks.standard_problems(p, system.get(p.stem, ''))
                     + undefined_ids(doc_checks.no_code(doc_checks.strip_history(read(p))), known.ids, known.prefixes)]
        docs += doc_checks.doc_problems() + doc_checks.record_problems() + circles(known.status)
        items = roadmap_index.read_items(PROJECT)
        planned = {i for it in items for i, _ in policy_rows(it['text'])}  # 로드맵 항목이 스스로 정한 ID
        waiting = {i for it in items if it['folder'] != 'applied' for i, _ in policy_rows(it['text'])}
        gone = {}
        for pid in [] if unread else gone_ids(known, files + doc_checks.standard_docs(), waiting):
            home = next(where % k for where, table in (('brief/%s.md', pre), ('standards/%s.md', system)) for k, v in table.items() if v == pid.split('-')[0])
            gone.setdefault(home, []).append(pid)
        docs += ['%s: 지운 정책 번호가 개정 이력에 없음(%s) — 「%s 뺌 — 까닭」이나 「%s → 새 번호」로 적음(같은 번호를 다시 쓰지 않으려고 둠)' % (home, ' · '.join(ids), ids[0], ids[0])
                 for home, ids in gone.items()]
        notes = []
        for where, text, hard in doc_checks.references():
            (docs if hard else notes).extend('%s: %s' % (where, x) for x in dict.fromkeys(
                undefined_ids(text, known.ids | planned, known.prefixes) + missing_drifts(text, known.drifts)))
        docs = [p for p in docs if readable(p)]
        for p in docs:
            print('   - ' + p)
        print('시스템 문서 · 링크 · 표 · 목록과 카드 문제 %d개' % len(docs))
        bad += bool(shared) + bool(docs)
        for p in filter(readable, notes):
            print('안내  %s(기획 중인 항목에서 새로 만들 ID면 그대로 둠)' % p)
        bare = sorted(i for i, s in known.status.items() if any(w == '승인 전' and not why for w, why in status_parts(s)))
        if bare:
            print('안내  까닭을 적지 않은 「승인 전」 — %s · `승인 전(구현 관찰)`처럼 적음' % (' · '.join(bare[:8]) + (' 외 %d개' % (len(bare) - 8) if len(bare) > 8 else '')))
        names = screen_names(src / '00-1_screen-ui.md')
        if names == set() and files:
            print('안내  00-1_screen-ui.md에 화면이 하나도 없음 — 기획서에 적은 화면(메시지 포함)을 화면 목록에 올림')
        for p in files if names else []:
            lost = unlisted(read(p), names)
            if lost:
                print('안내  %s: 화면 및 UI 정의(00-1_screen-ui.md)에 없는 화면 이름 — %s · 디바이스 설정처럼 우리 화면이 아니면 그대로 둠' % (p.name, told(lost)))
        lost = place_names(names) if names else []
        if lost:
            print('안내  00-1_screen-ui.md: 「여는 곳」 · 「시작 화면」 · 「앱 종료 · 나가기」에 적었는데 화면 장에 없는 이름 — %s · 우리 화면이 아니면 그대로 둠' % told(lost))
        for it in items if names else []:
            lost = item_names(it, names) if it['folder'] == 'ready' else []
            if lost:
                print('안내  roadmap/ready/%s.md: 「영향 화면」에 화면 목록에 없는 이름 — %s · 새로 만드는 화면이면 이름 뒤에 「(새 화면)」을 붙임' % (it['stem'], told(lost)))
        only = moved_only(names) if names else []
        if only:
            print('안내  00-1_screen-ui.md: 「화면 사이 이동」에는 있는데 화면 장에 없는 이름 — %s · 지우거나 이름을 바꾼 화면이면 이동에서도 고침' % ' · '.join(only))
        deep = [p.name for p in files if any(d > 3 for d, _ in tree_lines(read(p), '유저가 보는 화면'))]
        if deep:
            print('안내  「유저가 보는 화면」의 노출 블록을 세 번 넘게 들여 씀 — %s · 깊은 화면은 새 블록으로 나눔' % ' · '.join(deep))
        for p in files:
            said = body_ids(read(p), known.prefixes)
            if said:
                print('안내  %s: 본문에 정책 ID를 적음 — %s · 본문은 ID 없이 풀어 쓰고, 다른 기획서는 이름으로 가리킴(ID는 「정책」 · 「앱 대조」 장에만)' % (p.name, ' · '.join('%s(%s)' % x for x in said[:5]) + (' 외 %d개' % (len(said) - 5) if len(said) > 5 else '')))
            if empty_tables(read(p)):
                print('안내  %s: 「정책」 장에 행이 없는 표가 있음 — %s · 행이 없으면 표와 굵은 줄을 지움' % (p.name, ' · '.join(empty_tables(read(p)))))
        for rel in quiet_edits(files + doc_checks.standard_docs()):
            print('안내  %s: 정책 행을 고쳤는데 「개정 이력」에 새 줄이 없음 — 바뀐 것을 한 줄로 더함' % rel)
        log = read(PROJECT / 'change-log.md') if (PROJECT / 'change-log.md').is_file() else ''
        for code, label in ended.items():
            if label not in log and code + '-' not in log:
                print('안내  없앤 기획서 「%s」(%s)이 change-log.md에 없음 — 왜 없앴는지와 옮긴 정책의 새 번호를 적음' % (label, code))
        for p in partly_open(items, files):
            print('안내  ' + p)
        partly = any(0 < sum(r['status'] == '적용' for r in it['requests']) < len(it['requests']) for it in items if it['folder'] == 'ready')
        old = [p.name for p in files if ONLY_HERE.search(normalize(read(p)))] if project.uses('로드맵') and not partly and not unread else []
        if old:
            print('안내  「(지금은 …에만 적용)」이 남아 있는데 나눠 적용하는 로드맵 항목이 없음 — %s · 모두 열렸으면 그 말을 지움(일부만 되돌린 것이면 그대로 둠)' % ' · '.join(old))
        for p in doc_checks.loose_notes(known.status) + doc_checks.part_notes(files):
            print('안내  ' + p)
        empty = [k for k in ('name', 'service_name') if not project.value(k)]
        if files and empty:
            print('안내  project.json의 %s이(가) 비어 있어 생성물에 이름이 들어가지 않음' % ' · '.join(empty))
        if project.uses('로드맵'):
            roadmap = roadmap_index.problems(PROJECT)
            for p in roadmap:
                print('   - ' + p)
            print('로드맵 항목 문제 %d개' % len(roadmap))
            bad += bool(roadmap)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
