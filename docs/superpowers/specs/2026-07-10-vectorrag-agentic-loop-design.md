# VectorRAG 에이전틱 루프 프로토타입 설계

## 배경

기존 `mvp/`는 Neo4j 기반 화(episode) 단위 GraphRAG 인덱싱 파이프라인이다. 이번 작업은 그것과
무관한 독립 프로토타입으로, 검색 파이프라인의 "검색 전략" 단계(local/global search, 노드
클러스터링, LLM-as-Judge 기반 VectorRAG/GraphRAG 조합 선택 등)를 최소 단위로 검증하기 위한
발판이다. 복잡한 부분(충돌 탐지, 그래프 클러스터링, 검색 전략 분기)은 이번 스코프에서 제외하고,
**LangGraph로 구성한 단순 에이전틱 루프가 tool calling으로 VectorDB에 인덱싱/검색할 수 있는지**만
검증한다.

## 목표

- LangGraph `StateGraph`로 표준 ReAct 패턴(agent 노드 ↔ tools 노드) 루프를 직접 구성한다.
- 에이전트가 사용자 메시지를 보고 "인덱싱" 또는 "검색" 중 필요한 도구를 스스로 호출한다.
- VectorDB(Qdrant)는 Docker Compose로 띄운다.
- FastAPI `/chat` 엔드포인트로 루프를 호출할 수 있게 한다.

## 비-목표

- local/global search, 노드 클러스터링, LLM-as-Judge 검색 전략 분기, 충돌 탐지 — 모두 이후 단계.
- 인증/재시도/백오프 등 프로덕션 견고성.
- 자동화 테스트 스위트 (수동 curl 시나리오로 검증).

## 아키텍처

```
agentic-workflow/
├── docker-compose.yml       # Qdrant만 컨테이너로 실행
├── .env.example
├── requirements.txt
├── src/
│   ├── config.py            # env var 로딩
│   ├── embeddings.py        # OpenAI 임베딩 래퍼
│   ├── vectordb.py          # Qdrant client 래퍼: ensure_collection / upsert / search
│   ├── tools.py             # LangChain @tool: index_document, search_documents
│   ├── agent.py             # LangGraph StateGraph (agent 노드 + ToolNode 루프)
│   └── webapp.py            # FastAPI: POST /chat
└── main.py                  # uvicorn 진입점
```

- Qdrant는 `qdrant/qdrant` 이미지, REST 6333 / gRPC 6334, 볼륨 마운트로 영속화, 로컬 개발용
  인증 없음 (mvp의 `NEO4J_AUTH=none` 패턴과 동일한 사상).
- 앱 자체는 컨테이너화하지 않고 `uvicorn`으로 로컬 실행 (mvp가 Flask를 로컬 실행하던 것과 동일).

## 데이터 흐름 (에이전틱 루프)

1. `POST /chat {"message": "..."}` 수신.
2. `HumanMessage`로 LangGraph 그래프 진입 → `agent` 노드가
   `ChatOpenAI(tools=[index_document, search_documents])`를 호출.
3. LLM이 메시지 성격을 보고 판단:
   - "~를 저장해줘/기억해줘" 류 → `index_document` 호출.
   - 질문형 → `search_documents` 호출.
   - 둘 다 필요 없으면 바로 답변.
4. `tools_condition`이 tool_call 유무로 라우팅. 있으면 `ToolNode`가 도구를 실행하고 결과를
   `ToolMessage`로 추가한 뒤 다시 `agent` 노드로 복귀. 없으면 `END`.
5. `agent` 노드가 도구 결과를 보고 최종 답변(tool_calls 없는 AIMessage)을 생성하면 종료.
6. FastAPI가 마지막 AIMessage.content를 `{"answer": "..."}`로 응답.

## 도구 정의

- `index_document(text: str, source: str = "user") -> str`
  - 단순 단락 분리(빈 줄 기준) → OpenAI 임베딩 → Qdrant upsert(payload: text, source).
  - 몇 개 청크를 저장했는지 알려주는 문자열 반환.
- `search_documents(query: str, top_k: int = 5) -> str`
  - 쿼리 임베딩 → Qdrant 검색 → 결과를 "텍스트 + 스코어" 목록 문자열로 반환.
  - 결과 없으면 "관련 문서를 찾지 못했습니다" 반환 (예외 대신 정상 흐름 처리).

## 에러 처리

- `OPENAI_API_KEY` 미설정 시 앱 시작 시점에 즉시 실패 (config 검증).
- Qdrant 연결 실패 시 `/chat`에서 500 + 명확한 에러 메시지.
- 검색 결과 없음은 예외가 아니라 정상 응답 경로로 처리.
- 재시도/백오프는 스코프 밖.

## 검증 방법 (수동)

1. `docker compose up -d` (Qdrant 기동)
2. `uvicorn main:app --reload` (앱 기동)
3. 인덱싱 문장으로 curl: 에이전트가 `index_document`를 호출하는지 확인.
4. 검색 질문으로 curl: 에이전트가 `search_documents`를 호출하고, 방금 인덱싱한 내용을 반영한
   답변을 생성하는지 확인.

자동화 테스트는 이번 스코프에서 작성하지 않는다.
