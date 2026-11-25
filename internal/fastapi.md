# Spring → FastAPI (내부 REST)

외부에 공개하지 않습니다. 모든 요청에 `Authorization: Bearer {internal-token}`을 붙입니다. JSON 필드는 **snake_case**입니다.

몇 초 안에 끝나는 작업만 이 경로로 부릅니다. 오래 걸리는 분석은 RabbitMQ로 보냅니다([mq.md](mq.md)).

| 서비스 | 레포 | 로컬 포트 (결정 필요) |
|---|---|---|
| TTS | pp-tts | 8002 |
| STT | pp-stt | 8001 |
| OCR 운영 API | pp-ocr | 8000 |

---

## 1. TTS (pp-tts)

### 음성 합성 `초안`

`POST /internal/v1/tts`

**Request**

```json
{
  "text": "도입 후 상담 처리 시간이 얼마나 줄어드는지 근거가 있나요?",
  "lang": "ko",
  "voice": "default",
  "speed": 1.0
}
```

| 필드 | 규칙 |
|---|---|
| `text` | 필수, 1000자 이하 |
| `lang` | `ko` / `en` |
| `voice` | 선택. 사용할 목소리 목록 결정 필요 |
| `speed` | 선택. 0.5 ~ 2.0, 기본 1.0 |

**Response** `200` `audio/wav` (바이너리)

| 헤더 | 설명 |
|---|---|
| `X-Audio-Duration-Ms` | 음성 길이 |

**Errors**: `400 TEXT_TOO_LONG`, `503 MODEL_NOT_READY`

### 상태 확인 `초안`

`GET /health` → `200 { "status": "ok", "model_loaded": true }`

---

## 2. STT (pp-stt)

짧은 음성(Q&A 답변 등, 3분 이하)만 처리합니다. 리허설 영상 전사는 분석 워커가 합니다.

### 음성 전사 `초안`

`POST /internal/v1/stt` (`multipart/form-data`)

| 파트 | 설명 |
|---|---|
| `audio` | 음성 파일 (`audio/webm`, `audio/wav`) |
| `language` | `ko` / `en`. 기본 `ko` |

**Response** `200`

```json
{
  "text": "파일럿 기준으로 평균 처리 시간이 ...",
  "language": "ko",
  "duration_ms": 41000,
  "segments": [
    { "start_ms": 0, "end_ms": 4200, "text": "파일럿 기준으로", "confidence": 0.93 }
  ]
}
```

**Errors**: `400 AUDIO_TOO_LONG`, `400 UNSUPPORTED_FILE_TYPE`, `422 NO_SPEECH`, `503 MODEL_NOT_READY`

### 상태 확인 `초안`

`GET /health` → `200 { "status": "ok", "model_loaded": true }`

---

## 3. OCR 운영 API (pp-ocr) `구현`

실제 OCR 요청·결과는 RabbitMQ로 주고받습니다. 이 API는 상태 확인·운영용입니다. 코드: `pp-ocr/src/pp_ocr/api.py`

| 경로 | 인증 | 설명 |
|---|---|---|
| `GET /health/live` | 없음 | `200 { "status": "alive" }` |
| `GET /health/ready` | 필요 | 준비되면 `200 { "ready": true }`, 아니면 `503` (`worker_unavailable`, `state_store_unavailable`) |
| `GET /internal/jobs/{job_id}` | 필요 | OCR 작업 상태. 없으면 `404 job_not_found` |
| `GET /metrics` | 필요 | Prometheus 지표 (text) |

`GET /internal/jobs/{job_id}` 응답:

```json
{
  "job_id": "1d5c9a7e-...",
  "status": "succeeded",
  "attempts": 1,
  "page_count": 24,
  "completed_pages": 24,
  "last_error": null,
  "updated_at": "2026-11-25T03:00:00Z",
  "result": { }
}
```
