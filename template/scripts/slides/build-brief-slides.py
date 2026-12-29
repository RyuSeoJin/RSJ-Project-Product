"""기획서(brief/*.md)를 읽어 기획서 PPT를 만듭니다.
기획서만 읽습니다. 정본 규칙을 새로 가져오거나 고쳐 쓰지 않습니다.
글 상자 · 표 높이 · 표지 부품은 slide_parts.py에 있습니다. python-pptx가 필요합니다(python3 -m pip install python-pptx).

쪽 구성: 표지 → 개요 → 목표 및 의도 → 유저가 보는 화면(들여 쓴 위계 트리) → 메시지 → 세부 기능 → 진입 · 이탈 동작
→ 정책 → 데이터 정의 → 구현 필수 정보 → 앱 대조 → 참조 문서. 기획서에 없는 장은 쪽을 두지 않습니다.
- 소제목(굵은 줄) 묶음은 쪽 사이에서 나누지 않고, 지금 쪽에 다 들어가지 않으면 다음 쪽에서 한 번에 보여 줍니다.
  묶음이 한 쪽보다 길면 표를 행 단위로 나눠 다음 쪽에 잇고, 이어지는 쪽에는 소제목 뒤에 「(이어서)」를 붙입니다.
- 같은 장이 여러 쪽이면 제목 뒤에 작은 글자로 「(N/전체)」를 붙입니다. 글자를 줄여 밀어 넣지 않습니다.
- 기획서 머리 목록(정본 ID · 개정 · 대조 기준), 정책 · 앱 대조의 상태 · 판정 뜻풀이 표
  (「상태 | 뜻」 · 「판정 | 뜻」)는 작성 규칙(rules/brief-writing.md)과 같은 글이라 PPT에 그리지 않습니다.
- 노출 위치 · 흐름의 목록은 한 줄을 상자 하나로, 들여 쓴 줄을 오른쪽으로 들여 그리고 위 상자에서 선을 잇습니다.
  한 단에 다 들어가지 않으면 두 단으로, 그래도 넘치면 다음 쪽에 잇고 이어지는 단 위에 위 줄들을 작게 적습니다.
- 번호 목록은 들여 쓴 단계를 살려 「1.」 · 「1.1.」로 매깁니다. 흐름도는 그리지 않으므로 「전체 흐름은 아래와 같습니다」와 흐름도의 색 설명 문장도 뺍니다.
- 본문의 그림은 시안 카드로 넣고(가로로 긴 그림은 두 칸), 그림 파일이 없거나 넣을 수 없는 형식이면 문제로 알립니다.
- 코드 블록의 글은 그대로 넣습니다. 흐름도 블록(`flow` · `요약흐름`)은 그림이라 뺍니다.
- 링크는 글자가 아니라 상자(도형)에 겁니다. 피그마 링크 한 줄이 상자 하나입니다.
- 넘침은 그리기 전에 글 높이를 어림해 막고, 블록 하나가 한 쪽보다 길면 SystemExit로 멈춥니다.

사용: python3 scripts/slides/build-brief-slides.py [--src brief] [--out google-slides/brief] [기획서 …]
      기획서는 `01_notice` · `brief/01_notice.md` · `notice` 모두 됩니다. 주지 않으면 src의 README.md를 뺀 모든 기획서를 만들고, 기획서가 없어진 옛 PPT를 알립니다.
"""
from pathlib import Path
import hashlib, html, json, re, sys, zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'docs')]
from brief_md import LINK_TARGET, normalize, brief_key, brief_file, brief_name, brief_text, cells  # noqa: E402  markcont 방식 기획서를 옛 모양으로 읽음
PROJECT = HERE.parents[1]
SRC = PROJECT / 'brief'
OUT = PROJECT / 'google-slides/brief'

try:
    import slide_parts as v1  # noqa: E402  공통 부품
except ModuleNotFoundError as e:
    if e.name != 'pptx':
        raise
    raise SystemExit('python-pptx가 없습니다 — `python3 -m pip install python-pptx`로 설치한 뒤 다시 실행합니다')
kit = v1.kit
from pptx.util import Inches, Pt

clean, runs_text, para_h, table_h = v1.clean, v1.runs_text, v1.para_h, v1.table_h
BS = v1.BS
LEFT_X, FULL_W, BOTTOM, REF_BOTTOM = v1.LEFT_X, v1.FULL_W, v1.BOTTOM, v1.REF_BOTTOM
OVERVIEW_W = v1.OVERVIEW_W

TOP = 1.5                   # 흐름 띠가 없어 본문이 제목 바로 아래에서 시작합니다
SIZE = dict(v1.SIZE, h2=15, overview=15, overview_table=11, link=10, tree=10, card=11, card_sub=9.5)
LEGEND_HEADS = {('상태', '뜻'), ('판정', '뜻')}     # 작성 안내의 뜻풀이 표 — PPT에 그리지 않음
TREE_SECTIONS = {'노출 위치': 'place', '흐름': 'flow', '흐름도': 'flow'}
# 쪽 묶음 — (쪽 제목, 기획서 장들). 「노출 위치」는 normalize가 돌려주는 「유저가 보는 화면」의 옛 이름입니다. 한 쪽 묶음에 장이 둘 이상이면 장 이름을 쪽 안 제목(h2)으로 둡니다
PAGES = [('개요', ['개요']), ('유저가 보는 화면', ['노출 위치', '유저가 보는 화면']), ('메시지', ['메시지']), ('진입 · 이탈 동작', ['진입 동작', '이탈 동작']),
         ('목표·의도', ['목표·의도']), ('정책', ['정책']), ('구현 필수 정보', ['구현 필수 정보']), ('흐름', ['흐름']),
         ('화면', ['화면']), ('앱 대조', ['앱 대조']), ('참조 문서', ['참조 문서'])]
# 새 장 순서(전체 구조 → 컴포넌트별 규칙) — 「화면 구성」 장이 있는 기획서는 이 순서로 쪽을 만듦
PAGES_NEW = [('개요', ['개요']), ('목표 및 의도', ['목표 및 의도']), ('유저가 보는 화면', ['노출 위치']), ('메시지', ['메시지']), ('흐름도', ['흐름도']), ('세부 기능', ['세부 기능']),
             ('화면 구성', ['화면 구성']), ('진입 · 이탈 동작', ['진입 동작', '이탈 동작']), ('정책', ['정책']),
             ('데이터 정의', ['데이터 정의']), ('구현 필수 정보', ['구현 필수 정보']), ('화면 상세', ['화면 상세']),
             ('앱 대조', ['앱 대조']), ('참조 문서', ['참조 문서'])]
