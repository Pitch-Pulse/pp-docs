# Spring → FastAPI (내부 REST)

외부에 공개하지 않습니다. JSON 필드는 **snake_case**, 시간·길이는 **밀리초 정수**(`~_ms`)입니다([공통 규칙](../conventions.md#1-기본)).

몇 초~수십 초 안에 끝나는 작업만 이 경로로 부릅니다. OCR처럼 오래 걸리고 재시도가 필요한 작업은 RabbitMQ로 보냅니다([mq.md](mq.md)).

| 서비스 | 레포 | 포트 (GPU 서버 compose 기본값) |
|---|---|---|
| OCR 운영 API | pp-ocr | 8000 |
| STT | pp-stt | 8001 |
| TTS | pp-tts | 8002 |

## 0. 음성 서버 공통 (pp-stt · pp-tts)

### 인증

- 모든 경로(`/health/live` 제외)에 `Authorization: Bearer {internal-token}`을 붙입니다. 토큰은 서버마다 따로입니다(`PP_STT_API_TOKEN`, `PP_TTS_API_TOKEN`, production은 24자 이상).
- 음성 서버는 S3 키·DB 접속 정보를 갖지 않습니다. 음성·텍스트는 요청 본문으로 받고 결과를 응답으로 돌려줍니다. 저장은 부르는 쪽(Spring·분석 워커)이 합니다.
- 음성 서버는 원본 음성과 텍스트를 로그에 남기지 않습니다(요청 ID·경로·상태·시간만).

### 요청 헤더

| 헤더 | 필수 | 설명 |
|---|:---:|---|
| `Authorization` | O | `Bearer {internal-token}` |
| `X-Request-Id` | | 추적용. 없으면 서버가 만들어 응답 헤더에 넣음 |
| `X-Priority` | | `qa`(Q&A, 사용자가 기다림) / `batch`(영상 전사·미리 합성). 기본 `batch` |

- GPU 한 장에서 추론은 한 번에 하나씩 돕니다. **`qa`는 항상 `batch`보다 먼저** 처리합니다. 이미 시작한 `batch` 추론은 끝까지 갑니다.
- `batch` 대기가 상한을 넘으면 `429 BUSY` + `Retry-After`(초)로 거절합니다. STT의 `qa`는 거절하지 않습니다. TTS는 `qa` 대기도 `PP_TTS_QA_QUEUE_MAX`(기본 8건)로 제한하며 초과하면 같은 `429 BUSY`를 반환합니다. TTS `batch` 상한은 `PP_TTS_BATCH_QUEUE_MAX`(기본 32건)입니다.

### 오류 응답

공통 규칙 형식에 `retryable`을 더합니다.

```json
{ "code": "MODEL_NOT_READY", "message": "모델을 불러오는 중입니다.", "retryable": true }
```

| HTTP | code | 상황 | 다시 시도 |
|---|---|---|:---:|
| 400 | `INVALID_REQUEST` | 필드 누락·형식 오류 | X |
| 401 | `UNAUTHORIZED` | 토큰 없음·틀림 | X |
| 429 | `BUSY` | `batch` 또는 TTS `qa` 대기열이 가득 참. `Retry-After` 헤더 | O |
| 499 | `REQUEST_CANCELLED` | TTS 호출 연결이 끊김. 이미 연결이 없으므로 주로 로그에서 관찰 | X |
| 504 | `SYNTHESIS_TIMEOUT` | TTS 대기 또는 추론 제한 시간 초과 | 시작 전 O / 시작 후 X |
| 503 | `MODEL_NOT_READY` | 모델 적재·예열 중. `Retry-After` 헤더 / 적재 실패 | O / X |
| 500 | `INTERNAL_ERROR` | 추론 실패 | O |

- `MODEL_NOT_READY`는 두 경우가 있습니다. 모델을 불러오는 중이면 `retryable: true`와 `Retry-After`(초)가 옵니다. 준비에 실패했으면 설정을 고친 뒤 프로세스를 다시 띄워야 풀리므로 `retryable: false`이고 `Retry-After`가 없습니다. 원인은 `/health/ready`의 `reason`과 `error`에 있습니다. TTS는 `voice_bank_invalid`(목소리), `model_load_failed`(적재), `model_warmup_failed`(예열)를 구분합니다.

기능별 오류는 각 절에 적습니다.

### 상태 확인 `구현`

| 경로 | 인증 | 응답 |
|---|---|---|
| `GET /health/live` | 없음 | `200 { "status": "alive" }` (프로세스가 살아 있음) |
| `GET /health/ready` | 필요 | 모델 적재·예열이 끝나면 `200`, 아니면 `503` |

`/health/ready` 본문 (pp-stt 예, 주요 필드만):

```json
{
  "ready": true,
  "state": "ready",
  "model": "large-v3-turbo",
  "model_version": "<HF 커밋> (faster-whisper 1.2.1)",
  "device": "cuda",
  "config_id": "fw-large-v3-turbo-float16-b1-pfiller",
  "load_s": 6.1,
  "warmup_s": 0.4
}
```

- 준비 전에는 `ready: false`와 `reason`(`model_not_loaded` / `model_loading` / `model_load_failed`)이 옵니다.
- pp-tts는 여기에 `voices`(목소리 수), `voice_styles`(목소리 × 말투 수), `voice_bank_version`이 더해집니다. 모든 계열에서 참조 폴더·각 목소리의 실제 `neutral` 파일·계열별 참조 길이를 모델 적재 전에 검사합니다. 목소리가 없는 서버는 준비됨으로 응답하지 않습니다. 엔진을 직접 사용하는 코드의 첫 말투 대체 기능과 서버 준비 조건은 별개입니다.
- TTS의 `queue`에는 `qa_limit`, `batch_limit`, 각 대기 수와 실행 여부가 포함됩니다.
- `config_id`는 디코딩 설정 묶음의 이름입니다. 같은 `config_id`·`model_version`이면 같은 입력에 같은 결과가 나옵니다. 결과를 저장할 때 같이 기록하면 나중에 비교할 수 있습니다.

---

## 1. TTS (pp-tts)

Q&A 질문 음성을 만듭니다. 목소리는 페르소나별로 미리 만든 기준 음성을 복제합니다(Qwen3-TTS).

### 목소리 목록 `초안`

`GET /internal/v1/tts/voices`

**Response** `200`

```json
{
  "voice_bank_version": "62b47439b530",
  "items": [
    {
      "voice_id": "persona_attack",
      "description": "남성, 세게 몰아붙이는 말투",
      "styles": [ { "style_id": "neutral", "voice_version": "332506e74e36" } ]
    },
    { "voice_id": "persona_neutral", "description": "남성, 차분하고 또렷한 진행자 말투", "styles": [ { "style_id": "neutral", "voice_version": "2c8b607bb1ca" } ] },
    { "voice_id": "persona_skeptic", "description": "여성, 또렷하고 밝은 말투", "styles": [ { "style_id": "neutral", "voice_version": "7399b7480f2d" } ] }
  ]
}
```

- 위 값은 2026-12-06부터 쓰는 운영 은행입니다. 목소리 3개 × 말투 `neutral` 1개이고, 기준 음성은 녹음에서 잘랐습니다(만드는 법은 pp-tts README "목소리 은행"). 은행에 따라 말투가 더 있을 수 있지만 모든 목소리에 `neutral`은 있습니다.
- 성향과 목소리의 연결은 pp-core가 정합니다. 압박 질문 `persona_attack`, 우호 질문 `persona_skeptic`, 그 밖(중립)은 `persona_neutral`이고, 은행에 없는 목소리면 기본 목소리로 합성합니다(pp-core #222).
- `voice_version`은 (목소리, 말투)마다 기준 음성 + 기준 문장의 해시입니다. 기준 음성을 다시 만들면 바뀝니다. `voice_bank_version`은 전체 묶음의 해시입니다. 은행을 바꾸면 `voice_bank_version`과 바뀐 목소리의 `voice_version`이 달라집니다.

### 음성 합성 `초안`

`POST /internal/v1/tts`

**Request**

```json
{
  "text": "도입 후 상담 처리 시간이 얼마나 줄어드는지 근거가 있나요?",
  "voice_id": "persona_skeptic",
  "style_id": "neutral",
  "seed": 0
}
```

| 필드 | 규칙 |
|---|---|
| `text` | 필수, 앞뒤 공백 제거 후 1~300자. 한국어 |
| `voice_id` | 필수. 목록에 있는 값. 없으면 `404 VOICE_NOT_FOUND`(다른 목소리로 바꾸지 않음) |
| `style_id` | 선택, 기본 `neutral`. 그 목소리에 없는 말투면 `neutral`로 합성하고 응답 헤더로 알림 |
| `seed` | 선택, 기본 `0`. 같은 값이면 같은 음성 |

- 속도(`speed`)·언어 선택은 지원하지 않습니다. 지금 모델에 속도 조절이 없고, 한국어로 고정되어 있습니다.
- 질문 한 문장은 보통 300자 안입니다. 더 긴 글은 부르는 쪽이 문장 단위로 나눠 보냅니다.

**Response** `200` `audio/wav` (24kHz, 모노, 16bit PCM)

| 헤더 | 설명 |
|---|---|
| `X-Audio-Duration-Ms` | 음성 길이 |
| `X-Voice-Id`, `X-Style-Id` | 실제로 쓴 목소리·말투 |
| `X-Style-Fallback` | 요청한 말투가 없어 `neutral`로 바꿨으면 `true` |
| `X-Voice-Version` | 쓴 기준 음성의 해시 |
| `X-Config-Id` | 모델·설정 묶음 이름 |

- **같은 `text`·`voice_id`·`style_id`·`seed`에 `X-Voice-Version`·`X-Config-Id`가 같으면 같은 음성**입니다. Spring은 이 값을 키로 저장해 재사용합니다([storage.md](storage.md) 질문 음성).
- Q&A 화면에서 사용자가 기다리는 합성은 `X-Priority: qa`, 질문 풀 미리 합성은 `batch`로 보냅니다.
- TTS 제한 시간은 대기와 추론을 합산합니다. `qa`는 `PP_TTS_SYNTHESIS_TIMEOUT_S`(기본 90초), `batch`는 `PP_TTS_BATCH_SYNTHESIS_TIMEOUT_S`(기본 600초)입니다. 대기 상한은 처리 보장이 아니며 처리 속도에 따라 대기 중에도 만료될 수 있습니다.
- 시작 전에 취소·만료된 요청은 대기열에서 제거합니다. 시작 후 만료는 `504`와 `retryable: false`를 반환하며, 진행 중인 모델 추론이 끝날 때까지 실행 슬롯을 유지합니다. 이 결과는 버리므로 동일 요청을 자동 재시도하지 않습니다.
- Core는 기본 QA 제한 시간보다 긴 HTTP 120초(전체 응답 대기 125초)를 사용합니다. TTS의 QA 설정을 늘리면 Core 제한 시간도 함께 조정해야 합니다. `429`·`504` 등 실패는 질문 음성의 `FAILED` 상태와 `TTS_HTTP_{상태}` 코드로 남고 자동 재합성하지 않습니다. 사용자가 상태를 확인한 뒤 명시적 `/question-audio/{audioId}/retry`로 다시 요청합니다.
- 호스트 검증 도구 `pp-tts/scripts/verify_live.py`는 `uv sync`로 dev 의존성을 설치한 뒤 실행합니다. `--no-dev` GPU 이미지 안에서 실행하지 않습니다. 기본은 목록의 첫 목소리이며 `--voice-id`로 선택할 수 있습니다.

**Errors**: `400 INVALID_REQUEST`(빈 글), `400 TEXT_TOO_LONG`(300자 초과), `404 VOICE_NOT_FOUND`, 공통 오류

> 결정 필요: 꼬리질문처럼 첫 소리가 빨리 나와야 하는 경우의 스트리밍 합성(엔진은 지원, 첫 소리 약 0.4초). 경로·형식은 Q&A 작업을 시작할 때 정합니다.

---

## 2. STT (pp-stt)

Q&A 답변 같은 짧은 음성과 리허설 영상의 긴 음성을 **같은 모델로** 전사합니다. 분석 워커는 영상에서 음성을 뽑은 뒤 이 API를 부릅니다(워커가 따로 Whisper를 돌리지 않습니다).

말소리가 없는 구간은 부르는 쪽이 VAD로 걸러 보냅니다. 서버는 VAD를 하지 않고, 남은 무음·잡음에서 생기는 환각만 규칙으로 버립니다.

### 음성 전사 `초안`

`POST /internal/v1/stt` (`multipart/form-data`)

| 파트 | 필수 | 설명 |
|---|:---:|---|
| `audio` | O | WAV(`audio/wav`), **16kHz · 모노 · 16bit PCM**. 다른 형식은 부르는 쪽이 변환합니다 |
| `language` | | `ko` / `en`. 기본 `ko` |
| `hotwords` | | 자료에 나오는 고유명사·용어. 쉼표 구분, 합쳐서 200자 이하. 인식 힌트로만 씀 |
| `prev_text` | | 앞 구간의 마지막 한두 문장. 긴 음성을 나눠 보낼 때 문맥 유지용 |

| `X-Priority` | 최대 길이 | 용도 |
|---|---|---|
| `qa` | 3분 | Q&A 답변. 바로 응답 |
| `batch` (기본) | 60분 | 리허설 영상. L4 기준 30분 음성 약 30초(실측 1회) |

- 브라우저가 webm으로 올리는 음성(예: [api/qa.md](../api/qa.md) 음성 답변)은 STT에 보내기 전에 WAV 16kHz로 바꿔야 합니다.

  > 결정 필요: 변환을 브라우저(pp-client, 실시간 PCM과 같은 코드)에서 할지 Spring(ffmpeg)에서 할지. pp-stt GPU 이미지에는 디코더를 넣지 않는 것이 기본안입니다.

- 60분 넘는 영상은 부르는 쪽이 60분 이하로 나누고, 뒤 조각에 `prev_text`를 넣습니다. 결과 시각은 조각 시작 기준이므로 부르는 쪽이 오프셋을 더합니다.
- 응답 시간 상한은 부르는 쪽이 정합니다(권장: `qa` 10초, `batch` 음성 길이의 1/10 + 30초).

**Response** `200`

```json
{
  "language": "ko",
  "duration_ms": 41000,
  "text": "파일럿 기준으로 평균 처리 시간이 삼십 퍼센트 줄었습니다",
  "segments": [
    { "start_ms": 0, "end_ms": 4200, "text": "파일럿 기준으로 평균 처리 시간이", "confidence": 0.93 }
  ],
  "words": [
    { "word": "파일럿", "start_ms": 120, "end_ms": 640, "prob": 0.97 }
  ],
  "tags_supported": false,
  "tags": [],
  "raw_text": "파일럿 기준으로 평균 처리 시간이 삼십 퍼센트 줄었습니다",
  "quality": {
    "avg_logprob": -0.21,
    "speech_ratio": 0.88,
    "low_conf_word_ratio": 0.03,
    "dropped_segments": 0
  },
  "config_id": "fw-large-v3-turbo-float16-b1-pfiller",
  "model_version": "<HF 커밋> (faster-whisper 1.2.1)"
}
```

| 필드 | 설명 |
|---|---|
| `text` | 화면용 전사. 필러 태그는 빼고, 모델이 글자로 쓴 필러("어", "음")는 남김 |
| `segments` | 버리지 않고 남긴 구간. `confidence`는 구간 평균 로그확률을 0~1로 바꾼 값(`exp(avg_logprob)`). Spring `transcript_segments`에 그대로 저장 가능 |
| `words` | 어절(띄어쓰기 단위). 시각은 앞으로만 감. `prob`는 어절 안 가장 낮은 토큰 확률. 발화 속도·휴지 계산용 |
| `tags_supported` | 필러·반복 태그를 내는 모델인지 |
| `tags` | `[{ "tag": "<uh>", "kind": "filler", "word": "어", "start_ms", "end_ms" }]`. `kind`: `filler` / `repeat` / `laugh` / `other` |
| `raw_text` | 태그를 제자리에 둔 전사(`있었<repeat> 있었습니다`). 태그가 없으면 `text`와 같음 |
| `quality.speech_ratio` | 남긴 구간이 음성 전체에서 차지하는 비율 |
| `quality.dropped_segments` | 환각 규칙으로 버린 구간 수 |

- **`tags_supported: false`이면 필러 지표는 "측정 불가"** 로 둡니다. 태그가 비었다고 필러 0회로 보지 않습니다.
- 지금 기본 모델(`large-v3-turbo`)은 태그를 내지 않습니다. 태그 모델(SeloWhisper)은 pp-stt#4 변환이 끝나면 설정으로 바꿉니다.

**Errors**

| HTTP | code | 상황 |
|---|---|---|
| 400 | `UNSUPPORTED_FILE_TYPE` | WAV가 아니거나 16kHz·모노·16bit가 아님 |
| 400 | `AUDIO_TOO_LONG` | 우선순위별 최대 길이 초과 |
| 422 | `NO_SPEECH` | 전체에 남은 말소리가 없음(빈 음성, 무음, 환각만 있음) |
| | 공통 오류 | |

### 판정용 전사 txt

pp-core 평가표 판정(`TimedTranscript`)은 `[시작초-끝초] 문장` 한 줄 = 한 구간 형식을 받습니다. 이 txt는 **pp-core가 저장한 `transcript_segments`(ms)로 만듭니다.** STT는 위 JSON만 돌려줍니다.

---

## 3. 실시간 음성 (pp-stt WebSocket) `보류`

메시지 형식은 [#1 (RT-01)](https://github.com/Pitch-Pulse/pp-docs/issues/1)에서 정합니다. 여기에는 pp-stt 쪽이 필요로 하는 조건만 적습니다.

| 항목 | pp-stt 쪽 조건·제안 |
|---|---|
| 접속 경로 | pp-stt가 `/ws/live`를 엽니다. GPU 서버는 외부 인바운드를 열지 않으므로, 브라우저가 붙는 `wss://` 주소는 서비스 호스트 앞단(터널·리버스 프록시)이 받아 GPU 서버로 넘깁니다. Spring이 주는 `wsUrl`은 그 공개 주소입니다 |
| 오디오 | 바이너리 프레임, 16kHz · 모노 · s16le. 프레임마다 순번과 세션 기준 시작 샘플 위치가 있어야 합니다(VAD로 빠진 무음 뒤에도 시각을 맞추기 위해) |
| VAD | 클라이언트(pp-client#12)가 합니다. 발화 시작·끝을 메시지로 알려 주면 pp-stt는 발화 단위로 확정 결과를 냅니다 |
| 결과 | `partial`(중간, 바뀔 수 있음)과 `final`(확정, 한 번만)을 구분. 시각은 세션 기준 ms. 필드는 위 2절과 같은 이름을 씁니다 |
| 입장권 | pp-stt가 검증합니다. 필요한 것: 서명 방식(예: HS256 JWT), 키를 pp-stt에 주는 방법(환경 변수), 담기는 값(user·project·rehearsal·session, 만료, 허용 origin), 재사용 판단 기준 |
| 우선순위 | 실시간 전사는 `qa`와 같은 등급으로 처리합니다. 영상 전사(`batch`)보다 먼저 |

> 결정 필요: 운율(속도·휴지·성량·억양)은 PCM이 필요합니다. pp-stt는 전사만 하므로, 운율을 계산하는 쪽이 PCM을 어떻게 받을지(연결 계층이 사본을 넘기는지, 같은 스트림을 따로 받는지) #1과 pp-core#34에서 정합니다.

---

## 4. OCR 운영 API (pp-ocr) `구현`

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
