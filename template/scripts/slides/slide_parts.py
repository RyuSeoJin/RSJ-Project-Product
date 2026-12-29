"""기획서 PPT의 공통 부품 — 글 폭 어림 · 글 상자 · 표 높이 · 표지. build-brief-slides.py가 불러 씁니다.

그리기 도구는 같은 폴더의 slidekit.py입니다. python-pptx가 필요합니다.
표지에 넣는 서비스 이름 · 회사 이름은 project.json에서 읽습니다.
"""
from pathlib import Path
from urllib.parse import unquote
import re, sys

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / 'scripts'))
sys.path[:0] = [str(PROJECT / 'scripts/slides'), str(PROJECT / 'scripts/docs')]
from brief_md import LINK_TARGET, LINK_URL  # noqa: E402
import project  # noqa: E402
import slidekit as kit  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

NAME = project.value('name')
SERVICE = project.value('service_name') or NAME
COMPANY = project.value('company')
META = {'name': NAME, 'version': '', 'date': '', 'author': '', 'status': ''}
KIND = '기획서'
BS = chr(92)

# 쪽 안의 자리(in)
BOTTOM = 6.95              # 푸터 위
REF_BOTTOM = 7.04          # 참조 줄의 아래 끝 — 푸터(7.08) 바로 위
LEFT_X = kit.MX
FULL_W = kit.SW - 2 * kit.MX
OVERVIEW_W = (2.8, 6.6)    # 개요 표의 칸 나눔(주요 기능 이름이 한 줄에 들어가게)
SIZE = {'body': 12, 'intro': 12, 'sub': 11, 'table': 10, 'tag': 9, 'ref': 9.5, 'head': 13}


def clean(s):
    """화면에 보일 글 — Markdown 표시를 걷어 냅니다."""
    s = s.replace(BS + '~', '~')
    s = re.sub(r'!\[([^\]]*)\]' + LINK_TARGET, r'\1', s)
    # 링크는 주소에 빈칸이 없는 것만 — 「[상점으로](팝업 닫기 …)」처럼 버튼 뒤 괄호 설명은 글로 남깁니다
    s = re.sub(r'\[([^\]]+)\]' + LINK_TARGET, r'\1', s)
    s = s.replace('**', '')
    s = re.sub(r'`([^`]*)`', r'\1', s)
    return s.strip()


IMAGE = re.compile(r'!\[([^\]]*)\]\(\s*(' + LINK_URL + r')(?:\s+"[^"\n]*")?\s*\)')
WEB_LINK = re.compile(r'\[([^\]]+)\]\(\s*(?=<?https?://)(' + LINK_URL + r')(?:\s+"[^"\n]*")?\s*\)')


def images_of(raw):
    """글 안의 그림 → [(설명, 경로)]. 주소의 `<…>` · `%20`은 풉니다."""
    return [(m.group(1), unquote(m.group(2).strip('<>'))) for m in IMAGE.finditer(raw)]


def screens_of(row_cells):
    """「시안 | 피그마」 표의 칸 → 그림 목록 · 링크 목록."""
    images, links = [], []
    for cell in row_cells:
        images += images_of(cell)
        rest = IMAGE.sub('', cell)
        for part in rest.split(' · '):
            m = WEB_LINK.search(part)
            if m:
                desc = clean(part[:m.start()])
                links.append((desc, m.group(1), m.group(2).strip('<>')))
    return images, links


def runs_text(slide, x, y, w, h, paras, name=None):
    """문단마다 글 조각(run)의 크기 · 색을 따로 정합니다. paras: [{'runs': [(글, size, bold, color)], 'indent': in, 'space': pt}]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(kit.TEXT_MARGIN)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.line_spacing = kit.LINE_SPACING
        para.space_after = Pt(p.get('space', 3))
        if p.get('indent'):
            pPr = para._p.get_or_add_pPr()
            pPr.set('marL', str(int(Inches(p['indent'] + p.get('left', 0)))))
            pPr.set('indent', str(int(-Inches(p['indent']))))
        elif p.get('left'):
            para._p.get_or_add_pPr().set('marL', str(int(Inches(p['left']))))
        for s, size, bold, color in p['runs']:
            # 글 안의 줄바꿈은 문단을 나누지 않고 줄만 바꿉니다 — 번호 뒤 들여쓰기가 이어집니다
            for k, part in enumerate(s.split('\n')):
                if k:
                    para.add_line_break()
                r = para.add_run()
                r.text = part
                kit._font(r, size, bold, color)
    return tb


def para_h(s, w, size, indent=0.0, space=3):
    # 어림 폭은 상자 여백보다 조금 좁게 — 문장부호가 많은 줄에서 실제 줄 수가 어림보다 하나 많아지곤 합니다
    return kit.est_lines(s, w - 0.2 - indent, size) * kit.line_height(size) + space / 72.0


def table_h(head, rows, widths, size):
    def row(r):
        lines = max(kit.est_lines(c, wd - 0.18, size) for c, wd in zip(r, widths))
        return max(0.34, lines * kit.line_height(size) + 0.1)
    return row(head), [row(r) for r in rows]


class Builder:
    def __init__(self, key, doc):
        self.key, self.doc = key, doc
        self.name = doc['title'].replace(' 기획서', '')
        self.deck = kit.Deck(KIND, dict(META, name=(NAME + ' ' + self.name).strip()))
        self.rendered = []           # 대조용 — 화면에 그린 규칙 · 칸 글
        self.title_groups = {}

    def page_count(self, slide, k, n):
        """제목 뒤에 작은 글자로 「(k/n)」 — 여러 쪽으로 이어지는 제목만."""
        title = next(sh for sh in slide.shapes if sh.name == 'title')
        r = title.text_frame.paragraphs[0].add_run()
        r.text = '  (%d/%d)' % (k, n)
        kit._font(r, 16, False, kit.SUB)

    def cover(self):
        """표지 — 프로젝트명 · 기획서 이름 · 하단에 작게 회사명. 개정 · 날짜 · 작성자 · 상태 · 부제는 두지 않습니다."""
        d = self.deck
        s = d.prs.slides.add_slide(d.blank)
        d.page += 1
        kit.box(s, 0, 0, kit.SW, kit.SH, fill=kit.INK, name='cover-bg')
        kit.text(s, 0.9, 2.35, 11.5, 0.5, SERVICE, size=18, bold=True, color=kit.ACCENT, name='cover-project')
        kit.text(s, 0.9, 2.9, 11.5, 1.4, self.doc['title'], size=40, bold=True, color=kit.WHITE, name='cover-title')
        kit.text(s, 0.9, kit.SH - 0.95, 6, 0.35, COMPANY, size=11, color='9FAAB3', name='cover-company')
