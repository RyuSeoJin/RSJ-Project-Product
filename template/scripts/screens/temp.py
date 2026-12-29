"""임시 항목을 다룹니다 — 정책이나 리소스가 정해지지 않아 목업으로 채운 것의 기록입니다.

    python3 scripts/screens/temp.py add {화면 ID} --kind image --what "목록 그림 6장" --reason "목록에 넣을 것이 정해지지 않음"
                           [--where "공지 목록"] [--policy NTC-P03 [--brief 01_notice.md]] [--resource 이름]
    python3 scripts/screens/temp.py done {화면 ID} T1
    python3 scripts/screens/temp.py placeholder {화면 ID} --size 402x874 --label "카드 그림" [--out live/temp-card.svg]
    python3 scripts/screens/temp.py report [--check]

- add          임시 항목을 적고 번호(T1 · T2 …)를 붙입니다. --policy는 기다리는 기획서 정책 ID입니다
               (--brief를 생략하면 화면에 연결된 기획서). --resource는 기다리는 리소스 이름입니다.
- done         실제 값으로 바꾼 임시 항목을 지웁니다.
- placeholder  「임시」 글자가 든 자리 채움 그림(SVG)을 만듭니다.
- report       모든 화면의 임시 항목을 모아 roadmap/temp-items.md에 적습니다. 기다리던 정책이 「확정」이
               되었거나 리소스가 리소스 표에 생기면 「작업 필요」로 올라옵니다. scripts/build.py가 함께 만듭니다.
               --check는 쓰지 않고 최신인지만 봅니다. 임시 항목이 한 번도 없던 저장소에는 파일을 만들지 않습니다.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "hub"))
try:
    import hub as H  # noqa: E402 — 공통 도구(scripts/hub/hub.py)
except ModuleNotFoundError as e:
    raise SystemExit(f"오류  도구 파일 {e.name}.py가 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다")

STATE_ORDER = ("ready", "missing", "unclear", "unlinked", "waiting", "unknown")
STATE_NOTE = {
    "ready": "기다리던 정책이 확정되었거나 리소스가 생겼습니다. 임시 값을 실제 값으로 바꿉니다",
    "missing": "적어 둔 기획서나 정책 ID를 찾지 못했습니다. 기획서에서 ID가 바뀌었는지 확인합니다",
    "unclear": "기획서의 상태 칸을 읽지 못했습니다. 기획서를 직접 확인합니다",
    "unlinked": "기다리는 정책이나 리소스를 적지 않았습니다. 기획서에 미결 항목으로 올리고 그 ID를 적습니다",
    "waiting": "정책이 아직 미결 · 승인 전이거나, 값을 개발이나 운영이 정하는 중이거나, 리소스가 아직 없습니다",
    "unknown": "기획서 자리를 찾지 못해 확인하지 못했습니다",
}
BADGE = {"ready": "빨강", "missing": "빨강", "unclear": "주황", "unlinked": "회색", "waiting": "주황", "unknown": "회색"}


def screen_dir(screen_id: str) -> Path | None:
    path = H.screens_dir() / screen_id
    return path if (path / "meta.json").is_file() else None


def collect(hub: dict, policy: Path | None) -> list[dict]:
    rows = []
    for screen in H.screen_dirs():
        meta, _ = H.screen_file(screen / "meta.json")
        if not meta:
            continue                          # 까닭은 check_screens.py가 알립니다
        brief = (meta.get("brief") or {}).get("file") or ""
        for item in H.temp_items(screen):
            state, detail = H.temp_state(item, hub, policy, brief)
            rows.append({"screen": screen.name, "name": meta.get("name") or screen.name, "status": meta.get("status"),
                         "item": item, "state": state, "detail": detail})
    rows.sort(key=lambda r: (STATE_ORDER.index(r["state"]), r["screen"], str(r["item"].get("id", ""))))
    return rows


def cell(text) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def report_md(rows: list[dict]) -> str:
    badges = ", ".join(f"{H.TEMP_STATES[s]}={BADGE[s]}" for s in STATE_ORDER)
    out = [
        "---", "문서: 임시 항목", "생성: scripts/screens/temp.py report", f"배지: {badges}", "뷰어: markcont", "---", "",
        "# 임시 항목", "",
        "> [!NOTE]",
        "> 스크립트가 만든 파일입니다. 손으로 고치지 않습니다 — 화면의 `temp.json`을 고치고 "
        "`python3 scripts/build.py`로 다시 만듭니다.", "",
        "정책이나 리소스가 정해지지 않아 목업으로 채운 것의 목록입니다. 임시 항목이 남은 화면은 「확정」으로 바꿀 수 없고, "
        "임시 값은 개발 기준이 아닙니다.", "",
        "## 한눈에", "", "| 상태 | 항목 | 뜻 |", "|---|---|---|",
    ]
    for s in STATE_ORDER:
        out.append(f"| {H.TEMP_STATES[s]} | {sum(1 for r in rows if r['state'] == s)} | {STATE_NOTE[s]} |")
    out += ["", "## 항목", ""]
    if not rows:
        out += ["임시 항목이 없습니다.", ""]
        return "\n".join(out)
    out += ["| 상태 | 화면 | 임시 | 종류 | 무엇 | 이유 | 기다리는 것 |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        it = r["item"]
        what = cell(it.get("what"))
        if it.get("where"):
            what += f"<br>자리: {cell(it['where'])}"
        out.append(f"| {H.TEMP_STATES[r['state']]} | {cell(r['name'])}<br>`{r['screen']}` | {cell(it.get('id'))} | "
                   f"{H.TEMP_KINDS.get(it.get('kind'), cell(it.get('kind')))} | {what} | {cell(it.get('reason'))} | "
                   f"{cell(r['detail'])} |")
    out.append("")
    return "\n".join(out)


def cmd_add(a) -> int:
    screen = screen_dir(a.screen_id)
    if screen is None:
        print(f"오류  화면 `{a.screen_id}`가 없습니다")
        return 1
    if a.kind not in H.TEMP_KINDS:
        print(f"오류  --kind는 {' · '.join(f'{k}({v})' for k, v in H.TEMP_KINDS.items())} 중 하나여야 합니다")
        return 1
    if a.brief and not a.policy:
        print("오류  --brief는 --policy와 함께 씁니다")
        return 1
    hub = H.load_hub()
    policy, _ = H.policy_root()
    path = screen / "temp.json"
    meta, wrong = H.screen_file(screen / "meta.json")
    data, more = H.screen_file(path) if path.is_file() else ({}, [])
    if wrong + more:
        print("\n".join(f"오류  {msg}" for msg in wrong + more))
        return 1
    items = data["items"] = data.get("items") or []
    numbers = [int(i["id"][1:]) for i in items if isinstance(i, dict) and H.TEMP_ID.match(str(i.get("id", "")))]
    item = {"id": f"T{max(numbers, default=0) + 1}", "kind": a.kind, "what": a.what}
    if a.where:
        item["where"] = a.where
    item["reason"] = a.reason
    waits = {}
    if a.policy:
        waits["brief"] = H.brief_arg(hub, a.brief) or (meta.get("brief") or {}).get("file") or ""
        waits["policy"] = a.policy
    if a.resource:
        waits["resource"] = a.resource
    if waits:
        item["waits_on"] = waits
    item["added"] = H.today()
    state, detail = H.temp_state(item, hub, policy, (meta.get("brief") or {}).get("file") or "")
    if state == "missing":
        print(f"오류  {detail} — 적지 않았습니다")
        return 1
    items.append(item)
    H.write_json(path, data)
    print(f"{a.screen_id}: 임시 {item['id']} 「{a.what}」 — {H.TEMP_STATES[state]}({detail})")
    if state == "unlinked":
        print("안내  기다리는 정책(--policy)이나 리소스(--resource)를 적어 두어야 나중에 찾을 수 있습니다")
    if meta.get("status") == "final":
        print("경고  확정 화면에 임시 항목이 생겼습니다 — 검사가 오류로 알립니다. 상태를 검토나 작업 중으로 되돌립니다")
    return 0


def cmd_done(a) -> int:
    screen = screen_dir(a.screen_id)
    if screen is None:
        print(f"오류  화면 `{a.screen_id}`가 없습니다")
        return 1
    path = screen / "temp.json"
    data, wrong = H.screen_file(path) if path.is_file() else ({}, [])
    if wrong:
        print("\n".join(f"오류  {msg}" for msg in wrong))
        return 1
    items = data.get("items") or []
    keep = [i for i in items if not (isinstance(i, dict) and i.get("id") == a.temp_id)]
    if len(keep) == len(items):
        print(f"오류  `{a.screen_id}`에 임시 {H.project.josa(a.temp_id, '이가')} 없습니다")
        return 1
    live = screen / "live"
    marked = [p.relative_to(screen).as_posix() for p in live.rglob("*.html")
              if f'data-temp="{a.temp_id}"' in p.read_text(encoding="utf-8", errors="replace")] if live.is_dir() else []
    if marked:
        print(f"오류  HTML 시안에 data-temp=\"{a.temp_id}\" 표시가 남아 있습니다 — {' · '.join(marked)}. "
              "실제 값으로 바꾸고 표시를 지운 뒤 다시 합니다")
        return 1
    data["items"] = keep
    H.write_json(path, data)
    print(f"{a.screen_id}: 임시 {a.temp_id} 지움 · 남은 임시 항목 {len(keep)}개")
    return 0


def cmd_placeholder(a) -> int:
    screen = screen_dir(a.screen_id)
    if screen is None:
        print(f"오류  화면 `{a.screen_id}`가 없습니다")
        return 1
    m = re.fullmatch(r"(\d+)x(\d+)", a.size)
    if not m:
        print("오류  --size는 402x874처럼 씁니다")
        return 1
    w, h = int(m.group(1)), int(m.group(2))
    out = (screen / a.out).resolve()
    if screen.resolve() not in out.parents or out.suffix.lower() != ".svg":
        print("오류  --out은 화면 폴더 안의 .svg 파일이어야 합니다")
        return 1
    big = max(12, min(w, h) // 5)
    small = max(9, big // 3)
    label = (a.label + " · " if a.label else "") + f"{w} × {h}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
           f'<rect width="{w}" height="{h}" fill="#d9d9de"/>\n'
           f'<path d="M0 0L{w} {h}M{w} 0L0 {h}" stroke="#b4b4bd" stroke-width="2"/>\n'
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="none" stroke="#e5484d" stroke-width="2" stroke-dasharray="8 6"/>\n'
           f'<text x="{w / 2}" y="{h / 2}" text-anchor="middle" font-family="sans-serif" font-weight="700" '
           f'font-size="{big}" fill="#e5484d">임시</text>\n'
           f'<text x="{w / 2}" y="{h / 2 + big * 0.9}" text-anchor="middle" font-family="sans-serif" '
           f'font-size="{small}" fill="#55555e">{label.replace("&", "&amp;").replace("<", "&lt;")}</text>\n'
           "</svg>\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"만듦  {H.SCREENS.name}/{a.screen_id}/{out.relative_to(screen.resolve()).as_posix()} — temp.py add로 임시 항목에 적습니다")
    return 0


def cmd_report(a) -> int:
    hub = H.load_hub()
    policy, note = H.policy_root()
    rows = collect(hub, policy)
    dest = H.TEMP_REPORT
    if not rows and not dest.is_file():
        print("임시 항목이 없습니다 — roadmap/temp-items.md를 만들지 않습니다")
        return 0
    if H.resources_state == "unread":
        print("안내  리소스 표를 읽지 못해 roadmap/temp-items.md를 그대로 둡니다 — `gh auth status`를 보고 다시 실행합니다")
        return 0
    text = report_md(rows)
    if a.check:
        if not dest.is_file() or dest.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            print("낡음  roadmap/temp-items.md — python3 scripts/build.py로 다시 만듭니다")
            return 1
        print(f"최신  roadmap/temp-items.md — 임시 항목 {len(rows)}개")
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    if note:
        print(f"안내  {note}")
    print(f"만듦  roadmap/temp-items.md — 임시 항목 {len(rows)}개")
    for s in STATE_ORDER:
        mine = [r for r in rows if r["state"] == s]
        if not mine:
            continue
        print(f"{H.TEMP_STATES[s]} {len(mine)}")
        for r in mine:
            print(f"  {r['screen']} {r['item'].get('id')} 「{r['item'].get('what', '')}」 — {r['detail']}")
    return 0


def main() -> int:
    H.use_utf8_output()
    p = H.project.Parser(description="임시 항목을 다룹니다.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="임시 항목 적기")
    s.add_argument("screen_id")
    s.add_argument("--kind", required=True, help="text 문구 · data 데이터 · image 그림 · value 값")
    s.add_argument("--what", required=True, help="무엇을 임시로 채웠나")
    s.add_argument("--reason", required=True, help="왜 임시인가")
    s.add_argument("--where", default="", help="화면의 어느 자리인가")
    s.add_argument("--policy", default="", help="기다리는 정책 ID")
    s.add_argument("--brief", default="", help="그 정책이 있는 기획서 파일(생략하면 화면에 연결된 기획서 · 시스템 문서는 standards/이름.md)")
    s.add_argument("--resource", default="", help="기다리는 리소스 이름")
    s.set_defaults(func=cmd_add)
    s = sub.add_parser("done", help="실제 값으로 바꾼 임시 항목 지우기")
    s.add_argument("screen_id")
    s.add_argument("temp_id")
    s.set_defaults(func=cmd_done)
    s = sub.add_parser("placeholder", help="「임시」 자리 채움 그림 만들기")
    s.add_argument("screen_id")
    s.add_argument("--size", required=True, help="가로x세로(pt) — 예: 402x874")
    s.add_argument("--label", default="")
    s.add_argument("--out", default="live/temp-placeholder.svg", help="화면 폴더 안의 경로")
    s.set_defaults(func=cmd_placeholder)
    s = sub.add_parser("report", help="모든 화면의 임시 항목을 모아 roadmap/temp-items.md에 적기")
    s.add_argument("--check", action="store_true", help="쓰지 않고 최신인지만 봄")
    s.set_defaults(func=cmd_report)
    a = p.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