TREE_INDENT = 0.36          # 트리 한 단의 들여쓰기
TREE_GAP = 0.06             # 트리 상자 사이
TREE_PAD = 0.09             # 트리 상자 위아래 여백(합)
COL_GAP = 0.45              # 트리 두 단 사이
SLOT_W = 2.18               # 시안 그림 칸 폭 — 한 쪽에 다섯 칸
SLOT_GAP = 0.3
MAX_SLOTS = 5
IMG_MAX_H, IMG_MIN_H = 3.9, 2.2
# 흐름도 색 설명 문장(rules/brief-writing.md 「흐름 소개 한 줄」) — PPT에는 흐름도를 그리지 않으므로 뺌
FLOW_INTRO = re.compile(r'^[^.]*전체 흐름은 아래와 같습니다\.')
FLOW_COLORS = re.compile(r'\s*(?:보라색|초록색|회색)은 (?:운영|유저|시스템)[^.]*하는 일입니다\.')
GAL_TOP = 0.15              # 시안 카드 위 여백
CODE_LINES = 8              # 코드 블록을 한 덩이로 두는 줄 수 — 넘으면 나눠 다음 쪽에 이음
PICTURES = ('PNG', 'JPEG', 'GIF', 'BMP', 'TIFF')   # PowerPoint에 넣을 수 있는 그림 형식


# ── 기획서 읽기 ────────────────────────────────────────────────

def md_inline(s):
    """clean()과 같지만 앞뒤 빈칸을 남깁니다 — 굵은 글 조각을 이어 붙일 때 씁니다."""
    s = re.sub(r'\s*<br\s*/?>\s*', ' ', s.replace(BS + '~', '~').replace(BS + '|', '|'), flags=re.I)
    s = re.sub(r'!\[([^\]]*)\]' + LINK_TARGET, r'\1', s)
    s = re.sub(r'\[([^\]]+)\]' + LINK_TARGET, r'\1', s)
    s = s.replace('**', '')
    s = s.replace('](', '] (')   # 버튼 바로 뒤 괄호 설명(「[프로필](들어오는 곳 …)」) — 링크가 아니므로 한 칸 띄워 보입니다
    return re.sub(r'`([^`]*)`', r'\1', s)


def cln(s):
    return md_inline(s).strip()


def link_parts(raw):
    """「설명 [키](주소)」 조각들 → (앞 글, [(설명, 키, 주소)]). ` · `로 나뉜 조각마다 링크 하나를 봅니다."""
    m = re.match(r'([^:\[\]]+:)\s*(.*)$', raw)
    label, rest = (m.group(1), m.group(2)) if m else ('', raw)
    plain, links = [], []
    for part in rest.split(' · '):
        found = list(v1.WEB_LINK.finditer(part))
        if not found:
            plain.append(cln(part))
            continue
        desc = cln(part[:found[0].start()])
        if desc.startswith('피그마'):
            if '피그마' not in plain:
                plain.insert(0, '피그마')
            desc = desc[3:].strip()
        for k, f in enumerate(found):
            links.append((desc if k == 0 else '', f.group(1), f.group(2).strip('<>')))
    head = ' '.join(x for x in [cln(label), ' · '.join(p for p in plain if p)] if x)
    return head, links


def parse(path):
    text = normalize(brief_text(path))
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)       # 맨 위 CHANGELOG 주석
    doc = {'title': '', 'sections': []}
    sec, table, fence, code = None, None, '', None
    nums = {}                    # 들여쓰기 단계 → 지금 번호(번호 목록)
    for raw in text.split('\n'):
        line = raw.rstrip()
        m = re.match(r'^\s*(`{3,})\s*(\S*)', line)
        if fence:
            if m and len(m.group(1)) >= len(fence) and not m.group(2):
                while code and not code[-1].strip():
                    code.pop()
                if sec is not None:
                    sec['blocks'] += [{'kind': 'code', 'text': '\n'.join(code[i:i + CODE_LINES])} for i in range(0, len(code or []), CODE_LINES)]
                fence, code = '', None
            elif code is not None:
                code.append(line)
            continue
        if m:
            fence, code, table = m.group(1), None if m.group(2) in ('flow', '요약흐름') else [], None
            continue
        if line.startswith('|'):
            if re.fullmatch(r'\|[\s|:-]+\|', line):
                continue
            if sec is None:
                continue
            if table is None:
                table = {'kind': 'table', 'head': cells(line), 'rows': []}
                sec['blocks'].append(table)
            else:
                table['rows'].append(cells(line))
            continue
        table = None
        if line.startswith('# '):
            doc['title'] = cln(line[2:])
            continue
        if line.startswith('## '):
            nums = {}
            sec = {'name': cln(line[3:]), 'blocks': []}
            doc['sections'].append(sec)
            continue
        if sec is None:          # 머리(시범 안내 · 정본 ID 목록) — PPT에 그리지 않음
            continue
        s = line.strip()
        if not s or s == '---':
            continue
        m = re.match(r'^( *)(?:[-*]|(\d+)[.)]) (.+)$', line)
        if m:
            depth = len(m.group(1)) // 2
            item = {'kind': 'item', 'depth': depth, 'raw': m.group(3)}
            nums = {d: n for d, n in nums.items() if d < depth or (d == depth and m.group(2))}
            if m.group(2):       # 번호는 Markdown처럼 첫 번호부터 차례로 — 모두 「1.」로 적은 목록도 1 · 2 · 3
                nums[depth] = nums[depth] + 1 if depth in nums else int(m.group(2))
                item['num'] = ''.join('%d.' % nums[d] for d in sorted(nums))
            sec['blocks'].append(item)
            continue
        nums = {}
        if v1.IMAGE.search(s) and not v1.IMAGE.sub('', s).strip():
            sec['blocks'].append({'kind': 'image', 'images': v1.images_of(s)})
            continue
        m = re.match(r'^\*\*(.+?)\*\*(.*)$', s)
        if m:
            label, rest = cln(m.group(1)), m.group(2).strip()
            if label in ('유저 행동:', '운영 행동:'):      # 기능 소제목에 딸린 줄 — 소제목으로 두면 기능 이름과 다른 쪽으로 갈림
                sec['blocks'].append({'kind': 'para', 'text': label + ' ' + cln(rest)})
                continue
            desc = ''
            if rest.startswith('—'):
                desc = cln(rest[1:])
            elif rest:
                label += cln(rest) if rest.startswith('(') else ' ' + cln(rest)
            sec['blocks'].append({'kind': 'head', 'text': label})
            if desc:
                sec['blocks'].append({'kind': 'para', 'text': desc, 'size': 11, 'desc': True})
            continue
        if s.startswith('> '):
            s = s[2:]
        sec['blocks'].append({'kind': 'para', 'text': cln(s)})
    m = re.match(r'(.+?)\s*\(([^()]+)\)$', doc['title'])
    doc['name'], doc['tag'] = (m.group(1), m.group(2)) if m else (doc['title'], '')
    return doc


