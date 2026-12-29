"""화면 시안 도구가 제대로 도는지 임시 저장소에서 시험합니다. 실제 저장소는 건드리지 않습니다.

    python3 scripts/hub/test_hub.py

임시 폴더에 작은 저장소를 만들고(도구 스크립트 · 토큰 · 가짜 기획서만), git으로 커밋한 뒤
새 화면 → 검토 → 확정 → 기획서 변경 감지 → 임시 항목 → 사이트 생성 → 기기 더하기 → 잘못 적은 파일 → 따르는 정책 바뀜 → 토큰을 뺀 저장소 · 이력을 일부만 받은 저장소까지 차례로 돌립니다(SCRIPTS).
git 명령이 필요합니다. project.json은 실제 값 대신 시험용 값을 씁니다(SETTINGS).
리소스 표는 hub.py가 GitHub에서 받지만, 시험은 네트워크 없이 돌도록 임시 저장소의
hub.py 사본 끝에 「임시 파일에서 읽는 load_resources」를 덧붙입니다(RESOURCES_OVERRIDE).
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

LIB = Path(__file__).resolve().parent          # scripts/hub
PRODUCT = LIB.parents[1]                       # 저장소 루트
BRIEF_DIR = "brief"

# 시험할 도구 — 스크립트 이름 → 저장소 루트 기준 경로
SCRIPTS = {
    "check.py": "scripts/screens/check_screens.py",
    "new_screen.py": "scripts/screens/new_screen.py",
    "set_status.py": "scripts/screens/set_status.py",
    "temp.py": "scripts/screens/temp.py",
    "build_site.py": "scripts/screens/build_screen_site.py",
}
# 임시 저장소에 복사할 것(저장소 루트 기준)
COPY = ["scripts/project.py", "scripts/hub/hub.py", "scripts/hub/config.json", "scripts/docs/brief_md.py", "scripts/screens", "standards/tokens"]
PHONE = {"id": "phone", "name": "휴대폰", "width": 402, "height": 874}
TABLET = {"id": "tablet", "name": "태블릿", "width": 834, "height": 1194}
SETTINGS = {"name": "시험", "devices": [PHONE]}
# 임시 저장소의 리소스 표 — hub.py 사본이 GitHub 대신 이 파일을 읽게 합니다
TEST_RESOURCES = "test-resources"
RESOURCES_OVERRIDE = f'''

# --- test_hub.py가 덧붙임: 리소스 표를 GitHub 대신 임시 저장소의 {TEST_RESOURCES}/resources.json에서 읽음 ---
def load_resources():
    global _resources
    import json as _json
    from pathlib import Path as _Path
    path = _Path(__file__).resolve().parents[2] / "{TEST_RESOURCES}" / "resources.json"
    rows = _json.loads(path.read_text(encoding="utf-8"))["rows"] if path.is_file() else []
    _resources = {{r["name"]: r for r in rows}}
    return _resources
'''


def tiny_png(rgb: bytes = b"\xff\xff\xff", size: tuple[int, int] = (402, 874)) -> bytes:
    """한 가지 색 PNG. rgb를 바꾸면 내용(해시)이 다른 파일이 됩니다."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    header = struct.pack(">IIBBBBB", *size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress((b"\x00" + rgb * size[0]) * size[1])) + chunk(b"IEND", b""))


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=test",
                        "-c", "user.email=test@example.invalid", *args],
                       check=True, capture_output=True, text=True)
    return r.stdout.strip()


def remove_tree(path: Path) -> None:
    """git이 만든 읽기 전용 파일과, 읽기 전용 폴더에서 복사한 것까지 지웁니다."""
    path = Path(path)

    def force(func, p, *_):
        for q in (Path(p).parent, Path(p)):
            if q == path or path in q.parents:        # 시험 폴더 밖은 건드리지 않음
                os.chmod(q, stat.S_IRWXU)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=force)
    else:
        shutil.rmtree(path, onerror=force)


