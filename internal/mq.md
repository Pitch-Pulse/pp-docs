# RabbitMQ 메시지

Spring ↔ Python 워커 사이 비동기 작업. JSON 필드는 **snake_case**입니다.

공통 원칙:

- **메시지에는 위치만 싣습니다.** 큰 데이터(전사문, 측정값, OCR 결과)는 S3 파일에 쓰고 경로만 보냅니다.
- **같은 메시지가 두 번 와도 결과가 같아야 합니다.** 받는 쪽은 `message_id`(또는 `event_id`)로 중복을 거릅니다.
- **Spring은 DB 저장이 끝난 뒤 발행합니다** (Outbox). 발행에 실패하면 스케줄러가 다시 보냅니다.
- 처리할 수 없는 메시지는 `*.dlq` / dead 큐로 보냅니다.

### Spring 발행·소비 방식 `구현`

pp-core `global/outbox`, `global/inbox`에 공통으로 구현되어 있습니다. 새 메시지(리허설 분석 등)도 같은 방식을 씁니다.

- **발행**: 업무 데이터와 같은 트랜잭션에 `outbox_events`를 저장합니다(`OutboxAppender`, 트랜잭션 밖에서 호출하면 실패). relay가 커밋 뒤 발행합니다.
  - persistent, `content_type: application/json`, AMQP `message-id` = `event_id`, mandatory
  - publisher confirm(ack)을 받고 queue까지 라우팅돼야 발행 완료로 봅니다. 실패하면 1초부터 두 배씩, 최대 5분 간격으로 다시 보냅니다
  - 다시 보낼 때 `event_id`와 내용은 그대로입니다. 같은 메시지가 두 번 갈 수 있습니다(at-least-once)
  - 받을 queue가 없으면 발행되지 않은 것으로 보고 계속 재시도합니다
- **소비**: 수동 ACK. 처리한 이벤트 기록(`processed_messages`)과 결과 반영을 한 트랜잭션으로 커밋한 뒤 ACK합니다.

---

## 1. 리허설 분석 `초안`

출처: `pp-core/docs/architecture-communication.md` 5.3

| 큐 | 보내는 쪽 → 받는 쪽 | 내용 |
|---|---|---|
| `analysis.request` | Spring → 분석 워커 | 분석 작업 |
| `analysis.progress` | 분석 워커 → Spring | 진행 단계 |
| `analysis.result` | 분석 워커 → Spring | 측정 완료 또는 실패 |
| `report.interpret` | Spring → Spring | 해석(LLM) 단계 |
| `analysis.request.dlq` 등 | — | 처리 실패 메시지 |

> 결정 필요: exchange 이름과 routing key. OCR처럼 `pp.analysis` topic exchange + `analysis.requested.v1` 형식으로 맞출지

모든 메시지 공통 필드:

| 필드 | 설명 |
|---|---|
| `message_id` | UUID. 중복 처리 방지용 |
| `report_id` | 대상 리포트 |
| `attempt` | 시도 횟수, 1부터 |
| `occurred_at` | 발생 시각 (ISO 8601 UTC) |

### analysis.request

```json
{
  "message_id": "0d6c4b1e-...",
  "report_id": 123,
  "attempt": 1,
  "occurred_at": "2026-11-08T05:20:00Z",
  "language": "ko",
  "video_key": "rehearsals/45/video.mp4",
  "vision_features_key": "rehearsals/45/vision.json",
  "evaluation": {
    "version": "v1",
    "thresholds": { "speech_rate_max": 380 }
  },
  "output_prefix": "derived/123/"
}
```

- `vision_features_key`: 특징 파일이 없으면 `null`. 이때 비언어 지표는 측정 불가로 처리합니다.
- `evaluation.thresholds`: 기준값은 Spring이 정해서 보냅니다. 워커는 기준값을 따로 갖지 않습니다.

### analysis.progress

```json
{
  "message_id": "5e2a...",
  "report_id": 123,
  "attempt": 1,
  "occurred_at": "2026-11-08T05:22:00Z",
  "stage": "TRANSCRIBING",
  "progress": 0.4
}
```

`stage`: `EXTRACTING` / `TRANSCRIBING` / `MEASURING`

