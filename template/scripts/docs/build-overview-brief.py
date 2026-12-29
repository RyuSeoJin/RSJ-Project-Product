"""전체 기획서는 제품 전체를 한 문서로 보는 요약입니다. 정본이 아니라 생성물이며, 정본은 기능별 기획서입니다.
기획서 작성 규칙(rules/brief-writing.md)의 장 이름을 그대로 써서
기획서 PPT 생성기(scripts/slides/build-brief-slides.py)가 그대로 PPT를 만들 수 있습니다.

장 구성
- 개요 — 기능 목차(기획서 README 목차 순서와 번호) · 기획서마다 소개 문장(「해당 문서는 …」처럼 문서를 알리는 문장은 뺌)과 「주요 기능 | 정의」 표
- 노출 위치 — 기획서마다 노출 위치 목록을 한 갈래로 요약(위 줄이 하나뿐인 동안 「›」로 잇고, 갈라지는 곳부터는 그 아래에서 열리는 것을 차례로 모두 모음 · 괄호 설명은 뺌 · 화면 목록에 있는 「(웹)」 · 「(iOS)」는 이름이라 남김)
- 메시지 — 메시지 장이 있는 기획서의 메시지와 나가는 때
- 진입 동작 · 이탈 동작 — 기획서마다 ID 수와 들어오는 곳 · 도착(겹치는 것은 한 번 · 괄호 설명은 뺌)
- 목표·의도 — 기획서마다 목표 표(있으면) · 의도 표의 행
- 정책 — 정책 · 진입 · 이탈 행과 시스템 문서(standards/)의 규칙을 상태별로 센 표와, 「미결」 · 「승인 전」이 남은 행 모음(데이터 정의의 필드 포함), 정해진 정책 한 줄씩(확정 · 위임)
  (한 행에 상태가 섞이면 덜 정해진 쪽으로 셉니다: 미결 > 승인 전 > 확정 > 그 밖(위임 · 따름))
- 참조 문서 — 기획서 색인(PPT) · 시스템 문서
- 문장은 모두 기획서에서 옮기며, 이 생성기에서 새 규칙을 더하지 않습니다. 개요 첫 문단만 고정 문장입니다.
- 결과는 생성물입니다. 손으로 고치지 않고, 기획서가 바뀌면 다시 만듭니다.

사용: python3 scripts/docs/build-overview-brief.py [--check]   (--check: 지금 파일과 다르면 쓰지 않고 끝 코드 1)
"""
from pathlib import Path
import re, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brief_md import POLICY_ID, normalize, brief_key, brief_text, cells, is_rule, policy_table_rows, read, rule_text, screen_names, split_out, status_parts, tight  # noqa: E402  markcont 방식 기획서를 옛 모양으로 읽음

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project  # noqa: E402  project.json

PROJECT = Path(__file__).resolve().parents[2]
BRIEF = PROJECT / 'brief'
OUT = BRIEF / '00_overview.md'
project.utf8_output()
SERVICE = project.value('service_name')
SKIP = ('README', 'overview', 'screen-ui')
ID = POLICY_ID


def kind(status):
    """상태 칸 → 세는 칸. 섞이면 덜 정해진 쪽. 괄호 안에 적은 까닭은 세지 않음."""
    words = [s for s, _ in status_parts(status)]
    return next((k for k in ('미결', '승인 전', '확정') if k in words), '그 밖')


SCREENS = sorted((n for n in screen_names(BRIEF / '00-1_screen-ui.md') or () if n.endswith(')')), key=len, reverse=True)   # 「설정 화면(웹)」처럼 괄호까지가 이름인 화면


def no_paren(s):
    """괄호 설명을 뺍니다(겹친 괄호 포함). 화면 목록에 괄호째 있는 이름은 남깁니다."""
    s = re.sub(r'\s+(?=\((?:%s)\))' % '|'.join({re.escape(n[n.rindex('(') + 1:-1]) for n in SCREENS}), '', s) if SCREENS else s
    for i, n in enumerate(SCREENS):
        s = s.replace(tight(n), '\0%d\0' % i)
    prev = None
    while prev != s:
        prev, s = s, re.sub(r'\s*\([^()]*\)', '', s)
    return re.sub('\0(\\d+)\0', lambda m: SCREENS[int(m.group(1))], s).strip()


