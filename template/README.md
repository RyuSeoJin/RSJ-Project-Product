# 기획 저장소 틀

기획서를 쓰고, 런칭 뒤 업데이트를 관리하고, 구현과 어긋난 곳을 찾는 방식을 담은 틀입니다. 특정 프로젝트의 내용은 없습니다.
정본은 `RSJ-Project-Product` 저장소의 `template/`이고, 프로젝트는 여기서 시작해 새 판을 계속 받아 씁니다.

**처음에 읽을 것** — 아래면 첫 기획서를 쓸 수 있습니다. 나머지 규칙은 그 일을 시작할 때 읽습니다.

| 읽는 것 | 어디까지 |
|---|---|
| `AGENTS.md` | 「정본과 올릴 곳」 · 「커밋 · push」 |
| `rules/brief-writing.md` | 「기획서에 쓰는 것 · 쓰지 않는 것」 · 「정책 ID」. 장마다 지킬 것은 그 장을 쓸 때 봅니다 |
| `templates/brief.md` | 전부 |
| 중앙 규칙(`core/base/rules/`) | `change-scope.md` · `reporting.md`. 나머지는 `AGENTS.md` 「중앙 규칙」 표의 때가 왔을 때 읽습니다 |

작은 프로젝트(한두 사람 · 구현 저장소 하나)는 화면 시안 · 토큰 · 변경 검토 · 기획서 PPT · 정책 시트 · 디자인 스킬을 빼고 시작하는 것을 권합니다(아래 「안 쓰는 부분 빼기」). 필요해지면 다시 넣습니다.

## 새 프로젝트를 시작할 때

1. `RSJ-Project-Product`를 받아 둔 폴더에서 아래를 실행합니다. 틀과 중앙 규칙이 함께 복사되고 이름과 날짜가 채워집니다. 저장소 이름은 `{프로젝트}-Product`처럼 짓습니다.

   ```bash
   python3 template/scripts/receive.py new ../{프로젝트}-Product --name "{프로젝트 이름}" --repo {조직/저장소}
   ```

2. **바라볼 저장소를 정합니다** — `remaining-work.md` 「바라볼 저장소」의 역할마다 어떤 저장소를 볼지 정하고, 적힌 자리(`AGENTS.md` 「관련 저장소」 · `project.json`)에 옮긴 뒤 그 줄을 지웁니다. 아직 없는 저장소는 「관련 저장소」에만 「아직 없음」으로 적고 `project.json`에는 적지 않습니다. 생기면 `AGENTS.md` 「저장소가 새로 생겼을 때 고칠 곳」을 따릅니다.
3. `project.json`의 나머지 값을 채웁니다(아래 「project.json에 채우는 값」). 이 순서에 나오지 않는 `{ }` · `YYYY-MM-DD`는 양식과 예시이므로 그대로 둡니다. 쓰지 않을 부분이 있으면 이때 뺍니다(아래 「안 쓰는 부분 빼기」).
4. 1단계에서 만든 폴더로 터미널을 옮겨, 기본 브랜치가 `main`인 git 저장소로 만들고 여기까지를 첫 커밋으로 남깁니다. 커밋 형식은 `core/base/rules/git-rules.md`와 `AGENTS.md` 「커밋 · push」를 따릅니다. 이 컴퓨터에서 git을 처음 쓰면 `git config --global user.name "이름"`과 `git config --global user.email "메일"`을 먼저 실행합니다.

   ```bash
   cd {만든 폴더}
   python3 scripts/build.py
   git init -b main
   git add -A
   git commit -m "chore(repo): 기획 저장소 틀로 시작"
   ```

5. GitHub 저장소를 만들어 올립니다. GitHub CLI(`gh`)를 쓰면 `gh repo create {조직/저장소} --private --source . --push` 한 번으로 됩니다. 웹에서 빈 저장소를 만들었으면 아래를 실행합니다.

   ```bash
   git remote add origin https://github.com/{조직/저장소}.git
   git push -u origin main
   ```

   올린 뒤 저장소 Settings → Actions → General → Workflow permissions에서 「Allow GitHub Actions to create and approve pull requests」를 켭니다. 틀의 새 판이 PR로 오려면 필요합니다.

