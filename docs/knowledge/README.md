# docs/knowledge 관리 방식

| 파일 | 원본(소유) | 비고 |
|---|---|---|
| breeding-plan.md, support-cards.md, mechanics.md, skills.md, events.json, input-notes.md | 클라우드 레포 `feat/scaffold` | 수정은 클라우드에서만 하고 PC는 `git pull`로 받는다. PC에서 직접 고치지 않는다(어긋남 방지). |
| run-log.md | PC 레포 (`pc-local` 브랜치) | 게임 운영 팀장이 PC에서 계속 추기. 클라우드로 덮어쓰지 않는다. |

## 동기화 절차
- 클라우드 -> PC: 클라우드에서 커밋 후 `feat/scaffold`에 push, PC에서 `git fetch origin; git merge --ff-only origin/feat/scaffold`(또는 pull). 
- PC 전용 변경(run-log.md, 도구 실험): `pc-local` 브랜치에 커밋/push. `feat/scaffold`에는 충돌 위험이 있어 직접 push하지 않는다. 클라우드 쪽이 필요할 때 `git merge origin/pc-local`로 가져간다.
- 스크린샷(shots/)은 사적 화면이 있을 수 있어 절대 커밋하지 않는다(.gitignore).
