# 공통 규칙

모든 API가 따르는 규칙. 여기서 정한 것은 각 문서에서 반복하지 않습니다.

## 1. 기본

| 항목 | 규칙 |
|---|---|
| Base URL | `/api/v1` (React → Spring), `/internal/v1` (Spring → FastAPI) |
| 형식 | 요청·응답 모두 `application/json; charset=utf-8` (파일 제외) |
| ID | 숫자(`Long`). JSON에서는 숫자로 보냄. 예: `"projectId": 12` |
| 시간 | ISO 8601 UTC. 예: `"2026-11-25T03:00:00Z"`. 화면 표시는 클라이언트에서 KST 변환 |
| 길이·시점 | 밀리초 정수. 필드 이름은 `~Ms`로 끝남. 예: `startMs`, `durationMs` |
| enum | 대문자 스네이크. 예: `PRESENTER`, `TRANSCRIBING` |

## 2. JSON 필드 표기

| 구간 | 표기 | 예 |
|---|---|---|
| React ↔ Spring (REST, SSE) | **camelCase** | `reportId`, `createdAt` |
| Spring ↔ Python (RabbitMQ, 내부 REST) | **snake_case** | `report_id`, `job_id` |

Spring 기본 Jackson 설정이 camelCase이고, 기존 OCR 메시지 계약은 snake_case로 되어 있어서 이렇게 나눴습니다.

> `pp-core/docs/architecture-communication.md` 5.2의 SSE 예시는 `report_id`처럼 snake_case로 되어 있는데, React로 가는 것이므로 여기서는 camelCase로 맞춥니다.

## 3. 인증

- 로그인은 Google 계정 하나로만 합니다. 로그인 후 `POST /api/v1/auth/refresh`로 Access Token(JWT, 15분)을 받고, 이후 요청에 `Authorization: Bearer {token}` 헤더를 붙입니다. 상세는 [api/auth.md](api/auth.md)입니다.
- 쿠키는 인증 경로(`/api/v1/auth/`)의 Refresh Token과 로그인 중 인가 요청 상태에만 씁니다. 다른 API는 쿠키로 인증하지 않습니다.
- 토큰이 없거나 만료되면 `401 UNAUTHORIZED`가 나옵니다. Client는 한 번 재발급한 뒤 다시 요청합니다.
- 프로젝트 멤버가 아닌 사람이 프로젝트 리소스에 접근하면 `403 FORBIDDEN`이 나옵니다.
- 내부 API(`/internal/v1`)는 서비스 간 토큰을 `Authorization: Bearer {internal-token}`으로 보냅니다.

> 현재 구현된 로그인은 로컬 개발 로그인뿐이고 Access Token은 8시간입니다. 위 Google 로그인·재발급 계약은 `확정`이며 [pp-docs#15](https://github.com/Pitch-Pulse/pp-docs/issues/15)와 연결된 구현 이슈에서 반영합니다.

> 자료 등록 API는 아직 임시 `X-User-Id: {userId}` 헤더를 필수로 받고, 이 값은 토큰 사용자와 같아야 합니다. 메서드 단위 인가로 전환하면([Core #72](https://github.com/Pitch-Pulse/pp-core/issues/72)) 이 헤더는 필요 없고 무시됩니다.

## 4. 권한

프로젝트 안에서의 역할은 `project_members.role`로 정합니다.

| 역할 | 할 수 있는 것 |
|---|---|
| 프로젝트 생성자 | 전부 (프로젝트 수정·보관, 멤버 관리 포함) |
| `PRESENTER` | 자료 업로드, 평가표 수정, 리허설·분석·Q&A, 조회 |
| `REVIEWER` | 영상·리포트 조회, 코멘트 작성 (후순위) |

> 결정 필요: 생성자를 별도 역할(`OWNER`)로 둘지, `created_by`로만 판단할지

## 5. 성공 응답

별도 감싸는 객체 없이 리소스를 그대로 반환합니다.

| 상황 | 상태 코드 |
|---|---|
| 조회·수정 성공 | `200 OK` |
| 생성 성공 | `201 Created` |
| 비동기 작업 접수 (분석 요청 등) | `202 Accepted` |
| 삭제 성공, 본문 없음 | `204 No Content` |

목록은 아래 형식입니다.

```json
{
  "items": [ ... ],
  "page": 0,
  "size": 20,
  "totalElements": 42,
  "totalPages": 3
}
```

- 쿼리: `?page=0&size=20&sort=createdAt,desc`. 페이지는 0부터 시작합니다.
- 개수가 적은 하위 목록(멤버, 평가 항목 등)은 페이지 없이 `{ "items": [...] }`로만 반환합니다.

## 6. 에러 응답

```json
{
  "code": "PROJECT_NOT_FOUND",
  "message": "프로젝트를 찾을 수 없습니다.",
  "errors": [
    { "field": "title", "reason": "200자 이하로 입력해 주세요." }
  ]
}
```

- `code`: 클라이언트가 분기 처리에 쓰는 값. 대문자 스네이크로 씁니다.
- `message`: 사용자에게 그대로 보여 줘도 되는 한국어 문장.
- `errors`: 입력 검증 실패일 때만 넣습니다.

공통 에러 코드:

| HTTP | code | 상황 |
|---|---|---|
| 400 | `INVALID_REQUEST` | 입력 검증 실패 |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료 |
| 403 | `FORBIDDEN` | 권한 없음 |
| 404 | `{RESOURCE}_NOT_FOUND` | 대상 없음. 예: `REHEARSAL_NOT_FOUND` |
| 409 | `CONFLICT` 또는 구체 코드 | 상태가 맞지 않음. 예: `ANALYSIS_IN_PROGRESS` |
| 500 | `INTERNAL_ERROR` | 서버 오류 |

기능별 에러 코드는 각 문서에 적습니다.

## 7. 파일 업로드

큰 파일은 Spring을 거치지 않고 브라우저가 S3에 바로 올립니다.

1. React → Spring: 업로드할 파일 정보(이름, 타입, 크기)를 보내고 서명 URL(presigned URL)을 받습니다.
2. React → S3: 받은 URL로 `PUT` 업로드. 헤더 `Content-Type`은 1번에 보낸 값과 같아야 합니다.
3. React → Spring: 업로드 완료를 알립니다. Spring이 S3에 파일이 있는지 확인합니다.

자료 업로드(`api/documents.md`)가 이 방식으로 구현되어 있습니다. 업로드 URL은 15분, 다운로드 URL은 10분 유효합니다.

서명 URL 응답 형식:

```json
{
  "uploadUrl": "https://s3.../...?X-Amz-Signature=...",
  "method": "PUT",
  "headers": { "Content-Type": "video/mp4" },
  "expiresAt": "2026-11-25T03:15:00Z"
}
```

파일을 내려받을 때도 Spring이 서명 URL(`downloadUrl`)을 발급합니다. S3 경로 규칙은 [internal/storage.md](internal/storage.md)를 봅니다.

## 8. SSE (서버 → 화면 알림)

- 분석 진행 상태, Q&A 답변 피드백 두 곳에서만 씁니다.
- 응답 `Content-Type: text/event-stream`. 이벤트 형식은 `event: {이름}` + `data: {JSON}`입니다.
- 브라우저 기본 `EventSource`는 인증 헤더를 못 붙이므로 `fetch`로 스트림을 읽습니다.
- 서버는 20초마다 주석 줄(`: ping`)을 보내 연결을 유지합니다.
- **SSE는 알림일 뿐입니다.** 연결이 끊겼다가 다시 붙으면 REST로 현재 상태를 먼저 조회합니다.