def usable(images, base, problems):
    """그림 → [(설명, 파일)]. 넣을 수 없는 것은 빼고 까닭을 problems에 적습니다."""
    from PIL import Image
    out = []
    for alt, src in images:
        path, why = (base / src).resolve(), ''
        if re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:', src):
            why = '인터넷 주소의 그림은 넣지 않음'
        elif not path.is_file():
            why = '없는 그림'
        else:
            try:
                with Image.open(path) as im:
                    why = '' if im.format in PICTURES else '%s 형식은 PowerPoint에 넣을 수 없음(PNG로 바꿈)' % im.format
            except OSError:
                why = '%s 파일은 PowerPoint에 넣을 수 없음(PNG로 바꿈)' % (path.suffix.lstrip('.').upper() or '이')
        if why:
            problems.append('%s: %s' % (why, src))
        else:
            out.append((cln(alt), path))
    return out


def gallery_of(table, base, problems):
    """「단계 | 캡처(시안) | (피그마) | 관련 정책」 표 → 시안 카드."""
    head = table['head']
    pol = len(head) - 1 if head[-1] == '관련 정책' else None
    cards = []
    for r in table['rows']:
        r = r + [''] * (len(head) - len(r))
        imgs, links = v1.screens_of([c for i, c in enumerate(r) if i not in (0, pol)])
        cards.append({'name': cln(r[0]), 'policy': cln(r[pol]) if pol is not None else '',
                      'images': usable(imgs, base, problems),
                      'links': [(cln(d), k, u) for d, k, u in links]})
    return {'kind': 'gallery', 'cards': cards}


def is_gallery(table):
    h = table['head']
    return len(h) >= 2 and h[0] == '단계' and h[1] in ('캡처', '시안')


def prepare(doc, base):
    """장 블록 → 그릴 블록. 목록은 글머리 · 링크 줄로, 뜻풀이 표는 빼고, 시안 표는 카드로 바꿉니다."""
    problems = doc['problems'] = []
    for sec in doc['sections']:
        out = []
        tree = sec['name'] in TREE_SECTIONS
        sec['items'] = []
        title = None             # 바로 앞 소제목(설명 글만 뒤따른 동안)
        for b in sec['blocks']:
            if b['kind'] == 'head':
                if b['text'] == title:       # 노출 블록 제목은 블록 위 굵은 줄로도 읽혀 두 번 나옴 — 하나만 둠
                    continue
                title = b['text']
            elif not b.get('desc'):
                title = None
            if b['kind'] == 'para':
                text = FLOW_INTRO.sub('', FLOW_COLORS.sub('', b['text'])).strip()
                if not text:
                    continue
                b = dict(b, text=text)
            if b['kind'] == 'image':
                cards = [{'name': a, 'policy': '', 'images': [(a, p)], 'links': []} for a, p in usable(b['images'], base, problems)]
                if out and out[-1].get('pictures'):       # 이어진 그림은 나란히
                    out[-1]['cards'] += cards
                elif cards:
                    out.append({'kind': 'gallery', 'pictures': True, 'cards': cards})
                continue
            num = {'num': b['num']} if b.get('num') else {}
            if b['kind'] == 'item':
                if tree and num:
                    out.append({'kind': 'para', 'text': b['num'] + ' ' + cln(b['raw'])})
                elif tree:
                    sec['items'].append((b['depth'], cln(b['raw'])))
                elif re.search(r'\]\(https?://', b['raw']):
                    head, links = link_parts(b['raw'])
                    out.append({'kind': 'bullet', 'text': head, 'depth': b['depth'], **num})
                    out += [{'kind': 'link', 'desc': d, 'key': k, 'url': u, 'depth': b['depth'] + 1} for d, k, u in links]
                else:
                    out.append({'kind': 'bullet', 'text': cln(b['raw']), 'depth': b['depth'], **num})
            elif b['kind'] == 'table':
                if tuple(b['head'][:2]) in LEGEND_HEADS:
                    continue
                if is_gallery(b):
                    out.append(gallery_of(b, base, problems))
                    continue
                out.append({'kind': 'table', 'head': [cln(c) for c in b['head']],
                            'rows': [[cln(c) for c in r] + [''] * (len(b['head']) - len(r)) for r in b['rows']],
                            'raw': b['rows']})
            else:
                out.append(b)
        sec['draw'] = out
    return doc


# ── 글 폭 · 표 칸 ──────────────────────────────────────────────

def line_w(s, size):
    """한 줄 글 폭(in) — slidekit의 글자 폭 어림(자간 포함)."""
    return sum(kit._char_em(c) + kit.LETTER_SPACING for c in s) * size / 72.0


def col_widths(head, rows, w, size):
    """칸 폭 — 짧은 칸(ID · 상태 등)은 한 줄에 들어가는 폭을 주고, 남은 폭을 긴 칸들이 글 길이 비율로 나눕니다."""
    import math
    n = len(head)
    col = [[head[c]] + [r[c] for r in rows if c < len(r)] for c in range(n)]
    natural = [max(line_w(x, size + (1 if i == 0 else 0)) for i, x in enumerate(cs)) + 0.26 for cs in col]
    word = [max(max((line_w(t, size) for t in x.split()), default=0) for x in cs) + 0.26 for cs in col]
    if sum(natural) <= w:
        return [w * x / sum(natural) for x in natural]
    widths = [None] * n
    room = w
    # 짧은 칸부터 제 폭을 줍니다 — 남은 칸이 나눠 가질 폭이 너무 좁아지지 않는 동안만
    for c in sorted(range(n), key=lambda c: natural[c]):
        rest = [k for k in range(n) if widths[k] is None and k != c]
        if natural[c] <= w * 0.22 and (not rest or room - natural[c] >= 1.6 * len(rest)):
            widths[c] = natural[c]
            room -= natural[c]
    free = [c for c in range(n) if widths[c] is None]
    if free:
        weight = {c: math.sqrt(sum(len(x) for x in col[c][1:]) / max(1, len(col[c]) - 1) + 1) * math.sqrt(natural[c]) for c in free}
        for c in free:
            widths[c] = max(word[c], room * weight[c] / sum(weight.values()))
        over = sum(widths) - w
        if over > 0.001:        # 최소 폭을 지키느라 넘치면 가장 넓은 칸에서 깎습니다
            big = max(free, key=lambda c: widths[c])
            widths[big] -= over
    return widths


