# 화면 제출 묶음 · 임시 항목 도구

기획자 · UI 디자이너 · 개발자가 같은 화면을 보도록 화면 모양을 「제출 묶음」으로 모으고, 정해지지 않은 곳은
임시 항목으로 적는 도구입니다. 동작과 조건의 정본은 [기획서](../../brief/README.md)이고, 제출 묶음은 그 모양만 담습니다.

- 제출 묶음 자리: `screen-bundles/` — 첫 화면을 만들 때 생깁니다
- 열람 사이트: `screen-site/` — 생성물이며 git에 넣지 않습니다
- 임시 항목 모음: `roadmap/temp-items.md` — 생성물(`python3 scripts/build.py`가 함께 만듭니다)
- 토큰: [standards/tokens/](../../standards/tokens/README.md)
- 공통 도구 · 설정: [scripts/hub/](../hub/README.md)

## 제출 묶음

```text
screen-bundles/{화면 ID}/
  meta.json      화면 이름 · 상태 · 기획서 링크 · 작업 도구 · 담당자 · 기기
  states/        상태별 화면 이미지(PNG · JPG · WebP) — 예: default.png · error.png
  live/          HTML 시안이 있을 때만(index.html) — 사이트에서 실제로 열립니다
  spec.json      개발자가 보는 값 — 사용한 토큰 · 쓰는 리소스 · 요소별 위치와 크기
  source.json    원본 파일 위치와 해시 — PSD · 피그마 링크 · Claude Design 프로젝트
  temp.json      임시 항목 — 정책이나 리소스가 정해지지 않아 목업으로 채운 것
```

- **파일마다 적는 칸과 모양**은 [빈 제출 묶음 안내](template/README.md)에 예시와 함께 있습니다.
- **화면 ID**는 폴더 이름입니다. 영문 · 숫자 · 하이픈으로 씁니다(예: `home`, `notice-list`).
- **화면 이름**(`meta.json`의 `name`)은 기획서 「화면 및 UI 정의」(`brief/00-1_screen-ui.md`)의 이름을 그대로 씁니다.
- **원본 파일**은 저장소에 넣지 않습니다. PSD는 공유 드라이브에 두고 `source.json`에 위치와 해시만 적습니다.
- 이미지 이름이 `default`인 것이 대표 이미지가 됩니다. 없으면 이름순 첫 이미지입니다.
- **그림 크기**는 `project.json`의 `devices`에 적은 기기와 가로세로 비율을 맞춥니다. 두 배 · 세 배로 뽑거나 아래로 길게 이어 붙인 그림은 그대로 됩니다. 기기보다 옆으로 넓은 그림은 다른 기기의 그림일 수 있어 검사가 알립니다(PNG · JPG).
- **기기가 둘 이상인 화면**은 `new_screen.py`에 `--device`를 기기마다 쓰고, 그림 이름 끝에 `@{기기 ID}`를 붙여 기기마다 넣습니다(예: `default@phone.png` · `default@desktop.png`). 기기 ID는 `project.json`의 `devices`에 적은 것입니다. 기기마다 그림이 있어야 확정할 수 있고, 처음 적은 기기의 `default`가 대표 이미지가 됩니다.
- `meta.json`의 `devices`를 비우면 **전체 기기**에서 쓰는 화면으로 봅니다. 일부 기기에서만 쓰는 화면은 그 기기만 적습니다.

### 기기를 나중에 더할 때

1. `project.json`의 `devices`에 새 기기를 한 줄 더합니다.
2. 이미 있는 화면마다 새 기기에서도 쓰는지 정합니다.
   - 쓰지 않으면 `meta.json`의 `devices`에 쓰는 기기만 적습니다(예: `["phone"]`). 그림은 그대로 둡니다.
   - 쓰면 있던 그림의 이름에 원래 기기를 붙이고(`default.png` → `default@phone.png`) 새 기기의 그림을 넣습니다.
3. `python3 scripts/screens/check_screens.py`로 빠진 화면이 없는지 봅니다. 기기를 정하지 않은 화면은 전체 기기로 보므로, 검토 화면은 경고로 확정 화면은 오류로 나옵니다.
4. 새 기기의 그림을 넣은 확정 화면은 기획서와 다시 대조하고 `set_status.py {화면 ID} final`을 한 번 더 실행합니다.

### 화면 상태

| 상태 | 뜻 | 갖춰야 하는 것 |
|---|---|---|
| `draft` 작업 중 | 디자이너가 만드는 중 | 화면 ID · 이름 |
| `review` 검토 | 기획자 대조를 기다림 | + 기획서 파일 · 화면 이미지 1장 이상(기기가 둘 이상이면 기기마다) · 작업 도구 |
| `final` 확정 | 개발 기준 | + 기획서 커밋(git 저장소일 때만 확정할 수 있음) · `spec.json`의 요소 1개 이상 · 담당자 · **임시 항목 없음** |