6. `remaining-work.md` 「사용자 결정 대기」의 나머지 질문에 답하고, 답을 적힌 자리에 옮긴 뒤 줄을 지웁니다. 아직 정하지 않을 것은 남겨 둡니다.
7. `python3 scripts/build.py`가 「문제 없음」으로 끝나는지 보고, 그동안 고친 것을 커밋합니다.
8. 이 README의 제목과 첫 문단을 그 프로젝트 소개로 바꿉니다. 무엇을 하는 제품인지 한 줄, 누가 쓰는지, 플랫폼과 언어, 지금 단계(기획 · 개발 · 출시)를 적습니다. 제품 소개의 정본은 이 문단입니다. 시작 순서를 마치면 이 절은 지워도 됩니다. 지울 때는 `AGENTS.md` 첫머리에서 이 절을 가리키는 곳도 고칩니다.
9. 첫 기획서를 씁니다(아래 「기획서를 새로 쓸 때」). 예전에 쓰던 기획 문서가 있으면 `rules/brief-writing.md` 「예전 문서를 옮길 때」를 먼저 봅니다.

## 안 쓰는 부분 빼기

아래 부분은 지워도 나머지 도구와 검사가 그대로 돕니다. 한 줄에 적은 것은 함께 지웁니다. 일부만 지우면 검사가 「반만 남음」으로 알립니다. 표에 없는 파일은 지우지 않습니다(지우면 검사가 실패합니다).

| 부분 | 지울 것 | 함께 고칠 곳 |
|---|---|---|
| 화면 시안 | `scripts/screens/` · `scripts/hub/` · 있으면 `screen-bundles/` · `roadmap/temp-items.md` | `AGENTS.md` 「커밋 전 확인」의 `test_hub.py` 줄 · `rules/management.md` 「정본을 고치는 순서」 · 이 README 「project.json에 채우는 값」의 `assets_repo` · `devices` 줄 |
| 토큰 | `standards/tokens/` | `standards/README.md` 표 · `AGENTS.md` 「저장소가 새로 생겼을 때 고칠 곳」의 디자인시스템 줄 · 화면 시안을 쓰면 `scripts/screens/README.md`. 화면 시안을 빼고 디자인 시스템 저장소가 따로 있으면 토큰을 읽는 곳이 없으므로 함께 뺌 |
| 로드맵 | `roadmap/README.md` · `roadmap/planning/` · `roadmap/ready/` · `roadmap/applied/` · `rules/roadmap-workflow.md` · `templates/roadmap-item.md` | 지우기 전에 로드맵에 남은 항목을 `remaining-work.md` 「백로그」로 옮김 · `brief/README.md` · `rules/management.md` · `rules/brief-writing.md` · `roadmap/spec-drift-log.md` · `change-log.md` 「현행 기준」 · `AGENTS.md`의 표 · 이 README 「앞으로 할 업데이트를 정할 때」 절 |
| 스펙 드리프트 기록 | `roadmap/spec-drift-log.md` | `AGENTS.md` 「기록 남기기」 · `rules/brief-writing.md` 「앱 대조」 · `rules/roadmap-workflow.md` · `change-review/README.md` · `change-log.md` 「현행 기준」 |
| 변경 검토 | `change-review/` · `scripts/change-review/` | 지우기 전에 `pending.md`에 남은 카드의 방향을 정함 · `AGENTS.md` 「기록 남기기」 · 「저장소가 새로 생겼을 때 고칠 곳」 · 「합치다 충돌했을 때」의 `pending.md` 줄과 `CHG-NNN` · `remaining-work.md`의 「변경 검토 시작」 · `roadmap/spec-drift-log.md` 「어디서 찾았든 번호로 잇기」 · 이 README 「project.json에 채우는 값」의 `apps` 줄 |
| 기획서 PPT | `scripts/slides/` | `brief/README.md`의 명령 |
| 정책 시트 | `scripts/sheet/` | `brief/README.md`의 명령 |
| markcont 문서 스타일 | `assets/markcont/` | `rules/brief-writing.md` 「markcont 방식」 |
| 디자인 스킬 | `.claude/skills/` | — |