# ── 쪽 만들기 ──────────────────────────────────────────────────

class Builder(v1.Builder):
    def __init__(self, key, doc, src_dir):
        super().__init__(key, dict(doc, title=doc['name']))
        self.src = doc
        self.base = src_dir
        self.extents = {}          # 쪽 번호 → 그린 것의 아래 끝(어림)
        self.wanted = []           # 대조용 — 그려야 할 글

    # 공통 ───────────────────────────────────────
    def page(self, title, group):
        s = self.deck.slide(title, self.doc['title'])
        self.title_groups.setdefault(group, []).append(s)
        return s

    def reach(self, y):
        self.extents[self.deck.page] = max(self.extents.get(self.deck.page, 0), y)

    def cover(self):
        super().cover()
        if self.src['tag']:
            s = self.deck.prs.slides[-1]
            kit.text(s, 0.9, 4.3, 11.5, 0.45, self.src['tag'], size=16, color='C9D1D8', name='cover-tag')

    # 블록 높이와 그리기 ─────────────────────────────
    def measure(self, b, w):
        k = b['kind']
        if k == 'h2':
            return kit.line_height(SIZE['h2']) + 0.24
        if k == 'head':
            return kit.line_height(SIZE['head']) + 0.2
        if k == 'code':
            return sum(para_h(ln or ' ', w, SIZE['intro'], 0, 0) for ln in b['text'].split('\n')) + 0.14
        if k == 'para':
            return para_h(b['text'], w, b.get('size', SIZE['intro']), 0, 4) + 0.08
        if k == 'bullet':
            return para_h(b['text'], w - 0.28 * b['depth'], SIZE['intro'], self.mark_w(b), 3) + 0.05
        if k == 'link':
            return para_h(self.link_text(b), w - 0.28 * b['depth'], SIZE['link'], 0, 1) + 0.02
        if k == 'table':
            widths = self.widths(b, w)
            hh, rh = table_h(b['head'], b['rows'], widths, b.get('size', SIZE['table']))
            return hh + sum(rh) + 0.18
        if k == 'gallery':
            return self.gallery_need(b['cards'][:1])
        raise ValueError(k)

    def widths(self, b, w):
        if b.get('widths'):
            return [w * x / sum(b['widths']) for x in b['widths']]
        return col_widths(b['head'], b['rows'], w, b.get('size', SIZE['table']))

    @staticmethod
    def mark_w(b):
        """글머리 자리 폭(in) — 「1.1.」처럼 긴 번호는 넓게."""
        return max(0.24, line_w(b.get('num', ''), SIZE['intro']) + 0.1)

    @staticmethod
    def link_text(b):
        return (b['desc'] + ' ' if b['desc'] else '') + b['key'] + ' ↗'

    def draw(self, s, b, x, y, w, heads):
        k = b['kind']
        h = self.measure(b, w)
        if k == 'h2':
            kit.card_title(s, x, y + 0.04, w, b['text'] + ('  (이어서)' if b.get('cont') else ''), size=SIZE['h2'],
                           color=kit.SUB if b.get('cont') else kit.INK)
            self.rendered.append(b['text'])
        elif k == 'head':
            y += 0.06
            label = b['text'] + ('  (이어서)' if b.get('cont') else '')
            (kit.subhead if heads > 1 else kit.card_title)(s, x, y, w, label, size=SIZE['head'],
                                                           color=kit.SUB if b.get('cont') else kit.INK)
            self.rendered.append(b['text'])
        elif k == 'para':
            size = b.get('size', SIZE['intro'])
            runs_text(s, x, y, w, h, [{'runs': [(b['text'], size, False, kit.SUB)], 'space': 4}], name='para')
            self.rendered.append(b['text'])
        elif k == 'code':
            runs_text(s, x, y, w, h, [{'runs': [(ln or ' ', SIZE['intro'], False, kit.INK)], 'space': 0} for ln in b['text'].split('\n')], name='code')
            self.rendered.append(b['text'])
        elif k == 'bullet':
            d = b['depth']
            mark = kit.BULLET_MARKS[min(d, len(kit.BULLET_MARKS) - 1)]
            if b.get('num'):
                mark = b['num']
            runs = [(mark + '\t', SIZE['intro'], False, kit.ACCENT if d == 0 else kit.MUTED), (b['text'], SIZE['intro'], False, kit.INK)]
            runs_text(s, x + 0.28 * d, y, w - 0.28 * d, h, [{'runs': runs, 'indent': self.mark_w(b), 'space': 3}], name='bullet')
            self.rendered.append(b['text'])
        elif k == 'link':
            d = b['depth']
            runs = ([(b['desc'] + ' ', SIZE['link'], False, kit.SUB)] if b['desc'] else []) + [(b['key'] + ' ↗', SIZE['link'], False, kit.INK)]
            tb = runs_text(s, x + 0.28 * d, y, w - 0.28 * d, h, [{'runs': runs, 'space': 1}], name='figma-link')
            tb.click_action.hyperlink.address = b['url']
            self.rendered.append(b['key'])
        elif k == 'table':
            size = b.get('size', SIZE['table'])
            widths = self.widths(b, w)
            gf = kit.table(s, x, y + 0.04, w, widths, b['head'], b['rows'], size=size, row_h=0.34)
            self.bold_cells(gf, b, size)
            self.rendered += [c for r in b['rows'] for c in r] + b['head']
        self.reach(y + h)

    @staticmethod
    def bold_cells(gf, b, size):
        """칸 글의 **굵게**를 굵은 글 조각으로 — 앱 대조의 「다름」처럼 기획서가 강조한 곳."""
        raws = b.get('raw') or []
        for r, row in enumerate(b['rows'], 1):
            raw = raws[r - 1] if r - 1 < len(raws) else []
            for c, txt in enumerate(row):
                cell_raw = raw[c] if c < len(raw) else ''
                if '**' not in cell_raw:
                    continue
                para = gf.table.cell(r, c).text_frame.paragraphs[0]
                for run in list(para.runs):
                    para._p.remove(run._r)
                parts = [md_inline(p) for p in cell_raw.split('**')]
                parts[0], parts[-1] = parts[0].lstrip(), parts[-1].rstrip()
                for i, part in enumerate(parts):
                    if part:
                        run = para.add_run()
                        run.text = part
                        kit._font(run, size, i % 2 == 1, kit.TABLE['body_text'])

    def split_table(self, b, w, room, fresh=False):
        """표가 남은 자리에 다 들어가지 않으면 행을 나눕니다(머리줄은 다시 씁니다)."""
        widths = self.widths(b, w)
        hh, rh = table_h(b['head'], b['rows'], widths, b.get('size', SIZE['table']))
        used, n = hh + 0.18, 0
        for h in rh:
            if used + h > room:
                break
            used += h
            n += 1
        if n == 0 or (not fresh and n < min(3, len(b['rows']))):
            return None, b
        if len(b['rows']) - n == 1 and n > 3:
            n -= 1
        raw = b.get('raw') or []
        return dict(b, rows=b['rows'][:n], raw=raw[:n]), dict(b, rows=b['rows'][n:], raw=raw[n:])

    # 흐르는 쪽 ─────────────────────────────────
    @staticmethod
    def group(blocks):
        """묶음 번호와 들여쓰기 — 장 제목(h2) · 소제목부터 다음 장 제목 · 소제목 전까지가 한 묶음입니다.
        소제목이 둘 이상인 장은 ▼ 소제목 아래 블록을 소제목 글 줄에 맞춰 들입니다."""
        out, gid, in_head = [], 0, False
        for b in blocks:
            if b['kind'] == 'h2':
                in_head = False
                gid += 1
            elif b['kind'] == 'head':
                in_head = True
                gid += 1
            elif gid == 0:
                gid = 1
            ind = kit.TOGGLE_STEP if in_head and b['heads'] > 1 and b['kind'] != 'head' else 0
            out.append(dict(b, gid=gid, ind=ind))
        return out

    def flow(self, title, blocks):
        grouped = self.group(blocks)
        queue = list(grouped)
        shown = set()           # 제목 · 소제목을 이미 그린 묶음
        while queue:
            s = self.page(title, ('page', title))
            y, placed, last_gid = TOP, 0, None
            # 묶음이 쪽을 넘어 이어지면 새 쪽 맨 위에 그 소제목을 「(이어서)」로 다시 둡니다
            if queue[0]['kind'] not in ('head', 'h2') and queue[0]['gid'] in shown:
                queue.insert(0, dict(self.group_head(queue[0], grouped), cont=True))
            while queue:
                b = queue[0]
                x, w = LEFT_X + b['ind'], FULL_W - b['ind']
                if b['kind'] == 'gallery':
                    chunk, rest = self.gallery_split(b['cards'], BOTTOM - y)
                    if chunk is None:
                        if placed:
                            break
                        raise SystemExit('%s %s: 시안 카드 하나가 한 쪽에 들어가지 않습니다' % (self.key, title))
                    y = self.gallery(s, chunk, y)
                    placed += 1
                    last_gid = b['gid']
                    if rest:
                        queue[0] = dict(b, cards=rest)
                        break
                    queue.pop(0)
                    continue
                h = self.measure(b, w)
                # 묶음 첫 블록에서 — 묶음 전체가 지금 쪽에 들어가지 않고 새 쪽에는 들어가면 다음 쪽으로
                if placed and b['gid'] != last_gid:
                    grp = queue[:next((i for i, q in enumerate(queue) if q['gid'] != b['gid']), len(queue))]
                    need = sum(self.measure(q, FULL_W - q['ind']) for q in grp)
                    if y + need > BOTTOM and TOP + need <= BOTTOM:
                        break
                # 제목 · 소제목은 다음 블록과 떨어지지 않게 — 뒤따르는 설명 글과 첫 표(또는 그 첫 행들)까지 들어갈 때만 둡니다
                # 표를 소개하는 글도 표와 떨어지지 않게 둡니다
                intro = b['kind'] == 'para' and len(queue) > 1 and queue[1]['kind'] == 'table' and queue[1]['gid'] == b['gid']
                if placed and (b['kind'] in ('head', 'h2') or intro) and not self.can_follow(queue, BOTTOM - y - h):
                    break
                if placed and self.title_alone(queue, y + h):
                    break
                if y + h > BOTTOM:
                    if b['kind'] == 'table':
                        first, rest = self.split_table(b, w, BOTTOM - y, fresh=not placed)
                        if first is not None:
                            self.draw(s, first, x, y, w, b['heads'])
                            queue[0] = rest
                            break
                        if not placed:
                            raise SystemExit('%s %s: 표 한 행이 한 쪽보다 깁니다' % (self.key, title))
                    if placed:
                        break
                    raise SystemExit('%s %s: 블록 하나가 한 쪽보다 깁니다 — %s' % (self.key, title, b.get('text', b['kind'])[:30]))
                self.draw(s, b, x, y, w, b['heads'])
                if b['kind'] in ('head', 'h2'):
                    shown.add(b['gid'])
                queue.pop(0)
                y += h
                placed += 1
                last_gid = b['gid']

    def title_alone(self, queue, y):
        """아래에 다른 소제목이 바로 이어지는 제목 — 그 소제목 묶음이 다음 쪽으로 넘어가 제목만 남게 되면 True."""
        if len(queue) < 2 or any(q['kind'] not in ('head', 'h2') for q in queue[:2]):
            return False
        rest = queue[1:]
        grp = rest[:next((i for i, q in enumerate(rest) if q['gid'] != rest[0]['gid']), len(rest))]
        need = sum(self.measure(q, FULL_W - q['ind']) for q in grp)
        if y + need <= BOTTOM:
            return False
        return TOP + need <= BOTTOM or not self.can_follow(rest, BOTTOM - y - self.measure(rest[0], FULL_W))

    def can_follow(self, queue, room):
        for q in queue[1:]:
            if q['gid'] != queue[0]['gid']:
                return True
            w = FULL_W - q['ind']
            if q['kind'] == 'para':
                room -= self.measure(q, w)
                if room < 0:
                    return False
                continue
            if self.measure(q, w) <= room:
                return True
            if q['kind'] == 'table':
                return self.split_table(q, w, room)[0] is not None
            if q['kind'] == 'gallery':
                return self.gallery_split(q['cards'], room)[0] is not None
            return False
        return True

    @staticmethod
    def group_head(b, blocks):
        for q in blocks:
            if q['kind'] in ('head', 'h2') and q.get('gid') == b['gid']:
                return q
        return None

    # 시안 카드 ─────────────────────────────────
    @staticmethod
    def spans(card):
        """그림마다 차지하는 칸 수 — 가로로 긴 그림은 두 칸. 다 놓을 수 없으면 한 칸씩."""
        from PIL import Image
        if 'spans' not in card:
            sizes = [Image.open(p).size for _, p in card['images']]
            wide = [2 if w > h * 1.2 else 1 for w, h in sizes]
            card['spans'] = wide if sum(wide) <= MAX_SLOTS else [1] * len(sizes)
        return card['spans']

    def card_layout(self, card):
        """카드 폭 · 그림 아래 글 높이."""
        slots = max(1, sum(self.spans(card)))
        w = SLOT_W * slots + SLOT_GAP * (slots - 1)
        below = para_h(card['name'], w, SIZE['card'], 0, 2) + 0.04
        if len(card['images']) > 1:
            below += para_h(' · '.join(a for a, _ in card['images']), w, 9, 0, 1)
        if card['policy']:
            below += para_h('관련 정책 ' + card['policy'], w, SIZE['card_sub'], 0, 2)
        for d, k, u in card['links']:
            below += para_h(self.link_text({'desc': d, 'key': k}), w, SIZE['card_sub'], 0, 1)
        return slots, w, below

    def gallery_need(self, cards):
        return GAL_TOP + IMG_MIN_H + 0.14 + max(self.card_layout(c)[2] for c in cards)

    def gallery_split(self, cards, room):
        """한 쪽에 놓을 카드 — 다섯 칸까지, 그림 높이가 IMG_MIN_H 아래로 내려가지 않는 동안."""
        n, slots, below = 0, 0, 0.0
        for c in cards:
            sl, _, bl = self.card_layout(c)
            if slots + sl > MAX_SLOTS or GAL_TOP + IMG_MIN_H + 0.14 + max(below, bl) > room:
                break
            n, slots, below = n + 1, slots + sl, max(below, bl)
        if n == 0:
            return None, cards
        return cards[:n], cards[n:]

    def gallery(self, s, cards, y):
        from PIL import Image
        below = max(self.card_layout(c)[2] for c in cards)
        y += GAL_TOP
        ih = min(IMG_MAX_H, BOTTOM - y - 0.14 - below)
        x = LEFT_X
        for c in cards:
            slots, cw, _ = self.card_layout(c)
            if c['images']:
                for i, (alt, p) in enumerate(c['images']):
                    before, room = sum(self.spans(c)[:i]), SLOT_W + (self.spans(c)[i] - 1) * (SLOT_W + SLOT_GAP)
                    pw, ph = Image.open(p).size
                    scale = min(room / pw, ih / ph)
                    iw, hh = pw * scale, ph * scale
                    ix = x + before * (SLOT_W + SLOT_GAP) + (room - iw) / 2
                    pic = s.shapes.add_picture(str(p), Inches(ix), Inches(y), height=Inches(hh))
                    pic.name = 'figma-screen'
                    kit.box(s, ix, y, iw, hh, line=kit.LINE, name='figma-frame')
            else:
                kit.box(s, x + 0.2, y, SLOT_W - 0.4, ih, fill=kit.TINT, line=kit.LINE, round_=True,
                        label='시안 그림 없음 · 아래 피그마 링크', size=9, color=kit.MUTED, name='figma-empty')
            cy = y + ih + 0.14
            h = para_h(c['name'], cw, SIZE['card'], 0, 2) + 0.04
            runs_text(s, x, cy, cw, h, [{'runs': [(c['name'], SIZE['card'], True, kit.INK)], 'space': 2}], name='card-name')
            cy += h
            if len(c['images']) > 1:
                alts = ' · '.join(a for a, _ in c['images'])
                h = para_h(alts, cw, 9, 0, 1)
                runs_text(s, x, cy, cw, h, [{'runs': [(alts, 9, False, kit.MUTED)], 'space': 1}], name='card-alt')
                cy += h
            if c['policy']:
                h = para_h('관련 정책 ' + c['policy'], cw, SIZE['card_sub'], 0, 2)
                runs_text(s, x, cy, cw, h, [{'runs': [('관련 정책 ', SIZE['card_sub'], False, kit.MUTED), (c['policy'], SIZE['card_sub'], False, kit.SUB)], 'space': 2}], name='card-policy')
                cy += h
            for d, k, u in c['links']:
                h = para_h(self.link_text({'desc': d, 'key': k}), cw, SIZE['card_sub'], 0, 1)
                runs = ([(d + ' ', SIZE['card_sub'], False, kit.SUB)] if d else []) + [(k + ' ↗', SIZE['card_sub'], False, kit.INK)]
                tb = runs_text(s, x, cy, cw, h, [{'runs': runs, 'space': 1}], name='figma-link')
                tb.click_action.hyperlink.address = u
                cy += h
                self.rendered.append(k)
            self.rendered += [c['name'], c['policy']]
            self.reach(cy)
            x += cw + SLOT_GAP
        return y + ih + 0.14 + below + 0.1

    # 트리 쪽(노출 위치 · 흐름) ───────────────────────
    def tree(self, title, intro, items, kind):
        """한 줄이 상자 하나 — 들여 쓴 줄을 오른쪽으로 들이고, 위 상자 왼쪽 아래에서 선을 내려 잇습니다.
        흐름은 화살표, 노출 위치는 화살표 없는 선입니다. 한 단에 다 들어가지 않으면 두 단으로, 넘치면 다음 쪽에 잇습니다."""
        size = SIZE['tree']
        nodes, stack = [], []
        for depth, text in items:
            depth = min(depth, len(stack))
            stack = stack[:depth]
            nodes.append({'depth': depth, 'text': text, 'parent': stack[-1] if stack else None})
            stack.append(len(nodes) - 1)
        caption = '맨 왼쪽 줄은 차례로 노출되는 UI이고, 들여 쓴 줄은 그 UI에서 일어나는 판단 · 조작과 가는 곳(「조건 → 도착」)입니다.' if kind == 'flow' else ''
        bottom = BOTTOM - (0.4 if caption else 0)
        intro_h = sum(para_h(p, FULL_W, SIZE['intro'], 0, 4) + 0.04 for p in intro) + (0.12 if intro else 0)

        def sizes(col_w):
            out = []
            for n in nodes:
                avail = col_w - n['depth'] * TREE_INDENT
                # 어림보다 넓게 — 동그라미 번호 · 화살표가 많은 줄은 실제 폭이 어림보다 넓고, 맨 위 줄은 굵은 글입니다
                tw = line_w(n['text'], size) * (1.18 if n['depth'] == 0 else 1.1) + 0.34
                if tw <= avail:
                    out.append((tw, kit.line_height(size) + TREE_PAD))
                else:
                    lines = max(2, kit.est_lines(n['text'], avail - 0.4, size))
                    out.append((avail, lines * kit.line_height(size) + TREE_PAD))
            return out

        def chunks(col_w, first_room, room, cols, prefer=True):
            dims = sizes(col_w)
            out, i = [], 0
            while i < len(nodes):
                budget = first_room if len(out) < cols else room
                crumb = self.crumb(nodes, i)
                used = para_h(crumb, col_w, 9, 0, 1) + 0.04 if crumb else 0
                j, start_used = i, used
                while j < len(nodes) and used + dims[j][1] + TREE_GAP <= budget:
                    used += dims[j][1] + TREE_GAP
                    j += 1
                if j == i:
                    raise SystemExit('%s %s: 트리 상자 하나가 한 단에 들어가지 않습니다' % (self.key, title))
                if j < len(nodes) and prefer:
                    # 얕은 줄 앞에서 끊습니다 — 단을 2/3 넘게 채운 곳 가운데 가장 얕은 줄의 마지막 자리
                    acc, best = start_used, None
                    for k in range(i, j):
                        if k > i and acc >= budget * 0.65 and (best is None or nodes[k]['depth'] <= nodes[best]['depth']):
                            best = k
                        acc += dims[k][1] + TREE_GAP
                    if best is not None and nodes[best]['depth'] < nodes[j]['depth']:
                        j = best
                out.append((i, j))
                i = j
            return out, dims

        first_room = bottom - TOP - intro_h
        room = bottom - TOP
        cols, col_w = 1, FULL_W
        parts, dims = chunks(col_w, first_room, room, 1)
        if len(parts) > 1:
            cols, col_w = 2, (FULL_W - COL_GAP) / 2
            parts, dims = chunks(col_w, first_room, room, 2)
            plain = chunks(col_w, first_room, room, 2, prefer=False)
            if (len(plain[0]) + 1) // 2 < (len(parts) + 1) // 2:     # 얕은 줄에서 끊느라 쪽이 늘면 끊는 자리를 고르지 않습니다
                parts, dims = plain
        per = cols
        pages = [parts[k:k + per] for k in range(0, len(parts), per)]
        for pi, page in enumerate(pages):
            s = self.page(title, ('page', title))
            y0 = TOP
            if pi == 0 and intro:
                for p in intro:
                    h = para_h(p, FULL_W, SIZE['intro'], 0, 4) + 0.04
                    runs_text(s, LEFT_X, y0, FULL_W, h, [{'runs': [(p, SIZE['intro'], False, kit.SUB)], 'space': 4}], name='para')
                    self.rendered.append(p)
                    y0 += h
                y0 += 0.12
            for ci, (i, j) in enumerate(page):
                cx = LEFT_X + ci * (col_w + COL_GAP)
                self.tree_column(s, nodes, dims, i, j, cx, y0, col_w, kind)
            if len(page) == 2:
                kit.line(s, LEFT_X + col_w + COL_GAP / 2, y0, LEFT_X + col_w + COL_GAP / 2, bottom - 0.05, color=kit.LINE, width=0.75)
            if caption:
                kit.text(s, LEFT_X, BOTTOM - 0.35, FULL_W, 0.3, caption, size=10, color=kit.MUTED, name='tree-caption')
                self.reach(BOTTOM - 0.05)

    @staticmethod
    def crumb(nodes, i):
        """이어지는 단 위에 적는 위 줄들 — 「메인 화면 › 홈 탭 › … 에서 이어짐」."""
        path, p = [], nodes[i]['parent']
        while p is not None:
            path.insert(0, nodes[p]['text'])
            p = nodes[p]['parent']
        return ('… ' + ' › '.join(path) + ' 에서 이어짐') if path else ''

    def tree_column(self, s, nodes, dims, i, j, cx, y, col_w, kind):
        size = SIZE['tree']
        crumb = self.crumb(nodes, i)
        if crumb:
            h = para_h(crumb, col_w, 9, 0, 1)
            runs_text(s, cx, y, col_w, h, [{'runs': [(crumb, 9, False, kit.MUTED)], 'space': 1}], name='tree-crumb')
            y += h + 0.04
        top = y
        boxes = {}
        for k in range(i, j):
            w, h = dims[k]
            boxes[k] = (cx + nodes[k]['depth'] * TREE_INDENT, y, w, h)
            y += h + TREE_GAP
        # 선을 먼저 그리고 상자를 위에 얹습니다
        for k in range(i, j):
            p = nodes[k]['parent']
            if p is None:
                continue
            x, by, w, h = boxes[k]
            px = cx + nodes[p]['depth'] * TREE_INDENT + 0.16
            py = boxes[p][1] + boxes[p][3] if p in boxes else top - 0.02
            kit.elbow(s, px, py, x, by + h / 2, first='v', color='1E1E1E', width=0.75, arrow=kind == 'flow')
        for k in range(i, j):
            x, by, w, h = boxes[k]
            top_level = nodes[k]['depth'] == 0
            kit.box(s, x, by, w, h, fill=kit.WHITE, line=(kit.ACCENT if kind == 'flow' else kit.INK) if top_level else kit.INK,
                    round_=True, label=nodes[k]['text'], size=size, bold=top_level, align='l',
                    name='tree-node', width=1.25 if top_level else 0.75)
            self.rendered.append(nodes[k]['text'])
        self.reach(y)

    # 덱 ────────────────────────────────────────
    def build(self):
        self.cover()
        secs = {s['name']: s for s in self.src['sections']}
        used = set()
        plan = []
        for title, names in (PAGES_NEW if '화면 구성' in secs or '세부 기능' in secs else PAGES):
            plan.append((title, [n for n in names if n in secs]))
            used.update(names)
        plan += [(s['name'], [s['name']]) for s in self.src['sections'] if s['name'] not in used]   # 모르는 장도 빠뜨리지 않음
        for title, names in plan:
            if not names:
                continue
            if len(names) == 1 and names[0] in TREE_SECTIONS:
                sec = secs[names[0]]
                intro = [b['text'] for b in sec['draw'] if b['kind'] == 'para']
                if sec['items']:
                    self.tree(title, intro, sec['items'], TREE_SECTIONS[names[0]])
                    self.wanted += intro + [t for _, t in sec['items']]
                    continue
            blocks = []
            for n in names:
                sec = secs[n]
                draw = [dict(b) for b in sec['draw']]
                heads = sum(1 for b in draw if b['kind'] == 'head')
                if title == '개요':
                    for b in draw:
                        if b['kind'] == 'para':
                            b['size'] = SIZE['overview']
                        elif b['kind'] == 'table':
                            b['size'] = SIZE['overview_table']
                            if len(b['head']) == 2:
                                b['widths'] = OVERVIEW_W
                if len(names) > 1:
                    blocks.append({'kind': 'h2', 'text': n, 'heads': heads})
                    self.wanted.append(n)
                for b in draw:
                    b['heads'] = heads
                blocks += draw
                for b in draw:
                    if b['kind'] in ('para', 'bullet', 'head', 'code'):
                        self.wanted.append(b['text'])
                    elif b['kind'] == 'link':
                        self.wanted.append(b['key'])
                    elif b['kind'] == 'table':
                        self.wanted += [c for r in b['rows'] for c in r]
                    elif b['kind'] == 'gallery':
                        for c in b['cards']:
                            self.wanted += [c['name'], c['policy']] + [k for _, k, _ in c['links']]
            self.flow(title, blocks)
        for slides in self.title_groups.values():
            if len(slides) > 1:
                for k, sl in enumerate(slides, 1):
                    self.page_count(sl, k, len(slides))
        for sl in self.deck.prs.slides:     # 본문 쪽 하단에는 쪽 번호만
            for sh in [sh for sh in sl.shapes if sh.name == 'footer']:
                sh._element.getparent().remove(sh._element)
        return self.deck


