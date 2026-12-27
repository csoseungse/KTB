# KTB API
기본 주소는 http://127.0.0.1:8000/api 이다. 쓰기 요청에는 Content-Type application/json을 사용한다.

|메서드|경로|입력 또는 반환|
|---|---|---|
|GET|/health|status|
|GET, POST|/requests|목록 또는 product, country, criteria 등록|
|GET|/requests/{id}|의뢰 상세|
|POST|/requests/{id}/candidates|name, domain|
|GET|/requests/{id}/comparison|후보별 evidence, verdict, reason, history, introduction|
|POST|/candidates/{id}/evidence|url, checked_at(YYYY-MM-DD), finding|
|PUT|/candidates/{id}/assessment|verdict(추천, 보류, 제외), reason|
|POST|/candidates/{id}/consents|party(client, candidate), scope(contact), status(approved, revoked)|
|GET|/candidates/{id}/introduction-status?scope=contact|allowed, missing, scope|

POST 성공은 201과 id, 조회 및 평가 성공은 200이다. 없는 대상은 404, 중복 도메인은 409, 입력 오류는 422와 error 메시지를 반환한다.
