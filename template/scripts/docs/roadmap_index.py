"""사용: python3 scripts/docs/roadmap_index.py [--check] [--no-check]
- 생성물 세 개를 씁니다(--check면 쓰지 않고 최신인지만 봄).
    roadmap/planning/README.md   기획 중 목록
    roadmap/ready/README.md      PM의 입구 — 넘길 수 있는 항목과 요청 상태
    roadmap/ready/index.json     PM 자동화가 읽는 목록 — id · title · summary · areas · screens · requests · path
- 순서는 손으로 쓰는 로드맵(roadmap/README.md)의 「어떤 것부터 할까」 표에서 읽습니다.
- 로드맵과 항목 파일을 검사합니다(규칙: rules/roadmap-workflow.md).
    로드맵: 번호가 차례대로인가 · 순서를 정한 항목에 이유가 있는가 · 상태와 링크가 맞는가 · 항목 파일마다 한 번씩 나오는가 · 같은 이름이 두 번 나오지 않는가
    로드맵 「적용한 항목」: 적용한 날과 반영한 기획서가 있는가 · 최근 순인가
    applied/ 파일: 「적용한 기록」 안내가 있는가 · 모든 영역이 적용됐는가
    머리말의 문서 ID가 `roadmap-{파일 이름}`인가 · 겹치지 않는가
    머리말의 문서 상태가 들어 있는 폴더와 같은가(planning=기획 중 · ready=넘길 수 있음 · applied=적용함)
    ready/ 파일: 로드맵에서 순서를 정했는가 · 「작업 요청 요약」에 빈칸이 없는가 · 원래 기획서가 적혀 있는가 · 정책 행에 승인 전 · 미결이 없는가
    ready/ 파일: 「기능 소개」 · 「최소 기능」 · 「왜」 두 행이 채워졌는가(「개요」 · 「목표 및 의도」가 있는 기획서 모양 항목은 그것으로 갈음) · 「열린 질문」이 `—`인가
    ready/ 파일: 「작업 요청」 상태가 요청 전 · 요청됨 · 적용 가운데 하나인가 · 영역이 「작업 요청 요약」의 영역과 같은가
    ready/ 파일: 정책 행의 ID 모양과 상태가 맞는가 · 양식의 빈칸이 남지 않았는가
    ready/ 파일: 작업을 요청한 뒤 사양을 고칠 때마다 「요청 뒤 변경」 표에 줄을 더했는가(git 커밋 기록과 견줌 · 「작업 요청」 표 · 머리말 · 저장소 안 링크의 주소만 고친 것은 사양 변경이 아님)
문제가 있거나 --check에서 생성물이 낡았으면 종료 코드 1입니다. --no-check면 생성물만 만들고 항목은 검사하지 않습니다.
항목 검사는 `scripts/docs/check-briefs.py`도 이 모듈을 불러 함께 합니다(`scripts/build.py`는 그쪽에서 한 번만 알림).
로드맵을 빼고 쓰면(README.md 「안 쓰는 부분 빼기」) 아무것도 만들지 않고 검사하지 않습니다.
"""
from pathlib import Path
import datetime
import json
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brief_md import BLANK_HINT, POLICY_ID, bad_ids, blanks, cells, policy_rows, read, status_parts, status_problem, valid_date  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / 'scripts'))
import project as settings  # noqa: E402  글자 설정

settings.utf8_output()
FOLDERS = {'planning': '기획 중', 'ready': '넘길 수 있음', 'applied': '적용함'}
IDEA = '아이디어'                       # 파일 없이 로드맵에만 있는 항목의 상태
ORDER, LATER, DONE = '어떤 것부터 할까', '이후 업데이트할 항목', '적용한 항목'   # 로드맵의 세 표
NOTICE = '> [!NOTE] 적용한 기록'         # applied/ 파일의 제목 아래 안내
SUMMARY_KEYS = ['한 줄 설명', '영역', '영향 화면', '정책 ID', '선행 조건', '완료 기준']
WHY_KEYS = ['풀려는 문제', '볼 지표']
REQUEST_STATES = ('요청 전', '요청됨', '적용')
RULE = '../../rules/roadmap-workflow.md'
MADE = '<!-- 생성물 · 손으로 고치지 않음 — python3 scripts/docs/roadmap_index.py -->'