지운 뒤 이 README의 「폴더」와 「도구」 표에서 그 줄을 지우고 `python3 scripts/build.py`를 돌립니다. 뺀 부분을 가리키는 링크가 남은 문서를 안내로 알려 줍니다. 화면 시안과 변경 검토를 모두 뺐으면 `scripts/github.py`도 쓰는 곳이 없으므로 지워도 됩니다.

**뺀 부분을 다시 넣을 때**

1. `python3 scripts/receive.py --add {폴더}`로 위 표 「지울 것」에 적은 도구 · 규칙을 다시 받습니다. 여러 폴더면 `--add`를 여러 번 적습니다. 화면 시안이나 변경 검토를 넣는데 `scripts/github.py`가 없으면 그것도 적습니다. `roadmap/` · `standards/`처럼 프로젝트가 채우는 파일은 `RSJ-Project-Product`의 `template/`에서 복사합니다.
2. 「함께 고칠 곳」과 「폴더」 · 「도구」 표를 틀의 같은 문서와 견줘 지운 줄을 되돌립니다. 「백로그」로 옮긴 로드맵 항목은 로드맵으로 옮깁니다.
3. `python3 scripts/build.py`를 돌립니다. 받기는 나머지 도구도 같은 판으로 맞추므로 도구끼리 어긋나지 않습니다(`scripts/hub/config.json`은 프로젝트 것이라 그대로 남음).

## 기획서를 새로 쓸 때

1. `brief/README.md` 「기획서별 책임 범위」와 「기능별 목차」에 한 줄씩 더합니다.
2. `rules/brief-writing.md` 「정책 ID」 표에 파일과 접두어를 더합니다.
3. `templates/brief.md`를 `brief/{번호}_{이름}.md`로 복사해 `{ }` 칸을 채웁니다.
4. 화면이 생기면 `brief/00-1_screen-ui.md`에 더합니다. 문자 · 메일 · 봇 · 명령어처럼 메시지로 쓰는 기능이 있으면 `rules/brief-writing.md` 「메시지」를 봅니다.
5. `python3 scripts/build.py`로 생성물을 다시 만들고 검사합니다.

## 기획서를 나누거나 · 이름을 바꾸거나 · 없앨 때

1. 파일을 고칩니다. 이름을 바꾸면 머리말의 `정본 ID`를 새 파일 이름에 맞추고, 이미 붙은 다른 기획서의 번호는 바꾸지 않습니다.
2. 표 세 곳을 맞춥니다 — `brief/README.md` 「기능별 목차」 · 「기획서별 책임 범위」, `rules/brief-writing.md` 「정책 ID」. 없앤 기획서는 「정책 ID」 표의 줄을 지우지 않고 파일 칸을 `없앰(YYYY-MM-DD)`으로 바꿉니다. 그 접두어는 다시 쓰지 않습니다.
3. 정책 ID를 맞춥니다 — 남은 행의 ID는 그대로 둡니다. 옮긴 행은 새 기획서의 ID를 받고 두 문서의 「개정 이력」에 `ABC-P08 → XYZ-P01`로, 지운 행은 `ABC-P09 뺌`으로 적습니다. 기획서를 통째로 없애면 옮긴 ID를 받는 문서의 「개정 이력」과 `change-log.md`에 적습니다.
4. 옛 파일 이름과 옮기거나 지운 ID로 저장소를 찾아, 가리키던 곳을 고칩니다 — 다른 기획서 · `brief/00-1_screen-ui.md` · `standards/` · 로드맵 항목(머리말의 「원래 기획서」 포함) · `change-review/pending.md` · `roadmap/spec-drift-log.md` · `remaining-work.md`. 화면 시안이 있으면 `screen-bundles/`의 `meta.json`(`brief.file`)과 `temp.json`(`waits_on`)도 고칩니다. 확정 화면은 새 기획서를 커밋한 뒤 다시 확정합니다.
5. `python3 scripts/build.py`로 다시 만들고 검사한 뒤, 왜 나누거나 없앴는지를 `change-log.md`에 남깁니다.

화면 이름만 바꿀 때 고칠 자리는 `rules/brief-writing.md` 「화면 및 UI 정의」에 있습니다.

