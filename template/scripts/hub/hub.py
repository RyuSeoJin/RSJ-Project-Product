"""화면 제출 묶음 · 임시 항목 도구(scripts/screens/)가 함께 쓰는 것입니다.

설정은 두 곳입니다. 프로젝트마다 다른 값(이름 · 저장소 · 기기)은 저장소 루트의 project.json에서,
화면 상태와 작업 도구 이름은 같은 폴더의 config.json에서 읽습니다.
리소스 표는 project.json의 assets_repo가 있을 때만 그 저장소의 `resources/resources.json`을 GitHub에서 읽습니다.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from datetime import date
from pathlib import Path

LIB = Path(__file__).resolve().parent
PRODUCT = LIB.parents[1]                      # 저장소 루트
sys.path[:0] = [str(PRODUCT / "scripts"), str(PRODUCT / "scripts" / "docs")]
import project  # noqa: E402
import brief_md  # noqa: E402  표 칸 · 정책 상태 · 화면 이름 읽기(기획서 검사와 같은 기준)

DESIGN = PRODUCT                              # 기획서는 저장소 루트
BRIEF_DIR = "brief"

SCREENS = DESIGN / "screen-bundles"           # 제출 묶음 — 첫 화면을 만들 때 생김
SCREEN_TEMPLATE = DESIGN / "scripts" / "screens" / "template"
SCREEN_SITE = DESIGN / "screen-site"          # 열람 사이트 — 생성물 · git에 넣지 않음
TOKENS = DESIGN / "standards" / "tokens" / "tokens.json"
TEMP_REPORT = DESIGN / "roadmap" / "temp-items.md"
PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])

SCREEN_ID = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")
TOKEN_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX_COLOR = re.compile(r"^#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")
TOKEN_GROUPS = ("color", "font", "space", "radius")
SCREEN_FILES = ("meta.json", "spec.json", "source.json", "temp.json")
# 제출 묶음 파일의 칸 가운데 모양이 정해진 것
SHAPES = {"meta.json": {"brief": dict, "devices": list}, "spec.json": {"tokens": list, "elements": list, "resources": list},
          "source.json": {"files": list}, "temp.json": {"items": list}}
STATUS_ORDER = ("draft", "review", "final")

# 임시 항목 — 정책이나 리소스가 정해지지 않아 목업으로 채운 것
TEMP_KINDS = {"text": "문구", "data": "데이터", "image": "그림", "value": "값"}
TEMP_ID = re.compile(r"^T\d+$")
TEMP_STATES = {
    "ready": "작업 필요", "waiting": "기다리는 중", "unlinked": "대상 없음",
    "unclear": "확인 필요", "missing": "찾지 못함", "unknown": "확인 못 함",
}
# 기획서의 정책 줄 — 표의 첫 칸이 ID, 마지막 칸이 상태입니다(기획서 작성 규칙 「정책 ID」)
POLICY_ID = re.compile(r"^[A-Z]{2,8}-(?:[A-Z]{1,4})?\d{1,3}$")
# 한 행에 상태가 섞이면 덜 정해진 쪽을 씁니다
POLICY_STATUSES = ("미결", "승인 전", "개발 위임", "운영 위임", "확정")


def use_utf8_output() -> None:
    """파이프로 넘길 때도 한글이 깨지지 않게 하고, 파일 오류는 한 줄로 알립니다."""
    project.utf8_output()


def load_json(path: Path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_setting(path: Path) -> dict:
    """설정 파일. 읽을 수 없으면 어느 파일의 어디인지 알리고 멈춥니다."""
    try:
        data = load_json(path)
    except (OSError, ValueError) as e:
        raise SystemExit(f"오류  {path.relative_to(PRODUCT).as_posix()}을(를) 읽을 수 없습니다 — {project.json_problem(e)}")
    if not isinstance(data, dict):
        raise SystemExit(f"오류  {path.relative_to(PRODUCT).as_posix()}은(는) `{{ … }}` 모양이어야 합니다"
                         + (" — 형식은 standards/tokens/README.md" if path == TOKENS else ""))
    return data


def screen_file(path: Path) -> tuple[dict, list[str]]:
    """제출 묶음의 JSON 하나와 잘못된 곳. 모양이 다른 칸은 비워서 돌려주므로 읽는 쪽이 멈추지 않습니다."""
    try:
        data = load_json(path)
    except (OSError, ValueError) as e:
        return {}, [f"{path.name}을(를) 읽을 수 없습니다 — {project.json_problem(e)}"]
    if not isinstance(data, dict):
        return {}, [f"{path.name}은(는) `{{ … }}` 모양이어야 합니다"]
    wrong = []
    for key, kind in SHAPES.get(path.name, {}).items():
        if data.get(key) is None:
            continue
        if not isinstance(data[key], kind):
            wrong.append(f"{path.name}의 `{key}`은(는) {'`{ … }`' if kind is dict else '`[ … ]`'} 모양이어야 합니다 — 모양은 scripts/screens/template/{path.name}")
            data[key] = kind()
    return data, wrong


def load_hub() -> dict:
    """config.json에 project.json의 이름 · 저장소 · 기기를 더한 설정."""
    hub = load_setting(LIB / "config.json")
    hub["title"] = (project.value("name") + " 화면 모음").strip()
    hub["policy"] = {"repo": project.value("repo"), "branch": project.value("branch", "main"), "brief_dir": BRIEF_DIR}
    hub["devices"] = project.devices()
    return hub


def load_tokens() -> dict:
    """토큰 값. 토큰을 빼고 쓰면(README.md 「안 쓰는 부분 빼기」) 빈 묶음입니다."""
    return load_setting(TOKENS) if project.uses("토큰") else {group: {} for group in TOKEN_GROUPS}


def labels(hub: dict, key: str) -> dict:
    """hub.json의 statuses · tools를 {id: 이름}으로."""
    return {item["id"]: item["label"] for item in hub.get(key, [])}


def policy_root() -> tuple[Path | None, str]:
    """기획서가 있는 폴더(기획서 경로 · git 기록의 기준)와 안내. git 기록을 볼 수 없으면 커밋 대조만 빠집니다."""
    note = ""
    if not (PRODUCT / ".git").exists():
        note = "git 저장소가 아니어서 확정(final)과 기획서 변경 대조는 쓸 수 없습니다"
    elif not shutil.which("git"):
        note = "이 컴퓨터에서 git 명령을 찾지 못해 확정(final)과 기획서 변경 대조는 쓸 수 없습니다 — git을 설치합니다"
    return PRODUCT, note


def brief_path(hub: dict, file: str) -> str:
    """저장소 안의 상대 경로. 여러 기획서가 함께 쓰는 시스템 문서는 `standards/이름.md`로 적습니다."""
    return file if file.startswith("standards/") else f"{hub['policy']['brief_dir']}/{file}"


def brief_arg(hub: dict, text: str) -> str:
    """명령에 적은 기획서 → meta.json에 적는 이름. `brief/01_notice.md` · `01_notice` · `notice`도 받습니다."""
    if not text:
        return ""
    name = brief_md.brief_name(text)
    if "standards/" in text.replace("\\", "/"):
        return f"standards/{name}.md"
    return brief_md.brief_file(PRODUCT / hub["policy"]["brief_dir"], name).name


def brief_url(hub: dict, file: str, ref: str | None = None) -> str:
    """기획서 주소. project.json에 repo가 없으면 열람 사이트의 화면 상세에서 이 폴더의 기획서로 가는 상대 경로."""
    if not hub["policy"]["repo"]:
        return f"../../../{brief_path(hub, file)}"
    return f"https://github.com/{hub['policy']['repo']}/blob/{ref or hub['policy']['branch']}/{brief_path(hub, file)}"


def git(repo: Path, *args: str) -> str | None:
    """git 결과. 실패하면 None, 성공했는데 출력이 없으면 빈 문자열."""
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip()


def is_shallow(repo: Path) -> bool:
    """이력을 일부만 받은 저장소인가(`git clone --depth 1`). 기획서를 마지막으로 바꾼 커밋을 알 수 없습니다."""
    return git(repo, "rev-parse", "--is-shallow-repository") == "true"


def latest_brief_commit(policy: Path, hub: dict, file: str) -> str | None:
    """그 기획서를 마지막으로 바꾼 커밋. 커밋된 적이 없으면 None."""
    return git(policy, "log", "-1", "--format=%H", "--", brief_path(hub, file)) or None


def brief_has_local_edits(policy: Path, hub: dict, file: str) -> bool:
    return bool(git(policy, "diff", "HEAD", "--ignore-cr-at-eol", "--", brief_path(hub, file)))     # 줄 끝 모양(CRLF)만 다른 것은 수정이 아님


def same_commit(pinned: str, latest: str) -> bool:
    return len(pinned) >= 7 and latest.startswith(pinned)


def policy_state(hub: dict, policy: Path | None, meta: dict) -> tuple[str, str | None]:
    """기획서 연결 상태와 그 기획서의 최신 커밋.

    none 기획서 없음 · unknown 기획서 저장소를 모름 · missing 파일 없음 · ungit git 기록을 볼 수 없음 ·
    uncommitted 커밋된 적 없음 · unpinned 커밋 기록 전 · ok 일치 · edited 확정 뒤 고치고 아직 커밋하지 않음 · changed 확정 뒤 바뀜
    """
    brief = meta.get("brief") or {}
    file = brief.get("file") or ""
    if not file:
        return "none", None
    if policy is None:
        return "unknown", None
    if not (policy / brief_path(hub, file)).is_file():
        return "missing", None
    latest = latest_brief_commit(policy, hub, file)
    if latest is None:
        return "ungit" if policy_root()[1] else "uncommitted", None
    pinned = brief.get("commit") or ""
    if not pinned:
        return "unpinned", latest
    if not same_commit(pinned, latest):
        return "changed", latest
    return ("edited" if brief_has_local_edits(policy, hub, file) else "ok"), latest


_rules: dict[str, str] | None = None


def rule_marks() -> dict[str, str]:
    """기획서와 시스템 문서의 정책 ID → 그 행의 글(상태 칸은 뺌)을 줄인 표시. 글이 바뀌었는지 견줄 때 씁니다."""
    global _rules
    if _rules is None:
        _rules = {}
        for path in [*sorted((PRODUCT / BRIEF_DIR).glob("[0-9]*.md")), *sorted((PRODUCT / "standards").glob("*.md"))]:
            if path.name.startswith("00"):        # 전체 기획서(생성물)와 화면 목록
                continue
            for _, row in brief_md.policy_table_rows(brief_md.read(path)):
                if brief_md.POLICY_ID.match(row[0]):
                    _rules[row[0]] = hashlib.sha1("|".join(row[1:-1]).encode("utf-8")).hexdigest()[:8]
    return _rules


def followed(hub: dict, file: str) -> dict[str, str]:
    """그 기획서의 정책 표가 가리키는 다른 문서의 정책 ID → 지금 그 행의 표시. 확정할 때 meta.json의 `brief.follows`에 적습니다."""
    rows = [row for _, row in brief_md.policy_table_rows(brief_md.read(PRODUCT / brief_path(hub, file)))]
    own, marks = {row[0] for row in rows}, rule_marks()
    said = dict.fromkeys(i for row in rows for i in re.findall(brief_md._AN_ID, " | ".join(row[1:])))
    return {i: marks[i] for i in said if i in marks and i not in own}


def followed_changes(meta: dict) -> list[str]:
    """확정한 뒤 글이 바뀌었거나 없어진, 기획서가 따르는 정책 ID."""
    old = (meta.get("brief") or {}).get("follows")
    return [i for i, mark in old.items() if rule_marks().get(i) != mark] if isinstance(old, dict) else []


def screens_dir() -> Path:
    return SCREENS


def screen_dirs() -> list[Path]:
    base = screens_dir()
    if not base.is_dir():
        return []
    return sorted(p for p in base.iterdir() if p.is_dir())


def state_images(screen: Path) -> list[Path]:
    """상태별 화면 이미지. default가 맨 앞, 나머지는 이름순."""
    states = screen / "states"
    if not states.is_dir():
        return []
    files = [p for p in states.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT]
    return sorted(files, key=lambda p: (image_name(p)[0] != "default", p.name))


def image_name(image: Path) -> tuple[str, str]:
    """그림 파일 이름 → (화면 상태, 기기 ID). 기기가 둘 이상인 화면은 `default@phone.png`처럼 기기를 붙입니다."""
    state, _, device = image.stem.partition("@")
    return state, device


def today() -> str:
    return date.today().isoformat()


_policies: dict[tuple[str, str], dict | None] = {}


def brief_policies(policy: Path, hub: dict, file: str) -> dict[str, tuple[str, str]] | None:
    """기획서의 정책 ID → (상태, 상태 칸 원문). 기획서가 없으면 None.

    상태는 확정 · 승인 전 · 미결 · 개발 위임 · 운영 위임 중 하나이고(섞이면 덜 정해진 쪽), 읽지 못하면 ""입니다.
    같은 ID가 여러 표에 있으면 상태를 읽을 수 있는 줄을 씁니다(앱 대조 표가 아니라 정책 표).
    """
    key = (str(policy), file)
    if key not in _policies:
        path = policy / brief_path(hub, file)
        found: dict[str, tuple[str, str]] | None = None
        if file and path.is_file():
            found = {}
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.startswith("|"):
                    continue
                cells = brief_md.cells(line)
                if len(cells) < 3 or not POLICY_ID.match(cells[0]):
                    continue
                words = [s for s, _ in brief_md.status_parts(cells[-1])]
                status = next((s for s in POLICY_STATUSES if s in words), "")
                if cells[0] not in found or (status and not found[cells[0]][0]):
                    found[cells[0]] = (status, cells[-1])
        _policies[key] = found
    return _policies[key]


def screen_names(hub: dict) -> set[str] | None:
    """화면 및 UI 정의(brief/00-1_screen-ui.md)의 화면 이름. 그 문서가 없거나 아직 화면이 없으면 None."""
    return brief_md.screen_names(PRODUCT / brief_path(hub, "00-1_screen-ui.md")) or None


_resources: dict[str, dict] | None = None
resources_state = ""                          # none 리소스 저장소가 없음 · unread 있으나 읽지 못함 · "" 읽음


def load_resources() -> dict[str, dict]:
    """리소스 표(project.json assets_repo의 resources/resources.json · main)를 이름 → 줄로. 저장소가 없으면 빈 것.

    리소스 표는 참고 자료라 고정하지 않고 main을 읽습니다. GitHub CLI(gh) 로그인이 필요합니다(저장소가 비공개).
    """
    global _resources, resources_state
    if _resources is None:
        assets = project.value("assets_repo")
        if not assets:
            _resources, resources_state = {}, "none"
            return _resources
        import github
        try:
            data = json.loads(github.raw(assets, "resources/resources.json", "main").decode("utf-8"))
            _resources = {r["name"]: r for r in data["rows"]}
        except (SystemExit, ValueError, KeyError) as e:
            print(f"알림  {assets} 리소스 표를 읽지 못해 리소스 검사를 건너뜁니다: {str(e).splitlines()[0]}",
                  file=sys.stderr)
            _resources, resources_state = {}, "unread"
    return _resources


def temp_items(screen: Path) -> list[dict]:
    path = screen / "temp.json"
    if not path.is_file():
        return []
    return [i for i in screen_file(path)[0].get("items") or [] if isinstance(i, dict)]


def temp_state(item: dict, hub: dict, policy: Path | None, default_brief: str = "") -> tuple[str, str]:
    """임시 항목이 지금 어떤 상태인가 → (상태, 설명).

    ready 기다리던 것이 정해져 작업이 필요함 · waiting 기다리는 중 · unlinked 기다리는 대상을 적지 않음 ·
    unclear 정책 상태를 읽지 못함 · missing 정책 ID나 기획서를 찾지 못함 · unknown 기획서 저장소를 몰라 확인 못 함
    """
    waits = item.get("waits_on") or {}
    if not isinstance(waits, dict):
        return "missing", '`waits_on`은 `{"brief": "01_기획서.md", "policy": "ABC-P01"}` 모양이어야 함'
    parts: list[tuple[str, str]] = []
    pid = waits.get("policy") or ""
    if pid:
        brief = waits.get("brief") or default_brief
        if policy is None:
            parts.append(("unknown", f"{pid} — 기획서 저장소 위치를 몰라 확인하지 못함"))
        else:
            found = brief_policies(policy, hub, brief)
            if found is None:
                parts.append(("missing", f"기획서 `{brief or '(없음)'}`를 찾지 못함"))
            elif pid not in found:
                parts.append(("missing", f"`{brief}`에 정책 {project.josa(pid, '이가')} 없음"))
            else:
                status, raw = found[pid]
                if status == "확정":
                    parts.append(("ready", f"{pid} {raw}"))
                elif status.endswith("위임"):
                    parts.append(("waiting", f"{pid} {status} — 값을 {status[:2]}에서 정하면 반영하고 임시 항목을 지움"))
                elif status:
                    parts.append(("waiting", f"{pid} {status}"))
                else:
                    parts.append(("unclear", f"{pid} 상태 칸을 읽지 못함: {raw[:60]}"))
    name = waits.get("resource") or ""
    if name:
        row = load_resources().get(name)
        if row is None and resources_state == "none":
            parts.append(("waiting", f"리소스 `{name}` — 바라볼 리소스 저장소가 없어 자동으로 확인하지 못함 · 생기면 직접 바꾸고 지움"))
        elif row is None and resources_state == "unread":
            parts.append(("unknown", f"리소스 `{name}` — 리소스 표를 읽지 못해 확인하지 못함"))
        elif row is None:
            parts.append(("waiting", f"리소스 `{name}`이(가) 아직 리소스 표에 없음"))
        elif row["owner"] == "unassigned" or "placeholder" in row["flags"]:
            parts.append(("waiting", f"리소스 `{name}`의 관리하는 곳이 정해지지 않음"))
        else:
            parts.append(("ready", f"리소스 `{name}`이(가) 리소스 표에 있음"))
    if not parts:
        return "unlinked", "기다리는 정책이나 리소스를 적지 않음"
    order = ("missing", "unknown", "unclear", "waiting", "ready")
    state = min((p[0] for p in parts), key=order.index)
    return state, " · ".join(p[1] for p in parts)


def image_kind(data: bytes) -> str:
    """그림 파일의 실제 형식(확장자가 아니라 내용). 그림이 아니면 ""."""
    if data[:8] == PNG_SIGNATURE:
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    return "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else ""


def image_size(data: bytes) -> tuple[int, int] | None:
    """PNG · JPG 파일에서 (폭, 높이). 다른 형식이거나 읽을 수 없으면 None."""
    if data[:8] == PNG_SIGNATURE and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    at = 2 if data[:2] == b"\xff\xd8" else len(data)
    while at + 9 < len(data) and data[at] == 0xFF:
        if data[at + 1] == 0xFF:              # 채움 바이트
            at += 1
        elif 0xC0 <= data[at + 1] <= 0xCF and data[at + 1] not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[at + 5:at + 9])
            return width, height
        else:
            at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    return None


def zip_entry_name(info) -> str:
    """ZIP 항목 이름. UTF-8 표시가 없으면 Windows 한국어(cp949)로 읽습니다."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return info.filename