def front_matter(lines):
    """첫 `---` 묶음의 `키: 값` 줄(맨 위 주석 줄 뒤에 와도 읽음)."""
    try:
        a = next(i for i, ln in enumerate(lines[:8]) if ln.strip() == '---')
        b = next(i for i in range(a + 1, len(lines)) if lines[i].strip() == '---')
    except StopIteration:
        return {}
    meta = {}
    for ln in lines[a + 1:b]:
        key, sep, value = ln.partition(':')
        if sep:
            meta[key.strip()] = value.strip()
    return meta


def sections(lines):
    """코드 블록 밖의 `## ` · `### ` 제목 → 그 아래 줄(제목의 그림 글자는 뗌)."""
    out, name, fence = {}, None, None
    for ln in lines:
        m = re.match(r'^(`{3,})', ln)
        if m:
            if fence is None:
                fence = m.group(1)
            elif ln.strip() == fence:
                fence = None
        elif fence is None:
            h = re.match(r'^#{2,3} (.+)$', ln)
            if h:
                name = re.sub(r'^[^\w가-힣(「]+', '', h.group(1)).strip()
                out.setdefault(name, [])
                continue
        if name is not None:
            out[name].append(ln)
    return out


def table(lines):
    """줄 묶음의 첫 표 → 행(머리 · 구분 줄 제외)."""
    rows = [cells(ln) for ln in lines if ln.startswith('|')]
    return [r for r in rows[2:]] if len(rows) >= 2 else []


def read_item(path):
    lines = read(path).split('\n')
    meta = front_matter(lines)
    secs = sections(lines)
    title = next((ln[2:].strip() for ln in lines if ln.startswith('# ')), path.stem)
    summary = {r[0]: r[1] for r in table(secs.get('작업 요청 요약', [])) if len(r) >= 2}
    requests = [dict(area=r[0], ticket=r[1], status=r[2]) for r in table(secs.get('작업 요청', [])) if len(r) >= 3]
    why = {r[0]: r[1] for r in table(secs.get('왜', [])) if len(r) >= 2}
    intro = filled(secs.get('기능 소개', []))
    minimum = filled(secs.get('최소 기능', []))
    todo = next((ln.strip() for ln in secs.get('열린 질문', []) if ln.strip()), '—')
    brief_shape = '개요' in secs and '목표 및 의도' in secs
    open_rows = []
    for ln in lines:
        if ln.startswith('|'):
            c = cells(ln)
            if c and POLICY_ID.match(c[0]) and any(s in ('승인 전', '미결') for s, _ in status_parts(c[-1])):
                open_rows.append(c[0])
    return dict(path=path, folder=path.parent.name, stem=path.stem, meta=meta, title=title, summary=summary,
                requests=requests, todo=todo, open_rows=open_rows, changes=[r for r in table(secs.get('요청 뒤 변경', [])) if not all(blank(c) for c in r)], text='\n'.join(lines),
                why=why, intro=intro, minimum=minimum, brief_shape=brief_shape,
                notice=any(ln.startswith(NOTICE) for ln in lines))


def off(project):
    """로드맵을 빼고 쓰는가."""
    return project == settings.ROOT and not settings.uses('로드맵')


def read_items(project=PROJECT):
    items = []
    for folder in FOLDERS:
        base = project / 'roadmap' / folder
        if base.is_dir():
            items += [read_item(p) for p in sorted(base.glob('*.md')) if p.name != 'README.md']
    return items