## 앞으로 할 업데이트를 정할 때

1. `roadmap/README.md` 「이후 업데이트할 항목」에 한 줄로 적습니다.
2. 순서를 정하면 「어떤 것부터 할까」로 옮기고 이유를 적습니다.
3. 기획을 시작할 때 `templates/roadmap-item.md`를 `roadmap/planning/{주제}.md`로 복사하고 로드맵에 링크를 겁니다.
4. 기획이 끝나 넘길 기준을 채우면 `roadmap/ready/`로 옮기고, 「작업 요청」 표에 티켓을 적어 작업을 요청합니다. 기준과 순서는 `rules/roadmap-workflow.md` 「상태와 옮기는 기준」 · 「작업 요청」에 있습니다.
5. 적용하면 정책을 기획서에 반영하고, 파일을 `roadmap/applied/`로, 로드맵의 줄을 「적용한 항목」으로 옮깁니다.

## 폴더

| 자리 | 무엇 | 프로젝트에서 |
|---|---|---|
| `AGENTS.md` · `CLAUDE.md` | 사람과 AI 도구의 작업 규칙(정본은 `AGENTS.md`) | `{ }` 칸을 채움 |
| `project.json` | 도구가 읽는 프로젝트 값 | 채움 |
| `change-log.md` · `remaining-work.md` | 한 일과 결정 · 할 일과 결정 대기 | 계속 씀 |
| `rules/` | 기획서 작성 · 로드맵 진행 · 기획 관리 · 시스템 문서 규칙 · 스펙 변경 확인 · 용어집 | 정책 ID 표 · 용어집만 채움 |
| `templates/` | 빈 기획서 · 빈 로드맵 항목 | 복사해 씀 |
| `brief/` | 기능 기획서(정본) · 목차 · 화면 목록 · 전체 기획서(생성물) | 씀 |
| `roadmap/` | 로드맵(할 항목의 목록과 순서 · 적용한 항목) · 기획 중 · 넘길 수 있음 · 적용한 기록 · 스펙 드리프트 기록 | 씀 |
| `standards/` | 여러 기획서가 함께 쓰는 기준 · 토큰 | 필요할 때 |
| `screen-bundles/` | 화면 시안 묶음([안내](scripts/screens/README.md)) | 첫 화면을 올릴 때 생김 |
| `change-review/` | 구현 커밋을 읽어 정책과 다른 곳을 모으는 절차와 대기 문서 | 개발이 시작되면 |
| `scripts/` | 검사 · 생성 도구(아래 「도구」) | 그대로 씀 |
| `assets/markcont/` | 기획서를 markcont에서 볼 때 쓰는 문서 스타일 | 그대로 씀 |
| `.claude/skills/` | 디자인 스킬 `better-*`(MIT) | 그대로 씀 |
| `.github/workflows/receive.yml` | 틀의 새 판을 날마다 PR로 올리는 작업 | 그대로 씀 |
| `core/` | 중앙 규칙(`rsj-centralized-control`)의 사본 | **고치지 않음** |
| `workspace.json` | 중앙 규칙의 도구가 읽는 저장소 이름표 | 공개 범위가 바뀔 때만 고침 |
| `.template.json` | 틀에서 받은 기록 | 손으로 고치지 않음 |

## project.json에 채우는 값