def esc(s):
    return re.sub(r'(?<!\\)\|', r'\\|', s)


def readme_order():
    """기획서 README 「기능별 목차」 → [(번호, 이름, 기획서 키 또는 None, 덧붙인 설명, 깊이)].

    번호는 파일 번호를 씁니다(`02-1_이름` → 2.1). 기획서가 없는 묶음 줄은 목차에 적은 번호를 씁니다."""
    out, counters = [], []
    for line in read(BRIEF / 'README.md').splitlines():
        m = re.match(r'^( *)(\d+)\. \*\*(.+?)\*\*(.*)$', line)
        if not m:
            continue
        depth = len(m.group(1)) // 3
        counters = counters[:depth + 1]
        while len(counters) < depth + 1:
            counters.append(0)
        counters[depth] = int(m.group(2))
        rest = m.group(4)
        link = re.search(r'\[[^\]]*\]\(([\w-]+)\.md\)', rest)
        tail = rest[link.end():].strip(' ·') if link else ''
        num = re.match(r'^(\d{2}(?:-\d+)*)_', link.group(1)) if link else None
        if num:
            counters = [int(n) for n in num.group(1).split('-')]
        out.append(('.'.join(map(str, counters)), m.group(3).strip(), link.group(1) if link else None, tail, depth))
    return out