def blank(value):
    """비었거나 `—`로 시작함(「— (까닭)」처럼 빈칸에 설명을 붙여도 빈칸)."""
    v = (value or '').strip()
    return not v or v in ('-',) or v.startswith('—')


def filled(lines):
    """절 본문에 `—` 말고 글이 있는가."""
    return any(not blank(ln) for ln in lines)


def why_count(it):
    return sum(not blank(it['why'].get(k)) for k in WHY_KEYS)


def read_plan(project=PROJECT):
    """로드맵(roadmap/README.md)의 세 표 → 줄마다 {표, 번호, 이름, 링크(폴더, 파일), 이유, 상태, 적용한 날, 반영한 기획서}. `—`만 있는 빈 줄은 뺌."""
    path = project / 'roadmap' / 'README.md'
    if not path.is_file():
        return None
    secs, out = sections(read(path).split('\n')), []
    if any(sec not in secs for sec in (ORDER, LATER, DONE)):
        return None
    for sec in (ORDER, LATER, DONE):
        for r in table(secs[sec]):
            if all(blank(c) for c in r):
                continue
            r = r + [''] * (5 - len(r))
            name = r[0] if sec == LATER else r[1]
            m = re.search(r'\[([^\]]+)\]\(([^)]+)\)', name)
            link = re.fullmatch(r'(?:\./)?(\w+)/([^/]+)\.md', m.group(2)) if m else None
            out.append(dict(sec=sec, num=r[0] if sec == ORDER else '', name=m.group(1) if m else name, linked=bool(m),
                            link=link.groups() if link else None, why=r[3] if sec == ORDER else '', state=FOLDERS['applied'] if sec == DONE else r[4],
                            date=r[0] if sec == DONE else '', brief=r[3] if sec == DONE else ''))
    return out


def order_of(plan):
    """(폴더, 파일) → 로드맵에서 정한 번호."""
    return {r['link']: int(r['num']) for r in plan or [] if r['link'] and r['num'].isdigit()}


def plan_problems(plan, items, project=PROJECT):
    where = 'roadmap/README.md'
    if plan is None:
        return ['%s: 파일이 없거나 「%s」 · 「%s」 · 「%s」 표가 없음' % (where, ORDER, LATER, DONE)]
    out, last, seen, newer = [], 0, [], None
    named = {}
    for r in plan:
        named.setdefault(re.sub(r'\s+', '', r['name']), []).append(r)
    for same in named.values():
        if len(same) > 1 and any(r['sec'] != DONE for r in same) and len({r['link'] for r in same if r['link']}) != 1:     # 같은 파일을 두 번 적은 것은 아래에서 알림
            out.append('%s: 「%s」이(가) 두 번 나옴(%s) — 옮긴 항목이면 앞 자리의 줄을 지우고, 다른 항목이면 이름을 다르게 지음' % (where, same[0]['name'], ' · '.join('「%s」' % s for s in dict.fromkeys(r['sec'] for r in same))))
    states = (IDEA, FOLDERS['planning'], FOLDERS['ready'])
    files = {(it['folder'], it['stem']) for it in items}
    for r in plan:
        if r['sec'] == ORDER:
            if not r['num'].isdigit():
                out.append('%s: 「%s」의 순서가 숫자가 아님(%s)' % (where, r['name'], r['num'] or '없음'))
            else:
                if int(r['num']) < last:
                    out.append('%s: 「%s」의 순서 %s이(가) 윗줄보다 작음' % (where, r['name'], r['num']))
                last = int(r['num'])
            if blank(r['why']):
                out.append('%s: 「%s」에 왜 이 순서인지가 없음' % (where, r['name']))
        if r['sec'] == DONE:
            try:
                day = datetime.date.fromisoformat(r['date'])
            except ValueError:
                out.append('%s: 「%s」의 적용한 날이 YYYY-MM-DD가 아님(%s)' % (where, r['name'], r['date'] or '없음'))
            else:
                if newer and day > newer:
                    out.append('%s: 「%s」의 적용한 날이 윗줄보다 나중임(최근 것을 위에 둠)' % (where, r['name']))
                newer = day
            if blank(r['brief']):
                out.append('%s: 「%s」에 반영한 기획서가 없음' % (where, r['name']))
            for ref in re.findall(r'\]\(([^)#\s]+)', r['brief']):
                if '://' not in ref and not (project / 'roadmap' / ref).is_file():
                    out.append('%s: 「%s」의 반영한 기획서를 찾지 못함(%s)' % (where, r['name'], ref))
            if r['linked'] and (not r['link'] or r['link'][0] != 'applied'):
                out.append('%s: 「%s」의 링크가 applied/ 파일이 아님' % (where, r['name']))
        elif r['state'] not in states:
            out.append('%s: 「%s」의 상태가 %s 가운데 하나가 아님(%s)' % (where, r['name'], ' · '.join(states), r['state'] or '없음'))
        elif r['state'] == IDEA:
            if r['linked']:
                out.append('%s: 「%s」은(는) 링크가 있는데 상태가 아이디어임' % (where, r['name']))
        elif not r['link'] or FOLDERS.get(r['link'][0]) != r['state']:
            out.append('%s: 「%s」의 링크가 상태(%s)의 폴더가 아님' % (where, r['name'], r['state']))
        if r['link']:
            if r['link'] in seen:
                out.append('%s: %s/%s.md가 두 번 나옴' % ((where,) + r['link']))
            elif r['link'] not in files:
                out.append('%s: 없는 파일을 가리킴(%s/%s.md)' % ((where,) + r['link']))
            seen.append(r['link'])
    for key in sorted(files - set(seen)):
        out.append('%s: %s/%s.md가 로드맵에 없음' % ((where,) + key))
    return out


