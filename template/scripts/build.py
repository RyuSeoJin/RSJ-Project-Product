"""생성물을 다시 만들고 기획서 · 로드맵 항목을 검사합니다.

    python3 scripts/build.py          # 생성물을 다시 만든 뒤 검사
    python3 scripts/build.py --check  # 파일을 고치지 않고, 생성물이 최신인지와 검사 결과만 봄

생성물: brief/00_overview.md · roadmap/{planning,ready}/README.md · roadmap/ready/index.json
       · roadmap/temp-items.md(화면 시안에 임시 항목이 생긴 뒤부터)
화면 시안이나 로드맵을 빼고 쓰면(README.md 「안 쓰는 부분 빼기」) 그 부분의 생성물과 검사는 건너뜁니다.
브랜치를 합치다 생성물이 충돌하면 어느 쪽이든 고른 뒤 다시 실행합니다.
문제가 하나라도 있으면 종료 코드 1입니다.
"""
import subprocess
import sys
from pathlib import Path

try:
    import project
except ModuleNotFoundError:
    raise SystemExit('오류  scripts/project.py: 파일이 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다')

ROOT = Path(__file__).resolve().parents[1]
MAKERS = [['scripts/docs/roadmap_index.py', '--no-check'], ['scripts/docs/build-overview-brief.py'], ['scripts/screens/temp.py', 'report']]
CHECKERS = [['scripts/docs/check-briefs.py'], ['scripts/screens/check_screens.py']]


def run(script, *args):
    print(f'── {script} {" ".join(args)}'.rstrip(), flush=True)
    if not (ROOT / script).is_file():
        print(f'오류  {script}: 파일이 없습니다 — 지웠거나 이름을 바꿨으면 되돌립니다')
        return 1
    return subprocess.run([sys.executable, str(ROOT / script), *args], cwd=ROOT).returncode


def main():
    project.utf8_output()
    extra = sys.argv[1:]
    if extra not in ([], ['--check']):
        raise SystemExit('사용: python3 scripts/build.py [--check]')
    if [p for p in project.missing() if p.startswith('scripts/')]:      # 도구가 서로 불러 쓰므로 하나라도 없으면 돌리지 않음
        print('   - ' + project.missing_problems()[0])
        print('문제 있음: 도구 파일이 없어 돌리지 않음')
        return 1
    project.load()                                                      # 잘못 적은 project.json은 여기서 한 번만 알림
    # 뺀 부분의 도구는 건너뜀 — 무엇을 뺐는지와 반만 지운 것은 기획서 검사가 알림. 항목 문제도 기획서 검사가 한 번만 알림(--no-check)
    here = [s for s in MAKERS + CHECKERS if (ROOT / s[0]).is_file() or not any(s[0].startswith(p + '/') for part in project.PARTS for p in project.part_state(part)[1])]
    if project.part_state('화면 시안')[0] == '반만':                      # 무엇이 모자란지는 기획서 검사가 알림
        here = [s for s in here if not s[0].startswith('scripts/screens/')]
    if not project.uses('로드맵'):
        here = [s for s in here if 'roadmap_index' not in s[0]]
    failed = [s[0] for s in here if run(*s, *(extra if s in MAKERS else []))]
    print('문제 없음' if not failed else '문제 있음: ' + ' · '.join(failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
