# KTB 로컬 실행
Python 3.12 + FastAPI에서 검증했다. 처음 설치할 때는 setup.md의 환경 준비 단계를 먼저 진행한다. 이후 start.cmd를 실행하거나 프로젝트 루트에서 아래 명령을 입력한다.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

[거래처 조사 열기](http://127.0.0.1:8000) · 종료는 서버 창에서 Ctrl+C

1. 품목, 대상국, 선정 기준을 입력한다.
2. 후보 회사명과 도메인을 등록한다. 예시로 A사 a.example, B사 b.example을 사용한다.
3. 각 후보의 근거와 평가를 저장하고 비교한다.
4. 연락처 소개에 대한 실제 동의 여부를 당사자별로 기록한다. 양쪽 모두 동의하면 소개 가능으로 바뀐다. 외부 전송 기능은 없다.

데이터는 backend/data/ktb.sqlite3에 저장된다. 서버를 종료한 뒤 파일을 복사해 백업한다. 인증이 없는 로컬 단일 운영자용이다. 외부에 공개하지 않는다.

## 검증
~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
~~~
테스트는 임시 SQLite 파일과 예시 데이터만 사용한다.
