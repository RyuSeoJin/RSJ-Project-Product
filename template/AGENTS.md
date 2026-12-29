# {프로젝트 이름} 기획 저장소 — 작업 규칙

이 파일은 사람과 AI 도구(Claude Code, Codex 등)가 이 저장소에서 일할 때 따르는 작업 규칙의
정본입니다. 다른 도구의 진입 파일은 이 파일을 불러오기만 합니다. 규칙을 고칠 때는 진입 파일이 아니라
이 파일을 고칩니다.

| AI 도구 | 처음 읽는 파일 |
|---|---|
| Codex · OpenCode | 이 파일(`AGENTS.md`) |
| Claude Code | `CLAUDE.md` → `@AGENTS.md` |

폴더와 파일이 무엇을 하는지는 `README.md`에 있습니다. `{ }`나 「정하기 전」으로 남은 칸은 프로젝트를 시작할 때 채웁니다(`README.md` 「새 프로젝트를 시작할 때」).
채우기 전에는 짐작으로 정하지 않고 작업을 맡긴 사람에게 묻습니다.

## 정본과 올릴 곳

같은 사실은 정본 한 곳에만 둡니다. 이 저장소에는 기획 몫만 두고, 다른 곳이 정본인 것은 옮겨 적지 않습니다. 작업하다 그런 사항이
바뀌면 이 저장소가 아니라 그 정본에 올립니다.

| 바뀌는 것 | 정본 · 올릴 곳 |
|---|---|
| 목표 · 의도 · 범위 · 사용자 흐름(화면 이름 수준) · 업무 규칙(조건 · 상태 · 결과) · 알려야 하는 것 · BM과 제품 경험 때문에 거는 한도와 그 이유 · 화면 · 자리 · 기능 이름 | **이 저장소** — 기획서(`brief/`) · 화면 목록(`brief/00-1_screen-ui.md`) · 로드맵 항목(`roadmap/`) |
| 화면 구성 · 배치 · 보이는 모습, 앱 내부 처리(캐시 · 다시 받기 · 재연결 · 타이밍), 분석 이벤트 이름 | 앱 저장소. 화면을 바꾸는 동안은 그 작업에 붙인 시안 |
| 정확한 문구(버튼 글자 포함) | 정하기 전 — 정할 때까지 기획서에 쓰지 않고 각 앱의 문구 파일을 봄(remaining-work 「사용자 결정 대기」) |
| 상호작용 · 컴포넌트 · 토큰 · 움직임 · 접근성 방식, 플랫폼마다 다른 방식, 문구 쓰는 법 | 디자인 시스템 저장소 |
| 데이터 필드 · API · 오류 코드 · 서버 판정 · 검증 · 엔지니어링 한도 | 백엔드 저장소 |
| 테스트 케이스 · 검증 기록 · 버그 | QA 저장소 — 기대값은 기획서의 확정 정책 |
| 운영 값(가격 · 보상 · 이벤트 · 배너) | 운영 도구(CMS) |
| 약관 · 동의 · 개인정보 · 환불 안내 | 법무가 확인한 약관 · 개인정보 처리방침 문서 |

- 다른 저장소에는 그 저장소의 규칙을 따라 PR로 올립니다(원격은 아래 「관련 저장소」). 운영 도구와 약관 문서는 저장소가 아니므로 고칠 내용을 작업을 맡긴 사람에게 알립니다.
- 다른 곳이 정본인 내용이 이 저장소 문서와 다르면 그 정본을 따릅니다. 기획에서 바라는 화면 모습 · 상호작용 · 문구가 있으면 기획서에 적어 두지 않고 그 정본에 올립니다.
- 운영 도구나 법무가 확인한 문서가 없는 프로젝트는 운영 값과 약관 · 개인정보 문서를 어디에 둘지 정해 위 표를 고칩니다. 정하기 전에는 기획서에 값이나 글을 대신 적지 않고 `remaining-work.md` 「사용자 결정 대기」에 올립니다.
- 저장소가 적은 프로젝트는 위 표의 줄을 합쳐도 됩니다. 예를 들어 구현 저장소 하나가 앱과 서버를 모두 맡으면 화면 구성 · 앱 내부 처리 · 상호작용 · 데이터 · 테스트 줄을 한 줄로 모아 「구현 저장소」로 적습니다. 「이 저장소」 줄은 그대로 둡니다.
- 한도는 이유에 따라 정본이 갈립니다. BM · 제품 경험 때문이면 이 저장소, 엔지니어링 제약이면 백엔드입니다. 이유를 모르면 짐작으로 나누지 않습니다.

