"""빈 제출 묶음으로 새 화면을 만듭니다.

    python3 scripts/screens/new_screen.py {화면 ID} --name "화면 이름" [--brief 01_notice.md]
        [--section "기획서 안의 제목"] [--tool photoshop] [--owner 담당] [--device phone]
"""
from __future__ import annotations

import sys

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "hub"))
try:
    import hub as H  # noqa: E402 — 공통 도구(scripts/hub/hub.py)
except ModuleNotFoundError as e:
    raise SystemExit(f"오류  도구 파일 {e.name}.py가 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다")


def main() -> int:
    H.use_utf8_output()
    p = H.project.Parser(description="빈 제출 묶음으로 새 화면을 만듭니다.")
    p.add_argument("screen_id", help="화면 ID — 영문 · 숫자 · 하이픈")
    p.add_argument("--name", required=True, help="기획서 「화면 및 UI 정의」의 화면 이름")
    p.add_argument("--brief", default="", help="기획서 파일 이름 — 01_notice.md처럼(brief/01_notice.md도 됨)")
    p.add_argument("--section", default="", help="기획서 안의 제목")
    p.add_argument("--tool", default="", help="작업 도구 — config.json의 tools")
    p.add_argument("--owner", default="", help="담당자")
    p.add_argument("--device", action="append", default=[], help="기기 ID — 여러 번 쓸 수 있습니다")
    a = p.parse_args()

    hub = H.load_hub()
    a.brief = H.brief_arg(hub, a.brief)
    tools = H.labels(hub, "tools")
    devices = [d["id"] for d in hub.get("devices", [])]
    screen = H.screens_dir() / a.screen_id
    problems = []
    if not H.SCREEN_ID.match(a.screen_id):
        problems.append("화면 ID는 영문 · 숫자 · 하이픈으로 씁니다(예: notice-list)")
    elif screen.exists():
        problems.append(f"화면 `{a.screen_id}`가 이미 있습니다")
    if a.tool and a.tool not in tools:
        problems.append(f"작업 도구 `{a.tool}`는 {' · '.join(tools)} 중 하나여야 합니다")
    for d in a.device:
        if d not in devices:
            problems.append(f"기기 `{d}`는 {' · '.join(devices)} 중 하나여야 합니다")
    if a.section and not a.brief:
        problems.append("--section은 --brief와 함께 씁니다")
    if a.brief:
        policy, note = H.policy_root()
        if policy is None:
            print(f"경고  {note} — 기획서 `{a.brief}`가 있는지 확인하지 못했습니다")
        elif not (policy / H.brief_path(hub, a.brief)).is_file():
            problems.append(f"기획서 `{a.brief}`를 {hub['policy']['brief_dir']}에서 찾을 수 없습니다")
    if problems:
        for msg in problems:
            print(f"오류  {msg}")
        return 1

    names = H.screen_names(hub)
    if names is not None and a.name not in names:
        print(f"경고  화면 이름 「{a.name}」이(가) 화면 및 UI 정의(brief/00-1_screen-ui.md)에 없습니다 — 그 문서의 이름을 그대로 씁니다")
    template = H.SCREEN_TEMPLATE
    (screen / "states").mkdir(parents=True)
    for name in H.SCREEN_FILES:
        data = H.load_json(template / name)
        if name == "meta.json":
            data.update(id=a.screen_id, name=a.name, tool=a.tool, owner=a.owner,
                        devices=a.device, updated=H.today())
            data["brief"] = {"file": a.brief, "section": a.section, "commit": ""}
        H.write_json(screen / name, data)

    if not a.device and len(devices) > 1:
        print(f"안내  기기를 적지 않아 전체 기기({' · '.join(devices)})에서 쓰는 화면으로 봅니다 — 일부에서만 쓰면 meta.json의 devices에 그 기기만 적습니다")
    print(f"만듦  {screen.relative_to(H.PRODUCT).as_posix()}/")
    print("다음  states/에 화면 이미지를 넣고 spec.json · source.json을 채운 뒤")
    print(f"      python3 scripts/screens/set_status.py {a.screen_id} review")
    return 0


if __name__ == "__main__":
    sys.exit(main())
