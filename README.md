# pp-docs

Pitch-Pulse API 명세 저장소. 모든 레포를 같은 폴더에 클론해 두고 작업할 때, API를 만들거나 바꾸면 여기에 같이 기록합니다.

```
Pitch-Pulse/
├── pp-client/  pp-core/  pp-ocr/  pp-stt/  pp-tts/
└── pp-docs/    ← 여기
```

## 문서 목록

**공통**

- [conventions.md](conventions.md): URL, 인증, JSON 표기, 에러, 시간, 업로드 방식 등 모든 API 공통 규칙

**React ↔ Spring (pp-core)**

| 문서 | 내용 |
|---|---|
| [api/auth.md](api/auth.md) | 가입, 로그인, 내 정보 |
| [api/projects.md](api/projects.md) | 프로젝트, 멤버 |
| [api/documents.md](api/documents.md) | 자료(RFP·제안서·발표자료) 업로드 |
| [api/evaluation.md](api/evaluation.md) | RFP 평가표 추출·수정·확정 |
| [api/rehearsals.md](api/rehearsals.md) | 리허설, 영상 업로드, 실시간 세션(보류) |
| [api/reports.md](api/reports.md) | 분석 요청, 진행 상태(SSE), 리포트, 회차 비교 |
| [api/qa.md](api/qa.md) | 예상 질문, 답변 피드백 |
| [api/comments.md](api/comments.md) | 검토자 코멘트 (후순위) |

**서비스 간 (내부)**

| 문서 | 내용 |
|---|---|
| [internal/fastapi.md](internal/fastapi.md) | Spring → FastAPI (음성 서버 공통, TTS, STT, 실시간 음성 조건, OCR 운영 API) |
| [internal/mq.md](internal/mq.md) | RabbitMQ 메시지 (분석, OCR) |
| [internal/storage.md](internal/storage.md) | S3 경로 규칙, 비언어 특징 파일 형식 |

## 작업 방법

```bash
cd pp-docs
git pull
# 문서 수정
git add .
git commit -m "docs: 리허설 생성 API 응답 필드 추가"
git push
```

1. API를 만들기 전에 해당 문서에 먼저 적거나, 이미 있는 초안을 고칩니다.
2. 구현하면서 바뀐 점은 같은 PR·커밋 주기 안에 여기에도 반영합니다.
3. 다른 사람 코드가 깨지는 변경(필드 삭제·이름 변경, 응답 구조 변경)은 팀 채널에 한 줄 공유합니다.
4. 커밋 메시지는 다른 레포와 같이 `type: 변경 내용` 형식을 씁니다.

## 상태 표기

엔드포인트마다 상태를 붙입니다. 바뀌면 같이 고쳐 주세요.

| 표기 | 뜻 |
|---|---|
| `초안` | 설계 문서 기준으로 적어 둔 것. 구현하면서 바뀔 수 있음 |
| `확정` | 프론트·백엔드가 합의함. 바꾸려면 공유 필요 |
| `구현` | 실제 코드에 반영됨 |
| `보류` | 채택 여부 미정 |

`pp-core/docs/architecture-communication.md`, `pp-core/docs/erd.dbml`, pp-core 엔티티, `pp-ocr/docs/rabbitmq-contract.md`를 바탕으로 작성했습니다.
자료 업로드·본문 조회(`api/documents.md`), OCR 메시지(`internal/mq.md` 2절), 자료·OCR 결과 경로(`internal/storage.md`)는 `구현`이고, 나머지는 `초안`입니다.

## 엔드포인트 작성 양식

새 API는 아래 양식을 복사해서 씁니다.

````markdown
### 기능 이름 `초안`

`METHOD /api/v1/경로`

- 권한: 누가 호출할 수 있는지
- 설명: 한두 줄

**Request**

```json
{ }
```

**Response** `200`

```json
{ }
```

**Errors**: `404 XXX_NOT_FOUND`, ...
````