기획서에 무엇을 쓰고 무엇을 쓰지 않는지는 [기획서 작성 규칙](rules/brief-writing.md) 「기획서에 쓰는 것 · 쓰지 않는 것」이 정합니다.

## 1. 작업 전에 읽는 파일

| 파일 | 왜 읽는가 |
|---|---|
| `change-log.md` | 맨 위 「현행 기준」에서 지금의 정본 · 규칙 · 상시 규칙을 확인합니다 |
| `remaining-work.md` | 다음 작업 큐 · 결정 대기 · 백로그 · 중앙에 되돌려 보낼 것에서 다음 걸음을 확인합니다 |
| `rules/brief-writing.md` 「기획서에 쓰는 것 · 쓰지 않는 것」 | 기획서 · 화면 목록 · 로드맵 항목에 무엇을 쓰고, 무엇을 다른 곳에 맡기는지 확인합니다 |
| 고치려는 영역의 규칙 | 기획서는 `brief/README.md` · `rules/brief-writing.md`, 자료의 지위와 고치는 순서는 `rules/management.md`, 로드맵 항목은 `rules/roadmap-workflow.md`, 여러 기획서가 함께 쓰는 시스템 규칙은 `rules/system-documents.md` |

스펙을 바꾸겠다고 하거나 바꾸면 어떨지 물으면, 고치기 전에 `rules/update-spec-check.md`와 `rules/update-spec-check-{프로젝트}.md`를 읽고
고려할 것을 찾아 알립니다. 따로 부탁하지 않아도 매번 합니다.

## 2. 중앙 규칙

이 저장소의 규칙은 두 곳에서 받은 사본입니다. `python3 scripts/receive.py` 한 번으로 함께 받습니다. 새 판이 생기면 이 저장소에 PR로 옵니다.

| 받는 것 | 정본 | 이 저장소의 자리 |
|---|---|---|
| 모든 저장소가 함께 쓰는 규칙(범위 · 보고 · 이력 · 문체 · 커밋) | `rsj-centralized-control` | `core/` |
| 기획 규칙과 도구(기획서 · 로드맵 · 화면 시안 · 변경 검토) | `RSJ-Project-Product` | `rules/`(`dictionary.md` 빼고) · `templates/` · `scripts/` · `change-review/`의 안내 · `assets/` · `.claude/skills/` |

| 언제 | 읽는 파일 |
|---|---|
| 작업을 시작할 때 한 번 | `template/…` 브랜치의 「새 판 받기」 PR이 열려 있는지 봄 — 있으면 무엇이 바뀌는지 알리고 합칠지 물음 · 바로 보려면 `python3 scripts/receive.py --check` |
| 모든 작업 전 | `core/base/rules/change-scope.md` |
| 사용자에게 보고 · 안내 · 질문할 때(항상) | `core/base/rules/reporting.md` |
| 이력 · 할 일을 쓸 때 | `core/base/rules/change-log-writing.md` · `core/base/rules/remaining-work.md` |
| 문서를 쓸 때 | `core/base/rules/writing-principles.md` · `core/base/rules/doc-write-style.md` |
| 커밋 · push | `core/base/rules/git-rules.md` |
| 규칙을 새로 넣고 싶을 때 | `core/base/rules/feature-request.md` |
| 규칙 · 기획서 · 디자인 · 앱이 어긋날 때 | `core/base/rules/rule-conflict.md` |
| 규칙을 받거나 되돌려 보낼 때 | 이 절 · 틀 저장소 `RSJ-Project-Product`의 `README.md` |

- **고칠 점이 보이면** 사용자에게 제안하고, 승인받으면 고쳐서 `python3 scripts/receive.py --send "무엇을 고침" --why "까닭"`으로 보낼 내용을 보여 준 뒤 `--yes`로 정본에 PR을 엽니다. 프로젝트 이름과 값은 빼고 씁니다. 바로 보내지 않을 것은 고치지 않고 `remaining-work.md` 「중앙에 되돌려 보낼 것」에 적습니다.
- **받기는 승인받은 뒤에만** 합니다. 이미 만든 산출물은 새 규칙에 맞춰 고쳐 쓰지 않고, 받은 뒤의 작업부터 따릅니다.
- `core/`의 문서가 말하는 `repo-change-log.md` · `repo-remaining-work.md`는 이 저장소에서 `change-log.md` · `remaining-work.md`이고, `sync_core.py`로 받으라는 말은 `scripts/receive.py`로 받는 것입니다. `core/base/scripts/regen.py`는 이 저장소에서 돌리지 않습니다.
- `rules/brief-writing.md`의 「정책 ID」 표는 이 프로젝트가 채우는 자리입니다. 받을 때도 표는 그대로 남습니다.

