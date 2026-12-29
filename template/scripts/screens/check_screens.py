"""저장소 설정 · 토큰 · 화면 제출 묶음을 검사합니다.

    python3 scripts/screens/check_screens.py

오류가 있으면 1로 끝납니다. 경고는 알리기만 합니다.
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


def check_hub(hub: dict) -> list[str]:
    errors = []
    for key in ("title", "policy", "devices", "statuses", "tools"):
        if key not in hub:
            errors.append(f"config.json: `{key}`이(가) 없습니다")
    if tuple(s.get("id") for s in hub.get("statuses", [])) != H.STATUS_ORDER:
        errors.append("config.json: statuses는 draft · review · final 순서여야 합니다")
    return errors


def check_tokens(tokens: dict) -> list[str]:
    errors = []
    for group in sorted(set(tokens) - set(H.TOKEN_GROUPS)):
        errors.append(f"tokens.json: 모르는 묶음 `{group}`")
    for group in H.TOKEN_GROUPS:
        items = tokens.get(group)
        if not isinstance(items, dict):
            errors.append(f"tokens.json: `{group}` 묶음이 없습니다")
            continue
        for name, tok in items.items():
            where = f"tokens.json: {group}.{name}"
            if not H.TOKEN_NAME.match(name):
                errors.append(f"{where} — 이름은 영문 소문자 · 숫자 · 하이픈으로 씁니다")
            if not isinstance(tok, dict):
                errors.append(f"{where} — 값은 객체여야 합니다")
                continue
            if group == "color":
                for key in ("value", "dark"):
                    v = tok.get(key)
                    if key == "dark" and v is None:
                        continue
                    if not isinstance(v, str) or not H.HEX_COLOR.match(v):
                        errors.append(f"{where}.{key} — #RRGGBB 또는 #RRGGBBAA여야 합니다")
            elif group == "font":
                if not tok.get("family"):
                    errors.append(f"{where} — family가 필요합니다")
                for key in ("size", "weight", "line_height"):
                    if not isinstance(tok.get(key), (int, float)):
                        errors.append(f"{where}.{key} — 숫자여야 합니다")
            elif not isinstance(tok.get("value"), (int, float)):
                errors.append(f"{where}.value — 숫자여야 합니다")
    return errors


def token_names(tokens: dict) -> set[str]:
    return {f"{g}.{n}" for g in H.TOKEN_GROUPS for n in (tokens.get(g) or {})}


def check_screen(screen: Path, hub: dict, tokens: dict, policy: Path | None,
                 meta: dict | None = None) -> tuple[list[str], list[str]]:
    """화면 하나의 (오류, 경고). meta를 주면 디스크의 meta.json 대신 씁니다."""
    sid = screen.name
    errors: list[str] = []
    warnings: list[str] = []

    def err(msg: str) -> None:
        errors.append(f"{H.SCREENS.name}/{sid}: {msg}")

    def warn(msg: str) -> None:
        warnings.append(f"{H.SCREENS.name}/{sid}: {msg}")

    data: dict = {}
    for name in H.SCREEN_FILES:
        if name == "meta.json" and meta is not None:
            data[name] = meta
            continue
        path = screen / name
        if not path.is_file():
            err(f"{name}이(가) 없습니다")
            continue
        data[name], wrong = H.screen_file(path)
        for msg in wrong:
            err(msg)
    meta = data.get("meta.json")
    if not meta:
        return errors, warnings
    spec = data.get("spec.json") or {}
    source = data.get("source.json") or {}
    tools = H.labels(hub, "tools")
    devices = [d["id"] for d in hub.get("devices", [])]

    if not H.SCREEN_ID.match(sid):
        err("화면 ID(폴더 이름)는 영문 · 숫자 · 하이픈으로 씁니다")
    if meta.get("id") != sid:
        err(f"meta.json의 id `{meta.get('id')}`가 폴더 이름과 다릅니다")
    if not meta.get("name"):
        err("화면 이름(name)이 비어 있습니다")
    else:
        names = H.screen_names(hub)
        if names is not None and meta["name"] not in names:
            warn(f"화면 이름 「{meta['name']}」이(가) 화면 및 UI 정의(brief/00-1_screen-ui.md)에 없습니다")
    status = meta.get("status")
    if status not in H.STATUS_ORDER:
        err(f"상태 `{status}`는 draft · review · final 중 하나여야 합니다")
        return errors, warnings
    level = H.STATUS_ORDER.index(status)
    tool = meta.get("tool") or ""
    if tool and tool not in tools:
        err(f"작업 도구 `{tool}`가 config.json의 tools에 없습니다")
    mine = [str(d) for d in meta.get("devices") or []]
    uses = mine or devices                    # 비우면 전체 기기
    for d in mine:
        if d not in devices:
            err(f"기기 `{d}`가 project.json의 devices에 없습니다")
    shot = {H.image_name(p)[1] for p in H.state_images(screen)}
    for d in sorted(shot - {""} - set(uses)):
        err(f"states/의 그림이 이 화면의 기기가 아닌 `@{d}`로 끝납니다 — 기기는 {' · '.join(uses) or '없음'}입니다")
    if len(uses) > 1 and level >= 1:
        lost = [d for d in uses if d not in shot]
        if lost:
            (err if level >= 2 else warn)(f"기기 {' · '.join(lost)}의 그림이 없습니다 — 기기가 둘 이상이면 states/에 `default@{lost[0]}.png`처럼 기기마다 넣습니다"
                                          + ("" if mine else " · meta.json의 devices가 비어 있어 전체 기기로 봅니다. 쓰지 않는 기기가 있으면 쓰는 기기만 적습니다"))
    sizes = {d["id"]: d for d in hub.get("devices", [])}
    for p in H.state_images(screen):
        raw = p.read_bytes()
        if not H.image_kind(raw):
            err(f"그림 {p.name}을(를) 그림으로 열 수 없습니다 — PNG · JPG · WebP가 아니거나 비었거나 깨진 파일입니다. 다시 내보내 넣습니다")
            continue
        dev, got = sizes.get(H.image_name(p)[1] or (uses[0] if uses else "")), H.image_size(raw)
        # 길게 이어 붙인 그림은 기기보다 세로로 길어도 됨 — 기기보다 옆으로 넓은 것만 다른 기기의 그림으로 봄
        if dev and got and all(got) and got[0] / got[1] > dev["width"] / dev["height"] * 1.05:
            warn(f"그림 {p.name}({got[0]}×{got[1]})이 기기 {dev.get('name') or dev['id']}({dev['width']}×{dev['height']})보다 옆으로 넓습니다"
                 f" — 다른 기기의 그림이 아닌지 봅니다. 다른 기기의 그림이면 이름 끝에 `@기기 ID`를 붙입니다")
    brief = meta.get("brief") or {}
    elements = spec.get("elements") or []

    # 상태별로 갖춰야 하는 것
    if level >= 1:
        if not brief.get("file"):
            err("검토 이상은 기획서 파일(brief.file)이 필요합니다")
        if not H.state_images(screen):
            err("검토 이상은 states/에 화면 이미지가 1장 이상 필요합니다")
        if not tool:
            err(f"검토 이상은 작업 도구가 필요합니다 — meta.json의 `tool`에 {' · '.join(f'`{i}`({n})' for i, n in tools.items())} 가운데 하나를 적습니다(다른 도구를 쓰면 scripts/hub/config.json의 `tools`에 더합니다)")
    if level >= 2:
        if not brief.get("commit"):
            err("확정은 기획서 커밋(brief.commit)이 필요합니다 — set_status.py로 확정합니다")
        if not elements:
            err("확정은 spec.json의 요소(elements)가 1개 이상 필요합니다")
        if not meta.get("owner"):
            err("확정은 담당자(owner)가 필요합니다")

    # spec.json
    refs = [str(r) for r in spec.get("tokens") or []]
    for i, el in enumerate(elements, 1):
        where = f"spec.json 요소 {i}"
        if not isinstance(el, dict):
            err(f"{where} — 객체여야 합니다")
            continue
        if not el.get("name"):
            err(f"{where} — 이름(name)이 필요합니다")
        if el.get("device") and str(el["device"]) not in uses:
            err(f"{where}({el.get('name') or ''}) — 기기 `{el['device']}`가 이 화면의 기기가 아닙니다 — 기기는 {' · '.join(uses) or '없음'}입니다")
        for key in ("x", "y", "width", "height"):
            if not isinstance(el.get(key), (int, float)):
                err(f"{where}({el.get('name') or ''}) — {H.project.josa(key, '은는')} 숫자여야 합니다")
        if not isinstance(el.get("tokens") or [], list):
            err(f"{where}({el.get('name') or ''}) — tokens는 `[ … ]` 모양이어야 합니다")
            continue
        refs.extend(str(r) for r in el.get("tokens") or [])
    known = token_names(tokens)
    for ref in sorted(set(refs)) if H.project.uses("토큰") else ():      # 토큰을 빼고 쓰면 디자인 시스템의 이름이라 여기서 확인하지 않음
        if ref not in known:
            (err if level >= 2 else warn)(f"토큰 `{ref}`가 tokens.json에 없습니다")

    # 화면이 쓰는 리소스 — 리소스 표의 이름
    table = H.load_resources()
    for name in map(str, spec.get("resources") or []):
        row = table.get(name)
        if table and row is None:
            (err if level >= 2 else warn)(f"리소스 `{name}`이(가) 리소스 표에 없습니다")
        elif row and "placeholder" in row["flags"] and level >= 2:
            warn(f"확정 화면이 자리 채움 리소스 `{name}`을(를) 씁니다")

    # temp.json — 임시 항목
    temp = data.get("temp.json") or {}
    items = temp.get("items") or []
    seen: set[str] = set()
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            err(f"temp.json 항목 {i} — 객체여야 합니다")
            continue
        tid = str(item.get("id") or "")
        where = f"임시 {tid or i}"
        if not H.TEMP_ID.match(tid):
            err(f"temp.json 항목 {i} — id는 T1 · T2처럼 씁니다")
        elif tid in seen:
            err(f"{where} — id가 겹칩니다")
        seen.add(tid)
        if item.get("kind") not in H.TEMP_KINDS:
            err(f"{where} — kind는 {' · '.join(H.TEMP_KINDS)} 중 하나여야 합니다")
        for key, label in (("what", "무엇"), ("reason", "이유")):
            if not item.get(key):
                err(f"{where} — {label}({key})이 필요합니다")
        state, detail = H.temp_state(item, hub, policy, brief.get("file") or "")
        if state == "missing":
            err(f"{where} — {detail}")
        elif state == "ready":
            warn(f"{where} 「{item.get('what', '')}」 — 기다리던 것이 정해졌습니다 · 작업 필요({detail})")
        elif state == "unclear":
            warn(f"{where} — {detail}")
        elif state == "unlinked":
            warn(f"{where} 「{item.get('what', '')}」 — 기다리는 정책이나 리소스를 적지 않아 나중에 찾을 수 없습니다")
    if level >= 2 and items:
        err(f"임시 항목 {len(items)}개가 남아 있어 확정할 수 없습니다 — 실제 값으로 바꾼 뒤 temp.py done으로 지웁니다")
    live_dir = screen / "live"
    if live_dir.is_dir():
        marked = set()
        for page in live_dir.rglob("*.html"):
            marked |= set(re.findall(r'data-temp="([^"]+)"', page.read_text(encoding="utf-8", errors="replace")))
        for tid in sorted(marked - seen):
            err(f"HTML 시안의 data-temp=\"{tid}\"가 temp.json에 없습니다")

    # source.json
    for i, f in enumerate(source.get("files") or [], 1):
        if not isinstance(f, dict) or not f.get("location"):
            err(f"source.json 파일 {i} — 위치(location)가 필요합니다")
            continue
        if f.get("kind") and f["kind"] not in tools:
            err(f"source.json 파일 {i} — 종류 `{f['kind']}`가 config.json의 tools에 없습니다")

    # live/
    live = screen / "live"
    if live.is_dir() and not (live / "index.html").is_file():
        warn("live/에 index.html이 없습니다")

    # 기획서 연결
    state, latest = H.policy_state(hub, policy, meta)
    file = brief.get("file") or ""
    if state == "missing":
        err(f"기획서 `{file}`를 찾을 수 없습니다")
    elif state == "uncommitted":
        warn(f"기획서 `{file}`가 아직 커밋되지 않았습니다")
    elif state == "edited" and level >= 2:
        warn(f"기획서 `{file}`에 커밋하지 않은 수정이 있습니다 — 확정은 커밋된 {latest[:7]} 기준입니다. 커밋하면 화면을 다시 대조한 뒤 `python3 scripts/screens/set_status.py {sid} final`")
    elif state == "changed" and level >= 2:
        pinned = brief["commit"]
        if H.git(policy, "cat-file", "-e", f"{pinned}^{{commit}}") is None:
            shallow = H.is_shallow(policy)
            err(f"기획서 커밋 {pinned[:7]}을(를) 기획서 저장소에서 찾을 수 없습니다"
                + (" — 이력을 일부만 받은 저장소입니다. `git fetch --unshallow`로 전체 이력을 받은 뒤 다시 검사합니다" if shallow else ""))
        else:
            warn(f"기획서 바뀜 · 재확인 필요 — 확정 {pinned[:7]} → 지금 {latest[:7]} · 화면을 다시 대조한 뒤 `python3 scripts/screens/set_status.py {sid} final`")
    moved = H.followed_changes(meta) if level >= 2 else []
    if moved:
        warn(f"기획서가 따르는 정책이 바뀜 · 재확인 필요 — {' · '.join(moved)} · 화면을 다시 대조한 뒤 `python3 scripts/screens/set_status.py {sid} final`")
    section = brief.get("section") or ""
    if section and state not in ("none", "unknown", "missing") and isinstance(section, str):
        text = (policy / H.brief_path(hub, file)).read_text(encoding="utf-8", errors="replace")
        if not any(line.lstrip().startswith("#") and section in line for line in text.splitlines()):
            warn(f"기획서 `{file}`에 제목 「{section}」이(가) 없습니다")
    return errors, warnings


def main() -> int:
    H.use_utf8_output()
    errors: list[str] = []
    warnings: list[str] = []
    hub = H.load_hub()
    tokens = H.load_tokens()
    errors += check_hub(hub)
    errors += check_tokens(tokens)
    policy, note = H.policy_root()
    screens = H.screen_dirs()
    for screen in screens:
        e, w = check_screen(screen, hub, tokens, policy)
        errors += e
        warnings += w

    if note:
        print(f"안내  {note}")
    for msg in errors:
        print(f"오류  {msg}")
    for msg in warnings:
        print(f"경고  {msg}")
    print(f"화면 {len(screens)}개 · 오류 {len(errors)} · 경고 {len(warnings)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
