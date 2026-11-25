# RabbitMQ 메시지

Spring ↔ Python 워커 사이 비동기 작업. JSON 필드는 **snake_case**입니다.

공통 원칙:

- **메시지에는 위치만 싣습니다.** 큰 데이터(전사문, 측정값, OCR 결과)는 S3 파일에 쓰고 경로만 보냅니다.
- **같은 메시지가 두 번 와도 결과가 같아야 합니다.** 받는 쪽은 `message_id`(또는 `event_id`)로 중복을 거릅니다.
- **Spring은 DB 저장이 끝난 뒤 발행합니다** (Outbox). 발행에 실패하면 스케줄러가 다시 보냅니다.
- 처리할 수 없는 메시지는 `*.dlq` / dead 큐로 보냅니다.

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
| 요청 routing key / queue | `ocr.requested.v1` / `pp.ocr.requests.v1` |
| 결과 routing key / queue | `ocr.result.v1` / `pp.core.ocr.results.v1` (Spring 소유) |
| 격리 routing key / queue | `ocr.dead.v1` / `pp.ocr.dead.v1` |

### 요청 (Spring → OCR 워커)

스키마: `pp-ocr/contracts/ocr-request.v1.schema.json`, 예시: `pp-ocr/examples/ocr-request.v1.json`

| 필드 | 필수 | 설명 |
|---|:---:|---|
| `event_id` | O | 메시지 ID |
| `job_id` | O | 작업 ID. 재추출하면 새로 발급 |
| `project_id` | O | |
| `document_id` | O | |
| `document_version` | O | 정수 |
| `document_kind` | O | `PRESENTATION` / `RFP` |
| `source` | O | S3 객체 참조 (키, 버전, SHA-256, 크기) |
| `media_type` | O | `application/pdf` / pptx MIME |
| `engine` | | `structure` / `vl` / `hybrid` |
| `policy_version` | | |
| `requested_at` | O | |

- 원본 key는 `inputs/{project_id}/{document_id}/v{document_version}/{filename}` 형식이어야 합니다.
- 같은 `job_id`에 다른 원본을 보내면 충돌로 격리됩니다.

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

> 스키마를 바꿀 때는 `pp-ocr/contracts/`와 이 문서를 같이 고칩니다.