def check(key, builder, path):
    """그린 글이 기획서의 글 · 칸을 빠짐없이 담았는지, 넘친 쪽이 없는지, Markdown 표시가 남지 않았는지 봅니다."""
    problems = list(builder.src['problems'])
    have, codes = set(builder.rendered), [''.join(ln or ' ' for ln in b['text'].split('\n')) for sec in builder.src['sections'] for b in sec['draw'] if b['kind'] == 'code']
    missing = [w for w in builder.wanted if w and w not in have]
    if missing:
        problems.append('빠진 글 %d개: %s' % (len(missing), missing[:3]))
    over = {p: round(y, 2) for p, y in builder.extents.items() if y > REF_BOTTOM + 0.005}
    if over:
        problems.append('푸터를 넘는 쪽(어림): %s' % over)
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith('ppt/slides/slide') and name.endswith('.xml'):
                t = html.unescape(''.join(re.findall(r'<a:t>([^<]*)</a:t>', z.read(name).decode('utf-8'))))
                for code in codes:       # 코드 블록의 글은 원문 그대로라 표시가 있어도 됨
                    t = t.replace(code, '')
                for bad in ('**', BS + '~', '](', '`', BS + '|'):
                    if bad in t:
                        problems.append('%s에 Markdown 표시 %s' % (name, bad))
    return problems


