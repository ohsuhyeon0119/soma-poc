import logging
import re

import summary_store
from llm_indexer import extract_cypher
from neo4j_client import Neo4jClient

logger = logging.getLogger("lorekeeper.pipeline")

_NODE_PATTERN = re.compile(r"(\(\s*\w*\s*:\s*[A-Za-z_]\w*\s*)\{")


def inject_session_id(cypher: str, session_id: str) -> str:
    """생성된 Cypher의 모든 노드 패턴 (변수:Label {...})에 session_id를 강제로 주입한다.

    관계 패턴 [:REL {...}]은 대괄호라 이 정규식에 매칭되지 않아 그대로 둔다.
    LLM이 session_id를 몰라도 되게 해서, 프롬프트 지시 누락에 좌우되지 않고
    세션 간 데이터 오염을 코드 레벨에서 확실히 막는다.
    """
    count = 0

    def _replace(match: re.Match) -> str:
        nonlocal count
        count += 1
        return f'{match.group(1)}{{session_id: "{session_id}", '

    result = _NODE_PATTERN.sub(_replace, cypher)
    if count == 0:
        logger.warning("session_id 주입 대상 노드 패턴을 찾지 못함 - LLM 출력 형식이 바뀌었을 수 있음")
    return result


def index_texts(
    chunks: list[str],
    session_id: str,
    reset: bool = False,
    on_progress=None,
    on_chunk_done=None,
) -> list[dict]:
    """텍스트 청크(화 단위) 목록을 순서대로 특정 세션의 Neo4j 그래프에 인덱싱한다.

    on_progress(i, total, message)가 주어지면 진행 상황마다 호출한다.
    on_chunk_done(result)이 주어지면 화 하나가 끝날 때마다 즉시 호출한다
    (중간에 실패/중단돼도 이미 끝난 화까지는 호출자가 기록을 남길 수 있도록).
    """
    db = Neo4jClient()
    results = []
    if reset:
        logger.info("세션 %s DB 초기화 중...", session_id)
        db.reset(session_id=session_id)
        summary_store.reset_summary(session_id)

    last_event_name = db.find_last_event(session_id)

    try:
        total = len(chunks)
        for i, chunk in enumerate(chunks, start=1):
            graph_dump = db.dump_graph_text(session_id)
            rolling_summary = summary_store.load_summary(session_id)

            logger.info(
                "[%d/%d] 화 처리 시작 (%d자, 그래프 덤프 %d자, 이전 사건: %s)",
                i, total, len(chunk), len(graph_dump), last_event_name,
            )
            if on_progress:
                on_progress(i, total, f"이전 사건: {last_event_name}")

            result = extract_cypher(chunk, last_event_name, graph_dump, rolling_summary)
            cypher = inject_session_id(result["cypher"], session_id)
            last_event_name = result.get("last_event_name", last_event_name)
            chapter_summary = result.get("chapter_summary", "")

            n = db.run_cypher_script(cypher)
            summary_store.append_summary(session_id, chapter_summary)
            result_record = {"index": i, "statements": n, "last_event_name": last_event_name}
            results.append(result_record)

            if on_chunk_done:
                on_chunk_done(result_record)

            logger.info("[%d/%d] 완료: %d개 Cypher 문 실행, 마지막 사건: %s", i, total, n, last_event_name)
            if on_progress:
                on_progress(i, total, f"{n}개 문 실행 완료, 마지막 사건: {last_event_name}")
    except Exception:
        logger.exception("인덱싱 중 오류 발생 (처리된 화: %d/%d)", len(results), len(chunks))
        raise
    finally:
        db.close()

    return results
