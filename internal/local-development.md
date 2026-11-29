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

인프라는 `pp-infra/hosts/local`에서 `docker compose up -d`로 실행합니다. 기본 프로젝트 이름은 `pp-live-e2e`로 두어 이전 `pp-local` 볼륨의 계정과 충돌하지 않게 합니다. 기존 데이터를 초기화하거나 볼륨을 삭제하지 않습니다. 모델은 설정 파일 생성만으로 설치·적재되지 않습니다. STT·TTS·OCR의 실제 모델 준비와 readiness를 각각 확인해야 합니다. STT의 LIVE 설정은 후속 WebSocket 구현에서 연결합니다.

환경 설정 도구 검증: `python3 -m unittest discover -s pp-docs/tools -p 'test_local_env.py'`.
