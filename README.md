# RSJ-Project-Product

모든 프로젝트가 함께 쓰는 **기획 틀 · 규칙 · 도구**의 정본입니다. 기획서 작성, 로드맵과 업데이트 관리, 화면 시안, 구현과 어긋난 곳을 찾는 변경 검토을 담고 있습니다. 특정 프로젝트의 내용은 없습니다.

규칙은 이 저장소에서만 고칩니다. 바뀐 것은 프로젝트 저장소(`{프로젝트}-Product`)에 PR로 가고, 프로젝트에서 찾은 고칠 점은 이 저장소에 PR로 옵니다.

```mermaid
flowchart LR
  C["rsj-centralized-control<br/>모든 저장소의 공통 규칙"] -->|새 판 PR| T["RSJ-Project-Product<br/>기획 틀 + core/ 사본"]
  T -->|새 판 PR| A["프로젝트 A 저장소"]
  T -->|새 판 PR| B["프로젝트 B 저장소"]
  A -.->|고친 규칙 PR| T
```

## 새 프로젝트를 시작할 때

이 저장소를 받아 둔 폴더에서 실행합니다.

```bash
python3 template/scripts/receive.py new ../{프로젝트}-Product --name "{프로젝트 이름}" --repo {조직/저장소}
```

기획과 QA는 저장소를 나눠 받습니다(`{프로젝트}-Product` · `{프로젝트}-QA`). 한 저장소에서 다른 틀을 받으려 하면 도구가 멈춥니다.

틀과 중앙 규칙이 복사되고 이름 · 날짜가 채워집니다. 나머지는 만들어진 폴더의 `README.md` 「새 프로젝트를 시작할 때」를 이어서 합니다.
끝나면 아래 「받는 프로젝트」에 한 줄을 더합니다.

## 업데이트가 PR로 오가는 방식

| 무엇이 바뀌면 | 어디에 PR이 생기나 | 언제 |
|---|---|---|
| 중앙 규칙(`rsj-centralized-control`) | 이 저장소 — `core/`를 새 판으로 | 매일 아침 6시쯤 |
| 이 저장소의 `template/` · `core/` | 프로젝트 저장소마다 | 매일 아침 7시쯤 |
| 프로젝트에서 고친 공용 규칙 | 그 규칙의 정본 — 기획 규칙은 이 저장소, `core/`는 중앙 | `--send`를 실행할 때 |

- 합치는 것은 늘 사람이 정합니다. 기다리지 않고 바로 받으려면 GitHub의 Actions 탭에서 「Run workflow」를 누릅니다.
- 새 판이 없으면 PR도 없습니다. 합치지 않은 지난 판의 PR은 더 새로운 PR이 생기면 닫힙니다.
- 프로젝트에서 공용 파일을 고쳐 둔 상태면 덮어쓰지 않고 작업이 실패로 끝납니다. 고친 것을 `--send`로 보내거나 되돌린 뒤 다시 돌립니다.

**저장소마다 한 번 켤 것** — Settings → Actions → General → Workflow permissions에서 「Allow GitHub Actions to create and approve pull requests」를 켭니다. 켜지 않으면 PR을 열지 못합니다. 켠 뒤에는 다음 실행 때 못 연 PR을 다시 엽니다.
이 저장소를 비공개로 두면 프로젝트의 Actions가 읽지 못하므로, 이 저장소의 읽기 권한만 있는 토큰을 만들어 프로젝트 저장소의 Secrets에 `TEMPLATE_TOKEN`으로 넣습니다.
GitHub은 공개 저장소에 60일 동안 활동이 없으면 예약 작업을 끕니다. Actions 탭에서 다시 켭니다.

## 프로젝트에서 새 판을 직접 받을 때

프로젝트 폴더에서 실행합니다.

```bash
python3 scripts/receive.py --check   # 무엇이 바뀌는지만 봄
python3 scripts/receive.py           # 받음
```

| 파일 | 받을 때 |
|---|---|
| 공용 — `rules/` · `templates/` · `scripts/` · `change-review/`의 안내 · `assets/` · `.claude/skills/` · `core/` | 이 저장소와 같아집니다. 프로젝트에서 고쳤으면 덮어쓰지 않고 멈춥니다 |
| 프로젝트 것 — `brief/` · `roadmap/` · `standards/` · `template/rules/dictionary.md` · 「정책 ID」 표 · `project.json` · `change-log.md` · `remaining-work.md` · `AGENTS.md` · `README.md` | 건드리지 않습니다. 틀이 바뀌었으면 무엇이 바뀌었는지 알려 줍니다 |

나누는 기준은 [`template.json`](template.json)에 있습니다. 프로젝트에서 일부러 지운 공용 폴더는 다시 생기지 않으며, `--add {폴더}`로 되돌립니다.

이 도구를 쓰기 전에 틀을 복사해 만든 프로젝트는 `template/scripts/receive.py`를 그 프로젝트의 `scripts/`에 복사해 넣고 `--from {이 저장소} --check`로 다른 곳을 먼저 봅니다.

## 규칙을 고칠 때

프로젝트에서 일하다 고칠 점을 찾으면 그 자리에서 고쳐 써 본 뒤 아래로 보냅니다. 무엇이 나가는지 먼저 보여 주고, `--yes`를 붙여야 실제로 보냅니다.

```bash
python3 scripts/receive.py --send "무엇을 고침" --why "까닭"         # 보낼 내용만 봄
python3 scripts/receive.py --send "무엇을 고침" --why "까닭" --yes   # PR을 엶
```

- 새로 만든 규칙 파일은 `--with rules/{파일}`로 함께 보냅니다.
- 프로젝트 · 서비스 · 회사 · 저장소 이름이 들어 있으면 보내지 않고 멈춥니다.
- 그동안 정본도 바뀌었으면 둘을 합쳐서 보내고, 같은 자리가 겹치면 멈춥니다.
- 합쳐지면 다음 받기 때 다른 프로젝트에도 갑니다. 이 저장소를 직접 고칠 때는 [`AGENTS.md`](AGENTS.md)를 따릅니다.

| 고칠 것 | 고치는 곳 |
|---|---|
| 커밋 · 보고 · 이력 · 문체처럼 모든 저장소가 쓰는 규칙 | `rsj-centralized-control` → 이 저장소가 `core/`로 받음 |
| 기획 규칙 · 도구 | 이 저장소의 `template/` |
| 한 프로젝트에서만 맞는 것 | 그 프로젝트 |

## 받는 프로젝트

| 프로젝트 | 저장소 | 시작한 날 |
|---|---|---|
| — | — | — |

## 폴더

| 자리 | 무엇 |
|---|---|
| `template/` | 프로젝트로 가는 파일. 프로젝트 저장소의 맨 위에 그대로 놓입니다 |
| `core/` | 중앙 규칙의 사본. 프로젝트에도 함께 갑니다 · 여기서 고치지 않습니다 |
| `template.json` | 공용 파일과 프로젝트 것을 나누는 기준 |
| `repo-change-log.md` · `repo-remaining-work.md` | 바뀐 것과 받는 쪽 할 일 · 남은 일 |
| `scripts/receive_core.py` | 중앙 규칙의 새 판을 `core/`로 받음 |
| `tests/` | 받기 도구 시험 |
| `.github/workflows/` | 중앙 새 판 PR · 합치기 전 검사 |
