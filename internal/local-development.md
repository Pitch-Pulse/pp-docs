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

## Google 로그인 로컬 시험

구현: [api/auth.md](../api/auth.md), [Core #71](https://github.com/Pitch-Pulse/pp-core/issues/71), [Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46). 설정 전체는 [live-auth.md](live-auth.md#설정)를 본다.

로컬에서도 운영과 같은 흐름(Google 로그인 → 콜백 → Refresh Token 쿠키 → 재발급)을 거친다. 운영과 다른 값은 아래뿐이다.

| 항목 | 운영 | 로컬 |
|---|---|---|
| Client origin | `https://pitch-pulse.kr` | `http://127.0.0.1:5173` |
| Google redirect URI | `https://pitch-pulse.kr/api/v1/auth/login/oauth2/code/google` | `http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google` |
| 쿠키 `Secure` | 켬 | 끔 |
| Google OAuth 클라이언트 | 운영용 | 로컬용 |
| 개발 로그인 | 사용 불가(켜면 시작 실패) | `local` 프로필에서 사용 가능 |
| 신규가입 (`PP_AUTH_SIGNUP_ENABLED`) | 닫힘(기본 `false`) | 열림(`true`) |

1. Google Cloud Console에서 로컬용 OAuth 클라이언트(웹 애플리케이션)를 만들고 승인된 리디렉션 URI에 `http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google`을 등록한다. Google은 루프백 주소에 한해 `http`와 IP 주소를 허용한다.
2. Audience가 External이면 `openid email profile`만 요청하는 현재 로그인은 Testing 상태에서도 테스트 사용자 등록 없이 사용할 수 있다. [Google Auth Platform 문서](https://support.google.com/cloud/answer/15549945?hl=ko#publishing-status)
3. `python3 pp-docs/tools/local-env.py`를 실행하면 아래 값 중 Google client ID·secret을 뺀 나머지가 pp-core `.env`에 채워진다. Google 두 값은 직접 넣는다. secret은 커밋하지 않는다.

   ```dotenv
   PP_AUTH_GOOGLE_CLIENT_ID=
   PP_AUTH_GOOGLE_CLIENT_SECRET=
   PP_AUTH_GOOGLE_REDIRECT_URI=http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google
   # Access Token 서명 키. 32자 이상, PP_LIVE_SIGNING_KEY(STT 입장권 키)와 다른 값
   PP_AUTH_TOKEN_SIGNING_KEY=
   PP_AUTH_COOKIE_SECURE=false
   # 처음 보는 Google 계정도 사용자로 만든다. 키가 없거나 false면 운영처럼 /login?error=SIGNUP_CLOSED
   PP_AUTH_SIGNUP_ENABLED=true
   PP_LIVE_ALLOWED_ORIGIN=http://127.0.0.1:5173
   ```

4. Core(`./gradlew bootRun`)와 Client(`npm run dev -- --host 127.0.0.1 --port 5173 --strictPort`)를 실행한다. Vite의 `/api` 프록시가 로그인 경로(`/api/v1/auth/**`)도 Core로 넘기므로 프록시 설정은 바꾸지 않는다. `changeOrigin: false`라서 Core에 `Origin`·`Host`가 `127.0.0.1:5173`으로 전달된다.
5. 브라우저에서 `http://127.0.0.1:5173/login`을 열고 확인한다.
   - Google 로그인 후 프로젝트 목록(또는 `returnTo` 경로)으로 돌아온다.
   - 새로고침해도 로그인이 유지된다(재발급).
   - 개발자 도구에서 `pp_refresh` 쿠키가 `HttpOnly`, `Path=/api/v1/auth`이고 `sessionStorage`·`localStorage`에 토큰이 없다.
   - 두 탭을 열어 둔 채 15분 이상 지나도 로그아웃되지 않는다.
   - 로그아웃 후 새로고침하면 로그인 화면이 나온다.

자주 나는 문제:

| 증상 | 원인 |
|---|---|
| Google `redirect_uri_mismatch` | 등록한 URI와 `PP_AUTH_GOOGLE_REDIRECT_URI`가 scheme·host·port·path까지 같지 않음 |
| Google "액세스 차단됨" | 화면의 오류 코드를 확인한다. `org_internal`은 Google Cloud 프로젝트의 Audience가 Internal인데 조직 외 계정으로 로그인할 때 발생한다. Google Workspace 관리자의 앱 접근 제한도 확인한다. |
| 로그인 후 `/login?error=OAUTH_FAILED` | `localhost`로 시작했는데 `127.0.0.1`로 돌아와 인가 요청 쿠키가 실리지 않음 |
| 재발급 `403 ORIGIN_NOT_ALLOWED` | `localhost:5173`으로 열었거나 `PP_LIVE_ALLOWED_ORIGIN`이 Client 주소와 다름 |
| 로그인 후 `/login?error=SIGNUP_CLOSED` | `PP_AUTH_SIGNUP_ENABLED`가 없거나 `false`라 처음 보는 Google 계정을 만들지 않음 |
| 새로고침하면 로그인이 풀림 | `PP_AUTH_COOKIE_SECURE`가 켜져 있어 브라우저(Safari 등)가 HTTP에서 쿠키를 저장하지 않음 |

Google 없이 시험할 때:

- 개발 로그인: Core `PP_LIVE_DEVELOPMENT_LOGIN=true`와 `SPRING_PROFILES_ACTIVE=local`(다른 프로필이면 시작 실패), Client `VITE_LIVE_DEV_LOGIN_ENABLED=true`. 개발 로그인도 Refresh Token 쿠키를 설정하므로 재발급·로그아웃·여러 탭 동작을 Google 없이 확인할 수 있다. Google client ID가 비어 있으면 "Google로 로그인"은 `/login?error=OAUTH_FAILED`로 돌아온다.
- 자동 테스트: Core 테스트는 Google을 호출하지 않고 OIDC 응답을 모의한다. Client 테스트는 API fixture를 쓴다.
- `tools/local-env.py`는 `PP_AUTH_TOKEN_SIGNING_KEY`를 `PP_LIVE_SIGNING_KEY`와 다른 값으로 pp-core `.env`에만 만들고, `PP_AUTH_COOKIE_SECURE=false`, `PP_AUTH_SIGNUP_ENABLED=true`, 로컬 `PP_AUTH_GOOGLE_REDIRECT_URI`를 채운다. 이미 있는 키는 덮어쓰지 않으므로 기존 `.env`에는 빠진 키만 더해진다. pp-stt에는 입장권 키만 넣는다.
- 확인 기록(2026-11-30): 로컬 Core(PostgreSQL)와 Vite 개발 서버에서 개발 로그인 → `pp_refresh` 쿠키(HttpOnly, SameSite=Strict, Path=/api/v1/auth) → 새로고침 유지 → 프로젝트 생성 → 로그아웃 후 쿠키 삭제를 확인했다. Google 시작 리다이렉트(고정 redirect URI, `pp_login` SameSite=Lax)는 가짜 client ID로 확인했다.
- 확인 기록(2026-11-30, 실제 Google 계정): 로컬용 OAuth 클라이언트로 `http://127.0.0.1:5173/login`에서 Google 로그인 → `auth_user_identities`에 `google` 계정 연결 → 콜백 쿠키 발급과 화면 복원 시 회전 → 새로고침 시 다시 회전 → 로그아웃 시 같은 계열 토큰 3개 모두 폐기를 DB로 확인했다. Core 로그 오류는 없었다.

## 실행 환경의 현재 한계

2026-11-29 에이전트 환경에서 OCR init-db/worker의 PostgreSQL loopback이 `Operation not permitted`로 차단됐다. 로컬 Playwright 서버 실행도 같은 제한이 있었지만, 이후 GitHub CI에서는 인증/워크스페이스 20개와 리허설 18개가 통과했다. 이 CI는 API 계약 fixture와 실제 비전 모델 smoke를 포함하며 실제 OCR→LLM→최종 질문 TTS 서비스 전체 E2E는 별도다. native Chrome에서 실제 생성 음성 입력·Spring 저장·영상/로그 저장·MP4 구간 탐색·SSE를 확인했고, OCR 모델 자체 추론과 TTS 합성은 별도로 확인했다. 다음 실행 환경·검증 순서는 [후속 계획](../next-steps.md)을 따른다.

기본 클라이언트 진입은 `/` 또는 `/projects`다. 로그인→실제 프로젝트→자료→예상 질문→리허설→저장 기록을 같은 프로젝트 ID와 URL로 사용한다. 기존 목업·로컬 비전 확인은 `/preview/*`에서만 사용하며 실제 서비스 연결과 구분한다.