def git(project, *args):
    """git 명령의 출력. git이 없거나 실패하면 None."""
    try:
        r = subprocess.run(['git', *args], cwd=project, capture_output=True)
    except OSError:
        return None
    return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


INNER_LINK = re.compile(r'(?<=\]\()(?![a-zA-Z][a-zA-Z0-9+.-]*:)(?=[^()\s]*[./#])[^()\s]+(?=\))')   # 저장소 안을 가리키는 링크의 주소


def spec_of(text):
    """요청한 사양 — 머리말 · 「작업 요청」 · 「요청 뒤 변경」 · 개정 이력을 뺀 글과, 「요청 뒤 변경」 표의 행, 요청했는가."""
    lines = text.replace('\r\n', '\n').split('\n')
    if lines and lines[0].strip() == '---' and '---' in lines[1:]:
        lines = lines[lines.index('---', 1) + 1:]
    end = next((i for i, ln in enumerate(lines) if ln.strip() == '<summary>개정 이력</summary>'), len(lines) + 1)
    secs = sections(lines)
    body, skip = [], False
    for ln in lines[:end - 1]:
        if re.match(r'^#{2,3} ', ln):
            skip = re.sub(r'^#+[^\w가-힣(「]+', '', ln).strip() in ('작업 요청', '요청 뒤 변경')
        if not skip and ln.strip():
            body.append(INNER_LINK.sub('', ln.strip()))
    asked = any(len(r) >= 3 and r[2] in ('요청됨', '적용') for r in table(secs.get('작업 요청', [])))
    rows = [r for r in table(secs.get('요청 뒤 변경', [])) if not all(blank(c) for c in r)]
    return body, rows, asked


