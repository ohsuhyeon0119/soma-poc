# Neo4j Browser (http://localhost:7474) 시각화 쿼리 모음

인증이 꺼져 있어(`NEO4J_AUTH=none`) 로그인 없이 바로 접속됩니다.

아래 쿼리들은 세션 구분 없이 DB 전체를 대상으로 합니다. 특정 세션만 보려면 `/sessions/<id>` 페이지의 시각화 프리셋 버튼을 사용하세요 (session_id로 자동 필터링됨).

## 1. 전체 그래프 한눈에 보기
```cypher
MATCH (n) RETURN n LIMIT 200
```

## 2. 사건(Event) 타임라인 순서 보기
```cypher
MATCH path = (e1:Event)-[:PRECEDES*]->(e2:Event)
WHERE NOT ()-[:PRECEDES]->(e1) AND NOT (e2)-[:PRECEDES]->()
RETURN path
```

## 3. 특정 인물과 관련된 관계 + 유효 구간(since/until) 보기
```cypher
MATCH (c:Character {name: "김독자"})-[r]-(other)
RETURN c, r, other
```

## 4. 특정 시점(Event) 기준 유효했던 관계 찾기
```cypher
MATCH (a)-[r]->(b)
WHERE r.since = "여명단 창설"
RETURN a, r, b
```

## 5. 라벨별 노드 개수 확인 (인덱싱 결과 검증용)
```cypher
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS count ORDER BY count DESC
```