### analysis.result

성공:

```json
{
  "message_id": "9a1f...",
  "report_id": 123,
  "attempt": 1,
  "occurred_at": "2026-11-08T05:26:00Z",
  "status": "MEASURED",
  "result_key": "derived/123/measure.json",
  "duration_ms": 612000,
  "usage": { "stt_ms": 41000, "prosody_ms": 3200 }
}
```

실패:

```json
{
  "message_id": "9a1f...",
  "report_id": 123,
  "attempt": 1,
  "occurred_at": "2026-11-08T05:23:00Z",
  "status": "FAILED",
  "error_code": "NO_AUDIO",
  "retryable": false
}
```

`error_code` 목록은 [api/reports.md 실패 코드](../api/reports.md#실패-코드-초안)와 같습니다.

### measure.json (S3 파일)

| 키 | Spring 저장 위치 |
|---|---|
| `transcript_segments` | `transcript_segments` |
| `metrics` | `report_metrics` |
| `events` | `analysis_events` (`METRIC`) |
| `unmeasurable` | `report_metrics` (측정 불가 + 사유) |

```json
{
  "schema": "measure/v1",
  "report_id": 123,
  "duration_ms": 612000,
  "transcript_segments": [
    { "sequence_no": 1, "start_ms": 0, "end_ms": 4200, "text": "안녕하십니까", "confidence": 0.94 }
  ],
  "metrics": [
    { "metric_code": "SPEECH_RATE", "numeric_value": 395.0, "unit": "syllables_per_min" }
  ],
  "events": [
    { "metric_code": "SPEECH_RATE", "start_ms": 134000, "end_ms": 152000, "numeric_value": 430.0, "unit": "syllables_per_min", "payload": { "level": "TOO_FAST" } }
  ],
  "unmeasurable": [
    { "metric_code": "FRONT_GAZE", "reason": "VISION_FEATURES_MISSING" }
  ]
}
```

> 결정 필요: `metrics`에 점수(`score`)까지 넣을지, 점수 계산은 Spring이 할지. architecture-communication.md는 "점수는 코드가 계산"이라고만 되어 있음

---

## 2. OCR `구현`

자료(RFP, 발표자료) 글자 추출. 자세한 규칙은 `pp-ocr/docs/rabbitmq-contract.md`, 스키마 원본은 `pp-ocr/contracts/`에 있습니다.

| 항목 | 이름 |
|---|---|
| Exchange | `pp.ocr` (durable topic) |
| 요청 routing key / queue | `ocr.requested.v1` / `pp.ocr.requests.v1` (pp-ocr만 선언) |
| 결과 routing key / queue | `ocr.result.v1` / `pp.core.ocr.results.v1` (Spring 소유) |
| 격리 routing key / queue | `ocr.dead.v1` / `pp.ocr.dead.v1` |

- exchange, 결과 queue, 격리 queue는 Spring과 pp-ocr이 같은 인자(durable, `x-queue-type: quorum`)로 선언합니다. 인자가 다르면 나중에 뜬 쪽의 선언이 실패합니다.
- 요청 queue는 consumer timeout이 워커 설정에 따라 정해지므로 pp-ocr 워커만 선언합니다. 워커가 한 번도 뜨지 않은 브로커에서는 Spring의 OCR 요청이 발행되지 않고 Outbox에서 대기합니다.

### 요청 (Spring → OCR 워커)

스키마: `pp-ocr/contracts/ocr-request.v1.schema.json`, 예시: `pp-ocr/examples/ocr-request.v1.json`

| 필드 | 필수 | 설명 |
|---|:---:|---|
| `event_id` | O | 메시지 ID |
| `job_id` | O | 작업 ID. 재추출하면 새로 발급 |
| `project_id` | O | |
| `document_id` | O | |
| `document_version` | O | 정수 |
| `document_kind` | O | `RFP` / `PROPOSAL` / `PRESENTATION` / `COMPETITOR` (Spring `DocumentType`과 같은 값) |
| `source` | O | S3 객체 참조 (키, 버전, SHA-256, 크기) |
| `media_type` | O | `application/pdf` / pptx MIME |
| `engine` | | `structure` / `vl` / `hybrid` |
| `policy_version` | | |
| `requested_at` | O | |

- 원본 key는 `inputs/{project_id}/{document_id}/v{document_version}/{filename}` 형식이어야 합니다. Spring은 `.../source.pdf` 또는 `.../source.pptx`를 씁니다.
- 같은 `job_id`에 다른 원본을 보내면 충돌로 격리됩니다.
- `project_id`, `document_id`는 **문자열**입니다(계약 pattern `^[A-Za-z0-9_-]{1,100}$`). 공통 규칙의 "ID는 숫자"와 다른 예외입니다.
- `source`는 `backend: s3`, `bucket`(Spring·pp-ocr 공용 버킷), `key`, `version_id`(버킷 버전 관리가 꺼져 있으면 `null`), `sha256`, `size_bytes`입니다. 파일 바이트나 서명 URL은 싣지 않습니다.

Spring 생산 `구현` (pp-core `OcrRequester`):

- 업로드 완료(`upload-complete`) 트랜잭션에서 `document_extractions`(`QUEUED`)와 요청 Outbox를 함께 저장합니다.
- 대상은 RFP·제안서·발표자료·경쟁사 자료 파일입니다([Core #235](https://github.com/Pitch-Pulse/pp-core/pull/235)). 글 직접 입력은 파일이 없어 요청하지 않습니다.
- 업로드 완료를 다시 호출해도 새 `job_id`를 만들지 않습니다. 재업로드(새 버전)는 새 문서·새 `job_id`입니다.
- pp-core 테스트는 이 스키마 파일을 `src/test/resources/contracts/`에 복사해 Spring이 만든 메시지를 검증합니다. 스키마를 바꾸면 그 사본도 같이 바꿉니다.

### 결과 (OCR 워커 → Spring)

스키마: `pp-ocr/contracts/ocr-result.v1.schema.json`

| 필드 | 필수 | 설명 |
|---|:---:|---|
| `event_id`, `job_id`, `project_id`, `document_id`, `document_version`, `engine` | O | 요청과 같음 |
| `status` | O | `succeeded` / `partial_failed` / `failed` |
| `page_count`, `completed_pages`, `failed_pages` | O | |
| `manifest` | | 결과 파일(S3) 참조 |
| `errors` | | 페이지별 오류 |
| `completed_at` | O | |

Spring 소비 `구현` (pp-core `OcrResultListener`, `OcrResultService`):

| 상황 | 처리 |
|---|---|
| 반영 성공 | 문서 추출 상태 반영, 페이지 본문 저장 후 ACK |
| 이미 처리한 `event_id`, 이미 끝난 job | 아무것도 바꾸지 않고 ACK |
| JSON 아님·v1 결과가 아님·쪽수 불일치 | `pp.ocr.dead.v1`로 격리 후 ACK (헤더 `x-pp-core-rejected: INVALID`) |
| Spring에 없는 `job_id` | 격리 후 ACK (`UNKNOWN_JOB`). 운영에서 조정 |
| job은 있지만 project·document·version이 다름 | 격리 후 ACK (`MISMATCH`) |
| DB·S3 일시 장애 | 5초 쉬고 큐로 되돌림(재시도) |

- manifest와 페이지 JSON은 트랜잭션 밖에서 S3로 읽고, 버킷·크기·SHA-256·job/문서/버전이 맞는지 확인합니다. 맞지 않으면 job을 `FAILED`(`result_unreadable`)로 기록합니다.
- `partial_failed`는 `PARTIAL_FAILED`로 두고 읽은 페이지만 저장합니다. 성공으로 바꾸지 않습니다.
- 같은 문서에 더 최신 job이 있으면, 늦게 온 이전 job 결과는 그 job에만 기록하고 문서 본문을 덮지 않습니다.
- 페이지 본문은 `document_pages`(job별)에, 합친 본문은 `project_documents.text_content`에 저장합니다. 블록·표는 S3 페이지 JSON에 두고 경로만 저장합니다.

> 스키마를 바꿀 때는 `pp-ocr/contracts/`, pp-core `src/test/resources/contracts/`, 이 문서를 같이 고칩니다.
