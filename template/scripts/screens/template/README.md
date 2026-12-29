# 빈 제출 묶음

`new_screen.py`가 이 폴더의 JSON 파일을 `screen-bundles/{화면 ID}/`로 복사하고 `states/` 폴더를 만듭니다.
이 README는 복사하지 않습니다.

## meta.json

| 항목 | 뜻 |
|---|---|
| `id` | 화면 ID — 폴더 이름과 같아야 합니다 |
| `name` | 화면 이름 — 기획서 「화면 및 UI 정의」의 이름 그대로 |
| `status` | `draft` · `review` · `final` |
| `brief.file` | 기획서 파일 이름(예: `01_notice.md`) |
| `brief.section` | 기획서 안의 제목(선택) — 검사가 그 제목이 있는지 확인합니다 |
| `brief.commit` | 확정할 때의 기획서 커밋 — `set_status.py`가 채웁니다 |
| `brief.follows` | 확정할 때 기획서가 따르던 다른 문서의 정책(시스템 문서 등)과 그 글의 표시 — `set_status.py`가 채우고, 그 정책이 바뀌면 검사가 알립니다 |
| `tool` | `scripts/hub/config.json`의 `tools` 중 하나 |
| `owner` | 담당자 |
| `devices` | `project.json`의 `devices` ID 목록. 비우면 전체 기기 |
| `updated` | 마지막 상태 변경 날짜 — `set_status.py`가 채웁니다 |

## spec.json

```json
{
  "tokens": ["color.text-primary", "font.body"],
  "elements": [
    {"name": "확인 버튼", "x": 16, "y": 780, "width": 370, "height": 52,
     "tokens": ["color.button-primary", "radius.button"], "note": ""}
  ],
  "notes": ""
}
```

- 위치와 크기는 `project.json`의 기기 크기와 같은 단위(앱은 pt(dp) · 웹과 PC 프로그램은 px)이며, 화면 왼쪽 위가 기준입니다.
- 기기가 둘 이상인 화면의 치수는 `meta.json`의 `devices`에 처음 적은 기기의 것입니다(비웠으면 `project.json`의 첫 기기). 다른 기기에서 치수가 다르면 같은 요소를 한 줄 더 적고 `"device": "tablet"`처럼 기기 ID를 붙입니다.
- 요소 이름은 기획서의 UI 이름을 씁니다.
- 위 예시 값은 형식 설명용입니다.

`spec.json`의 `resources`에는 이 화면이 쓰는 리소스 이름을 적습니다(리소스 저장소의 리소스 표에 있는 이름).

```json
{"tokens": [], "resources": ["notice-empty-image"], "elements": [], "notes": ""}
```

## temp.json

정책이나 리소스가 정해지지 않아 목업으로 채운 것입니다. `temp.py add`로 적고 `done`으로 지웁니다.

```json
{
  "items": [
    {"id": "T1", "kind": "data", "what": "읽지 않은 공지 표시", "where": "설정 화면",
     "reason": "알릴지 정해지지 않음",
     "waits_on": {"brief": "01_notice.md", "policy": "NTC-P03"}, "added": "YYYY-MM-DD"}
  ]
}
```

| 항목 | 뜻 |
|---|---|
| `id` | `T1` · `T2` … — HTML 시안의 `data-temp="T1"`과 같은 번호 |
| `kind` | `text` 문구 · `data` 데이터 · `image` 그림 · `value` 값 |
| `what` · `where` · `reason` | 무엇을 · 어느 자리에 · 왜 임시로 채웠나 |
| `waits_on.policy` · `waits_on.brief` | 기다리는 기획서 정책 ID와 그 기획서 파일(생략하면 화면에 연결된 기획서) |
| `waits_on.resource` | 기다리는 리소스 이름 |

임시 항목이 남은 화면은 확정할 수 없습니다. 위 예시 값은 형식 설명용입니다.

## source.json

```json
{
  "files": [
    {"kind": "photoshop", "location": "공유 드라이브/{프로젝트}/notice.psd", "sha256": "", "note": ""}
  ]
}
```

`kind`는 `scripts/hub/config.json`의 `tools` 중 하나입니다. 원본 파일은 저장소에 넣지 않습니다.
