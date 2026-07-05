import logging
from urllib.parse import quote

from flask import Flask, abort, redirect, render_template, request, url_for

import db
from logging_config import setup_logging
from pipeline import index_texts

setup_logging()
logger = logging.getLogger("lorekeeper.webapp")

app = Flask(__name__)
db.init_db()

NEO4J_BROWSER_URL = "http://localhost:7474"

PRESET_QUERY_TEMPLATES = [
    {
        "label": "전체 그래프 보기",
        "description": "모든 노드와 관계를 한눈에",
        "cypher": (
            'MATCH (n {{session_id: "{sid}"}})-[r]->(m {{session_id: "{sid}"}}) '
            "RETURN n, r, m LIMIT 150"
        ),
    },
    {
        "label": "인물 간 관계만 보기",
        "description": "Character-Character 관계만 필터링",
        "cypher": (
            'MATCH (a:Character {{session_id: "{sid}"}})-[r]-(b:Character {{session_id: "{sid}"}}) '
            "RETURN a, r, b LIMIT 100"
        ),
    },
    {
        "label": "사건 타임라인 보기",
        "description": "Event가 PRECEDES로 이어진 시간 순서",
        "cypher": (
            'MATCH path = (e1:Event {{session_id: "{sid}"}})-[:PRECEDES*]->(e2:Event {{session_id: "{sid}"}}) '
            "WHERE NOT ()-[:PRECEDES]->(e1) AND NOT (e2)-[:PRECEDES]->() "
            "RETURN path"
        ),
    },
    {
        "label": "유효 구간(since/until) 있는 관계 보기",
        "description": "시간에 따라 성립/종료된 관계만",
        "cypher": (
            'MATCH (a {{session_id: "{sid}"}})-[r]->(b {{session_id: "{sid}"}}) '
            "WHERE r.since IS NOT NULL RETURN a, r, b LIMIT 100"
        ),
    },
    {
        "label": "라벨별 노드 개수",
        "description": "인덱싱이 스키마대로 잘 됐는지 확인",
        "cypher": (
            'MATCH (n {{session_id: "{sid}"}}) '
            "RETURN labels(n)[0] AS label, count(*) AS count ORDER BY count DESC"
        ),
    },
]


def preset_query_links(session_id: str):
    links = []
    for q in PRESET_QUERY_TEMPLATES:
        cypher = q["cypher"].format(sid=session_id)
        url = f"{NEO4J_BROWSER_URL}/browser/?cmd=edit&arg={quote(cypher)}"
        links.append({"label": q["label"], "description": q["description"], "url": url})
    return links


def _get_session_or_404(session_id: str) -> dict:
    session = db.get_session(session_id)
    if session is None:
        abort(404)
    return session


@app.get("/")
def sessions_list():
    return render_template("sessions_list.html", sessions=db.list_sessions())


@app.post("/sessions")
def create_session():
    name = request.form.get("name", "").strip()
    if not name:
        abort(400, "세션 이름을 입력하세요")
    session_id = db.create_session(name)
    logger.info("새 세션 생성: %s (%s)", name, session_id)
    return redirect(url_for("session_detail", session_id=session_id))


@app.get("/sessions/<session_id>")
def session_detail(session_id):
    session = _get_session_or_404(session_id)
    return render_template(
        "session_detail.html",
        session=session,
        episodes=db.list_episodes(session_id),
        presets=preset_query_links(session_id),
        neo4j_browser_url=NEO4J_BROWSER_URL,
    )


@app.post("/sessions/<session_id>/index")
def session_index(session_id):
    session = _get_session_or_404(session_id)
    files = request.files.getlist("episodes")
    reset = request.form.get("reset") == "on"

    filenames = [f.filename for f in files]
    logger.info(
        "[%s] 업로드 요청 수신: %d개 파일 %s (reset=%s)", session_id, len(files), filenames, reset
    )

    chunks = [f.read().decode("utf-8") for f in files]

    if reset:
        db.clear_episodes(session_id)

    def on_progress(i, total, message):
        logger.info("[%s] [%d/%d] %s", session_id, i, total, message)

    def on_chunk_done(result):
        idx = result["index"] - 1
        db.add_episode(
            session_id,
            filename=filenames[idx] if idx < len(filenames) else None,
            statements=result["statements"],
            last_event_name=result["last_event_name"],
        )
        logger.info("[%s] 화 기록 저장됨 (seq 반영): %s", session_id, filenames[idx] if idx < len(filenames) else "?")

    try:
        results = index_texts(
            chunks,
            session_id=session_id,
            reset=reset,
            on_progress=on_progress,
            on_chunk_done=on_chunk_done,
        )
    except Exception:
        logger.exception("[%s] 인덱싱 파이프라인 실행 중 오류 발생 (이미 끝난 화까지는 기록됨)", session_id)
        raise

    logger.info("[%s] 인덱싱 완료: %d개 화 처리", session_id, len(results))
    return redirect(url_for("session_detail", session_id=session_id))


if __name__ == "__main__":
    logger.info("서버 시작: http://localhost:8000")
    app.run(host="0.0.0.0", port=8000, debug=True)
