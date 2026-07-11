# 판타지 웹소설 코퍼스 (《변경의 유산》) 집필 계획

> **For agentic workers:** 이 계획은 창작 콘텐츠(소설) 생성 계획으로, 코드/테스트 기반 표준 템플릿 대신 "집필 → 지식베이스 갱신 → 검증 → 커밋" 사이클로 각 태스크를 구성한다. superpowers:executing-plans 방식으로 순차 실행한다(단일 스레드가 전체 서사 일관성을 유지해야 하므로 subagent-driven-development는 사용하지 않는다).

**Goal:** LLM이 사전 학습하지 않은 50화(편당 약 5,000자, 총 약 25만 자) 분량의 원작 판타지 웹소설과, 화별로 함께 성장하는 지식베이스(md)를 `poc/story/`에 완성한다.

**Architecture:** 5부(Arc) × 10화 구조. Arc 시작 전 outline.md에 해당 Arc의 화별 요약을 확정하고, 화를 집필할 때마다 knowledge/characters.md, knowledge/world.md, knowledge/timeline.md에 새로 등장/변경된 사실을 반영한다. Arc 단위(10화)로 커밋한다.

**Tech Stack:** 순수 마크다운/텍스트 파일. 코드 없음.

## Global Constraints

- 산출물은 전부 `poc/story/` 아래에 저장한다 (design spec 확정 사항).
- 각 화 본문은 한국어 기준 약 5,000자 분량.
- 단일 타임라인(회귀/빙의 없음), 회상 화는 자연스럽게 포함 가능.
- 의도적 설정 충돌·레트콘은 심지 않는다 (일관된 베이스라인 코퍼스).
- 지식베이스 형식은 LoreKeeper KG 스키마를 참고하지 않고 자유롭게 설계한다 (design spec 확정 사항).
- 스토리·인물·세계관은 완전히 새로 창작한다.

---

## 세계관 시드 (Task 0에서 knowledge/world.md, characters.md에 그대로 반영)

**대륙/국가**: 벨리언 대륙, 아스카나 왕국(왕도 실바르), 이웃국 로텐그라드 왕국.
**고대 문명**: 이슈나 제국 (멸망), 유산은 "각인"으로 신체에 새겨지는 유물 파편. 완전체는 "이슈나의 심장". 이슈나를 멸망시킨 봉인된 존재는 "재의 군주".

**주요 인물(초기 세팅)**:
- 테오 발켄 (주인공, 22세, 그리무어 변경 마을 용병 정찰대원)
- 로사 하빈 (테오의 소꿉친구, 그리무어 대장장이의 딸, 궁수)
- 간 촌장 (그리무어 촌장)
- 미카엘 테런 (테오의 스승, 은퇴 용병 — 주로 회상에 등장)
- 레이너드 폰 아스틸 (아스카나 왕실 기사단장)
- 셀비아 다우드 (기사단 소속 기사, 테오와 얽히는 인물)
- 볼칸 (비밀 결사 '재의 손'의 지도자, "재의 사도")
- 카르멜 1왕자, 이자벨라 2왕녀 (왕위 계승 다툼 당사자)
- 핀 (동료가 될 마법사), 다렌 (동료가 될 용병검사 — 3부 배신자 후보)
- 사샤 (로텐그라드 왕국 첩보원)

**장소**: 그리무어 마을(북부 변경), 잠든 왕의 무덤(이슈나 유적 던전, 그리무어 인근), 왕도 실바르, 아스틸 궁, 로텐그라드 왕국, 이슈나 제국 유적 여러 곳(4부).

---

### Task 0: 스토리 스캐폴딩 + 아웃라인 + 지식베이스 시드

**Files:**
- Create: `story/outline.md`
- Create: `story/knowledge/characters.md`
- Create: `story/knowledge/world.md`
- Create: `story/knowledge/timeline.md`
- Create: `story/episodes/` (디렉터리, 1화부터 파일 생성)

**Interfaces:**
- Produces: 이후 모든 Task가 참조하는 인물명·지명·용어의 확정 표기, 5부×10화 화별 1~2문장 요약

- [ ] **Step 1:** `story/knowledge/world.md` 작성 — 대륙/국가/세력/마법체계/역사(이슈나 제국, 재의 군주)를 위 세계관 시드 기준으로 상세 서술
- [ ] **Step 2:** `story/knowledge/characters.md` 작성 — 위 주요 인물 각각에 대해 이름/나이/소속/외형/성격/능력/현재 상태(1화 시작 시점 기준)를 항목화
- [ ] **Step 3:** `story/outline.md` 작성 — 5부 구조표 + 50화 각각 1~2문장 요약(화별 사건, 회상 화 표시)
- [ ] **Step 4:** `story/knowledge/timeline.md` 초기화 — "1화 시작 이전" 배경 사건(이슈나 제국 멸망 시점 등)만 우선 기록, 이후 화별로 追加
- [ ] **Step 5:** 커밋 (`git add story/outline.md story/knowledge && git commit`)

### Task 1: 1부 "변경" (1~10화) 집필

