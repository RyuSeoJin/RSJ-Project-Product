"""화면 상태를 바꿉니다. 그 상태에 필요한 것이 갖춰졌는지 먼저 검사합니다.

    python3 scripts/screens/set_status.py {화면 ID} draft|review|final     # 작업 중 · 검토 · 확정으로 적어도 됩니다

final로 바꾸면 그 기획서의 최신 커밋을 brief.commit에, 기획서가 따르는 다른 문서의 정책(시스템 문서 등)을 brief.follows에 기록합니다.
다른 상태로 바꾸면 둘을 비웁니다.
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
from check_screens import check_screen  # noqa: E402


def main() -> int:
    H.use_utf8_output()
    hub = H.load_hub()
    names = H.labels(hub, "statuses")
    p = H.project.Parser(description="화면 상태를 바꿉니다.")
    p.add_argument("screen_id", help="화면 ID")
    p.add_argument("status", nargs="+", help=" · ".join(f"{s}({names.get(s, s)})" for s in H.STATUS_ORDER))
    a = p.parse_args()
    word = " ".join(a.status)                 # 「작업 중」은 따옴표 없이 적으면 두 값으로 들어옵니다
    a.status = next((s for s in H.STATUS_ORDER if word in (s, names.get(s), names.get(s, "").replace(" ", ""))), "")
    if not a.status:
        print(f"오류  상태 `{word}`는 쓸 수 없습니다 — {' · '.join(f'{s}({names.get(s, s)})' for s in H.STATUS_ORDER)} 가운데서 고릅니다")
        return 2

    screen = H.screens_dir() / a.screen_id
    if not (screen / "meta.json").is_file():
        print(f"오류  화면 `{a.screen_id}`가 없습니다")
        return 1
    tokens = H.load_tokens()
    policy, note = H.policy_root()
    meta, wrong = H.screen_file(screen / "meta.json")
    if wrong:
        print("\n".join(f"오류  {msg}" for msg in wrong))
        return 1
    old = meta.get("status")
    brief = meta["brief"] = meta.get("brief") or {"file": "", "section": "", "commit": ""}
    latest = None
    brief.pop("follows", None)

    if a.status == "final":
        if note:
            print(f"오류  확정하려면 기획서의 커밋 기록이 필요합니다 — {note}")
            return 1
        file = brief.get("file") or ""
        if not file:
            print("오류  기획서 파일(brief.file)이 비어 있습니다")
            return 1
        if H.is_shallow(policy):
            print("오류  이력을 일부만 받은 저장소라 기획서를 마지막으로 바꾼 커밋을 알 수 없습니다 — `git fetch --unshallow`로 전체 이력을 받은 뒤 다시 확정합니다")
            return 1
        latest = H.latest_brief_commit(policy, hub, file)
        if latest is None:
            print(f"오류  기획서 `{file}`의 커밋을 찾을 수 없습니다 — 파일이 없거나 아직 커밋되지 않았습니다")
            return 1
        brief["commit"] = latest
        follows = H.followed(hub, file)
        if follows:
            brief["follows"] = follows
    else:
        brief["commit"] = ""
    meta["status"] = a.status
    meta["updated"] = H.today()

    errors, warnings = check_screen(screen, hub, tokens, policy, meta=meta)
    for msg in warnings:
        print(f"경고  {msg}")
    if errors:
        for msg in errors:
            print(f"오류  {msg}")
        print(f"상태를 바꾸지 않았습니다 — {names.get(old, old)} 그대로입니다")
        return 1

    H.write_json(screen / "meta.json", meta)
    tail = f" · 기획서 커밋 {latest[:7]}" if latest else ""
    print(f"{a.screen_id}: {names.get(old, old)} → {names[a.status]}{tail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