받은 판은 `.template.json`(틀)과 `core/.source.json`(중앙)에 남습니다. 두 파일이 없으면 아직 받지 않은 것이므로 사용자에게 알립니다.

## 3. 관련 저장소

| 역할 | 저장소 | 원격 |
|---|---|---|
| 중앙 | rsj-centralized-control | `RyuSeoJin/rsj-centralized-control` |
| 기획 틀 | RSJ-Project-Product | `RyuSeoJin/RSJ-Project-Product` |
| 기획 | {저장소 이름} — **이 저장소** | `{조직/저장소}` |

- 나머지 역할(앱 · 웹 · 디자인시스템 · 백엔드 · QA · 리소스)은 정한 것마다 위 표에 한 줄씩 둡니다. 표에 없는 역할은 아직 정하지 않은 것이므로 짐작으로 적지 않고 작업을 맡긴 사람에게 묻습니다. 정할 것은 [`remaining-work.md`](remaining-work.md) 「사용자 결정 대기」에 있습니다.
- 저장소가 없는 역할도 줄을 둡니다 — 두지 않기로 했으면 저장소 칸에 `없음`, 나중에 만들 것이면 `아직 없음(언제 생기는지)`으로 적고 원격 칸은 `—`로 둡니다.
- 두지 않는 역할이 있으면 그 역할의 정본을 누가 맡는지 위 「정본과 올릴 곳」 표에서 함께 고칩니다. QA 저장소가 없으면 버그뿐 아니라 테스트 케이스와 검증 기록을 둘 곳도 정합니다(예: 버그는 구현 저장소의 이슈 · 검증 기록은 기획서의 「앱 대조」). 아직 없는 역할의 몫은 기획서에 대신 적지 않고 `remaining-work.md` 「사용자 결정 대기」에 「{역할}에 올릴 것 — 무엇」으로 모아 둡니다.
- 다른 저장소 문서는 상대 경로로 걸지 않고 `{저장소}@{커밋 7자리} {정책 ID}`로 가리킵니다. 링크를 걸 때는 커밋이 들어간 고정 주소를 씁니다(`core/base/rules/git-rules.md` 「다른 저장소 가리키기」). 로컬 폴더 위치는 컴퓨터마다 달라 적지 않습니다.
- 이 저장소만 받아서 보고 · 만들고 · 돌릴 수 있어야 합니다. 다른 저장소를 옆 폴더로 찾는 도구를 만들지 않고, 필요한 자료는 GitHub에서 읽어 `.cache/`에 둡니다(커밋하지 않음).

**저장소가 새로 생겼을 때 고칠 곳** — 위 표의 줄과 「정본과 올릴 곳」 표를 고치고, 모아 둔 「{역할}에 올릴 것」을 그 저장소로 보냅니다. 위에 없던 역할(예: 매장 번호판 · 관리자 웹 · 데이터 분석)을 더할 때도 같습니다 — 그 역할이 무엇의 정본인지를 「정본과 올릴 곳」에 한 줄로 적습니다. 역할마다 아래도 함께 고칩니다.

| 생긴 저장소 | 함께 고칠 곳 |
|---|---|
| 앱 · 웹 · 프로그램 | `project.json`의 `apps` · 변경 검토 시작([안내](change-review/README.md) 「시작하기」) |
| 디자인시스템 | `standards/tokens/tokens.json`의 값을 그 저장소로 옮김 · 그 뒤로는 거기서 바꾸고 옮겨 받음 · 옮겨 받을 때마다 `standards/tokens/README.md`의 「옮겨 온 곳」 줄을 고침 |
| 백엔드 | 기획서의 엔지니어링 한도 · API 내용이 남아 있으면 그 저장소로 옮김 |
| QA | 다른 곳에 올려 둔 버그를 옮기고, 앱 대조 · 드리프트 기록에 적은 버그 번호를 새 번호로 맞춤 |
| 리소스 | `project.json`의 `assets_repo` |

## 4. 커밋 · push

이 저장소는 git으로 관리하고 `core/base/rules/git-rules.md`를 따릅니다. 기본 브랜치는 `main`입니다.

### 영역

커밋 제목 `{유형}({영역}): …`의 영역입니다.

