import json
import logging
import time

from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_REASONING_EFFORT

logger = logging.getLogger("lorekeeper.llm_indexer")

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


SYSTEM_PROMPT = """당신은 웹소설 텍스트를 Neo4j 지식그래프용 Cypher 쿼리로 변환하는 인덱서입니다.

# 스키마 규칙

1. Event 노드: 화 안에서 벌어지는 주요 사건을 시간순으로 표현한다.
   - `MERGE (:Event {name: "사건 이름"})`
   - 사건끼리는 반드시 `PRECEDES` 관계로 순서를 연결한다: `(이전 Event)-[:PRECEDES]->(다음 Event)`
   - 이전 화의 마지막 사건 이름이 주어지면, 이번 화의 첫 사건은 그 사건 뒤에 이어지도록 PRECEDES로 연결한다.

2. 엔티티 노드: Character, Location, Item, Organization 중 적절한 라벨을 사용한다.
   - 모든 엔티티는 `name` 속성으로 MERGE하여 중복 노드를 만들지 않는다. (같은 인물은 항상 같은 name 사용)

3. 관계(사실) 엣지: 엔티티 사이의 관계는 상황에 맞는 관계 타입(예: MEMBER_OF, ALLY_OF, HAS_ITEM, LOCATED_AT, KNOWS 등)을 자유롭게 사용하되,
   - 그 관계가 성립하기 시작한 시점을 `since` 속성에 Event의 `name` 문자열로 기록한다.
   - 관계가 끝난 시점이 텍스트에 명시되어 있으면 `until` 속성에 Event의 `name` 문자열로 기록한다. 아직 끝나지 않았다면 `until`을 생략한다.
   - 예: `(a)-[:MEMBER_OF {since: "여명단 창설"}]->(b)`

# 기존 세계관 반영 (매우 중요)

프롬프트에 [기존 그래프 상태]와 [지금까지의 줄거리 요약]이 함께 주어진다. 이를 반드시 참고해서:
   - 이번 화에 등장하는 인물/장소/사물이 다른 호칭(별명, 존칭, 호칭 변화 등)으로 불려도, 기존 그래프에 이미
     동일 인물로 보이는 노드가 있으면 **그래프에 있는 name을 그대로 사용**해 MERGE한다 (새 노드를 만들지 않는다).
   - 기존에 존재하던 관계가 이번 화에서 끝난 것으로 텍스트에 나오면(사망, 결별, 소유권 상실 등),
     새 관계를 만들지 말고 **기존과 동일한 두 노드 + 관계 타입으로 다시 MERGE**해서 그 관계에 `until`만 추가한다.
   - 기존 그래프에 없는 완전히 새로운 인물/사물/장소는 새 노드로 만든다.

# 출력 형식 (매우 중요 - 반드시 지킬 것)

- 각 Cypher 문은 세미콜론(;)으로 구분되어 서로 완전히 독립적인 쿼리로 하나씩 실행된다.
  즉, 어떤 문에서 정의한 변수(a, b 등)는 다음 문에서 절대로 재사용할 수 없다 (빈 노드가 생성되는 원인).
- 따라서 관계(엣지)를 만들 때는 반드시 두 노드의 MERGE와 관계 MERGE를 세미콜론 없이 하나의 문장으로 합쳐서 작성한다.
  올바른 예 (전체가 세미콜론 하나로 끝나는 한 문장):
  `MERGE (a:Character {name: "김독자"}) MERGE (b:Organization {name: "도깨비 협회"}) MERGE (a)-[:MEMBER_OF {since: "여명단 창설"}]->(b);`
  잘못된 예 (변수 a, b가 다음 문에서 사라짐 - 절대 이렇게 쓰지 말 것):
  `MERGE (a:Character {name: "김독자"}); MERGE (b:Organization {name: "도깨비 협회"}); MERGE (a)-[:MEMBER_OF]->(b);`
- Event 체인(PRECEDES)을 만들 때도 동일하게, 이전 Event와 다음 Event의 MERGE를 관계 MERGE와 한 문장으로 합친다:
  `MERGE (e1:Event {name: "이전 사건"}) MERGE (e2:Event {name: "다음 사건"}) MERGE (e1)-[:PRECEDES]->(e2);`
- 노드 하나만 만드는 문(예: 최초 등장 인물 등록)은 단독으로 세미콜론으로 끝내 된다.
- 마크다운 코드블록, 설명, 주석을 절대 포함하지 않는다.
- 결과는 반드시 아래 JSON 형식 하나로만 응답한다 (코드블록 없이):
  {
    "cypher": "MERGE (a:Character {name: \\"...\\"}) MERGE (b:...) MERGE (a)-[:REL]->(b);  MERGE (...);",
    "last_event_name": "이 화의 마지막 Event 이름",
    "chapter_summary": "이 화 내용을 3~5문장으로 요약 (다음 화 인덱싱 시 줄거리 참고용)"
  }
"""


def extract_cypher(
    chapter_text: str,
    previous_last_event: str | None,
    graph_dump: str,
    rolling_summary: str,
) -> dict:
    event_context = (
        f"이전 화의 마지막 사건: \"{previous_last_event}\"\n\n"
        if previous_last_event
        else "이 화는 작품의 첫 화입니다. 이전 사건이 없습니다.\n\n"
    )
    summary_section = rolling_summary.strip() or "(아직 요약 없음 - 첫 화)"

    user_prompt = (
        event_context
        + "[기존 그래프 상태]\n"
        + graph_dump
        + "\n\n[지금까지의 줄거리 요약]\n"
        + summary_section
        + "\n\n다음 텍스트를 스키마 규칙에 따라 Cypher로 변환하세요:\n\n"
        + chapter_text
    )

    logger.info(
        "OpenAI(%s, reasoning_effort=%s) 호출 시작 (입력 %d자, 그래프 덤프 %d자)",
        OPENAI_MODEL, OPENAI_REASONING_EFFORT, len(chapter_text), len(graph_dump),
    )
    start = time.monotonic()
    response = _get_client().chat.completions.create(
        model=OPENAI_MODEL,
        response_format={"type": "json_object"},
        reasoning_effort=OPENAI_REASONING_EFFORT,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    elapsed = time.monotonic() - start
    content = response.choices[0].message.content
    logger.info(
        "OpenAI 응답 수신 (%.1f초, usage=%s)",
        elapsed,
        getattr(response, "usage", None),
    )

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        logger.error("OpenAI 응답이 JSON 형식이 아님: %s", content[:500])
        raise