**Files:**
- Create: `story/episodes/ep01.md` ~ `story/episodes/ep10.md`
- Modify: `story/knowledge/characters.md`, `story/knowledge/world.md`, `story/knowledge/timeline.md`

**Interfaces:**
- Consumes: Task 0의 outline.md 1부 요약, characters.md/world.md 초기 세팅
- Produces: 1부 종료 시점 테오의 상태(유물 각인 획득, 마을 이탈), 왕도로 향하는 여정 시작 — Task 2가 이어받을 시점

- [ ] **Step 1:** outline.md의 1~10화 요약을 참조해 `ep01.md`부터 순서대로 각 화(약 5,000자) 집필. 화 끝날 때마다 해당 화의 신규/변경 사실을 characters.md/world.md/timeline.md에 반영
- [ ] **Step 2:** 10화 집필 완료 후, 1부 전체를 관통해 인물 상태·시간 순서 모순이 없는지 자체 검토(테오의 능력 습득 시점, 등장 인물 등퇴장 일관성)
- [ ] **Step 3:** 커밋 (`git add story/episodes/ep0*.md story/episodes/ep10.md story/knowledge && git commit -m "1부 변경 (1~10화)"`)

### Task 2: 2부 "왕도" (11~20화) 집필

**Files:**
- Create: `story/episodes/ep11.md` ~ `story/episodes/ep20.md`
- Modify: `story/knowledge/*.md`

**Interfaces:**
- Consumes: Task 1 종료 시점 상태(테오 왕도 도착 전/도착), characters.md 최신본
- Produces: 왕위 계승 다툼 구도 확정, 재의 손 실체 첫 단서 — Task 3가 이어받을 시점

- [ ] **Step 1:** outline.md 11~20화 요약 기반 집필 + 화별 지식베이스 갱신
- [ ] **Step 2:** 2부 일관성 자체 검토
- [ ] **Step 3:** 커밋

### Task 3: 3부 "추적" (21~30화) 집필

**Files:**
- Create: `story/episodes/ep21.md` ~ `story/episodes/ep30.md`
- Modify: `story/knowledge/*.md`

**Interfaces:**
- Consumes: Task 2 종료 시점 상태(동료 파티 결성 여부, 재의 손과의 접촉 정도)
- Produces: 동료 배신 사건 확정, 재의 손의 목적(봉인 해제) 노출 — Task 4가 이어받을 시점

- [ ] **Step 1:** outline.md 21~30화 요약 기반 집필 + 화별 지식베이스 갱신
- [ ] **Step 2:** 3부 일관성 자체 검토(배신 사건의 복선이 1~2부와 모순 없는지)
- [ ] **Step 3:** 커밋

### Task 4: 4부 "봉인" (31~40화) 집필

**Files:**
- Create: `story/episodes/ep31.md` ~ `story/episodes/ep40.md`
- Modify: `story/knowledge/*.md`

**Interfaces:**
- Consumes: Task 3 종료 시점 상태(재의 군주 정체 단서, 대륙 정세)
- Produces: 재의 군주 정체 확정, 대규모 전투 결과 — Task 5가 이어받을 시점

- [ ] **Step 1:** outline.md 31~40화 요약 기반 집필 + 화별 지식베이스 갱신
- [ ] **Step 2:** 4부 일관성 자체 검토
- [ ] **Step 3:** 커밋

### Task 5: 5부 "결전" (41~50화) 집필 + 최종 검증

**Files:**
- Create: `story/episodes/ep41.md` ~ `story/episodes/ep50.md`
- Modify: `story/knowledge/*.md`

**Interfaces:**
- Consumes: Task 4 종료 시점 상태(최종 전투 직전 구도)
- Produces: 완결

- [ ] **Step 1:** outline.md 41~50화 요약 기반 집필 + 화별 지식베이스 갱신
- [ ] **Step 2:** 전체 50화에 걸친 최종 일관성 검토 — characters.md/timeline.md와 실제 본문 대조 샘플 체크(최소 5개 지점)
- [ ] **Step 3:** 각 화 글자 수 확인(대략 5,000자 내외인지) 및 총량 확인
- [ ] **Step 4:** 커밋 (`git commit -m "5부 결전 (41~50화) — 완결"`)

---

## Self-Review 메모

- **스펙 커버리지**: design spec의 프리미스/세계관/구조/지식베이스 설계/서술 원칙 모두 Task 0~5에 반영됨.
- **Placeholder 없음**: 각 Task의 화별 상세 사건은 outline.md 작성 시점(Task 0)에 구체화되며, 그 전까지는 세계관 시드 수준의 요약만 존재 — 이는 창작 콘텐츠 특성상 불가피하며 코드 플랜의 "TBD" placeholder와는 다르다(코드처럼 사전에 정확한 함수 시그니처를 정할 수 없고, 서사는 진행하며 구체화하는 것이 정상 작법).
- **타입/명칭 일관성**: 인물/지명/용어 명칭은 Task 0에서 확정 후 전 Task에서 동일하게 사용.