def resolve(p, default):
    if not p:
        return default
    p = Path(p)
    if p.is_absolute():
        return p
    return p.resolve() if (Path.cwd() / p).exists() else (PROJECT / p).resolve()


def main():
    v1.project.utf8_output()
    ap = v1.project.Parser(description='기획서(brief) → 기획서 PPT')
    ap.add_argument('--src', help='기획서 폴더(기본 brief)')
    ap.add_argument('--out', help='PPT 폴더(기본 google-slides/brief)')
    ap.add_argument('keys', nargs='*', help='기획서 파일 이름 — 01_notice나 brief/01_notice.md. 비우면 README.md를 뺀 전부')
    a = ap.parse_args()
    src = resolve(a.src, SRC)
    out_dir = Path(a.out).resolve() if a.out else OUT
    keys = [brief_file(src, brief_name(k)).stem for k in (a.keys or [])] or sorted(p.stem for p in src.glob('*.md') if brief_key(p.stem) not in ('README', 'screen-ui'))
    lost = [k for k in keys if not (src / (k + '.md')).is_file()]
    if lost:
        raise SystemExit('오류  그런 기획서가 없습니다: %s — %s의 파일 이름을 씁니다(예: 01_notice)' % (' · '.join(lost), v1.project.shown(src)))
    out_dir.mkdir(parents=True, exist_ok=True)
    report, failed = [], False
    for key in keys:
        path = src / (key + '.md')
        doc = prepare(parse(path), path.parent)
        b = Builder(brief_key(key), doc, path.parent)  # 번호를 뗀 키 — 쪽 번호 표 · 출력 파일 이름이 그대로
        deck = b.build()
        out = out_dir / ('brief-%s.pptx' % brief_key(key))
        deck.save(str(out))
        problems = check(key, b, out)
        failed |= bool(problems)
        pages = {}
        for (_, title), slides in b.title_groups.items():
            pages[title] = [sl for sl in range(1, deck.page + 1) if deck.page_slide(sl) in slides]
        report.append({'file': out.name, 'brief': path.relative_to(PROJECT).as_posix() if PROJECT in path.parents else str(path),
                       'briefSha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'slides': deck.page,
                       'pages': pages, 'problems': problems})
        print('%s %d쪽%s' % (out.name, deck.page, (' · 문제 ' + '; '.join(problems)) if problems else ''))
    if not a.keys:
        old = sorted(p.name for p in out_dir.glob('brief-*.pptx') if p.name not in {r['file'] for r in report})
        if old:
            print('안내  기획서가 없어졌거나 이름이 바뀐 옛 PPT — %s · 쓰지 않으면 지움(%s)' % (' · '.join(old), v1.project.shown(out_dir)))
        (out_dir / 'build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
