# KTB 로컬 실행

AI 검색, 보고서, 이메일, 백업 및 모니터링은 [운영 안내](docs/operations.md)를 참조한다.

상단의 한국어 / English 메뉴로 화면 언어를 바꾼다. 언어 설정은 이 브라우저에 저장된다. 음성 입력 언어는 별도로 변경할 수 있다. 직접 입력한 자료는 원문으로 유지된다.

## English quick start

On the first launch, create the administrator in the terminal. Use a unique 3–64 character ID and a 12–128 character password. The website registers customer accounts only. Sign in as an administrator to review requests and share comparisons by setting their status to Completed. Only use this app on a trusted local computer.

Run start.cmd and open http://127.0.0.1:8000. Select English in the header. Choose a service, review the requirements, then select Start a request. My requests lists saved work. Changing the interface language keeps your entries in their original language.

Dictation defaults to the interface language. Choose Korean or US English separately in the dictation menu. Allow microphone access and review the transcript before saving. If your browser lacks local recognition, run the two PowerShell commands in the speech section below to install the optional multilingual model, then restart the server.

## 실행 방법
Python 3.12 + FastAPI에서 검증했다. 처음 설치할 때는 setup.md의 환경 준비 단계를 먼저 진행한다. 이후 start.cmd를 실행하거나 프로젝트 루트에서 아래 명령을 입력한다.

~~~powershell
.\.venv\Scripts\python.exe -m backend.admin
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

[거래처 조사 열기](http://127.0.0.1:8000) · 종료는 서버 창에서 Ctrl+C

첫 실행 시 터미널에서 관리자 아이디(영문, 숫자, . _ @ - 조합 3~64자)와 비밀번호(12~128자)를 직접 설정한다. 비밀번호 입력은 화면에 표시되지 않는다. 웹 회원가입은 고객 전용이다. 기존 의뢰는 관리자만 조회할 수 있다.

1. 고객은 로그인 후 품목, 대상국, 선정 기준을 입력한다. 관리자는 의뢰 관리에서 해당 의뢰를 선택하고 상태를 조사 중으로 변경한다.
2. 후보 회사명과 도메인을 등록한다. 예시로 A사 a.example, B사 b.example을 사용한다.
3. 각 후보의 근거와 평가를 저장하고 비교한다.
4. 연락처 소개에 대한 실제 동의 여부를 당사자별로 기록한다. 양쪽 모두 동의하면 소개 가능으로 바뀐다. 외부 전송 기능은 없다.

5. 관리자가 조사 완료 상태를 저장하면 해당 고객에게 비교표와 보고서가 공개된다. 조사 내용을 수정하려면 조사 중으로 되돌려 공개를 취소한다. 비교표 인쇄에서 PDF로 저장할 수 있다.

데이터는 backend/data/ktb.sqlite3에 저장된다. 계정 도입 직전의 기존 DB는 같은 폴더의 before-accounts.sqlite3에 한 번 백업한다. 이후 정기 백업은 서버 종료 후 별도 보관한다. 복구할 때는 서버 종료 후 현재 DB를 따로 보존하고 백업 사본을 ktb.sqlite3로 배치한 뒤 다시 실행한다. 계정 도입 전으로 복구하면 이후 등록 내용과 계정은 복구되지 않는다.

로그인 세션은 8시간 유효하다. 공유 PC에서는 사용 후 로그아웃한다. 로컬 파일에 직접 접근할 수 있는 사용자는 DB도 읽을 수 있으므로 신뢰하는 PC에서만 운영하고 외부에 공개하지 않는다.

## 검증
~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
~~~
테스트는 임시 SQLite 파일과 예시 데이터만 사용한다.

## 한국어·영어 음성 입력

화면 상단에서 한국어(기본값) 또는 English (US)를 선택한다. 선택한 언어는 모든 음성 입력칸에 적용된다. 두 언어는 같은 다국어 Whisper 모델을 사용한다.

127.0.0.1에서 입력칸 옆 **음성**을 누르고 마이크 권한을 허용한다. 말한 뒤 **중지**를 누르거나 최대 20초까지 기다린다. 텍스트를 확인하고 직접 저장한다.

브라우저가 선택한 언어의 기기 내 인식을 지원하면 해당 기능을 사용한다. 언어 팩이 필요하면 다운로드 여부를 묻는다. 지원하지 않는 경우 아래 명령을 루트에서 한 번 실행하고 서버를 다시 시작한다. 설치와 모델 다운로드에는 인터넷 연결이 필요하다.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-speech.txt
.\.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', local_dir='models/faster-whisper-small', allow_patterns=['model.bin','config.json','tokenizer.json','vocabulary.*'])"
~~~

Python 경로는 WebM 녹음이 가능한 브라우저에서 작동한다. 녹음은 현재 PC의 FastAPI에서 메모리로 처리하고 파일로 보관하지 않는다. 두 방식 모두 사용할 수 없으면 직접 입력한다. 클라우드 음성 인식으로 전환하지 않는다.