확정한 뒤 기획서가 바뀌면 검사가 「기획서 바뀜 · 재확인 필요」를 표시합니다. 고치고 아직 커밋하지 않았을 때도 「커밋하지 않은 수정이 있음」으로 알립니다. 기획서의 정책 표가 가리키는 다른 문서의 정책(예: 상태 칸의 `HLD-P01을 따름`)이 바뀌었을 때는 「기획서가 따르는 정책이 바뀜」으로 알립니다. 화면을 바뀐 기획서와 다시 대조하고, 맞으면 `set_status.py {화면 ID} final`을 한 번 더 실행하여 새 기획서 커밋으로 고정합니다.

## 정해지지 않은 것이 있을 때 — 임시 항목

정책이나 리소스가 정해지기를 기다리느라 디자인이 멈추지 않도록, 빈 곳은 목업으로 채우고 **임시**라고 적어 둡니다.

| 순서 | 하는 일 | 명령 |
|---|---|---|
| 1 | 이미 있는 리소스는 리소스 저장소(`project.json`의 `assets_repo`)의 리소스 표에서 찾아 `spec.json`의 `resources`에 이름을 적습니다 | — |
| 2 | 없는 것은 목업으로 채우고 임시 항목으로 적습니다. 기다리는 기획서 정책 ID나 리소스 이름을 함께 적습니다 | `temp.py add` · 그림은 `temp.py placeholder` |
| 3 | HTML 시안에서는 그 자리에 `data-temp="T1"`을 붙입니다. 사이트에서 점선 테두리와 「임시」 꼬리표로 보입니다 | — |
| 4 | 가능한 부분은 디자인을 진행합니다. 임시 항목이 남은 화면은 검토까지만 갈 수 있고 확정은 막힙니다 | `set_status.py` |
| 5 | 기획서에서 그 정책이 「확정」이 되거나 리소스가 표에 생기면 「작업 필요」로 올라옵니다. 바라볼 리소스 저장소가 없는 프로젝트에서는 리소스가 생겼는지 도구가 알 수 없으므로 사람이 봅니다 | `python3 scripts/build.py` → `roadmap/temp-items.md` |
| 6 | 실제 값으로 바꾸고 임시 항목을 지웁니다 | `temp.py done` |

정책이 「개발 위임」 · 「운영 위임」이면 값이 정해질 때까지 「기다리는 중」으로 남습니다. 임시 값은 개발 기준이 아닙니다. 시스템 문서의 정책을 기다리면 `--brief standards/이름.md`를 함께 씁니다. 기다리는 정책 ID가 기획서에 없으면 먼저 기획서(`brief/`)에 미결 항목으로 올립니다.

## 하는 일별 순서

**디자이너 — 화면 올리기**

1. `python3 scripts/screens/new_screen.py {화면 ID} --name "화면 이름" --brief 01_notice.md --tool photoshop`
2. `states/`에 화면 이미지를, 필요하면 `live/`에 HTML 시안을 넣습니다.
3. `spec.json`에 사용한 토큰과 요소 위치 · 크기를, `source.json`에 원본 위치를 적습니다.
4. `python3 scripts/screens/set_status.py {화면 ID} review`로 검토를 요청합니다.

**기획자 — 확정하기**

1. 화면을 기획서와 대조합니다.
2. `python3 scripts/screens/set_status.py {화면 ID} final` — 지금 기획서 커밋이 자동으로 기록됩니다.
3. 확정 기록을 `change-log.md`에 남깁니다.

**개발자 — 보기**

`python3 scripts/screens/build_screen_site.py`로 만든 `screen-site/index.html`을 엽니다. 배포 사이트가 생기면 그 주소를 씁니다.
같은 명령이 `screen-site/tokens.css`(토큰 CSS 변수)도 만들어서, HTML 시안은 이 변수를 쓸 수 있습니다. `live/index.html`에서 `<link rel="stylesheet" href="../../../tokens.css">`로 부릅니다. 이 경로는 열람 사이트에서만 맞으므로, 시안은 사이트를 만든 뒤 사이트에서 봅니다.

## 명령

저장소 맨 위에서 실행합니다. Python 3.9 이상, 표준 라이브러리만 씁니다.

```text
python3 scripts/screens/new_screen.py {화면 ID} --name "이름" [--brief 파일] [--section 제목] [--tool 도구] [--owner 담당] [--device 기기 ID …]
python3 scripts/screens/set_status.py {화면 ID} draft|review|final
python3 scripts/screens/check_screens.py
python3 scripts/screens/build_screen_site.py
python3 scripts/screens/temp.py add {화면 ID} --kind text|data|image|value --what "무엇" --reason "이유" [--policy 정책ID [--brief 파일]] [--resource 이름]
python3 scripts/screens/temp.py done {화면 ID} {T번호}
python3 scripts/screens/temp.py placeholder {화면 ID} --size 402x874 [--label 이름] [--out live/temp-이름.svg]
python3 scripts/screens/temp.py report [--check]
```

<details>
<summary>개정 이력</summary>

- 틀에서 시작함

</details>
