# 예상 Q&A

리허설(전사문·자료·평가표)을 바탕으로 예상 질문을 만들고, 사용자가 글 또는 음성으로 답하면 피드백을 스트리밍으로 받습니다. 질문 음성은 TTS로 만들어 S3에 저장해 재사용합니다.

관련 엔티티: 아직 없음 (`qa_questions`, `qa_answers` 테이블 추가 필요)

## 공통 객체

### Question

```json
{
  "id": 300,
  "rehearsalId": 45,
  "sequenceNo": 1,
  "text": "도입 후 상담 처리 시간이 얼마나 줄어드는지 근거가 있나요?",
  "intent": "정량 효과 근거 확인",
  "relatedItemCode": "A-1",
  "hasAudio": true,
  "answerCount": 1,
  "createdAt": "2026-11-08T06:00:00Z"
}
```

### Answer

```json
{
  "id": 77,
  "questionId": 300,
  "answerType": "VOICE",
  "text": "파일럿 기준으로 평균 처리 시간이 ...",
  "feedback": "수치는 좋지만 출처를 먼저 말하면 신뢰도가 올라갑니다. ...",
  "status": "COMPLETED",
  "createdAt": "2026-11-08T06:05:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `answerType` | `TEXT` / `VOICE` |
| `text` | 글 답변 또는 음성 답변 전사문 |
| `status` | `STREAMING` / `COMPLETED` / `FAILED` |

---

## 질문 생성 `초안`

`POST /api/v1/rehearsals/{rehearsalId}/qa/questions`

- 권한: 발표자 본인
- Spring AI로 생성합니다. 몇 초 걸리며 동기 응답입니다.

**Request**

```json
{ "count": 5, "reportId": 123 }
```

| 필드 | 규칙 |
|---|---|
| `count` | 선택. 기본 5, 최대 10 |
| `reportId` | 선택. 생략하면 최신 완료 리포트의 전사문 사용 |

**Response** `201`

```json
{ "items": [ /* Question */ ] }
```

**Errors**: `409 REPORT_NOT_READY`

## 질문 목록 `초안`

`GET /api/v1/rehearsals/{rehearsalId}/qa/questions`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{ "items": [ /* Question */ ] }
```

## 질문 음성 `초안`

`GET /api/v1/qa/questions/{questionId}/audio`

- 권한: 프로젝트 멤버
- 처음 요청하면 TTS로 만들고 S3에 저장합니다. 이후에는 저장된 것을 줍니다.

**Response** `200`

```json
{
  "audioUrl": "https://s3...",
  "contentType": "audio/wav",
  "durationMs": 5200,
  "expiresAt": "2026-11-25T04:00:00Z"
}
```

**Errors**: `503 TTS_UNAVAILABLE`

## 답변 제출 + 피드백 받기 (SSE) `초안`

`POST /api/v1/qa/questions/{questionId}/answers`

- 권한: 발표자 본인
- 응답이 SSE(`text/event-stream`)입니다. `fetch`로 POST 후 스트림을 읽습니다.
- 연결이 끊겨도 서버는 피드백을 끝까지 만들어 저장합니다. 나중에 답변 목록으로 다시 볼 수 있습니다.

**Request**: 글 답변 (`application/json`)

```json
{ "answerType": "TEXT", "text": "파일럿 기준으로 ..." }
```

**Request**: 음성 답변 (`multipart/form-data`)

| 파트 | 설명 |
|---|---|
| `answerType` | `VOICE` |
| `audio` | 음성 파일 (`audio/webm`, `audio/wav`). 3분 이하 |

**Response** `200` `text/event-stream`

| event | data |
|---|---|
| `answer` | `{ "answerId": 77 }` 시작하자마자 한 번 |
| `transcript` | `{ "text": "파일럿 기준으로 ..." }` 음성 답변일 때만 |
| `feedback.delta` | `{ "text": "수치는 좋지만" }` 여러 번 |
| `done` | `{ "answerId": 77 }` |
| `error` | `{ "code": "STT_FAILED" }` |

**Errors** (스트림 시작 전): `400 AUDIO_TOO_LONG`, `400 UNSUPPORTED_FILE_TYPE`

> 결정 필요: 음성 답변 원본을 S3에 저장할지 (`qa_answers.audio_storage_key`)

## 답변 목록 `초안`

`GET /api/v1/qa/questions/{questionId}/answers`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{ "items": [ /* Answer */ ] }
```