class Runner:
    def __init__(self, repo: Path):
        self.repo = repo
        self.screens = repo / "screen-bundles"
        self.site = repo / "screen-site"
        self.temp_report = repo / "roadmap" / "temp-items.md"
        self.resources = repo / TEST_RESOURCES
        self.passed = 0
        self.failed: list[str] = []

    def at(self, rel: str) -> Path:
        """짧은 경로(screens/ · tokens/ · resources/)를 임시 저장소의 자리로."""
        for old, new in (("screens/", self.screens), ("tokens/", self.repo / "standards" / "tokens"),
                         ("resources/", self.resources)):
            if rel.startswith(old):
                return new / rel[len(old):]
        return self.repo / rel

    def script(self, name: str, *args: str) -> tuple[int, str]:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, str(self.repo / SCRIPTS[name]), *args], cwd=self.repo,
                           capture_output=True, text=True, encoding="utf-8", env=env)
        return r.returncode, r.stdout + r.stderr

    def expect(self, label: str, ok: bool, detail: str = "") -> None:
        if ok:
            self.passed += 1
        else:
            self.failed.append(f"{label}\n    {detail.strip()}")

    def meta(self, sid: str) -> dict:
        return json.loads((self.screens / sid / "meta.json").read_text(encoding="utf-8"))

    def write_json(self, rel: str, data) -> None:
        path = self.at(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run(tmp: Path) -> Runner:
    repo = tmp / "repo"
    for rel in COPY:
        src, dst = PRODUCT / rel, repo / rel
        if not src.exists():                       # 토큰을 빼고 쓰는 프로젝트
            continue
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for path in [repo, *repo.rglob("*")]:              # 읽기 전용 폴더에서 복사해도 시험할 수 있게
        os.chmod(path, stat.S_IMODE(path.stat().st_mode) | stat.S_IWUSR)
    tokens = repo / "standards" / "tokens" / "tokens.json"
    if not tokens.is_file():                       # 토큰을 뺀 프로젝트에서도 토큰 검사까지 시험함
        tokens.parent.mkdir(parents=True, exist_ok=True)
        tokens.write_text('{"color": {}, "font": {}, "space": {}, "radius": {}}', encoding="utf-8")
    (repo / "project.json").write_text(json.dumps(SETTINGS, ensure_ascii=False), encoding="utf-8")
    hub_copy = repo / "scripts" / "hub" / "hub.py"
    hub_copy.write_text(hub_copy.read_text(encoding="utf-8") + RESOURCES_OVERRIDE, encoding="utf-8")
    policy = repo                                   # 기획서는 같은 저장소에 있습니다
    brief = policy / BRIEF_DIR / "99_test.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("# 시험 기획서\n\n## 확인 버튼\n\n내용\n", encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "first")
    t = Runner(repo)

    rc, out = t.script("check.py")
    t.expect("빈 저장소 검사 통과", rc == 0 and "오류 0" in out, out)

    sid = "test-screen"
    rc, out = t.script("new_screen.py", sid, "--name", "시험 화면", "--brief", "99_test.md",
                       "--section", "확인 버튼", "--tool", "photoshop", "--owner", "시험")
    t.expect("새 화면 만들기", rc == 0 and (t.screens / sid / "states").is_dir(), out)
    rc, out = t.script("check.py")
    t.expect("작업 중 화면 검사 통과", rc == 0, out)

    rc, out = t.script("new_screen.py", sid, "--name", "중복")
    t.expect("같은 ID는 거절", rc == 1, out)
    rc, out = t.script("new_screen.py", "bad id", "--name", "x")
    t.expect("잘못된 ID는 거절", rc == 1, out)
    rc, out = t.script("new_screen.py", "other", "--name", "x", "--brief", "nope.md")
    t.expect("없는 기획서는 거절", rc == 1 and not (t.screens / "other").exists(), out)

    rc, out = t.script("set_status.py", sid, "review")
    t.expect("이미지 없이 검토 거절", rc == 1 and t.meta(sid)["status"] == "draft", out)
    (t.screens / sid / "states" / "default.png").write_bytes(tiny_png())
    rc, out = t.script("set_status.py", sid, "review")
    t.expect("이미지가 있으면 검토", rc == 0 and t.meta(sid)["status"] == "review", out)

    rc, out = t.script("set_status.py", sid, "final")
    t.expect("요소 치수 없이 확정 거절", rc == 1 and t.meta(sid)["status"] == "review", out)
    t.write_json(f"screens/{sid}/spec.json", {"tokens": [], "elements": [
        {"name": "확인 버튼", "x": 16, "y": 780, "width": 370, "height": 52, "tokens": [], "note": ""}],
        "notes": ""})
    rc, out = t.script("set_status.py", sid, "final")
    head = git(policy, "rev-parse", "HEAD")
    t.expect("확정하면 기획서 커밋 기록", rc == 0 and t.meta(sid)["brief"]["commit"] == head, out)
    rc, out = t.script("check.py")
    t.expect("확정 직후 검사 통과", rc == 0 and "기획서 바뀜" not in out, out)

    meta = t.meta(sid)
    meta["brief"]["section"] = "없는 제목"
    t.write_json(f"screens/{sid}/meta.json", meta)
    rc, out = t.script("check.py")
    t.expect("없는 제목은 경고", rc == 0 and "없는 제목" in out, out)
    meta["brief"]["section"] = "확인 버튼"
    t.write_json(f"screens/{sid}/meta.json", meta)

    spec_path = t.screens / sid / "spec.json"
    spec_text = spec_path.read_text(encoding="utf-8")
    spec = json.loads(spec_text)
    spec["tokens"] = ["color.nope"]
    t.write_json(f"screens/{sid}/spec.json", spec)
    rc, out = t.script("check.py")
    t.expect("확정 화면의 없는 토큰은 오류", rc == 1 and "color.nope" in out, out)
    spec_path.write_text(spec_text, encoding="utf-8")

    tokens_path = t.at("tokens/tokens.json")
    tokens_text = tokens_path.read_text(encoding="utf-8") if tokens_path.is_file() else '{"color": {}, "font": {}, "space": {}, "radius": {}}'
    t.write_json("tokens/tokens.json", {"color": {"bad": {"value": "red"}}, "font": {}, "space": {}, "radius": {}})
    rc, out = t.script("check.py")
    t.expect("잘못된 색 토큰은 오류", rc == 1, out)
    t.write_json("tokens/tokens.json", {"color": {"text-primary": {"value": "#111111", "dark": "#EEEEEE"}},
                                        "font": {}, "space": {"side": {"value": 16}}, "radius": {}})
    rc, out = t.script("check.py")
    t.expect("올바른 토큰은 통과", rc == 0, out)

    t.write_json("tokens/tokens.json", [])
    for name in ("check.py", "build_site.py"):
        rc, out = t.script(name)
        t.expect(f"토큰 파일의 모양이 다르면 {name}가 알림", rc == 1 and "tokens.json" in out and "Traceback" not in out, out)
    t.write_json("tokens/tokens.json", {"color": {"text-primary": {"value": "#111111", "dark": "#EEEEEE"}},
                                        "font": {}, "space": {"side": {"value": 16}}, "radius": {}})

    brief.write_text("# 시험 기획서\n\n## 확인 버튼\n\n바뀐 내용\n", encoding="utf-8")
    rc, out = t.script("check.py")
    t.expect("확정 뒤 고친 기획서는 커밋하기 전에도 경고", rc == 0 and "커밋하지 않은 수정" in out, out)
    git(policy, "commit", "-q", "-am", "second")
    rc, out = t.script("check.py")
    t.expect("확정 뒤 기획서가 바뀌면 경고", rc == 0 and "기획서 바뀜" in out, out)

    rc, out = t.script("build_site.py")
    site = t.site
    index = (site / "index.html").read_text(encoding="utf-8") if (site / "index.html").is_file() else ""
    t.expect("사이트 생성", rc == 0 and "시험 화면" in index and "기획서 바뀜" in index, out)
    t.expect("화면 상세 · 이미지 복사",
             (site / "screens" / sid / "index.html").is_file()
             and (site / "screens" / sid / "states" / "default.png").is_file())
    css = (site / "tokens.css").read_text(encoding="utf-8") if (site / "tokens.css").is_file() else ""
    t.expect("토큰 페이지 · CSS 변수",
             (site / "tokens.html").is_file() and "--color-text-primary: #111111;" in css
             and "--space-side: 16px;" in css, css)
    tokens_path.write_text(tokens_text, encoding="utf-8")

    rc, out = t.script("set_status.py", sid, "draft")
    t.expect("작업 중으로 되돌리면 커밋 비움", rc == 0 and t.meta(sid)["brief"]["commit"] == "", out)

    test_temp(t, policy)
    test_devices(t)
    test_wrong_files(t)
    test_follow(t)
    return t


def test_devices(t: Runner) -> None:
    """기기를 나중에 더할 때 — 기기를 적지 않은 화면은 전체 기기로 보고 기기마다 그림을 찾습니다."""
    sid = "device-screen"
    t.script("new_screen.py", sid, "--name", "기기 시험", "--brief", "99_test.md", "--tool", "photoshop", "--owner", "시험")
    states = t.screens / sid / "states"
    (states / "default.png").write_bytes(tiny_png())
    t.write_json(f"screens/{sid}/spec.json", {"tokens": [], "elements": [
        {"name": "버튼", "x": 0, "y": 0, "width": 10, "height": 10}], "notes": ""})
    rc, out = t.script("set_status.py", sid, "final")
    t.expect("기기가 하나면 그림 한 장으로 확정", rc == 0, out)
    t.write_json("project.json", dict(SETTINGS, devices=[PHONE, TABLET]))
    rc, out = t.script("check.py")
    t.expect("기기를 더하면 확정 화면의 빠진 그림을 알림", rc == 1 and "tablet의 그림이 없습니다" in out and "전체 기기" in out, out)
    meta = t.meta(sid)
    t.write_json(f"screens/{sid}/meta.json", dict(meta, devices=["phone"]))
    rc, out = t.script("check.py")
    t.expect("쓰는 기기만 적으면 통과", rc == 0, out)
    t.write_json(f"screens/{sid}/meta.json", meta)
    (states / "default.png").rename(states / "default@phone.png")
    (states / "default@tablet.png").write_bytes(tiny_png())
    rc, out = t.script("check.py")
    t.expect("기기마다 그림이 있으면 통과", rc == 0, out)
    spec = {"tokens": [], "elements": [{"name": "버튼", "x": 0, "y": 0, "width": 10, "height": 10},
                                       {"name": "버튼", "device": "tablet", "x": 0, "y": 0, "width": 20, "height": 10}], "notes": ""}
    t.write_json(f"screens/{sid}/spec.json", spec)
    rc, out = t.script("check.py")
    t.expect("기기마다 다른 치수는 통과", rc == 0, out)
    rc, out = t.script("build_site.py")
    page = (t.site / "screens" / sid / "index.html").read_text(encoding="utf-8")
    t.expect("열람 사이트가 치수의 기기를 보여 줌", rc == 0 and "<th>기기</th>" in page and "<td>태블릿</td>" in page, out)
    spec["elements"][1]["device"] = "watch"
    t.write_json(f"screens/{sid}/spec.json", spec)
    rc, out = t.script("check.py")
    t.expect("요소의 기기가 이 화면의 기기가 아니면 오류", rc == 1 and "`watch`" in out, out)
    spec["elements"].pop()
    t.write_json(f"screens/{sid}/spec.json", spec)
    for name, size, wide in (("기기 크기의 세 배", (1206, 2622), False), ("길게 이어 붙인 그림", (402, 3000), False), ("옆으로 넓은 그림", (834, 1194), True)):
        (states / "default@phone.png").write_bytes(tiny_png(size=size))
        rc, out = t.script("check.py")
        t.expect(f"그림 비율 — {name}", rc == 0 and ("보다 옆으로 넓습니다" in out) == wide, out)
    (states / "default@phone.png").write_bytes(tiny_png())
    t.write_json("project.json", dict(SETTINGS, devices=["phone"]))
    rc, out = t.script("check.py")
    t.expect("기기를 잘못 적으면 모양을 알림", rc == 1 and "`devices`는" in out and "Traceback" not in out, out)
    t.write_json("project.json", SETTINGS)
    shutil.rmtree(t.screens / sid)


def test_wrong_files(t: Runner) -> None:
    """제출 묶음 파일을 잘못 적어도 어느 파일인지 알리고, 도구가 역추적을 내지 않습니다."""
    sid = "wrong-screen"
    t.script("new_screen.py", sid, "--name", "잘못", "--brief", "99_test.md", "--tool", "photoshop", "--owner", "시험")
    good = {name: (t.screens / sid / name).read_text(encoding="utf-8") for name in ("meta.json", "spec.json", "source.json", "temp.json")}
    temp = {"id": "T1", "kind": "text", "what": "문구", "reason": "미정", "waits_on": "ABC-P01"}
    cases = [("meta.json", dict(json.loads(good["meta.json"]), brief="99_test.md")), ("meta.json", None), ("meta.json", []),
             ("meta.json", dict(json.loads(good["meta.json"]), devices="phone")), ("spec.json", {"elements": "버튼"}), ("spec.json", {"tokens": "color.a"}),
             ("source.json", {"files": {}}), ("temp.json", None), ("temp.json", []), ("temp.json", {"items": [temp]})]
    for name, data in cases:
        path = t.screens / sid / name
        path.write_text("{ 깨짐" if data is None else json.dumps(data, ensure_ascii=False), encoding="utf-8")
        label = f"{name} {'깨짐' if data is None else json.dumps(data, ensure_ascii=False)[:24]}"
        rc, out = t.script("check.py")
        t.expect(f"잘못 적은 {label} — 검사가 알림", rc == 1 and "Traceback" not in out and ("temp.json" if name == "temp.json" else name) in out.replace("waits_on", "temp.json"), out)
        for args in (("set_status.py", sid, "review"), ("temp.py", "add", sid, "--kind", "text", "--what", "글", "--reason", "미정"),
                     ("temp.py", "done", sid, "T9"), ("temp.py", "report"), ("build_site.py",)):
            _, out = t.script(*args)
            t.expect(f"잘못 적은 {label} — {args[0]} {args[1] if len(args) > 1 else ''}", "Traceback" not in out, out)
        for each, text in good.items():
            (t.screens / sid / each).write_text(text, encoding="utf-8")
    shutil.rmtree(t.screens / sid)


def test_temp(t: Runner, policy: Path) -> None:
    """임시 항목 — 적기 · 확정 막기 · 정책이 정해지면 작업 필요로 올라오기 · 지우기."""
    brief = policy / BRIEF_DIR / "98_policy.md"
    rows = ("| ID | 정책 | 상태 |\n|---|---|---|\n| TST-P01 | 카드 목록 | {} |\n"
            "| TST-P02 | 버튼 | 탭은 확정(2026-01-01) · 나머지는 승인 전 |\n"
            "| TST-P03 | 높이 | 확정(2026-01-01) · 값은 운영 위임 |\n| TST-P04 | 색 | 미확정 |\n")
    brief.write_text("# 정책 시험\n\n" + rows.format("미결"), encoding="utf-8")
    git(policy, "add", ".")
    git(policy, "commit", "-q", "-m", "policy")
    t.resources.mkdir(parents=True, exist_ok=True)
    t.write_json("resources/resources.json", {"rows": [
        {"name": "res-ready", "owner": "ios", "flags": []},
        {"name": "res-loose", "owner": "unassigned", "flags": []}]})

    sid = "temp-screen"
    rc, out = t.script("new_screen.py", sid, "--name", "임시 시험", "--brief", "98_policy.md",
                       "--tool", "claude-design", "--owner", "시험")
    t.expect("임시 시험 화면 만들기", rc == 0 and (t.screens / sid / "temp.json").is_file(), out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "data", "--what", "카드 목록 6장",
                       "--reason", "카드 목록이 정해지지 않음", "--policy", "TST-P01")
    t.expect("임시 항목 적기 — 미결 정책은 기다리는 중", rc == 0 and "T1" in out and "기다리는 중" in out, out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "text", "--what", "안내 문구", "--reason", "미정",
                       "--policy", "TST-P99")
    t.expect("없는 정책 ID는 거절", rc == 1, out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "text", "--what", "안내 문구", "--reason", "미정")
    t.expect("기다리는 대상이 없으면 알림", rc == 0 and "T2" in out and "대상 없음" in out, out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "image", "--what", "아이콘", "--reason", "그림 없음",
                       "--resource", "res-ready")
    t.expect("리소스 표에 있는 리소스는 작업 필요", rc == 0 and "T3" in out and "작업 필요" in out, out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "image", "--what", "배경", "--reason", "그림 없음",
                       "--resource", "res-loose")
    t.expect("관리하는 곳이 없는 리소스는 기다리는 중", rc == 0 and "기다리는 중" in out, out)
    rc, out = t.script("temp.py", "add", sid, "--kind", "value", "--what", "버튼 높이", "--reason", "미정",
                       "--policy", "TST-P02")
    t.expect("섞인 상태는 덜 정해진 쪽으로 기다리는 중", rc == 0 and "기다리는 중(TST-P02 승인 전" in out, out)
    for pid, want in (("TST-P03", "기다리는 중(TST-P03 운영 위임"), ("TST-P04", "확인 필요")):
        rc, out = t.script("temp.py", "add", sid, "--kind", "value", "--what", "시험 값", "--reason", "미정", "--policy", pid)
        t.expect(f"{pid} 상태 읽기 — {want[:6]}", rc == 0 and want in out, out)
        t.script("temp.py", "done", sid, "T6")

    rc, out = t.script("temp.py", "placeholder", sid, "--size", "402x874", "--label", "카드 그림",
                       "--out", "live/temp-card.svg")
    svg = t.screens / sid / "live" / "temp-card.svg"
    t.expect("자리 채움 그림 만들기", rc == 0 and svg.is_file() and "임시" in svg.read_text(encoding="utf-8"), out)
    rc, out = t.script("temp.py", "placeholder", sid, "--size", "10x10", "--out", "../outside.svg")
    t.expect("화면 폴더 밖에는 만들지 않음", rc == 1, out)

    live = t.screens / sid / "live" / "index.html"
    live.write_text('<html><head></head><body><div data-temp="T1">목업</div><div data-temp="T9">?</div></body></html>',
                    encoding="utf-8")
    rc, out = t.script("check.py")
    t.expect("HTML 시안의 모르는 임시 표시는 오류", rc == 1 and 'data-temp="T9"' in out, out)
    live.write_text('<html><head></head><body><div data-temp="T1">목업</div></body></html>', encoding="utf-8")
    rc, out = t.script("check.py")
    t.expect("임시 항목이 있어도 작업 중 화면은 통과", rc == 0 and "적지 않아" in out and "작업 필요" in out, out)

    (t.screens / sid / "states" / "default.png").write_bytes(tiny_png())
    t.write_json(f"screens/{sid}/spec.json", {"tokens": [], "resources": ["res-ready"], "elements": [
        {"name": "목록", "x": 0, "y": 0, "width": 402, "height": 300}], "notes": ""})
    rc, out = t.script("set_status.py", sid, "review")
    t.expect("임시 항목이 있어도 검토는 가능", rc == 0, out)
    rc, out = t.script("set_status.py", sid, "final")
    t.expect("임시 항목이 남으면 확정 거절", rc == 1 and "임시 항목" in out and t.meta(sid)["status"] == "review", out)

    rc, out = t.script("temp.py", "report")
    report = t.temp_report
    text = report.read_text(encoding="utf-8") if report.is_file() else ""
    t.expect("임시 보고 — 미결은 기다리는 중", rc == 0 and "| 기다리는 중 | 임시 시험" in text and "TST-P01 미결" in text, text)

    rc, out = t.script("temp.py", "report", "--check")
    t.expect("임시 보고가 최신이면 통과", rc == 0, out)
    brief.write_text("# 정책 시험\n\n" + rows.format("확정(2026-01-01)"), encoding="utf-8")
    git(policy, "commit", "-q", "-am", "decided")
    rc, out = t.script("temp.py", "report", "--check")
    t.expect("정책이 바뀌면 임시 보고가 낡았다고 알림", rc == 1 and "낡음" in out and "TST-P01 미결" in report.read_text(encoding="utf-8"), out)
    rc, out = t.script("temp.py", "report")
    text = report.read_text(encoding="utf-8")
    t.expect("정책이 확정되면 작업 필요로 올라옴",
             rc == 0 and "TST-P01 확정(2026-01-01)" in text and text.count("| 작업 필요 | 임시 시험") == 2, text)

    rc, out = t.script("build_site.py")
    page = t.site / "screens" / sid / "index.html"
    copy = t.site / "screens" / sid / "live" / "index.html"
    index = (t.site / "index.html").read_text(encoding="utf-8")
    t.expect("사이트에 임시 표시",
             rc == 0 and "임시 5" in index and "임시 항목" in page.read_text(encoding="utf-8")
             and "data-hub-temp" in copy.read_text(encoding="utf-8")
             and "data-hub-temp" not in live.read_text(encoding="utf-8"), out)

    rc, out = t.script("temp.py", "done", sid, "T1")
    t.expect("HTML 표시가 남은 임시 항목은 지우지 않음", rc == 1, out)
    live.write_text("<html><head></head><body><div>실제 값</div></body></html>", encoding="utf-8")
    for tid in ("T1", "T2", "T3", "T4", "T5"):
        rc, out = t.script("temp.py", "done", sid, tid)
        t.expect(f"임시 {tid} 지우기", rc == 0, out)
    rc, out = t.script("temp.py", "done", sid, "T1")
    t.expect("없는 임시 항목 지우기는 거절", rc == 1, out)
    rc, out = t.script("set_status.py", sid, "final")
    t.expect("임시 항목을 다 지우면 확정", rc == 0 and t.meta(sid)["status"] == "final", out)
    spec = json.loads((t.screens / sid / "spec.json").read_text(encoding="utf-8"))
    spec["resources"] = ["no-such-resource"]
    t.write_json(f"screens/{sid}/spec.json", spec)
    rc, out = t.script("check.py")
    t.expect("확정 화면의 없는 리소스는 오류", rc == 1 and "no-such-resource" in out, out)
    shutil.rmtree(t.screens / sid)
    shutil.rmtree(t.resources)

    # 도구가 받아 주는 이름과, 틀렸을 때의 안내
    rc, out = t.script("new_screen.py", "web-list", "--name", "목록 화면(웹)", "--brief", f"{BRIEF_DIR}/99_test.md", "--tool", "figma", "--owner", "시험")
    t.expect("기획서를 경로로 적어도 됨", rc == 0 and t.meta("web-list")["brief"]["file"] == "99_test.md", out)
    shot = t.screens / "web-list" / "states" / "default.png"
    shot.write_bytes(b"not an image")
    rc, out = t.script("check.py")
    t.expect("그림이 아닌 파일은 오류", rc == 1 and "그림으로 열 수 없습니다" in out, out)
    shot.write_bytes(tiny_png(size=(1280, 800)))
    rc, out = t.script("set_status.py", "web-list", "끝남")
    t.expect("모르는 상태는 쓸 수 있는 상태를 알림", rc == 2 and "review(검토)" in out, out)
    rc, out = t.script("set_status.py", "web-list", "검토")
    t.expect("상태를 한국어로 적어도 됨", rc == 0 and t.meta("web-list")["status"] == "review", out)
    rc, out = t.script("set_status.py", "web-list", "작업", "중")
    t.expect("「작업 중」을 띄어 적어도 됨", rc == 0 and t.meta("web-list")["status"] == "draft", out)
    rc, out = t.script("new_screen.py", "no-name")
    t.expect("빠진 값은 한국어로 알림", rc == 2 and "빠진 값" in out and "required" not in out, out)
    rc, out = t.script("build_site.py")
    page = (t.site / "screens" / "web-list" / "index.html").read_text(encoding="utf-8")
    t.expect("옆으로 넓은 그림은 크게 · 눌러 원본 열기", rc == 0 and '<figure class="wide"><a href="states/default.png"' in page, out)
    spec_path = t.screens / "web-list" / "spec.json"
    good = spec_path.read_text(encoding="utf-8")
    spec_path.write_text('{"tokens": [],,}', encoding="utf-8")
    rc, out = t.script("check.py")
    t.expect("모양이 깨진 JSON은 고칠 곳을 알림", rc == 1 and "번째 줄" in out and "Traceback" not in out, out)
    spec_path.write_text(good, encoding="utf-8")
    shutil.rmtree(t.repo / "standards" / "tokens")
    rc, out = t.script("check.py")
    t.expect("토큰을 빼고 써도 검사가 돎", rc == 0, out)

    # 이력을 일부만 받은 저장소 — 기획서를 마지막으로 바꾼 커밋을 알 수 없음
    t.write_json("screens/web-list/spec.json", {"tokens": [], "elements": [{"name": "버튼", "x": 0, "y": 0, "width": 1, "height": 1}]})
    git(t.repo, "add", "-A")
    git(t.repo, "commit", "-q", "-m", "web")
    part = t.repo.parent / "part"
    subprocess.run(["git", "clone", "-q", "--depth", "1", t.repo.as_uri(), str(part)], check=True, capture_output=True)
    rc, out = Runner(part).script("set_status.py", "web-list", "final")
    t.expect("이력을 일부만 받은 저장소에서는 확정하지 않음", rc == 1 and "--unshallow" in out, out)
    rc, out = t.script("set_status.py", "web-list", "final")
    t.expect("전체 이력이 있으면 확정", rc == 0, out)
    shutil.rmtree(t.screens / "web-list")
    t.write_json("tokens/tokens.json", {"color": {}, "font": {}, "space": {}, "radius": {}})


def test_follow(t: Runner) -> None:
    """확정 화면의 기획서가 따르는 시스템 문서의 정책이 바뀌면 알리는가 · 줄 끝 모양만 다른 것은 수정으로 보지 않는가."""
    def rule(text: str) -> None:
        path = t.repo / "standards" / "flow.md"
        path.write_text(f"# 순서\n\n| ID | 조건 | 결과 | 상태 |\n|---|---|---|---|\n| FLW-P01 | 끝난 뒤 | {text} | 확정(2026-01-02) |\n"
                        "| FLW-P02 | 다른 때 | 상관없는 줄 | 확정(2026-01-02) |\n", encoding="utf-8")
    rule("10분 뒤 내림")
    brief = t.repo / BRIEF_DIR / "98_follow.md"
    brief.write_text("# 따름 기획서\n\n## 정책\n\n| ID | 정책 | 상태 |\n|---|---|---|\n| FOL-P01 | 끝나면 내립니다. | FLW-P01을 따름 |\n", encoding="utf-8")
    git(t.repo, "add", "-A")
    git(t.repo, "commit", "-q", "-m", "follow")
    t.script("new_screen.py", "follow", "--name", "따름 화면", "--brief", "98_follow.md", "--tool", "photoshop", "--owner", "시험")
    (t.screens / "follow" / "states" / "default.png").write_bytes(tiny_png())
    t.write_json("screens/follow/spec.json", {"tokens": [], "elements": [{"name": "번호", "x": 0, "y": 0, "width": 1, "height": 1}]})
    rc, out = t.script("set_status.py", "follow", "final")
    t.expect("확정하면 따르는 정책을 기록", rc == 0 and list(t.meta("follow")["brief"].get("follows", {})) == ["FLW-P01"], out)
    rc, out = t.script("check.py")
    t.expect("따르는 정책이 그대로면 조용함", rc == 0 and "따르는 정책" not in out, out)
    path = t.repo / "standards" / "flow.md"
    path.write_text(path.read_text(encoding="utf-8").replace("상관없는 줄", "바뀐 줄"), encoding="utf-8")
    rc, out = t.script("check.py")
    t.expect("따르지 않는 규칙이 바뀌면 조용함", rc == 0 and "따르는 정책" not in out, out)
    rule("15분 뒤 내림")
    rc, out = t.script("check.py")
    t.expect("따르는 정책이 바뀌면 경고", rc == 0 and "따르는 정책이 바뀜" in out and "FLW-P01" in out, out)
    rc, out = t.script("build_site.py")
    page = (t.site / "screens" / "follow" / "index.html").read_text(encoding="utf-8")
    t.expect("사이트에도 따르는 정책이 바뀐 것을 표시", rc == 0 and "따르는 정책 바뀜" in page, out)
    rc, out = t.script("set_status.py", "follow", "final")
    rc, out = t.script("check.py")
    t.expect("다시 확정하면 경고가 사라짐", rc == 0 and "따르는 정책이 바뀜" not in out, out)
    brief.write_bytes(brief.read_bytes().replace(b"\n", b"\r\n"))
    rc, out = t.script("check.py")
    t.expect("줄 끝 모양만 바뀐 기획서는 수정으로 보지 않음", rc == 0 and "커밋하지 않은 수정" not in out, out)
    t.script("set_status.py", "follow", "draft")
    t.expect("작업 중으로 되돌리면 따르는 정책도 비움", "follows" not in t.meta("follow")["brief"])
    shutil.rmtree(t.repo / "scripts" / "hub")
    rc, out = t.script("check.py")
    t.expect("공통 도구가 없으면 한국어로 알림", rc == 1 and "되돌립니다" in out and "Traceback" not in out, out)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not shutil.which("git"):
        print("git 명령을 찾지 못해 시험할 수 없습니다 — git을 설치한 뒤 다시 실행합니다")
        return 1
    if not (PRODUCT / "scripts" / "screens").is_dir():
        print("화면 시안을 빼고 쓰는 중이라 시험할 것이 없습니다 — scripts/hub도 지웁니다")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="screens-test-"))
    try:
        t = run(tmp)
    finally:                                      # 가운데서 멈춰도 임시 폴더를 지움
        remove_tree(tmp)
    for msg in t.failed:
        print(f"실패  {msg}")
    print(f"통과 {t.passed} · 실패 {len(t.failed)}")
    return 1 if t.failed else 0


if __name__ == "__main__":
    sys.exit(main())
