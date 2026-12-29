"""기획서의 정책 · 진입 동작 · 이탈 동작과 시스템 문서(standards/)의 규칙을 엑셀 파일 하나로 모읍니다. 시트에 올려 함께 볼 때 씁니다.

    python3 scripts/sheet/export-policy-sheet.py [출력.xlsx]     # 기본 .cache/policy-sheet.xlsx

탭: 「정책 목록」(문서마다 ID · 종류 · 내용 · 상태) · 「상태별 수」(문서마다 확정 · 승인 전 · 미결 · 그 밖)
문서(md)가 정본이고 시트는 보기용입니다. 시트에서 고친 것은 기획서에 자동으로 돌아오지 않습니다.
openpyxl이 필요합니다(python3 -m pip install openpyxl).
"""
import importlib.util
import re
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ModuleNotFoundError as e:
    if e.name != 'openpyxl':
        raise
    raise SystemExit('openpyxl이 없습니다 — `python3 -m pip install openpyxl`로 설치한 뒤 다시 실행합니다')

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('overview', ROOT / 'scripts/docs/build-overview-brief.py')
overview = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(overview)
from brief_md import LINK_TARGET, rule_text  # noqa: E402  overview가 scripts/docs를 불러올 자리에 넣음

HEAD = PatternFill('solid', fgColor='E8EAED')
STATUS = {'확정': 'D9EAD3', '승인 전': 'FCE5CD', '미결': 'F4CCCC'}
KINDS = (('in', '진입'), ('out', '이탈'), ('policy', '정책'))


def plain(s):
    """Markdown 표시를 걷어 낸 글."""
    s = re.sub(r'!?\[([^\]]*)\]' + LINK_TARGET, r'\1', s)
    return s.replace('**', '').replace('`', '').replace('\\|', '|').replace('\\~', '~').replace('<br>', '\n')


def briefs():
    order = overview.readme_order()
    keys = [k for _, _, k, _, _ in order if k]
    keys += sorted(p.stem for p in overview.BRIEF.glob('*.md')
                   if overview.brief_key(p.stem) not in overview.SKIP and p.stem not in keys)
    number = {k: n for n, _, k, _, _ in order if k}
    return [(number.get(k, ''), overview.parse(k)) for k in keys]


def table(ws, head, rows, widths):
    ws.append(head)
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), HEAD
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions


def main():
    args = sys.argv[1:]
    if len(args) > 1 or args and (args[0].startswith('-') or not args[0].lower().endswith('.xlsx')):
        raise SystemExit('쓰는 법: python3 scripts/sheet/export-policy-sheet.py [출력.xlsx] — 출력 이름은 .xlsx로 끝나야 합니다(비우면 .cache/policy-sheet.xlsx)')
    out = Path(args[0]) if args else ROOT / '.cache/policy-sheet.xlsx'
    rows, counts, shared = [], [], overview.standards()
    for no, b in briefs():
        n = {}
        for key, label in KINDS:
            for r in b[key]:
                text = rule_text(r['head'], r['cells']) if key == 'policy' else overview.summary_of(r)
                state = overview.kind(r['status'])
                n[state] = n.get(state, 0) + 1
                rows.append([no, b['name'], r['id'], label, plain(text), state, plain(r['status'])])
        counts.append([no, b['name']] + [n.get(s, 0) for s in ('확정', '승인 전', '미결', '그 밖')])
    made = len(counts)
    for doc in shared:
        n = {}
        for r in doc['rules']:
            state = overview.kind(r['status'])
            n[state] = n.get(state, 0) + 1
            rows.append(['', doc['name'], r['id'], '시스템 규칙', plain(r['text']), state, plain(r['status'])])
        counts.append(['', doc['name']] + [n.get(s, 0) for s in ('확정', '승인 전', '미결', '그 밖')])
    wb = Workbook()
    ws = wb.active
    ws.title = '정책 목록'
    table(ws, ['번호', '문서', 'ID', '종류', '내용', '상태', '상태 칸 원문'], rows, [8, 22, 12, 12, 80, 10, 30])
    for row in ws.iter_rows(min_row=2, min_col=6, max_col=6):
        color = STATUS.get(row[0].value)
        if color:
            row[0].fill = PatternFill('solid', fgColor=color)
    table(wb.create_sheet('상태별 수'), ['번호', '문서', '확정', '승인 전', '미결', '그 밖'], counts, [8, 26, 9, 9, 9, 9])
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(f'기획서 {made}개 · 시스템 문서 {len(shared)}개 · 정책 {len(rows)}줄 → {out}')


if __name__ == '__main__':
    main()