| 영역 | 무엇 |
|---|---|
| `repo` | 저장소 설정(`project.json` 포함) · 이 파일 같은 저장소 규칙 · 중앙 규칙 받기 · 이력 · 할 일 파일만 고치는 커밋 |
| `brief` | 기획 자료 — `brief/` · `roadmap/` · `rules/` · `templates/` · `standards/` · `change-review/` · `screen-bundles/` · `assets/` |
| `tools` | 도구 — `scripts/` · `.claude/skills/` |

### 커밋 전 확인

| 바뀐 것 | 확인 |
|---|---|
| `brief/` · `roadmap/` · `standards/` · `change-review/` · `screen-bundles/` · `rules/`와 루트의 안내 문서 | `python3 scripts/build.py`(생성물을 다시 만들고 검사) |
| `scripts/screens/` · `scripts/hub/` · `standards/tokens/` | `python3 scripts/hub/test_hub.py` |
| 그 밖의 `scripts/` | 고친 도구를 한 번 돌려 봄 · `python3 scripts/build.py --check` |
| 모든 커밋 | `python3 scripts/receive.py --local`이 「손댄 공용 파일 없음」 — 있으면 정본에 보낼 것(`--send`)인지 되돌릴 것인지 정함 |

### 합치다 충돌했을 때

| 충돌한 파일 | 하는 일 |
|---|---|
| 생성물 — `brief/00_overview.md` · `roadmap/planning/README.md` · `roadmap/ready/README.md` · `roadmap/ready/index.json` · `roadmap/temp-items.md` | 손으로 합치지 않음 — 나머지 충돌을 먼저 고치고, 이 파일은 어느 쪽이든 고른 뒤 `python3 scripts/build.py`로 다시 만듦 |
| `change-log.md` · 문서 끝 「개정 이력」 | 두 쪽의 줄을 모두 남기고 날짜순으로 둠 |
| `change-review/pending.md` | 두 쪽의 카드와 「처리 기록」을 모두 남김 — 한쪽에서 「처리 기록」으로 옮긴 카드는 다른 쪽에 남아 있어도 지움 · 「목록」 표를 남은 카드에 맞춤 |
| 같은 번호가 다른 뜻으로 두 번 생김 — 정책 ID · `DRIFT-NNN` · `CHG-NNN` · 화면의 `T1` | `main`에 먼저 들어간 쪽이 번호를 지키고, 나중 쪽이 다음 번호를 새로 받음 — 그 번호를 가리키던 곳도 함께 고침 |
| 그 밖의 문서 | 두 쪽이 정한 것을 견줘 하나로 고침 — 정책이 서로 다르면 짐작으로 고르지 않고 결정권자에게 물음 |

충돌 표시(`<<<<<<<` · `=======` · `>>>>>>>`)가 남아 있으면 `python3 scripts/build.py`가 알립니다.

## 5. 기록 남기기

- 형식은 `core/base/rules/change-log-writing.md` · `core/base/rules/remaining-work.md`를 따릅니다.
- **문서 개정 이력:** 문서(md)를 고치면 그 문서 **끝**의 「개정 이력」 접는 상자 목록 맨 위에 `- YYYY-MM-DD: …` 한 줄을 더합니다. 상자가 없는 문서는 끝에 새로 만듭니다. change-log · remaining-work · 생성물에는 두지 않습니다. `` ` `` 밖의 `<` · `>`는 `&lt;` · `&gt;`로 씁니다.

  ```markdown
  <details>
  <summary>개정 이력</summary>

  - YYYY-MM-DD: 가장 새 변경
  - YYYY-MM-DD: 그 전 변경

  </details>
  ```

- **파일 CHANGELOG 주석:** 코드 파일에는 쓰지 않습니다. 이력은 change-log와 커밋이 맡습니다.
- **변경 검토:** 구현 커밋에서 기획 정책과 다르게 구현된 것으로 보이는 부분은 [`change-review/pending.md`](change-review/pending.md)에 카드로 모으고, 방향은 결정권자가 정합니다([안내](change-review/README.md)).
- **어긋남 결정을 남기는 자리:** 구현과 정책이 어긋난 것은 [스펙 드리프트 기록](roadmap/spec-drift-log.md)에, 그 결정은 change-log에 남깁니다.

## 6. 문체

- 규칙 · 안내 문서(README · 이 파일 · `rules/`)는 합쇼체(「~합니다」)로 씁니다.
- 기능 기획서는 `rules/brief-writing.md` 「문체와 옮길 때 지킬 것」을 따릅니다(「~하면 ~됩니다 · ~할 수 있습니다」).
- change-log · remaining-work 항목은 짧은 명사형으로 쓰고, 이어지는 내용은 「 · 」로 잇습니다.