| 값 | 뜻 | 비어 있으면 |
|---|---|---|
| `name` | 프로젝트 이름 — 기획서 PPT · 화면 모음의 제목에 씀 · 보이는 글자라 한글도 됨 | 이름 없이 만듦 |
| `service_name` | 유저가 보는 서비스 이름 — 전체 기획서 첫 문장 · PPT 표지에 씀 | 이름 없이 만듦 |
| `company` | 회사 이름 — PPT 표지에 씀 | 이름 없이 만듦 |
| `repo` · `branch` | 이 저장소의 GitHub 자리(`조직/저장소`)와 기본 브랜치 — 화면 열람 사이트의 기획서 링크에 씀 | 폴더 안의 파일로 이음 |
| `assets_repo` | 그림 리소스 표(`resources/resources.json`)가 있는 저장소 | 리소스 검사를 건너뜀 |
| `apps` | 바라볼 구현 저장소(앱 · 웹 · 프로그램) — 변경 검토가 읽음. 플랫폼마다 `{"app": "iOS", "repo": "조직/저장소", "branch": "develop"}`처럼 한 줄 · 이름은 서로 다르게 · 주소가 아니라 `조직/저장소` · `branch`를 비우면 그 저장소의 기본 브랜치 · 아직 없는 저장소는 적지 않음 | 변경 검토를 쓸 수 없음 |
| `devices` | 화면 시안의 기준 기기. 기기마다 `{"id": "phone", "name": "휴대폰", "width": 402, "height": 874}`처럼 한 줄 — `id`는 도구와 그림 이름에 쓰는 영문 이름, 크기는 앱은 pt(dp), 웹은 px, PC 프로그램과 브라우저 확장 프로그램은 창 안쪽 크기를 배율 100%의 px(macOS는 pt)로 · 창 크기마다 한 줄로 적어도 됨 | 기기 검사를 할 수 없음 |

## 도구

저장소 맨 위에서 실행합니다. Python 3.9 이상입니다. Windows에서는 `python3` 대신 `python`을 씁니다.

| 명령 | 하는 일 | 더 필요한 것 |
|---|---|---|
| `python3 scripts/build.py` | 전체 기획서 · 로드맵 항목 목록 · 임시 항목 모음을 다시 만들고 검사(`--check`는 고치지 않고 확인만) | — |
| `python3 scripts/receive.py --check` | 틀과 중앙 규칙의 새 판이 있는지 봄 · `--check`를 빼면 받음(아래 「틀의 새 판 받기」) | 비공개 틀이면 GitHub 로그인 |
| `python3 scripts/docs/check-briefs.py` | 기획서 · 시스템 문서 · 화면 목록 · 로드맵 항목 · 문서 링크 · 변경 검토와 드리프트 목록 · 합치기 충돌 표시 검사 | — |
| `python3 scripts/sheet/export-policy-sheet.py` | 정책 · 진입 · 이탈 행과 시스템 문서의 규칙을 엑셀 한 파일로 | `python3 -m pip install openpyxl` |
| `python3 scripts/slides/build-brief-slides.py` | 기획서 PPT · 뒤에 기획서를 적으면 그것만(`01_notice`) | `python3 -m pip install python-pptx` |
| `python3 scripts/screens/…` | 화면 제출 묶음 · 임시 항목 · 열람 사이트([안내](scripts/screens/README.md)) | 확정(final)은 전체 이력을 받은 git 저장소 |
| `python3 scripts/change-review/commits.py fetch` | 구현 저장소의 새 커밋 읽기 · 다른 컴퓨터에서 이어받기([안내](change-review/README.md)) | GitHub CLI(`gh`) 로그인 |

## 틀의 새 판 받기

새 판이 생기면 매일 아침 이 저장소에 PR로 옵니다(`.github/workflows/receive.yml`). 내용을 보고 합칩니다. 바로 받으려면 `python3 scripts/receive.py --check`로 바뀔 것을 보고 `--check`를 뺀 채 돌립니다.

- `rules/` · `templates/` · `scripts/` · `core/`처럼 모든 프로젝트가 같게 쓰는 파일만 바뀝니다. `brief/` · `roadmap/` · `project.json` · 용어집과 「정책 ID」 표는 건드리지 않습니다.
- 이 프로젝트에서 공용 파일을 고쳤으면 덮어쓰지 않고 멈춥니다. 다른 프로젝트에도 맞는 수정이면 `python3 scripts/receive.py --send "무엇을 고침"`으로 `RSJ-Project-Product`에 PR을 보냅니다.
- 「안 쓰는 부분 빼기」로 지운 부분은 다시 생기지 않습니다.
- `AGENTS.md`처럼 프로젝트가 채운 문서의 틀이 바뀌었으면 무엇이 바뀌었는지 알려 주므로 필요한 것만 손으로 맞춥니다.
- 받은 뒤 `python3 scripts/build.py`를 돌리고, 받은 커밋을 `change-log.md`에 적습니다.
