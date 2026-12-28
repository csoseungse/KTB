# KTB 운영 안내

## 1. AI 거래처 조사

기존 .env의 OPENAI_API_KEY와 OPENAI_MODEL을 사용한다. 웹 검색과 구조화된 응답을 지원하는 모델이 필요하다. 설정 변경 후 start.cmd를 다시 실행한다. API 키는 브라우저에 넣지 않는다.

1. 관리자로 의뢰를 선택하고 **AI 거래처 발굴**을 누른다. 개인정보나 비밀이 포함된 의뢰는 수동 조사한다.
2. 확인 시 서비스 유형에 따른 대상, 품목, 국가, 선정 기준을 OpenAI로 보내 검색하고 검색 결과를 구조화한다. 두 번의 모델 호출과 검색 비용이 발생할 수 있다. 고객 아이디와 알림 주소는 검색 요청에 포함하지 않는다.
3. 응답에 실제 인용된 HTTPS 주소 중 후보 도메인과 일치하는 주소가 있어야 저장한다. 한 번에 최대 5개사를 추가하며 같은 의뢰 내 중복은 건너뛴다.
4. AI가 조건에 맞는다고 판단하고 다른 도메인에도 인용이 있으면 우선 검토로 표시한다. 도메인 일치만으로 회사 신원, 출처의 독립성이나 주장의 사실 여부가 증명되지는 않는다.
5. 원문 링크에서 회사명, 소재지, 제품과 발주 조건을 대조한다. AI 출처의 날짜는 검색일이다. 별도 확인 내용은 근거 추가에 입력한다. 평가 작성에서 확인란을 누르고 추천·보류·제외 및 사유를 저장한다. 근거를 추가한 뒤에는 다시 평가한다.

## 2. 보고서 공개

조사 완료로 변경하면 고객별 한국어·영어 HTML 보고서를 함께 생성한다. AI 후보 중 미검토 건이 남으면 공개가 차단된다. 추천으로 저장한 후보 중 앞의 두 곳을 우선 검토 목록에 표시한다. 원본 메모와 분석은 작성 언어를 유지한다. 조사 보고서 열기에서 인쇄 또는 PDF 저장이 가능하다. 조사 중으로 변경하면 보고서 공개와 대기 중인 완료 알림을 취소한다.

## 3. 이메일 알림

기본은 꺼짐이다. SMTP 업체가 STARTTLS를 지원해야 한다. 아래 예시를 실제 값으로 교체하여 기존 .env에 추가한다. 테스트할 때는 관리자가 소유한 수신 주소만 사용한다.

~~~dotenv
KTB_MAIL_ENABLED=0
SMTP_HOST=smtp.example.org
SMTP_PORT=587
SMTP_USER=account@example.org
SMTP_PASSWORD=
SMTP_FROM=sender@example.org
KTB_ADMIN_EMAIL=operations@example.org
~~~

설정을 마친 뒤 KTB_MAIL_ENABLED를 1로 바꾸고 재시작한다. 신규 의뢰는 관리자에게, 조사 완료는 신청 시 알림 이메일을 입력한 주소에 발송한다. 기존 의뢰에는 주소를 소급 적용하지 않는다. 알림에는 번호와 로그인 안내만 포함한다. 자동 발송은 서버 실행 중 최대 5회 시도하며, 실패하면 1·2·4·8분 간격으로 재시도한다. 수신 주소 인증은 없으므로 공개 서비스 전 검증 절차를 추가한다.

## 4. 백업과 모니터링

단일 서버 프로세스로 실행한다. 의뢰 관리의 운영 상태에서 AI와 SMTP 설정 여부, 메일 대기 및 실패 건수, 마지막 처리 상태와 UTC 시각을 확인한다. 설정됨은 실제 연결 성공을 의미하지 않는다. 상태는 60초마다 갱신한다.

서버 시작 후 및 실행 중 UTC 날짜별 한 번 backend/data/backups에 SQLite 사본을 생성한다. 무결성 검사 이후 최신 14개를 남긴다. 로그인 세션과 발송 대기열은 복원 후 재사용되지 않도록 제외한다. 서버가 꺼진 동안에는 실행되지 않는다. 로컬 사본만으로 디스크 손실에 대비할 수 없으므로 별도 보호된 저장소에도 복사한다.

복구하려면 서버를 종료하고 기존 DB를 별도 보존한 뒤 원하는 백업 사본을 backend/data/ktb.sqlite3로 복사한다. 재시작 후 다시 로그인하고 의뢰 및 보고서를 확인한다. 메일 발송 기록은 복원되지 않는다.

## 5. Google 지도

관리자는 후보 등록 시 회사 주소를 입력하거나 기존 후보의 위치 편집에서 주소를 저장한다. 조사 완료 건은 조사 중으로 변경한 뒤 수정하고 다시 공개한다. 이전에 발행한 보고서에 지도 링크를 넣으려면 조사 완료를 다시 저장한다.

- Google 지도 버튼으로 회사명과 주소를 검색한다. 길찾기는 주소가 있을 때만 나타난다. 같은 이름의 다른 업체가 검색될 수 있으므로 공식 주소와 대조한다.
- 비교 화면에 지도를 넣으려면 PC의 Google 지도에서 실제 장소를 선택하고 공유 → 지도 퍼가기 → HTML 복사를 사용한다. 위치 편집에 붙여넣고 저장한다. 일반 공유 링크는 사용할 수 없다.
- 모든 후보에 자동 검색 지도를 사용하려면 Maps Embed API 전용 키를 .env의 GOOGLE_MAPS_EMBED_KEY에 넣고 서버를 재시작한다. 키는 브라우저에서 보이므로 해당 API와 허용 웹사이트로 제한한다. 직접 등록한 퍼가기 지도가 우선이다.
- 지도 열기 또는 검색·길찾기를 선택할 때 Google에 연결된다. 공개 가능한 회사 주소만 입력한다.

## English

Use Edit location to save a company address and optionally paste the HTML from Google Maps → Share → Embed a map. Directions require an address. A dedicated GOOGLE_MAPS_EMBED_KEY enables search maps for candidates without a saved embed. Restrict the browser key to the Maps Embed API and the site. Verify the actual location before relying on search results.

Administrators can select **Find partners with AI** after checking that the query contains no private data. Verify cited sources and save an assessment for each AI candidate. Set the request to Completed to publish both report layouts. Use the browser print dialog to save a PDF. Email is off by default. Set the SMTP variables above and enable KTB_MAIL_ENABLED only when ready. Operations shows the last worker, backup, AI and mail results. Daily backups run while the server is on and retain 14 snapshots without active sessions or mail jobs.