def unrecorded_change(it, project):
    """요청한 뒤 사양을 고쳤는데 「요청 뒤 변경」에 적지 않았는가. 커밋 기록과 견줌(git이 없거나 커밋 전이면 False)."""
    ref = './' + it['path'].relative_to(project).as_posix()
    head = git(project, 'show', 'HEAD:' + ref)
    if head is None:
        return False
    body, rows, _ = spec_of(it['text'])
    before, before_rows, asked = spec_of(head)
    if not asked or rows != before_rows:
        return False                      # 아직 요청 전이던 문서이거나, 이번에 「요청 뒤 변경」을 적음
    noted = before                        # 이미 커밋한 변경 — 마지막으로 적은 때(적은 적이 없으면 요청한 때)의 사양까지 거슬러 견줌
    for sha in (git(project, 'log', '--format=%H', '--', ref) or '').split():
        old = git(project, 'show', sha + ':' + ref)
        if old is None:
            break
        old_body, old_rows, old_asked = spec_of(old)
        if not old_asked or old_rows != rows:
            break
        noted = old_body
    return body != noted


def areas(text):
    """「iOS · 백엔드(알림)」 → {iOS, 백엔드}."""
    return {x.strip() for x in re.split(r'\s*[·,/]\s*', re.sub(r'\([^()]*\)', '', text)) if x.strip(' —')}


def problems(project=PROJECT, items=None):
    if off(project):
        return []
    items = read_items(project) if items is None else items
    plan = read_plan(project)
    ranked = order_of(plan)
    out, seen = plan_problems(plan, items, project), {}
    for it in items:
        where = 'roadmap/%s/%s.md' % (it['folder'], it['stem'])
        doc_id = it['meta'].get('문서 ID', '')
        if doc_id != 'roadmap-' + it['stem']:
            out.append('%s: 문서 ID가 `roadmap-%s`가 아님(%s)' % (where, it['stem'], doc_id or '없음'))
        if doc_id in seen:
            out.append('%s: 문서 ID가 %s와 겹침' % (where, seen[doc_id]))
        seen.setdefault(doc_id, where)
        state = it['meta'].get('문서 상태', '')
        if state != FOLDERS[it['folder']]:
            out.append('%s: 문서 상태가 폴더와 다름(「%s」 · 폴더는 「%s」)' % (where, state or '없음', FOLDERS[it['folder']]))
        moved = it['meta'].get('옮긴 날', '')
        if moved and not valid_date(moved):
            out.append('%s: 머리말의 옮긴 날이 실제 날짜가 아님(%s) — YYYY-MM-DD로 씀' % (where, moved))
        for r in it['changes']:
            if not valid_date(r[0]):
                out.append('%s: 「요청 뒤 변경」의 날짜가 YYYY-MM-DD가 아님(%s)' % (where, r[0] or '빈칸'))
        if it['folder'] == 'applied':
            if not it['notice']:
                out.append('%s: 제목 아래 「적용한 기록」 안내가 없음' % where)
            for r in it['requests']:
                if r['status'] != '적용':
                    out.append('%s: 「작업 요청」 %s이(가) 아직 적용되지 않음(%s)' % (where, r['area'], r['status']))
        if it['folder'] != 'ready':
            continue
        if (it['folder'], it['stem']) not in ranked:
            out.append('%s: 로드맵의 「%s」에서 순서를 정하지 않음' % (where, ORDER))
        for key in SUMMARY_KEYS:
            if key == '선행 조건':  # 없으면 —
                if key not in it['summary']:
                    out.append('%s: 「작업 요청 요약」에 %s 행이 없음' % (where, key))
            elif blank(it['summary'].get(key)):
                out.append('%s: 「작업 요청 요약」의 「%s」 칸이 비어 있음' % (where, key))
        if blank(it['meta'].get('원래 기획서')):
            out.append('%s: 머리말의 원래 기획서가 비어 있음' % where)
        if not it['brief_shape']:
            if not it['intro']:
                out.append('%s: 「기능 소개」가 비어 있음' % where)
            if not it['minimum']:
                out.append('%s: 「최소 기능」이 비어 있음' % where)
            for key in WHY_KEYS:
                if blank(it['why'].get(key)):
                    out.append('%s: 「왜」의 「%s」 칸이 비어 있음' % (where, key))
        if not blank(it['todo']):
            out.append('%s: 「열린 질문」이 남아 있음(%s)' % (where, it['todo']))
        if it['open_rows']:
            out.append('%s: 승인 전 · 미결 정책 행이 있음(%s)' % (where, ' · '.join(it['open_rows'])))
        if not it['requests']:
            out.append('%s: 「작업 요청」 표가 없거나 비어 있음 — 맨 위 「작업 요청 요약」 아래에 `## 작업 요청` 제목을 두고 `영역` · `티켓` · `상태` 칸의 표를 영역마다 한 줄로 더함(아직 요청하지 않았으면 티켓은 `—` · 상태는 `요청 전`)' % where)
        else:
            told, asked = areas(it['summary'].get('영역', '')), set().union(*(areas(r['area']) for r in it['requests']))
            if told and told != asked:
                out.append('%s: 「작업 요청 요약」의 영역(%s)과 「작업 요청」 표의 영역(%s)이 다름' % (where, ' · '.join(sorted(told)), ' · '.join(sorted(asked)) or '없음'))
        for r in it['requests']:
            if r['status'] not in REQUEST_STATES:
                out.append('%s: 「작업 요청」 %s의 상태가 요청 전 · 요청됨 · 적용이 아님(%s)' % (where, r['area'], r['status']))
        for pid in bad_ids(it['text']):
            out.append('%s: ID 모양이 아님 — %s(`ABC-P01`처럼 접두어 · 종류 · 두 자리 번호)' % (where, pid))
        for pid, status in policy_rows(it['text']):
            if status_problem(status):
                out.append('%s: %s %s' % (where, pid, status_problem(status)))
        if blanks(it['text']):
            out.append('%s: 채우지 않은 칸이 남음 — %s' % (where, ' · '.join(blanks(it['text'])[:5]) + BLANK_HINT))
        if unrecorded_change(it, project):
            out.append('%s: 작업을 요청한 뒤 고친 사양이 「요청 뒤 변경」에 없음 — 이번에 바뀐 것의 줄을 더함(날짜 · 바뀐 정책 ID · 바뀐 것)' % where)
    return out


