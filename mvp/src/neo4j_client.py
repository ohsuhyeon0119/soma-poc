import logging

from neo4j import GraphDatabase

from config import NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER

logger = logging.getLogger("lorekeeper.neo4j_client")


class Neo4jClient:
    def __init__(self):
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        logger.info("Neo4j 연결: %s", NEO4J_URI)

    def close(self):
        self.driver.close()

    def reset(self, session_id: str | None = None):
        """session_id가 주어지면 해당 세션의 노드만, 없으면 DB 전체를 삭제한다."""
        with self.driver.session() as session:
            if session_id:
                summary = session.run(
                    "MATCH (n {session_id: $sid}) DETACH DELETE n", sid=session_id
                ).consume()
            else:
                summary = session.run("MATCH (n) DETACH DELETE n").consume()
        logger.info(
            "DB 초기화 완료 (session_id=%s, 삭제된 노드 %d개)", session_id, summary.counters.nodes_deleted
        )

    def find_last_event(self, session_id: str) -> str | None:
        """해당 세션의 타임라인에서 가장 마지막(다음 사건이 없는) Event 이름을 찾는다."""
        with self.driver.session() as session:
            record = session.run(
                """
                MATCH (e:Event {session_id: $sid})
                WHERE NOT (e)-[:PRECEDES]->(:Event {session_id: $sid})
                RETURN e.name AS name
                ORDER BY e.name
                LIMIT 1
                """,
                sid=session_id,
            ).single()
        return record["name"] if record else None

    def dump_graph_text(self, session_id: str) -> str:
        """해당 세션의 그래프 전체를 LLM 프롬프트에 넣기 좋은 텍스트로 직렬화한다."""
        with self.driver.session() as session:
            node_rows = session.run(
                "MATCH (n {session_id: $sid}) RETURN labels(n)[0] AS label, properties(n) AS props",
                sid=session_id,
            )
            node_lines = []
            for r in node_rows:
                props = {k: v for k, v in r["props"].items() if k != "session_id"}
                node_lines.append(f"- {r['label']}: {props}")

            rel_rows = session.run(
                """
                MATCH (a {session_id: $sid})-[r]->(b {session_id: $sid})
                RETURN a.name AS a_name, type(r) AS rel_type, properties(r) AS rel_props, b.name AS b_name
                """,
                sid=session_id,
            )
            rel_lines = []
            for r in rel_rows:
                props = dict(r["rel_props"])
                props_str = f" {props}" if props else ""
                rel_lines.append(f"- ({r['a_name']})-[{r['rel_type']}{props_str}]->({r['b_name']})")

        if not node_lines:
            return "(아직 이 세션에 인덱싱된 데이터가 없음 - 첫 화)"

        return (
            "[기존 노드]\n" + "\n".join(node_lines) + "\n\n[기존 관계]\n" + "\n".join(rel_lines)
        )

    def run_cypher_script(self, script: str):
        """세미콜론으로 구분된 여러 Cypher 문을 순서대로 실행한다."""
        statements = [s.strip() for s in script.split(";") if s.strip()]
        with self.driver.session() as session:
            for idx, statement in enumerate(statements, start=1):
                try:
                    session.run(statement)
                except Exception:
                    logger.error("Cypher 실행 실패 (문 %d/%d): %s", idx, len(statements), statement)
                    raise
        logger.info("Cypher %d개 문 실행 완료", len(statements))
        return len(statements)
