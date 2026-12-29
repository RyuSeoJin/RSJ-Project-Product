"""제출 묶음의 열람 사이트를 screen-site/에 만듭니다.

    python3 scripts/screens/build_screen_site.py

screen-site/는 생성물입니다. 손으로 고치지 않고 이 스크립트로 다시 만듭니다(git에 넣지 않음).
만드는 것: index.html(화면 목록) · screens/{화면 ID}/index.html(화면 상세) ·
tokens.html(토큰 목록) · tokens.css(토큰 CSS 변수) · hub.css
"""
from __future__ import annotations

import html
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "hub"))
try:
    import hub as H  # noqa: E402 — 공통 도구(scripts/hub/hub.py)
except ModuleNotFoundError as e:
    raise SystemExit(f"오류  도구 파일 {e.name}.py가 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다")
from check_screens import check_hub, check_tokens  # noqa: E402

SITE = H.SCREEN_SITE
esc = html.escape

CSS = """\
:root{--bg:#f6f6f4;--surface:#fff;--text:#1d1d1f;--muted:#6e6e73;--line:#e3e3e0;--accent:#2d5bd7;
--draft:#8e8e93;--review:#b7791f;--final:#2f855a;--warn:#c53030}
@media (prefers-color-scheme:dark){:root{--bg:#161617;--surface:#1f1f21;--text:#f2f2f2;--muted:#a1a1a6;
--line:#333336;--accent:#7aa2ff;--draft:#a1a1a6;--review:#e0a84a;--final:#5ec28a;--warn:#ff6b6b}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);line-height:1.5;
font-family:-apple-system,BlinkMacSystemFont,"Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
a{color:var(--accent)}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:12px 24px;
border-bottom:1px solid var(--line);background:var(--surface);position:sticky;top:0;z-index:1}
.brand{font-weight:700;color:var(--text);text-decoration:none}
.top nav a{margin-left:16px;color:var(--muted);text-decoration:none}
.top nav a:hover{color:var(--text)}
main{max-width:1200px;margin:0 auto;padding:24px}
h1{font-size:24px;margin:0 0 4px}
h2{font-size:18px;margin:32px 0 12px}
.muted{color:var(--muted);font-size:13px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 24px}
.chip{border:1px solid var(--line);background:var(--surface);color:var(--text);border-radius:999px;
padding:6px 14px;font:inherit;font-size:14px;cursor:pointer}
.chip.on{background:var(--text);color:var(--bg);border-color:var(--text)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:20px}
.card{display:block;background:var(--surface);border:1px solid var(--line);border-radius:12px;
overflow:hidden;color:inherit;text-decoration:none}
.card:hover{border-color:var(--accent)}
.cover{background:var(--line);display:flex;align-items:center;justify-content:center;color:var(--muted);
font-size:13px;overflow:hidden}
.cover img{width:100%;align-self:flex-start}
.card-body{padding:10px 12px;display:flex;flex-direction:column;gap:2px}
.badges{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.badge{font-size:12px;padding:1px 8px;border-radius:999px;border:1px solid currentColor;white-space:nowrap}
.s-draft{color:var(--draft)}.s-review{color:var(--review)}.s-final{color:var(--final)}.warn{color:var(--warn)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--surface);border:1px solid var(--line);font-size:14px}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;white-space:nowrap}
.info th{width:120px}
.shots{display:flex;flex-wrap:wrap;gap:20px}
.shots figure{margin:0;width:220px}
.shots figure.wide{width:min(100%,720px)}
.shots img{width:100%;border:1px solid var(--line);border-radius:12px;display:block}
.shots figcaption{font-size:13px;color:var(--muted);margin-top:6px}
.swatch{display:inline-block;width:14px;height:14px;border-radius:4px;border:1px solid var(--line);
vertical-align:-2px;margin-right:6px}
.swatch.big{width:40px;height:24px;vertical-align:middle}
.live{border:1px solid var(--line);border-radius:12px;background:#fff;display:block}
.empty{color:var(--muted);padding:32px 0}
code{font-family:ui-monospace,Consolas,monospace;font-size:13px}
@media (max-width:600px){main{padding:16px}.top{padding:12px 16px}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.shots figure{width:calc(50% - 10px)}.shots figure.wide{width:100%}}
"""