def rank(it, ranked):
    """로드맵에서 정한 순서 · 없으면 맨 뒤 · 같으면 파일 이름 순."""
    return (ranked.get((it['folder'], it['stem']), 10 ** 6), it['stem'])


def esc(text):
    return re.sub(r'(?<!\\)\|', r'\\|', text or '—')


def plain(text):
    """표 칸의 글 → JSON에 넣는 글(`\\|`를 `|`로)."""
    return text.replace('\\|', '|')


def outputs(project=PROJECT, items=None):
    items = read_items(project) if items is None else items
    by = {f: [it for it in items if it['folder'] == f] for f in FOLDERS}
    roadmap = project / 'roadmap'
    ranked = order_of(read_plan(project))

    def shown(it):
        return str(ranked.get((it['folder'], it['stem']), '—'))
    out = {}

    rows = sorted(by['planning'], key=lambda it: rank(it, ranked))
    body = [MADE, '# 기획 중인 로드맵 항목', '',
            '아직 넘길 수 없는 로드맵 항목입니다. 순서는 [로드맵](../README.md)에서 정합니다. 현재 사양이 아니며 TC 기대값으로 쓰지 않습니다. '
            '「기능 소개」 · 「최소 기능」 · 「왜」를 채우고 정책이 모두 확정되고 열린 질문이 없고 「작업 요청 요약」을 채우면 `ready/`로 옮깁니다'
            '([로드맵 진행 규칙](%s) 「planning → ready로 옮기는 기준」).' % RULE, '']
    if rows:
        body += ['| 순서 | 로드맵 항목 | 원래 기획서 | 옮긴 날 | 기능 소개 | 최소 기능 | 왜 | 열린 질문 |', '|---|---|---|---|---|---|---|---|']
        body += ['| %s | [%s](%s.md) | %s | %s | %s | %s | %d/%d | %s |' % (
            shown(it), esc(it['title']), it['stem'], esc(it['meta'].get('원래 기획서')),
            esc(it['meta'].get('옮긴 날')), '있음' if it['intro'] else '—', '있음' if it['minimum'] else '—', why_count(it), len(WHY_KEYS), esc(it['todo'])) for it in rows]
    else:
        body.append('기획 중인 로드맵 항목이 없습니다.')
    out[roadmap / 'planning' / 'README.md'] = '\n'.join(body) + '\n'

    rows = sorted(by['ready'], key=lambda it: rank(it, ranked))
    body = [MADE, '# 넘길 수 있는 로드맵 항목', '',
            '기획이 끝나 작업을 요청해도 되는 로드맵 항목입니다. 순서는 [로드맵](../README.md)에서 정합니다. PM은 이 목록에서 「요청 전」 항목을 골라 일정을 내고 작업을 요청합니다'
            '([로드맵 진행 규칙](%s) 「작업 요청」). 자동화는 [`index.json`](index.json)을 읽습니다.' % RULE, '']
    if rows:
        body += ['| 순서 | 로드맵 항목 | 한 줄 설명 | 영역 | 선행 조건 | 정책 ID | 요청 상태 |', '|---|---|---|---|---|---|---|']
        for it in rows:
            state = ' · '.join('%s %s' % (r['area'], r['status']) for r in it['requests']) or '—'
            body.append('| %s | [%s](%s.md) | %s | %s | %s | %s | %s |' % (
                shown(it), esc(it['title']), it['stem'], esc(it['summary'].get('한 줄 설명')), esc(it['summary'].get('영역')),
                esc(it['summary'].get('선행 조건')), esc(it['summary'].get('정책 ID')), esc(state)))
    else:
        body.append('넘길 수 있는 로드맵 항목이 없습니다.')
    out[roadmap / 'ready' / 'README.md'] = '\n'.join(body) + '\n'

    index = {'schema_version': 1, 'items': [{
        'id': it['meta'].get('문서 ID', ''),
        'title': it['title'],
        'summary': plain(it['summary'].get('한 줄 설명', '')),
        'areas': plain(it['summary'].get('영역', '')),
        'screens': plain(it['summary'].get('영향 화면', '')),
        'requests': [{k: plain(v) for k, v in r.items()} for r in it['requests']],
        'path': 'roadmap/ready/%s.md' % it['stem'],
    } for it in rows]}
    out[roadmap / 'ready' / 'index.json'] = json.dumps(index, ensure_ascii=False, indent=1) + '\n'

    return out


def main():
    args = sys.argv[1:]
    if set(args) - {'--check', '--no-check'}:
        raise SystemExit('사용: python3 scripts/docs/roadmap_index.py [--check] [--no-check]')
    if off(PROJECT):
        print('안내  로드맵을 빼고 쓰는 중이라 만들 것이 없음')
        return
    check = '--check' in args
    items = read_items()
    bad = [] if '--no-check' in args else problems(items=items)
    stale = []
    for path, body in outputs(items=items).items():
        if check:
            if not path.exists() or read(path) != body:
                stale.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(body)
            print('wrote', path.relative_to(PROJECT).as_posix())
    for p in bad:
        print('   - ' + p)
    for path in stale:
        print('STALE', path.relative_to(PROJECT).as_posix())
    print('로드맵 항목 %d개(기획 중 %d · 넘길 수 있음 %d · 적용함 %d)%s' % (
        len(items), *(sum(it['folder'] == f for it in items) for f in FOLDERS), '' if '--no-check' in args else ' · 문제 %d' % len(bad)))
    sys.exit(1 if bad or stale else 0)


if __name__ == '__main__':
    main()
