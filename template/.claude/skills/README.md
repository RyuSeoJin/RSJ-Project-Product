# 저장소 스킬

Claude Code가 이 저장소에서 쓰는 스킬입니다. 스킬 폴더 안의 파일은 받은 그대로 두고 고치지 않습니다.

| 스킬 | 가져온 곳 | 커밋 | 받은 날 | 라이선스 |
|---|---|---|---|---|
| `better-accessibility` · `better-colors` · `better-interface` · `better-layout` · `better-motion` · `better-typography` · `better-ui` · `better-writing` | [jakubkrehel/skills](https://github.com/jakubkrehel/skills) `skills/` | 185cb53a3035d48212cb9b553770400c89e249f3 | 2026-12-09 | MIT — [LICENSE-jakubkrehel-skills](LICENSE-jakubkrehel-skills) |

- **왜:** 화면 시안을 만들거나 검토할 때 씁니다.
- **받지 않은 스킬:** `better-interface`가 변경 검토를 넘기는 `interface-review`는 받지 않았습니다. 브랜치나 커밋의 화면 변경을 검토할 때는 바뀐 화면 이름을 정하여 `better-interface`로 그 화면을 검토합니다.
- **받은 방법:** `npx skills add`를 실행하지 않고 저장소를 받아 내용을 읽은 뒤 `skills/better-*` 폴더만 복사함(마크다운 · `agents/openai.yaml`뿐 · 실행 파일 없음).
- **새 판으로 바꿀 때:** 같은 방법으로 받아 폴더를 통째로 바꾸고 이 표의 커밋 · 받은 날을 고칩니다.
