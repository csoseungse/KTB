# KTB Python 개발 가이드

## 1. 디렉터리 구조

- backend/main.py — FastAPI 진입점, 환경변수, 화면 제공
- backend/api.py — 요청 검증과 API 처리
- backend/repositories/db.py — SQLite 연결과 초기화
- backend/services/introductions.py — 동의 및 철회 판단
- backend/tests/ — 임시 DB 통합 테스트
- db/migrations/ 및 db/seeds/ — 스키마와 테스트 데이터
- frontend/ — HTML, CSS, 브라우저 JavaScript
- docs/api.md — API 목록

## 2. 기술 구성

Python 3.12, FastAPI, Uvicorn, SQLite를 사용한다. Node.js 설치나 프론트엔드 빌드가 필요 없다.

## 3. 환경 준비

프로젝트 루트에서 PowerShell을 실행한다. 기존 .venv가 있으면 첫 줄은 건너뛴다.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
~~~

루트 .env는 서버 시작 시 자동으로 읽는다. 기본 기능에는 외부 API 키가 필요 없다. .env와 실제 DB는 공유하지 않는다.

## 4. 데이터와 API 합의하기

첫 작업은 가상 의뢰 한 건에 후보 두 곳을 등록하고 근거를 비교하는 것이다. docs/api.md에 필수값과 응답 예시를 먼저 기록한다.

| 테이블 | 주요 필드 | 제약 |
|---|---|---|
| requests | id, product, country, criteria | 품목과 대상국 필수 |
| candidates | id, request_id, name, domain | 의뢰별 정규화한 도메인 중복 방지 |
| evidence | id, candidate_id, url, checked_at, finding | 출처와 확인일 필수 |
| assessments | candidate_id, verdict, reason | 후보별 판단 근거 필수 |
| consents | candidate_id, party, scope, status, recorded_at | 양측의 동의와 철회 이력 보존 |

DB 담당자는 연결마다 외래 키 검사를 켜고 빈 DB에 번호순으로 SQL을 적용해 검증한다. 적용한 SQL은 보존하고 변경 사항은 다음 번호로 추가한다.

| API | 성공 기준 |
|---|---|
| POST /requests | 201과 생성된 의뢰 ID 반환 |
| POST /requests/{id}/candidates | 201 반환, 중복은 409 |
| POST /candidates/{id}/evidence | 201과 근거 ID 반환 |
| PUT /candidates/{id}/assessment | 200과 평가 결과 반환 |
| GET /requests/{id}/comparison | 200과 후보별 출처, 확인일, 판단 사유 반환 |
| POST /candidates/{id}/consents | 201과 동의 또는 철회 기록 ID 반환 |
| GET /candidates/{id}/introduction-status | 200과 소개 가능 여부, 차단 사유 반환 |

없는 대상은 404, 잘못된 입력은 422로 통일한다. 같은 소개 범위에서 의뢰인과 후보 양측의 최신 기록이 모두 동의일 때만 소개 가능으로 표시한다. 미확인 또는 철회 시 차단한다.

## 5. 실행 및 검증

START.md의 실행 및 테스트 절차를 따른다. API 명세는 실행 후 /openapi.json에서 확인한다.
