"""기획서 말고 함께 보는 문서의 검사입니다. scripts/docs/check-briefs.py가 불러 씁니다.

- 합치기 충돌 표시 — 저장소의 문서와 설정 파일에 `<<<<<<<` · `=======` · `>>>>>>>`가 남지 않았는가
- 문서 링크와 표 — 저장소 문서의 상대 링크가 실제 파일과 있는 제목을 가리키는가 · 표의 칸 수가 머리와 같은가
- 화면 및 UI 정의 — 개요의 단계마다 장이 있고 화면 수가 그 장의 화면과 같은가 · 같은 이름의 화면이 둘이 아닌가
- 시스템 문서(standards/{이름}.md) — 규칙 표의 ID · 상태 · 접두어가 기획서와 같은 기준에 맞는가
- 안 쓰는 부분 — 반만 지우지 않았는가 · 뺀 부분을 가리키는 링크가 어디에 남았는가(안내)
- 할 일(remaining-work.md)이 가리키는 정책 ID · 기획 문서가 있는가 · 변경 기록의 날짜가 최근 순인가(안내)
- 변경 검토 대기(change-review/pending.md) · 스펙 드리프트 기록(roadmap/spec-drift-log.md) — 목록과 카드의 번호 · 제목 · 상태가 같은가 · 적어 두지 않고 지운 번호가 없는가 · 처리 기록이 가리킨 드리프트가 있는가 · 카드의 앱 이름이 project.json의 apps에 있는가
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brief_md import (BLANK_HINT, HISTORY_SUMMARY, POLICY_ID, ROOT, bad_ids, blanks, cells, conflict_problem, dropped_links, fences, history_day_problems, history_days, history_problem,  # noqa: E402
                      is_rule, link_problems, policy_rows, read, shown, status_parts, status_problem, strip_history, table_problems, valid_date)

sys.path.insert(0, str(ROOT / 'scripts'))
import project  # noqa: E402  project.json
import roadmap_index  # noqa: E402  git 명령

STANDARDS = ROOT / 'standards'
# (문서, 번호 앞글자, 상태, 목록 말고 번호를 적는 표)
LEDGERS = (
    ('change-review/pending.md', 'CHG', ('검토 대기', '보류', '구현 수정 대기'), '처리 기록'),
    ('roadmap/spec-drift-log.md', 'DRIFT', ('판단 중', '임시 대응 중', '개선 예정', '해결', '보류'), ''),
)


def no_code(text):
    """코드 블록(카드 틀 같은 예시)을 뺀 글."""
    return re.sub(r'^(`{3,})[^\n]*\n.*?^\1`*[ \t]*$', '', fences(text), flags=re.S | re.M)


def standard_docs():
    """여러 기획서가 함께 쓰는 시스템 문서. standards/README.md는 목차라 뺌."""
    return sorted(p for p in STANDARDS.glob('*.md') if p.name != 'README.md')


def standard_ids(path):
    return [i for i, _ in policy_rows(read(path)) if POLICY_ID.match(i)]


def standard_problems(path, prefix):
    """시스템 문서 하나의 문제."""
    raw, ids, out = read(path), standard_ids(path), []
    if HISTORY_SUMMARY not in raw:
        out.append('문서 끝에 「개정 이력」 상자가 없음')
    if ids and not prefix:
        out.append('작성 규칙 「정책 ID」 표에 접두어가 없음 — 파일 칸에 `standards/%s`로 더함' % path.name)
    for pid, status in policy_rows(raw):
        if prefix and POLICY_ID.match(pid) and pid.split('-')[0] != prefix:
            out.append('%s: 접두어가 %s 아님' % (pid, project.josa(prefix, '이가')))
        if status_problem(status):
            out.append('%s: %s' % (pid, status_problem(status)))
    out += ['ID 모양이 아님: %s(`%s-P01`처럼 접두어 · 종류 · 두 자리 번호)' % (i, prefix or 'ABC') for i in bad_ids(raw)]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        out.append('정의가 겹치는 ID: ' + ' · '.join(dup))
    if blanks(raw):
        out.append('채우지 않은 칸이 남음: ' + ' · '.join(blanks(raw)[:5]) + BLANK_HINT)
    return list(dict.fromkeys(out))


def linked_docs():
    """링크와 표를 볼 문서 — 기획서(check-briefs가 따로 봄) · 이력 · 양식 · 받은 규칙과 스킬은 뺌."""
    out = [ROOT / n for n in ('README.md', 'AGENTS.md', 'remaining-work.md', 'brief/README.md', 'brief/00-1_screen-ui.md')]
    for folder in ('rules', 'standards', 'roadmap', 'change-review', 'scripts'):
        out += sorted((ROOT / folder).rglob('*.md'))
    return [p for p in out if p.is_file()]


def conflict_problems():
    """합치기 충돌 표시가 남은 문서 · 설정 파일. 기획서는 check-briefs가 따로 봄."""
    skip = {'.git', '.cache', '.claude', 'google-slides', 'screen-site', 'node_modules'}
    out = []
    for path in sorted([*ROOT.rglob('*.md'), *ROOT.rglob('*.json')]):
        where = path.relative_to(ROOT)
        if where.parts[0] in skip or (where.parts[0] == 'brief' and re.match(r'(?!00)\d', path.name)):
            continue
        if conflict_problem(read(path)):
            out.append('%s: %s' % (shown(path), conflict_problem(read(path))))
    return out


def screen_count_problems():
    """화면 및 UI 정의의 개요 표에 적은 단계와 화면 수."""
    path = ROOT / 'brief/00-1_screen-ui.md'
    if not path.is_file():
        return []
    secs = {re.sub(r'^[^\w가-힣]+', '', k): v for k, v in parts(no_code(strip_history(read(path)))).items()}
    stages = {re.sub(r'^\d+\.\s*', '', k): v for k, v in secs.items()}
    titles = [m.group(1).strip() for ls in secs.values() for m in (re.match(r'^#{3,4} (.+)$', ln) for ln in ls) if m and not re.match(r'\d+\. ', m.group(1))]
    out = ['%s: 같은 이름의 화면이 %d번 나옴 — %s · 한 화면이면 하나만 두고, 다른 화면이면 이름을 다르게 지음' % (shown(path), titles.count(t), t) for t in dict.fromkeys(titles) if titles.count(t) > 1]
    for r in rows(secs.get('개요', [])):
        name, count = r.get('단계', ''), r.get('화면 수', '')
        if not name.strip('— '):
            continue
        if name not in stages:
            out.append('%s: 개요에 적은 단계 「%s」의 장이 없음' % (shown(path), name))
            continue
        have = sum(bool(re.match(r'^#{3,4} ', ln)) for ln in stages[name])
        if count != str(have):
            out.append('%s: 「%s」 단계의 화면 수가 다름 — 개요 %s · 장에 적은 화면 %d' % (shown(path), name, count or '빈칸', have))
    return out


def doc_problems():
    out = conflict_problems() + screen_count_problems()
    for path in linked_docs():
        text = read(path)
        out += ['%s: %s' % (shown(path), p) for p in link_problems(path, strip_history(text)) + table_problems(text) + [history_problem(text)] + history_day_problems(text) if p]
    log = ROOT / 'change-log.md'
    out += ['change-log.md: 변경 이력의 날짜가 실제 날짜가 아님 — %s' % d for d in re.findall(r'^### (\d{4}-\d{1,2}-\d{1,2})', no_code(read(log)), re.M) if not valid_date(d)] if log.is_file() else []
    return out


def part_notes(briefs):
    """안 쓰는 부분을 뺐으면 무엇을 뺐는지와, 그 부분을 가리키는 링크가 남은 문서."""
    left = {}
    for path in [*linked_docs(), *briefs]:
        for name in dropped_links(path, strip_history(read(path))):
            left.setdefault(name, []).append(shown(path))
    out = ['「%s」을(를) 빼고 쓰는 중%s' % (name, ' — 이 부분을 가리키는 링크가 남은 문서: %s' % ' · '.join(left[name]) if name in left else '')
           for name in project.PARTS if not project.uses(name)]
    return out + (['CLAUDE.md가 없음 — Claude Code는 이 파일로 AGENTS.md를 읽으므로 되돌림(Claude Code를 쓰지 않으면 그대로 둠)'] if not (ROOT / 'CLAUDE.md').is_file() else [])


OPEN_LINE = re.compile(r'^\s*(?:[-*]|\d+\.|\|)\s*[`「(*]*([A-Z]{2,6}-P\d{2})(?!\d)|\(([A-Z]{2,6}-P\d{2})\)[.\s|]*$')     # 그 줄이 다루는 규칙 — 줄 맨 앞이나 맨 끝 괄호의 ID(견주려고 말한 ID는 뺌)


def loose_notes(status):
    """실패로 보지 않고 알리기만 할 것 — 할 일이 가리키는 없는 문서 · 시스템 문서의 「미결 사항」에 남은 확정 규칙 · 변경 기록과 개정 이력의 날짜 순서."""
    out, work, log = [], ROOT / 'remaining-work.md', ROOT / 'change-log.md'
    for ref in dict.fromkeys(re.findall(r'`((?:brief|roadmap|rules|standards|change-review)/[^`\s{}*…]+\.md)`', no_code(read(work)))) if work.is_file() else ():
        if not (ROOT / ref).exists() and not project.dropped(ROOT / ref) and ref != 'roadmap/temp-items.md':
            out.append('remaining-work.md: 없는 문서를 적음 — %s(앞으로 만들 문서면 그대로 둠)' % ref)
    for path in standard_docs():
        for head, lines in parts(no_code(strip_history(read(path)))).items():
            done = [i for i in dict.fromkeys(m.group(1) or m.group(2) for m in map(OPEN_LINE.search, lines) if m) if {s for s, _ in status_parts(status.get(i, ''))} == {'확정'}] if '미결 사항' in head else []
            if done:
                out.append('%s: 확정한 규칙이 「미결 사항」에 남음 — %s · 정해진 것이면 그 줄을 지움' % (shown(path), ' · '.join(done)))
    days = re.findall(r'^### (\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?)', no_code(read(log)), re.M) if log.is_file() else []
    for up, down in zip(days, days[1:]):
        if down[:len(up)] > up[:len(down)]:
            out.append('change-log.md: 변경 이력이 최근 순이 아님 — %s 아래에 %s' % (up, down))
            break
    for path in [*sorted((ROOT / 'brief').glob('*.md')), *(p for p in linked_docs() if p.parts[len(ROOT.parts)] != 'brief')]:
        days = [d for d in history_days(read(path)) if valid_date(d)]
        late = next(((up, down) for up, down in zip(days, days[1:]) if down > up), None)
        if late:
            out.append('%s: 「개정 이력」이 최근 순이 아님 — %s 아래에 %s · 새 줄은 맨 위에 더함' % ((shown(path),) + late))
    return out


def parts(text):
    """`## 제목` → 그 아래 줄."""
    out, cur = {}, None
    for ln in text.split('\n'):
        if ln.startswith('## '):
            cur = ln[3:].strip()
            out.setdefault(cur, [])
        elif cur is not None:
            out[cur].append(ln)
    return out


def rows(lines):
    """줄 묶음의 첫 표 → [{머리: 칸}]."""
    table = []
    for ln in lines:
        if ln.startswith('|'):
            table.append(cells(ln))
        elif table:
            break
    return [dict(zip(table[0], r)) for r in table[1:] if not is_rule(r)] if table else []


def plain(text):
    """표 안과 제목의 글을 견줄 때 — 표 안의 `\\|`를 `|`로."""
    return text.replace('\\|', '|')


def solved_drifts():
    """「해결」로 닫은 드리프트 번호."""
    path = ROOT / 'roadmap/spec-drift-log.md'
    secs = parts(no_code(strip_history(read(path)))) if path.is_file() else {}
    return {r.get('ID', '') for r in rows(secs.get('목록', [])) if r.get('상태') == '해결'}


def ledger_numbers(name, code, done=''):
    """대장에 올린 번호(목록과 처리 기록)."""
    path = ROOT / name
    secs = parts(no_code(strip_history(read(path)))) if path.is_file() else {}
    return {next(iter(r.values()), '') for sec in ('목록', done) for r in rows(secs.get(sec, []))}


def references():
    """정책 ID를 가리키는, 기획서 말고 다른 문서 → [(경로, 볼 글, 틀리면 실패인가)].
    지난 일을 적은 곳(처리 기록 · 해결한 드리프트 · 「요청 뒤 변경」 · applied/ · 개정 이력)은 지금 없는 ID가 있을 수 있어 뺌."""
    out = []
    names = [('brief/00-1_screen-ui.md', True), ('change-review/pending.md', True), ('roadmap/spec-drift-log.md', True), ('remaining-work.md', True)]
    names += [(shown(p), folder == 'ready') for folder in ('planning', 'ready')     # 기획 중인 항목은 아직 표로 쓰지 않은 새 ID를 적을 수 있음
              for p in sorted((ROOT / 'roadmap' / folder).glob('*.md')) if p.name != 'README.md']
    for name, hard in names:
        path = ROOT / name
        if not path.is_file():
            continue
        secs = parts(no_code(strip_history(read(path))))
        ledger = next((code for n, code, *_ in LEDGERS if n == name), '')     # 대장은 목록과 카드만 — 앞의 안내에는 보기 번호가 있음
        body = [ln for head, lines in secs.items()
                if head not in ('처리 기록', '요청 뒤 변경') and (not ledger or head == '목록' or head.startswith(ledger + '-')) and not any(r.get('항목') == '상태' and r.get('내용') == '해결' for r in rows(lines))
                for ln in [head, *lines]]
        out.append((name, '\n'.join(body), hard))
    return out


def ledger_problems(name, code, states, done):
    """번호를 매겨 목록과 카드로 함께 적는 문서 하나의 문제."""
    path = ROOT / name
    if not path.is_file():
        return []
    secs, out, listed, used = parts(no_code(strip_history(read(path)))), [], {}, []
    if '목록' not in secs:
        return ['%s: 「목록」 장이 없음 — 비었거나 제목이 바뀜' % name]
    apps = {t.get('app') or (t.get('repo') or '').split('/')[-1] for t in project.apps()} - {''}
    good = re.compile(code + r'-\d{3,4}$')
    for sec in ('목록', done):
        for r in rows(secs.get(sec, [])):
            num = next(iter(r.values()), '')
            if not good.match(num):
                out.append('「%s」의 번호가 `%s-001` 모양이 아님: %s' % (sec, code, num or '빈칸'))
                continue
            if num in used:
                out.append('%s 두 번 나옴 — 지운 번호도 다시 쓰지 않음' % project.josa(num, '이가'))
            used.append(num)
            if sec == '목록':
                listed[num] = r
            day = next((v for k, v in r.items() if k in ('찾은 날', '기록일', '처리한 날')), '')
            if not valid_date(day):
                out.append('%s: 「%s」의 날짜가 YYYY-MM-DD가 아님(%s)' % (num, sec, day or '빈칸'))
    cards = {}
    for head, lines in secs.items():
        m = re.match(code + r'-\S+', head)
        if not m:
            continue
        num, info = m.group(0), {r.get('항목', ''): r.get('내용', '') for r in rows(lines)}
        cards[num] = info
        if num not in listed:
            out.append('%s: 카드는 있는데 「목록」에 없음' % num)
            continue
        title = head[len(num):].strip()
        if plain(title) != plain(listed[num].get('제목', '')):
            out.append('%s: 제목이 다름 — 목록 「%s」 · 카드 「%s」' % (num, listed[num].get('제목', ''), title))
        for key in ('상태', '유형'):
            if key in listed[num] and info.get(key, '') != listed[num][key]:
                out.append('%s: %s 다름 — 목록 「%s」 · 카드 「%s」' % (num, project.josa(key, '이가'), listed[num][key], info.get(key, '')))
    for num, r in listed.items():
        if num not in cards:
            out.append('%s: 「목록」에 있는데 카드가 없음' % num)
        if r.get('상태', '') not in states:
            out.append('%s: 상태가 %s 가운데 하나가 아님(%s)' % (num, ' · '.join(states), r.get('상태', '') or '빈칸'))
        lost = [a for a in re.split(r'\s*[·,]\s*', r.get('앱', '')) if a and a not in apps] if apps else []
        if lost:
            out.append('%s: 앱 이름이 project.json의 apps에 없음(%s) — %s 가운데서 씀' % (num, ' · '.join(lost), ' · '.join(sorted(apps))))
    for num in vanished(name, code, used):
        out.append('%s 「목록」에%s 없음 — %s' % (project.josa(num, '이가'), '도 「%s」에도' % done if done else '',
                                          '방향이 정해져 지운 카드는 「%s」에 한 줄을 남김' % done if done else '끝난 것도 지우지 않고 상태를 「해결」로 둠'))
    if done and project.uses('스펙 드리프트 기록'):      # 처리 기록의 정책 ID는 지난 일이라 보지 않지만, 드리프트 번호는 지우지 않으므로 봄
        known = ledger_numbers('roadmap/spec-drift-log.md', 'DRIFT')
        said = re.findall(r'(?<![A-Za-z0-9-])DRIFT-\d{3,4}(?!\d)', '\n'.join(secs.get(done, [])))
        out += ['「%s」이 스펙 드리프트 기록에 없는 번호를 가리킴: %s' % (done, n) for n in dict.fromkeys(said) if n not in known]
    return ['%s: %s' % (name, p) for p in out]


def vanished(name, code, used):
    """적어 두지 않고 지운 번호 — 가운데가 빈 번호와, git 이력에서 표의 줄이 지워진 번호. used: 지금 표에 있는 번호."""
    now = {int(n.split('-')[1]): n for n in used}
    gone = {n: '%s-%03d' % (code, n) for n in range(min(now), max(now))} if now else {}
    row = r'^\|[[:space:]]*%s-[0-9]{3,4}[[:space:]]*\|' % code
    for cmd in (('log', '--format='), ('diff', 'HEAD')):
        diff = roadmap_index.git(ROOT, *cmd, '-p', '--unified=0', '--no-color', '--no-ext-diff', '-G', row, '--', name) or ''
        gone.update((int(n), '%s-%s' % (code, n)) for n in re.findall(r'^-\|\s*%s-(\d{3,4})\s*\|' % code, diff, re.M))
    return [gone[n] for n in sorted(gone) if n not in now]


def record_problems():
    return [p for ledger in LEDGERS for p in ledger_problems(*ledger)]