FILTER_JS = """\
<script>
document.querySelectorAll('.chip').forEach(function (chip) {
  chip.addEventListener('click', function () {
    document.querySelectorAll('.chip').forEach(function (c) { c.classList.toggle('on', c === chip); });
    var want = chip.dataset.filter;
    document.querySelectorAll('.card').forEach(function (card) {
      card.hidden = want !== 'all' && card.dataset.status !== want;
    });
  });
});
</script>
"""


def page(hub: dict, title: str, body: str, depth: int = 0) -> str:
    up = "../" * depth
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{up}hub.css">
</head>
<body>
<header class="top"><a class="brand" href="{up}index.html">{esc(hub["title"])}</a>
<nav><a href="{up}index.html">화면</a><a href="{up}tokens.html">토큰</a></nav></header>
<main>
{body}
</main>
</body>
</html>
"""


def device_for(hub: dict, meta: dict) -> dict:
    by_id = {d["id"]: d for d in hub.get("devices", [])}
    for d in meta.get("devices") or []:
        if d in by_id:
            return by_id[d]
    return hub["devices"][0] if hub.get("devices") else {"width": 402, "height": 874, "name": ""}


def live_frames(hub: dict, meta: dict) -> str:
    """HTML 시안을 화면의 기기마다 그 기기의 실제 크기로. 창보다 넓으면 줄이지 않고 옆으로 밀어 봅니다."""
    mine = [d for d in hub.get("devices", []) if d["id"] in (meta.get("devices") or [])] or hub.get("devices") or [device_for(hub, meta)]
    return "\n".join(
        f'<p class="muted">{esc(d.get("name") or d.get("id") or "")} {d["width"]} × {d["height"]}</p>\n'
        f'<div class="scroll"><iframe class="live" src="live/index.html" width="{d["width"]}" height="{d["height"]}" title="HTML 시안"></iframe></div>'
        for d in mine)


def wide_class(hub: dict, meta: dict, image: Path) -> str:
    """웹 · PC 화면의 그림이나 옆으로 넓은 그림은 휴대폰 화면보다 크게 보여 줍니다."""
    size = H.image_size(image.read_bytes())
    device = next((d for d in hub.get("devices", []) if d["id"] == H.image_name(image)[1]), None) or device_for(hub, meta)
    return ' class="wide"' if device["width"] >= 900 or (size and size[0] > size[1]) else ""


def status_badge(hub: dict, status: str) -> str:
    return f'<span class="badge s-{esc(status)}">{esc(H.labels(hub, "statuses").get(status, status))}</span>'


def collect(hub: dict, policy: Path | None) -> list[dict]:
    items = []
    for screen in H.screen_dirs():
        meta, wrong = H.screen_file(screen / "meta.json")
        if not meta:
            print(f"건너뜀  {H.SCREENS.name}/{screen.name}: {' · '.join(wrong) or 'meta.json이 비어 있습니다'}")
            continue
        spec = H.screen_file(screen / "spec.json")[0]
        source = H.screen_file(screen / "source.json")[0]
        state, latest = H.policy_state(hub, policy, meta)
        brief_file = (meta.get("brief") or {}).get("file") or ""
        items.append({
            "dir": screen, "id": screen.name, "meta": meta, "spec": spec, "source": source,
            "images": H.state_images(screen), "live": (screen / "live" / "index.html").is_file(),
            "state": state, "latest": latest, "moved": H.followed_changes(meta),
            "temp": [(t, *H.temp_state(t, hub, policy, brief_file)) for t in H.temp_items(screen)],
        })
    level = {s: i for i, s in enumerate(H.STATUS_ORDER)}
    items.sort(key=lambda it: (-level.get(it["meta"].get("status"), -1), it["meta"].get("name") or it["id"]))
    return items


def policy_badge(item: dict) -> str:
    out = ""
    if item["meta"].get("status") == "final" and (item["state"] in ("changed", "edited") or item["moved"]):
        out += '<span class="badge warn">기획서 바뀜 · 재확인 필요</span>'
    if item["temp"]:
        ready = sum(1 for _, state, _ in item["temp"] if state == "ready")
        out += f'<span class="badge warn">임시 {len(item["temp"])}</span>'
        if ready:
            out += f'<span class="badge warn">작업 필요 {ready}</span>'
    return out


TEMP_CSS = """<style data-hub-temp>
[data-temp]{outline:2px dashed #e5484d;outline-offset:-2px;position:relative}
[data-temp]::after{content:"임시 " attr(data-temp);position:absolute;top:0;left:0;background:#e5484d;color:#fff;
font:700 10px/1.5 sans-serif;padding:0 5px;z-index:99999;pointer-events:none;letter-spacing:0;white-space:nowrap}
[data-temp][data-hub-small]::after{top:auto;bottom:100%}
</style>
<script data-hub-temp>
addEventListener('load', function () {   // 글자 하나처럼 작은 자리는 꼬리표가 값을 가리므로 위쪽에 붙임
  document.querySelectorAll('[data-temp]').forEach(function (el) {
    var r = el.getBoundingClientRect();
    if ((r.height < 48 || r.width < 90) && r.top + scrollY >= 16 && getComputedStyle(el).overflow === 'visible') el.setAttribute('data-hub-small', '');
  });
});
</script>"""


def mark_temp(live: Path) -> None:
    """HTML 시안에서 data-temp가 붙은 자리에 점선 테두리와 「임시」 꼬리표가 보이게 합니다(사이트 사본에만)."""
    for page in live.rglob("*.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        if "data-temp=" not in text or "data-hub-temp" in text:
            continue
        at = text.lower().rfind("</head>")
        page.write_text(text[:at] + TEMP_CSS + text[at:] if at >= 0 else TEMP_CSS + text, encoding="utf-8")


def temp_section(it: dict) -> str:
    if not it["temp"]:
        return ""
    rows = []
    for t, state, detail in it["temp"]:
        what = esc(str(t.get("what", "")))
        if t.get("where"):
            what += f'<br><span class="muted">자리: {esc(str(t["where"]))}</span>'
        cls = "warn" if state in ("ready", "missing") else "s-review"
        rows.append(f'<tr><td>{esc(str(t.get("id", "")))}</td><td><span class="badge {cls}">{esc(H.TEMP_STATES[state])}</span></td>'
                    f'<td>{esc(H.TEMP_KINDS.get(t.get("kind"), str(t.get("kind", ""))))}</td><td>{what}</td>'
                    f'<td>{esc(str(t.get("reason", "")))}</td><td>{esc(detail)}</td></tr>')
    return ('<h2>임시 항목</h2>\n<p class="muted">정책이나 리소스가 정해지지 않아 목업으로 채운 것입니다. '
            '개발 기준이 아니며, 남아 있는 동안 이 화면은 확정할 수 없습니다.</p>\n'
            '<div class="scroll"><table><tr><th>임시</th><th>상태</th><th>종류</th><th>무엇</th><th>이유</th>'
            '<th>기다리는 것</th></tr>\n' + "\n".join(rows) + "\n</table></div>")


def build_index(hub: dict, items: list[dict]) -> str:
    names = H.labels(hub, "statuses")
    tools = H.labels(hub, "tools")
    counts = {s: sum(1 for it in items if it["meta"].get("status") == s) for s in H.STATUS_ORDER}
    chips = [f'<button class="chip on" data-filter="all">전체 {len(items)}</button>']
    chips += [f'<button class="chip" data-filter="{s}">{esc(names[s])} {counts[s]}</button>'
              for s in H.STATUS_ORDER]
    cards = []
    for it in items:
        meta = it["meta"]
        dev = device_for(hub, meta)
        if it["images"]:
            img = next((p for p in it["images"] if H.image_name(p) == ("default", dev.get("id"))), it["images"][0])
            cover = f'<img src="screens/{it["id"]}/states/{quote(img.name)}" alt="" loading="lazy">'
        else:
            cover = "<span>이미지 없음</span>"
        tool = tools.get(meta.get("tool") or "", "")
        cards.append(f"""<a class="card" data-status="{esc(meta.get("status") or "")}" href="screens/{it["id"]}/index.html">
<div class="cover" style="aspect-ratio:{dev["width"]} / {dev["height"]}">{cover}</div>
<div class="card-body"><strong>{esc(meta.get("name") or it["id"])}</strong><span class="muted">{esc(it["id"])}{" · " + esc(tool) if tool else ""}</span>
<div class="badges">{status_badge(hub, meta.get("status") or "")}{policy_badge(it)}</div></div></a>""")
    if cards:
        listing = f'<div class="chips">{"".join(chips)}</div>\n<div class="grid">\n' + "\n".join(cards) + "\n</div>\n" + FILTER_JS
    else:
        listing = '<p class="empty">아직 화면이 없습니다. <code>python3 scripts/screens/new_screen.py</code>로 만듭니다.</p>'
    body = f"""<h1>화면</h1>
<p class="muted">개발 기준은 「{esc(names["final"])}」 화면뿐입니다. 동작과 조건은 화면마다 연결된 기획서를 따릅니다.</p>
{listing}"""
    return page(hub, hub["title"], body)


def color_lookup(tokens: dict) -> dict:
    return {f"color.{n}": t.get("value") for n, t in (tokens.get("color") or {}).items()}


def token_chip(ref: str, colors: dict) -> str:
    sw = f'<span class="swatch" style="background:{esc(colors[ref])}"></span>' if colors.get(ref) else ""
    return f"<code>{sw}{esc(ref)}</code>"


def build_screen(hub: dict, it: dict, tokens: dict) -> str:
    meta, spec, source = it["meta"], it["spec"], it["source"]
    tools = H.labels(hub, "tools")
    devices = {d["id"]: d.get("name") or d["id"] for d in hub.get("devices", [])}
    brief = meta.get("brief") or {}
    file = brief.get("file") or ""
    colors = color_lookup(tokens)

    if file:
        pinned = brief.get("commit") or ""
        brief_html = f'<a href="{esc(H.brief_url(hub, file, pinned or None))}">{esc(file)}</a>'
        if brief.get("section"):
            brief_html += f" · 「{esc(brief['section'])}」"
        if pinned:
            brief_html += f' <span class="muted">확정 때 커밋 {esc(pinned[:7])}</span>'
        if it["state"] == "changed" and meta.get("status") == "final":
            brief_html += (f'<br><span class="badge warn">기획서 바뀜 · 재확인 필요</span> '
                           f'<a href="{esc(H.brief_url(hub, file))}">지금 기획서 보기</a>')
        elif it["moved"] and meta.get("status") == "final":
            brief_html += f'<br><span class="badge warn">따르는 정책 바뀜 · 재확인 필요</span> {esc(" · ".join(it["moved"]))}'
    else:
        brief_html = '<span class="muted">연결 안 됨</span>'
    device_names = " · ".join(devices.get(d, d) for d in meta.get("devices") or []) or "전체 기기"
    info = f"""<div class="scroll"><table class="info">
<tr><th>상태</th><td>{status_badge(hub, meta.get("status") or "")}</td></tr>
<tr><th>기획서</th><td>{brief_html}</td></tr>
<tr><th>작업 도구</th><td>{esc(tools.get(meta.get("tool") or "", meta.get("tool") or "-"))}</td></tr>
<tr><th>담당</th><td>{esc(meta.get("owner") or "-")}</td></tr>
<tr><th>기기</th><td>{esc(device_names)}</td></tr>
<tr><th>갱신</th><td>{esc(meta.get("updated") or "-")}</td></tr>
</table></div>"""

    if it["images"]:
        figures = "\n".join(
            f'<figure{wide_class(hub, meta, p)}><a href="states/{quote(p.name)}" target="_blank" rel="noopener" title="원본 크기로 열기">'
            f'<img src="states/{quote(p.name)}" alt="{esc(cap)}" loading="lazy"></a><figcaption>{esc(cap)}</figcaption></figure>'
            for p in it["images"]
            for cap in [" · ".join(x for x in (H.image_name(p)[0], devices.get(H.image_name(p)[1], H.image_name(p)[1])) if x)])
        shots = f'<div class="shots">\n{figures}\n</div>'
    else:
        shots = '<p class="empty">화면 이미지가 아직 없습니다.</p>'

    live = ""
    if it["live"]:
        live = f"""<h2>HTML 시안</h2>
<p><a href="live/index.html" target="_blank" rel="noopener">새 창에서 열기</a></p>
{live_frames(hub, meta)}"""

    used = spec.get("tokens") or []
    used_html = " ".join(token_chip(r, colors) for r in used) if used else '<span class="muted">없음</span>'
    rows = []
    by_device = any(isinstance(el, dict) and el.get("device") for el in spec.get("elements") or [])
    base = device_for(hub, meta)
    for el in spec.get("elements") or []:
        if not isinstance(el, dict):
            continue
        refs = " ".join(token_chip(r, colors) for r in el.get("tokens") or [])
        rows.append(f"<tr><td>{esc(str(el.get('name', '')))}</td>"
                    + (f"<td>{esc(devices.get(str(el.get('device') or base.get('id')), ''))}</td>" if by_device else "")
                    + "".join(f"<td>{esc(str(el.get(k, '')))}</td>" for k in ("x", "y", "width", "height"))
                    + f"<td>{refs}</td><td>{esc(str(el.get('note', '')))}</td></tr>")
    if rows:
        elements = ('<div class="scroll"><table><tr><th>요소</th>' + ('<th>기기</th>' if by_device else '') + '<th>x</th><th>y</th><th>너비</th><th>높이</th>'
                    '<th>토큰</th><th>메모</th></tr>\n' + "\n".join(rows) + "\n</table></div>")
    else:
        elements = '<p class="empty">요소 치수가 아직 없습니다.</p>'
    if rows and len(meta.get("devices") or devices) > 1 and not by_device:
        elements = f'<p class="muted">{esc(base.get("name") or base.get("id") or "")} 기준입니다.</p>\n' + elements
    notes = f'<p>{esc(spec["notes"])}</p>' if spec.get("notes") else ""

    src_rows = [f"<tr><td>{esc(tools.get(f.get('kind') or '', f.get('kind') or '-'))}</td>"
                f"<td>{esc(f.get('location') or '')}</td><td><code>{esc((f.get('sha256') or '')[:12])}</code></td>"
                f"<td>{esc(f.get('note') or '')}</td></tr>"
                for f in source.get("files") or [] if isinstance(f, dict)]
    sources = ('<div class="scroll"><table><tr><th>종류</th><th>위치</th><th>해시</th><th>메모</th></tr>\n'
               + "\n".join(src_rows) + "\n</table></div>") if src_rows else '<p class="muted">원본 기록 없음</p>'

    body = f"""<p class="muted"><a href="../../index.html">← 화면 목록</a></p>
<h1>{esc(meta.get("name") or it["id"])}</h1>
<p class="muted">{esc(it["id"])}</p>
{info}
{temp_section(it)}
<h2>상태별 화면</h2>
{shots}
{live}
<h2>치수와 토큰</h2>
<p>사용한 토큰: {used_html}</p>
{elements}
{notes}
<h2>원본</h2>
{sources}"""
    return page(hub, f"{meta.get('name') or it['id']} · {hub['title']}", body, depth=2)


def build_tokens(hub: dict, tokens: dict) -> str:
    def table(head: list[str], rows: list[str]) -> str:
        if not rows:
            return '<p class="empty">아직 값이 없습니다.</p>'
        return ('<div class="scroll"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>\n"
                + "\n".join(rows) + "\n</table></div>")

    color_rows = []
    for n, t in (tokens.get("color") or {}).items():
        dark = t.get("dark")
        dark_html = (f'<span class="swatch big" style="background:{esc(dark)}"></span> <code>{esc(dark)}</code>'
                     if dark else '<span class="muted">같음</span>')
        color_rows.append(f'<tr><td><code>color.{esc(n)}</code></td>'
                          f'<td><span class="swatch big" style="background:{esc(t.get("value", ""))}"></span> '
                          f'<code>{esc(t.get("value", ""))}</code></td><td>{dark_html}</td><td>{esc(t.get("note", ""))}</td></tr>')
    font_rows = [f'<tr><td><code>font.{esc(n)}</code></td><td>{esc(str(t.get("family", "")))}</td>'
                 f'<td>{esc(str(t.get("size", "")))}</td><td>{esc(str(t.get("weight", "")))}</td>'
                 f'<td>{esc(str(t.get("line_height", "")))}</td><td>{esc(t.get("note", ""))}</td></tr>'
                 for n, t in (tokens.get("font") or {}).items()]
    body = f"""<h1>토큰</h1>
<p class="muted">디자인 시스템에서 옮긴 값(<code>standards/tokens/tokens.json</code>)입니다. 정본은 디자인 시스템이고, 디자인 시스템 저장소가 없는 프로젝트에서만 이 값이 정본입니다. 크기 단위는 pt입니다. HTML 시안은 <code>tokens.css</code>의 CSS 변수를 씁니다.</p>
<h2>색</h2>
{table(["이름", "값", "다크 모드", "메모"], color_rows)}
<h2>글꼴</h2>
{table(["이름", "글꼴", "크기", "굵기", "줄 높이", "메모"], font_rows)}"""
    for group, title in (("space", "간격"), ("radius", "모서리")):
        rows = [f'<tr><td><code>{group}.{esc(n)}</code></td><td>{esc(str(t.get("value", "")))}</td>'
                f'<td>{esc(t.get("note", ""))}</td></tr>' for n, t in (tokens.get(group) or {}).items()]
        body += f"\n<h2>{title}</h2>\n" + table(["이름", "값", "메모"], rows)
    return page(hub, f"토큰 · {hub['title']}", body)


def build_tokens_css(tokens: dict) -> str:
    light, dark = [], []
    for n, t in (tokens.get("color") or {}).items():
        light.append(f"  --color-{n}: {t.get('value')};")
        if t.get("dark"):
            dark.append(f"  --color-{n}: {t['dark']};")
    for n, t in (tokens.get("font") or {}).items():
        light.append(f"  --font-{n}-family: \"{t.get('family')}\";")
        light.append(f"  --font-{n}-size: {t.get('size')}px;")
        light.append(f"  --font-{n}-weight: {t.get('weight')};")
        light.append(f"  --font-{n}-line-height: {t.get('line_height')}px;")
    for group in ("space", "radius"):
        for n, t in (tokens.get(group) or {}).items():
            light.append(f"  --{group}-{n}: {t.get('value')}px;")
    css = "/* 생성물 — tokens/tokens.json에서 만듭니다. 1pt = 1px */\n:root {\n" + "\n".join(light) + "\n}\n"
    if dark:
        css += "@media (prefers-color-scheme: dark) {\n  :root {\n" + "\n".join("  " + d for d in dark) + "\n  }\n}\n"
    return css


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    H.use_utf8_output()
    hub = H.load_hub()
    tokens = H.load_tokens()
    wrong = check_hub(hub) + check_tokens(tokens)
    if wrong:
        print("\n".join(f"오류  {msg}" for msg in wrong))
        return 1
    policy, note = H.policy_root()
    items = collect(hub, policy)

    if SITE.exists():
        shutil.rmtree(SITE)
    write(SITE / "hub.css", CSS)
    write(SITE / "tokens.css", build_tokens_css(tokens))
    write(SITE / "index.html", build_index(hub, items))
    write(SITE / "tokens.html", build_tokens(hub, tokens))
    for it in items:
        out = SITE / "screens" / it["id"]
        write(out / "index.html", build_screen(hub, it, tokens))
        if it["images"]:
            (out / "states").mkdir(parents=True, exist_ok=True)
            for img in it["images"]:
                shutil.copy2(img, out / "states" / img.name)
        if it["live"]:
            shutil.copytree(it["dir"] / "live", out / "live")
            mark_temp(out / "live")

    if note:
        print(f"안내  {note}")
    print(f"만듦  {SITE.relative_to(H.PRODUCT).as_posix()}/ — 화면 {len(items)}개 · 열기: index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