def parse(key):
    raw = brief_text(BRIEF / f'{key}.md')
    text = normalize(raw)
    lines = text.split('\n')
    title = next(l[2:].strip() for l in lines if l.startswith('# '))
    b = {'key': key, 'name': re.sub(r'\s*기획서$', '', title),
         'intro': [], 'features': [], 'ops': [], 'sys': [], 'place': [], 'in': [], 'out': [], 'goal': [], 'intent': [], 'policy': [], 'data': [], 'message': [],
         'tabs': re.findall(r'^== (.+)$', raw, re.M)}  # 세부 기능 탭 이름(역할 그대로) — 개요 기능 표가 없을 때 씀
    sec, head, fence, card = '', None, None, ''
    for l in lines:
        if fence is not None:  # 개요의 코드 블록(흐름도)은 블록째 옮김
            fence.append(l)
            if l.startswith('```'):
                b['intro'].append('\n'.join(fence) + '\n')
                fence = None
            continue
        if sec == '개요' and l.startswith('```') and not b['features'] and not b['ops'] and not b['sys']:
            fence = ['', l]
            continue
        if l.startswith('## '):
            sec, head = l[3:].strip(), None
            continue
        if not l.startswith('|'):
            head = None
            if sec == '데이터 정의' and re.fullmatch(r'\*\*.+\*\*', l):
                card = l.strip('*')
            if sec == '개요' and l.strip() and not b['features'] and not b['ops'] and not b['sys'] and not l.startswith(('**', '>')):
                if l.startswith('  ') and b['intro'] and b['intro'][-1].startswith(('- ', '  ')):  # 단계 묶음 목록의 다음 줄 글 · 번호 목록의 이어지는 줄을 위해 들여쓰기를 그대로
                    b['intro'].append(l.rstrip())
                else:
                    if not l.startswith('- ') and b['intro'] and b['intro'][-1].startswith(('- ', '  ')):  # 목록 다음의 보통 문장은 빈 줄로 띄워 목록에 붙지 않게
                        b['intro'].append('')
                    b['intro'].append(l.strip())
            m = re.match(r'^( *)- (.+)$', l)
            if sec == '노출 위치' and m:
                b['place'].append((len(m.group(1)) // 2, m.group(2).strip()))
            continue
        cs = cells(l)
        if head is None:
            head = cs
            continue
        if is_rule(cs):
            continue
        if sec == '개요' and head[:2] in (['주요 기능', '정의'], ['유저 기능', '정의']):
            b['features'].append(cs)
        elif sec == '개요' and head[:2] in (['운영 기능', '정의'], ['운영 설정', '정의']):  # 머리 「운영 기능」(옛 「운영 설정」도 읽음) · 개요를 유저 기능 · 운영 설정 두 표로
            b['ops'].append(cs)
        elif sec == '개요' and head[:2] == ['시스템 기능', '정의']:  # 시스템 기능 표
            b['sys'].append(cs)
        elif sec == '목표 및 의도' and head[:1] == ['목표']:  # 목표 표(한 행)를 의도 표와 나눔
            b['goal'].append(cs + [''] * (2 - len(cs)))
        elif sec in ('목표·의도', '목표 및 의도') and head[:1] == ['의도']:  # 장 이름 「목표 및 의도」
            b['intent'].append(cs + [''] * (3 - len(cs)))
        elif sec == '메시지' and head[0] == '메시지':
            b['message'].append(cs + [''] * (2 - len(cs)))
        elif sec == '데이터 정의' and head[0] == '필드' and head[-1] == '상태' and len(cs) == len(head):
            b['data'].append((card, cs[0], cs[-1]))
        elif sec in ('정책', '진입 동작', '이탈 동작') and cs and ID.match(cs[0]):
            row = {'id': cs[0], 'status': cs[-1], 'head': head, 'cells': cs}
            b['policy' if sec == '정책' else ('in' if sec == '진입 동작' else 'out')].append(row)
    return b


def place_summary(items):
    """노출 위치 목록 → [(놓이는 곳, 안에 놓이거나 열리는 UI)] — 맨 위 줄마다 한 행."""
    nodes = []
    stack = []
    for depth, text in items:
        depth = min(depth, len(stack))
        stack = stack[:depth]
        node = {'text': no_paren(text), 'kids': []}
        (stack[-1]['kids'] if stack else nodes).append(node)
        stack.append(node)
    rows = []
    for root in nodes:
        chain, cur = [root['text']], root
        while len(cur['kids']) == 1:
            cur = cur['kids'][0]
            if cur['text'] not in opens(chain[-1]):      # 하는 일 줄이 여는 화면을 바로 아래에 또 적었으면 한 번만
                chain.append(cur['text'])
        rows.append((' › '.join(chain), ' / '.join(uniq(below(cur))) or '—'))
    return rows


def opens(text):
    """「{하는 일} → {화면} · {화면}」이 여는 화면들과 그 줄 자신."""
    return [text, *(x.strip() for x in split_out(split_out(text, '→')[-1], ' · '))]


def below(node):
    """갈라진 곳 아래에서 열리는 것 — 더 깊이 열리는 화면까지 적은 순서대로."""
    out = []
    for kid in node['kids']:
        out += ([] if kid['text'] in opens(node['text']) else [kid['text']]) + below(kid)
    return out


def uniq(values):
    out = []
    for v in values:
        if v and v != '—' and v not in out:
            out.append(v)
    return out


def col(row, name):
    """진입 · 이탈 행에서 이름으로 칸 찾기(없으면 '')."""
    for i, h in enumerate(row['head']):
        if h == name and i < len(row['cells']):
            return row['cells'][i]
    return ''


def summary_of(row):
    """진입 · 이탈 행을 한 문장으로 — 「있는 곳 · 조작 → 도착」."""
    cs = row['cells']
    body = [c for c in cs[1:-2] if c and c != '—']
    arrive = cs[-2] if len(cs) >= 3 else ''
    return ' · '.join(body) + (' → ' + arrive if arrive else '')


def standards():
    """시스템 문서(standards/) → [{'name', 'file', 'rules': [{'id', 'text', 'status'}]}]. 글은 ID와 상태 사이의 칸을 이어 씁니다."""
    out = []
    for path in sorted((PROJECT / 'standards').glob('*.md')):
        if path.name == 'README.md':
            continue
        text = read(path)
        out.append({'name': next((ln[2:].strip() for ln in text.splitlines() if ln.startswith('# ')), path.stem), 'file': path.name,
                    'rules': [{'id': cs[0], 'text': ' · '.join(c for c in cs[1:-1] if c and c != '—'), 'status': cs[-1]}
                              for _, cs in policy_table_rows(text) if POLICY_ID.match(cs[0])]})
    return out


def left_rows(label, briefs, shared, state):
    """아직 정하지 않은 것 — 상태가 state인 행 → [(문서, ID, 글, 상태 칸)]. 데이터 정의의 필드는 카드와 상태마다 한 줄로 모읍니다."""
    out = []
    for k, b in briefs.items():
        out += [(label[k], r['id'], rule_text(r['head'], r['cells']) if r in b['policy'] else summary_of(r), r['status'])
                for r in b['in'] + b['out'] + b['policy'] if kind(r['status']) == state]
        fields = {}
        for card, name, status in b['data']:
            if kind(status) == state:
                fields.setdefault((card, status), []).append(name)     # 상태 칸의 까닭이 다르면 줄을 나눔
        out += [(label[k], '데이터', '「%s」의 %s' % (card, ' · '.join(names)), status) for (card, status), names in fields.items()]
    return out + [('시스템 · ' + s['name'], r['id'], r['text'], r['status']) for s in shared for r in s['rules'] if kind(r['status']) == state]


def settled_rows(label, briefs, shared):
    """정해진 정책 한 줄씩 → [(문서, ID, 글, 상태 칸)]. 「따름」만 적은 행은 따르는 쪽에 있어 뺌."""
    def good(status):
        words = {s for s, _ in status_parts(status)}
        return kind(status) in ('확정', '그 밖') and words - {'따름'}
    return ([(label[k], r['id'], rule_text(r['head'], r['cells']), r['status']) for k, b in briefs.items() for r in b['policy'] if good(r['status'])]
            + [('시스템 · ' + s['name'], r['id'], r['text'], r['status']) for s in shared for r in s['rules'] if good(r['status'])])


def build():
    order = readme_order()
    keys = [k for _, _, k, _, _ in order if k]
    lost = [k for k in keys if not (BRIEF / f'{k}.md').is_file()]
    if lost:
        raise SystemExit('brief/README.md 「기능별 목차」가 없는 파일을 가리킵니다: ' + ' · '.join(f'{k}.md' for k in lost))
    keys += sorted(p.stem for p in BRIEF.glob('*.md') if brief_key(p.stem) not in SKIP and p.stem not in keys)
    briefs, shared = {k: parse(k) for k in keys}, standards()
    no = {k: n for n, _, k, _, _ in order if k}
    label = {k: (no[k] + ' ' if k in no else '') + briefs[k]['name'] for k in keys}

    L = ['<!-- 생성물 · 손으로 고치지 않음 — python3 scripts/docs/build-overview-brief.py -->',
         '', '# 전체 기획서', '',
         '- 문서 상태: 생성물 · 정본 아님 — 기획서 %d개에서 모음 · 손으로 고치지 않음' % len(keys),
         '- 만드는 법: `python3 scripts/docs/build-overview-brief.py` (기획서를 고친 뒤 다시 만듭니다 · `--check`로 대조)',
         '', '## 개요', '',
         (f'「{SERVICE}」 ' if SERVICE else '') + '제품 전체를 한 문서로 보는 요약입니다. 어떤 제품인지는 [README](../README.md) 첫머리에 있습니다.',
         '기획서 %d개의 개요 · 유저가 보는 화면 · 진입 · 이탈 동작 · 목표·의도 · 정책 상태를 모았으며, 기능마다 정본은 각 기획서입니다.' % len(keys),
         *(['런칭 후 과제는 [로드맵](../roadmap/README.md)을 따릅니다.'] if project.uses('로드맵') else []),
         '', '**기능 목차** — 기획서 README의 목차 순서입니다.', '']
    for n, name, key, tail, depth in order:
        link = f' — [{briefs[key]["name"]} 기획서]({key}.md)' if key else ''
        L.append('  ' * depth + f'- **{n} {name}**{link}' + (f' · {tail}' if tail else ''))
    for k in keys:
        b = briefs[k]
        L += ['', f'**{label[k]}**', '']
        intro = [s for s in b['intro'] if not s.startswith(('이 기획서는 ', '해당 문서는 '))]  # 문서가 무엇을 다루는지 알리는 문장은 요약이 아님
        if intro:
            L += intro + ['']
        if b['ops']:  # 운영 설정 표를 먼저(작성 규칙)
            L += ['| 운영 기능 | 정의 |', '|---|---|'] + [f'| {r[0]} | {r[1] if len(r) > 1 else ""} |' for r in b['ops']] + ['']
        if b['features']:  # 모든 기능이 시스템 기능이면 유저 기능 표 없음
            L += ['| 유저 기능 | 정의 |' if b['ops'] or b['sys'] else '| 주요 기능 | 정의 |', '|---|---|'] + [f'| {r[0]} | {r[1] if len(r) > 1 else ""} |' for r in b['features']] + ['']
        if not (b['ops'] or b['features'] or b['sys']) and b['tabs']:  # 기능 표 없는 기획서
            L += ['세부 기능: ' + ' · '.join(b['tabs']), '']
        if b['sys']:  # 시스템 기능 표는 유저 기능 표 뒤
            L += ['| 시스템 기능 | 정의 |', '|---|---|'] + [f'| {r[0]} | {r[1] if len(r) > 1 else ""} |' for r in b['sys']] + ['']
        while L and L[-1] == '':
            L.pop()

    # 노출 위치
    L += ['', '## 유저가 보는 화면', '',
          '기획서마다 유저가 보는 화면 목록을 요약했습니다. 위 줄이 하나뿐인 동안 「›」로 잇고, 갈라지는 곳부터는 그 아래에서 열리는 것을 모두 모았습니다(괄호 설명은 뺌).',
          '', '| 기획서 | 놓이는 곳 | 안에 놓이거나 열리는 UI |', '|---|---|---|']
    for k in keys:
        for where, kids in place_summary(briefs[k]['place']):
            L.append(f'| {label[k]} | {esc(where)} | {esc(kids)} |')

    # 메시지 — 화면이 없는 제품이 두는 장
    said = [(k, r) for k in keys for r in briefs[k]['message']]
    if said:
        L += ['', '## 메시지', '', '기획서마다 제품이 보내는 메시지와 나가는 때입니다.', '', '| 기획서 | 메시지 | 언제 나감 |', '|---|---|---|']
        L += [f'| {label[k]} | {r[0]} | {r[1] or "—"} |' for k, r in said]

    # 진입 · 이탈
    L += ['', '## 진입 동작', '', '기획서마다 들어오는 곳입니다(겹치는 곳은 한 번 · 괄호 설명은 뺌).', '',
          '| 기획서 | 진입 | 들어오는 곳 |', '|---|---|---|']
    for k in keys:
        rows = briefs[k]['in']
        L.append(f'| {label[k]} | {len(rows)} | {" / ".join(uniq(no_paren(col(r, "들어오는 곳")) for r in rows)) or "—"} |')
    L += ['', '## 이탈 동작', '', '기획서마다 나간 뒤의 도착입니다(겹치는 도착은 한 번 · 괄호 설명은 뺌 · 정해지지 않은 도착은 빼고 미결 정책에 있음).', '',
          '| 기획서 | 이탈 | 도착 |', '|---|---|---|']
    for k in keys:
        rows = briefs[k]['out']
        L.append(f'| {label[k]} | {len(rows)} | {" / ".join(uniq(no_paren(col(r, "도착")) for r in rows)) or "—"} |')

    # 목표·의도
    L += ['', '## 목표·의도', '']
    goal_keys = [k for k in keys if briefs[k]['goal']]
    if goal_keys:
        L += ['기획서마다 목표 표의 행입니다(목표 표가 있는 기획서만).', '', '| 기획서 | 목표 |', '|---|---|']
        for k in goal_keys:
            for r in briefs[k]['goal']:
                L.append(f'| {label[k]} | {r[0]} |')
        L.append('')
    stated = any(r[2] for k in keys for r in briefs[k]['intent'])     # 옛 모양 기획서에만 있는 상태 칸
    L += ['기획서마다 의도 표의 행입니다.' + (' 상태 칸이 없는 기획서는 「—」입니다.' if stated else ''), '',
          '| 기획서 | 의도 | 내용 |' + (' 상태 |' if stated else ''), '|---|---|---|' + ('---|' if stated else '')]
    for k in keys:
        for r in briefs[k]['intent']:
            L.append(f'| {label[k]} | {r[0]} | {r[1]} |' + (f' {r[2] or "—"} |' if stated else ''))

    # 정책
    L += ['', '## 정책', '',
          '정책 · 진입 · 이탈 행' + (' · 시스템 문서의 규칙' if shared else '') + '을 상태 칸으로 셉니다. 한 행에 상태가 섞이면 덜 정해진 쪽(미결 > 승인 전 > 확정)으로 세고, 위임 · 「…를 따름」은 그 밖으로 셉니다.',
          '', '**상태별 행 수**', '',
          '| 기획서 | 정책 | 확정 | 승인 전 | 미결 | 진입 · 이탈 | 확정 | 승인 전 | 미결 | 그 밖(위임 · 따름) |',
          '|---|---|---|---|---|---|---|---|---|---|']
    tot = [0] * 9
    for k in keys:
        b = briefs[k]
        pol, io = b['policy'], b['in'] + b['out']
        n = [len(pol)] + [sum(kind(r['status']) == s for r in pol) for s in ('확정', '승인 전', '미결')]
        n += [len(io)] + [sum(kind(r['status']) == s for r in io) for s in ('확정', '승인 전', '미결')]
        n += [sum(kind(r['status']) == '그 밖' for r in pol + io)]
        tot = [a + c for a, c in zip(tot, n)]
        L.append(f'| {label[k]} | ' + ' | '.join(map(str, n)) + ' |')
    for s in shared:
        n = [len(s['rules'])] + [sum(kind(r['status']) == x for r in s['rules']) for x in ('확정', '승인 전', '미결')] + [0] * 4
        n += [sum(kind(r['status']) == '그 밖' for r in s['rules'])]
        tot = [a + c for a, c in zip(tot, n)]
        L.append(f"| 시스템 · {s['name']} | " + ' | '.join(map(str, n)) + ' |')
    L.append('| **합계** | ' + ' | '.join(f'**{x}**' for x in tot) + ' |')
    for state, what in (('미결', '아직 정하지 않은 것입니다. 정하면 그 문서부터 고친 뒤 이 문서를 다시 만듭니다.'),
                        ('승인 전', '적어 두었지만 결정권자가 아직 확인하지 않은 것입니다.')):
        L += ['', f'**{state}** — {what} 데이터 정의의 필드는 ID 칸에 「데이터」로 적었습니다.', '',
              '| 기획서 | ID | 내용 | 상태 |', '|---|---|---|---|']
        L += ['| %s |' % ' | '.join(row) for row in left_rows(label, briefs, shared, state)] or ['| — | — | — | — |']
    L += ['', '**정해진 정책** — 확정했거나 값을 위임한 정책입니다. 진입 · 이탈 행과, 다른 정책을 「따름」인 행은 뺐습니다.', '',
          '| 기획서 | ID | 내용 | 상태 |', '|---|---|---|---|']
    L += ['| %s |' % ' | '.join(row) for row in settled_rows(label, briefs, shared)] or ['| — | — | — | — |']

    # 참조 문서
    slides = project.uses('기획서 PPT')
    L += ['', '## 참조 문서', '', '| 번호 | 기획서 |' + (' PPT |' if slides else ''), '|---|---|' + ('---|' if slides else '')]
    for k in keys:
        L.append(f"| {no.get(k, '—')} | [{briefs[k]['name']} 기획서]({k}.md) |" + (f' brief-{brief_key(k)}.pptx |' if slides else ''))
    L += ['', '| 문서 | 볼 내용 |', '|---|---|']
    L += [f"| [{s['name']}](../standards/{s['file']}) | 여러 기획서가 함께 쓰는 시스템 규칙 {len(s['rules'])}개 |" for s in shared]
    L += ['| [기획서 사용 안내](README.md) | 기능별 목차 · 읽는 기준 · 다시 만드는 방법 |',
          '| [기획서 작성 규칙](../rules/brief-writing.md) | 장 순서 · 정책 상태 · 정책 ID |']
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('사용: python3 scripts/docs/build-overview-brief.py [--check]')
    text = build()
    if '--check' in sys.argv:
        same = OUT.exists() and OUT.read_text(encoding='utf-8') == text
        print('전체 기획서가 기획서와 맞습니다' if same else '전체 기획서가 낡았습니다 — 다시 만드세요')
        sys.exit(0 if same else 1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('wrote', OUT.relative_to(PROJECT))
