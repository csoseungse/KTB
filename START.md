# KTB 로컬 실행

상단의 한국어 / English 메뉴로 화면 언어를 바꾼다. 언어 설정은 이 브라우저에 저장된다. 음성 입력 언어는 별도로 변경할 수 있다. 직접 입력한 자료는 원문으로 유지된다.

## English quick start

Run start.cmd and open http://127.0.0.1:8000. Select English in the header. Choose a service, review the requirements, then select Start a request. My requests lists saved work. Changing the interface language keeps your entries in their original language.

Dictation defaults to the interface language. Choose Korean or US English separately in the dictation menu. Allow microphone access and review the transcript before saving. If your browser lacks local recognition, run the two PowerShell commands in the speech section below to install the optional multilingual model, then restart the server.

## 실행 방법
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

## 한국어·영어 음성 입력

화면 상단에서 한국어(기본값) 또는 English (US)를 선택한다. 선택한 언어는 모든 음성 입력칸에 적용된다. 두 언어는 같은 다국어 Whisper 모델을 사용한다.

127.0.0.1에서 입력칸 옆 **음성**을 누르고 마이크 권한을 허용한다. 말한 뒤 **중지**를 누르거나 최대 20초까지 기다린다. 텍스트를 확인하고 직접 저장한다.

브라우저가 선택한 언어의 기기 내 인식을 지원하면 해당 기능을 사용한다. 언어 팩이 필요하면 다운로드 여부를 묻는다. 지원하지 않는 경우 아래 명령을 루트에서 한 번 실행하고 서버를 다시 시작한다. 설치와 모델 다운로드에는 인터넷 연결이 필요하다.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-speech.txt
.\.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', local_dir='models/faster-whisper-small', allow_patterns=['model.bin','config.json','tokenizer.json','vocabulary.*'])"
~~~

Python 경로는 WebM 녹음이 가능한 브라우저에서 작동한다. 녹음은 현재 PC의 FastAPI에서 메모리로 처리하고 파일로 보관하지 않는다. 두 방식 모두 사용할 수 없으면 직접 입력한다. 클라우드 음성 인식으로 전환하지 않는다.
