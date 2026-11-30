# 로컬 개발 설정

워크스페이스 루트에서 `python3 pp-docs/tools/local-env.py`를 실행하면 각 서비스와 `pp-infra/hosts/local/.env`의 비어 있거나 없는 개발 설정을 채웁니다. 기존 비어 있지 않은 값은 보존합니다. LLM 키는 `pp-core/.env`에만 두며 다른 서비스에 복사하지 않습니다. 실제 `.env` 파일은 권한 600으로 보관하고 커밋하지 않습니다.

Core는 `./gradlew bootRun`에서만 저장소 루트 `.env`를 읽습니다. 외부 프로세스 환경 변수가 우선하며 따옴표로 감싼 값과 `export KEY=value`를 지원합니다. 셸 명령·변수 치환을 실행하지 않습니다. 테스트는 `.env`를 읽지 않습니다.

`SPRING_PROFILES_ACTIVE=local`에서 Core는 loopback의 18080 포트를 사용합니다. 로컬 개발 DB는 `ddl-auto=update`를 사용하며 이 설정을 운영 마이그레이션으로 사용하지 않습니다. 실제 서비스 연결 기본값은 아래와 같습니다.

| 구성 | 주소 |
|---|---|
| Core | `http://127.0.0.1:18080` |
| Client | `http://127.0.0.1:5173` |
| STT | `127.0.0.1:8001` |
| TTS | `127.0.0.1:8002` |
| PostgreSQL | `127.0.0.1:5433` |
| RabbitMQ | `127.0.0.1:5673` |
| LocalStack S3 | `http://127.0.0.1:4566` |

인프라는 `pp-infra/hosts/local`에서 `docker compose up -d`로 실행합니다. 기본 프로젝트 이름은 `pp-live-e2e`로 두어 이전 `pp-local` 볼륨의 계정과 충돌하지 않게 합니다. 기존 데이터를 초기화하거나 볼륨을 삭제하지 않습니다. 모델은 설정 파일 생성만으로 설치·적재되지 않습니다. STT·TTS·OCR의 실제 모델 준비와 readiness를 각각 확인해야 합니다. STT의 LIVE 설정은 현재 WebSocket·Outbox·Core 저장 지점 조회에 사용합니다.

환경 설정 도구 검증: `python3 -m unittest discover -s pp-docs/tools -p 'test_local_env.py'`.

## 실제 모델 준비와 실행

필요한 환경 변수만 서비스별로 생성한다. Core의 OPENAI_API_KEY를 모든 레포에 복사하지 않는다. 도구는 이미 준비된 TTS `.cache/models/base`와 OCR `pp-playground/.cache/models` 디렉터리를 발견한 경우에만 누락된 모델 경로를 채우며, 다운로드·음색 생성을 대신하지 않는다. 기존 비어 있지 않은 경로는 보존한다.

| 서비스 | 로컬 실행 | 선행 조건 |
|---|---|---|
| Core | `./gradlew bootRun` | 공통 인프라, Core .env, LLM 키, ffmpeg/ffprobe |
| STT | `.venv/bin/python -m uvicorn pp_stt.api:create_app --factory --host 127.0.0.1 --port 8001` | 모델 extra 설치, Whisper small 캐시/readiness |
| TTS | `.venv/bin/python -m uvicorn pp_tts.api:create_app --factory --host 127.0.0.1 --port 8002` | qwen3-official extra, Base 모델·실제 중립 음색 bank |
| OCR DB | `.venv/bin/python -m pp_ocr.manage init-db` | PostgreSQL ocr DB |
| OCR worker | `.venv/bin/python -m pp_ocr.worker` | 별도 실행, DB·RabbitMQ·S3·Paddle 모델 |
| OCR API | `.venv/bin/python -m uvicorn pp_ocr.api:create_app --factory --host 127.0.0.1 --port 8000` | API와 worker를 각각 실행 |
| Client | `npm run dev -- --host 127.0.0.1 --port 5173 --strictPort` | npm 의존성, Vite Core proxy |

각 서비스의 의존성·모델 설치는 해당 저장소 설정을 따른다. OCR CPU는 `requirements-models-cpu.txt`와 `docs/local-development.md`, TTS 음색은 `scripts/make_voices.py`를 사용한다. 이번 검증은 실제 Base/VoiceDesign을 로컬에 받고 실제 생성한 persona_neutral 음색을 썼다. 경로·모델·voice bank 파일이 없는 상태를 READY로 처리하지 않는다. CPU TTS는 질문 한 문장도 수십 초 걸릴 수 있다.

Core 미디어 설정: `PP_LIVE_ASSETS_FFMPEG`, `PP_LIVE_ASSETS_FFPROBE`, `PP_LIVE_ASSETS_CONVERSION_TIMEOUT`(기본 15m), `PP_LIVE_ASSETS_MAX_VIDEO_BYTES`(기본 1GiB), `PP_LIVE_ASSETS_MAX_LOG_BYTES`(기본 32MiB). 로컬에서는 기본 ffmpeg/ffprobe가 PATH에 있어야 한다. 스케줄러는 질문·영상 작업을 분리한다.

Client의 `VITE_LIVE_DEV_LOGIN_ENABLED=true`는 로컬 개발 로그인 UI를 연다. `VITE_LIVE_SYNTHETIC_INPUT_ENABLED=true`를 별도로 지정하면 로컬 Vite 개발 모드에서만 **개발용 샘플 입력**이 나타난다. 카메라·마이크 권한을 요구하지 않고 실제 VAD/STT/Core/녹화를 통과하는 도형·생성 음성이다. 자료 없이 시험할 때는 Q&A가 없으며 얼굴 점수도 null이다. production build에서는 이 선택지가 없다. 상세 절차는 pp-client `docs/live-smoke.md`를 따른다.

애플리케이션 클래스를 바꾸면 Vite HMR만으로 기존 클래스 인스턴스가 교체되지 않을 수 있으므로, 입력을 종료·저장한 후 페이지를 새로고침한다. Core 클래스 빌드 중에는 devtools 재시작으로 일시적인 API 실패가 생길 수 있다.

## 실행 환경의 현재 한계

2026-11-29 에이전트 환경에서 OCR init-db/worker의 PostgreSQL loopback이 `Operation not permitted`로 차단됐다. 로컬 Playwright 서버 실행도 같은 제한이 있었지만, 이후 GitHub CI에서는 인증/워크스페이스 20개와 리허설 18개가 통과했다. 이 CI는 API 계약 fixture와 실제 비전 모델 smoke를 포함하며 실제 OCR→LLM→최종 질문 TTS 서비스 전체 E2E는 별도다. native Chrome에서 실제 생성 음성 입력·Spring 저장·영상/로그 저장·MP4 구간 탐색·SSE를 확인했고, OCR 모델 자체 추론과 TTS 합성은 별도로 확인했다. 다음 실행 환경·검증 순서는 [후속 계획](../next-steps.md)을 따른다.

기본 클라이언트 진입은 `/` 또는 `/projects`다. 로그인→실제 프로젝트→자료→예상 질문→리허설→저장 기록을 같은 프로젝트 ID와 URL로 사용한다. 기존 목업·로컬 비전 확인은 `/preview/*`에서만 사용하며 실제 서비스 연결과 구분한다.
