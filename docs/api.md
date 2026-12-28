# KTB API
고객 가입은 POST /auth/register, 로그인은 POST /auth/login에 username과 password를 전달한다. GET /auth/me로 세션을 확인하고 POST /auth/logout에 빈 JSON 객체를 보낸다. 관리자는 로컬에서만 생성한다.

로그인하지 않으면 업무 API는 401을 반환한다. 고객은 본인 의뢰만 등록하고 조회한다. 다른 고객의 의뢰는 404, 본인 의뢰에 대한 관리자 작업은 403이다. 관리자가 PUT /requests/{key}/stage에 stage 값 received, researching, ready 중 하나를 전달한다. 고객은 ready 상태에서만 비교표를 읽을 수 있다. 원본 동의 이력은 관리자만 볼 수 있다.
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
