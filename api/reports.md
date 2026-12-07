# 분석 · 리포트

리허설 하나에 리포트가 여러 번(버전) 생길 수 있습니다. 분석은 Python 워커가 측정하고, Spring AI가 해석합니다.

관련 엔티티: `Report`, `ReportMetric`, `ChecklistResult`, `TranscriptSegment`, `AnalysisEvent` (pp-core `domain/report`)

## 실시간 회차에서 구현된 경로

CLOSED 회차에서 발표자가 `POST /api/v1/rehearsals/{id}/reports`에 `{"version":1}`을 보내면 HTTP 202와 리포트 ID를 받는다. 같은 입력 버전은 중복 생성을 막는다. 확정 평가표·전사·원본 로그·음향 집계를 스냅샷으로 보관한다. Core가 비전·음성·체크리스트를 처리하며 실시간 분석 단계는 QUEUED → MEASURING → INTERPRETING → COMPLETED 또는 FAILED다. 실패본은 `POST /api/v1/reports/{id}/retry`로 재시도한다.

멤버는 회차의 리포트 목록과 `/api/v1/reports/{id}` 상세, 하위 `/transcript`, `/timeline`, `/events`를 조회한다. 상세에는 analyses, metrics, checklist, inputSnapshot이 있다. overallScore와 개별 지표는 측정 자료에 따라 null이 될 수 있다. 시간은 원본 밀리초다. 아래 배치 분석 초안과 구분해 적용한다. [Core 구현](https://github.com/Pitch-Pulse/pp-core/pull/227)

영역 점수(비언어·음성·언어)의 JSON 형식, 측정 기준, 시각 기준은 [report-scores.md](report-scores.md)를 따른다.

## 진행 단계 (`stage`)

```
QUEUED → EXTRACTING → TRANSCRIBING → MEASURING → INTERPRETING → COMPLETED
                                                              ↘ FAILED (어느 단계에서든)
```

| 값 | 하는 곳 | 뜻 |
|---|---|---|
| `QUEUED` | Spring | 작업 대기 |
| `EXTRACTING` | 워커 | 영상에서 음성 추출 |
| `TRANSCRIBING` | 워커 | 영상에서 뽑은 음성을 pp-stt로 전사 ([internal/fastapi.md 2절](../internal/fastapi.md#2-stt-pp-stt)) |
| `MEASURING` | 워커 | 음성·비언어 지표 계산 |
| `INTERPRETING` | Spring AI | 평가항목 체크, 코칭 문장, 요약 |
| `COMPLETED` | — | 완료 |
| `FAILED` | — | 실패. `errorCode` 참고 |

> 결정 필요: `Report` 엔티티에 `stage` 컬럼 추가 (architecture-communication.md 9장)

## 공통 객체

### Report (요약)

```json
{
  "id": 123,
  "rehearsalId": 45,
  "version": 1,
  "stage": "COMPLETED",
  "overallScore": 82.0,
  "errorCode": null,
  "evaluationTableId": 7,
  "evaluationVersion": "v1",
  "startedAt": "2026-11-08T05:21:00Z",
  "completedAt": "2026-11-08T05:27:00Z",
  "createdAt": "2026-11-08T05:20:00Z"
}
```

### Report (상세)

요약 필드에 아래가 더해집니다.

```json
{
  "...": "요약 필드",
  "summary": "핵심 메시지 전달은 명확하지만 후반부 발화 속도가 빨라집니다. ...",
  "metrics": [
    {
      "metricCode": "SPEECH_RATE",
      "score": 72.0,
      "numericValue": 395.0,
      "unit": "syllables_per_min",
      "measurable": true,
      "unmeasurableReason": null
    },
    {
      "metricCode": "FRONT_GAZE",
      "score": null,
      "numericValue": null,
      "unit": "ratio",
      "measurable": false,
      "unmeasurableReason": "VISION_FEATURES_MISSING"
    }
  ],
  "checklist": [
    {
      "id": 900,
      "elementId": 700,
      "itemCode": "A-1",
      "itemName": "사업 목표 및 추진 전략의 적정성",
      "elementName": "현행 시스템 문제점 언급",
      "status": "EXPLAINED",
      "basis": "NEED_OR_PLAN",
      "startMs": 61000,
      "endMs": 75000,
      "quote": "현재 상담 시스템은 ...",
      "note": "문제점과 개선 방향을 함께 설명함",
      "changeReason": null
    }
  ]
}
```

| 필드 | 설명 |
|---|---|
| `metrics[].metricCode` | 지표 코드. 목록은 아래 "지표 코드" 참고 |
| `checklist[].status` | `EXPLAINED` (설명함) / `WEAK` (약함) / `ABSENT` (없음) / `UNVERIFIED` (판단 불가) |
| `checklist[].basis` | `METHOD` / `NEED_OR_PLAN` / `CREDENTIAL` / `UNRELATED` |
| `checklist[].changeReason` | 사용자가 판정을 바꿨을 때 사유 |

### 지표 코드 `초안`

| 코드 | 의미 | 단위 |
|---|---|---|
| `SPEECH_RATE` | 발화 속도 | `syllables_per_min` |
| `PAUSE` | 휴지(멈춤) | `ms` |
| `PITCH_VARIATION` | 억양 변화 | `semitone` |
| `VOLUME` | 성량 | `db` |
| `FILLER` | 필러("음", "어") | `count_per_min` |
| `FRONT_GAZE` | 정면 유지율 | `ratio` |
| `GESTURE` | 제스처량 | `ratio` |
| `TOPIC_RELEVANCE` | 주제 관련성 (LLM) | `score` |
| `REQUIRED_COVERAGE` | 필수 전달 항목 충족 (LLM) | `ratio` |

> 결정 필요: 지표 목록과 단위는 Python 측정 담당과 확정해야 함. 필러는 PoC 후 결정

---

## 분석 요청 `초안`

`POST /api/v1/rehearsals/{rehearsalId}/reports`

- 권한: 발표자 본인
- 영상 업로드가 `READY`여야 합니다. 새 버전 리포트를 만들고 바로 `202`를 돌려줍니다.

**Request**

```json
{ "evaluationTableId": 7 }
```

| 필드 | 규칙 |
|---|---|
| `evaluationTableId` | 선택. 생략하면 프로젝트의 최신 `CONFIRMED` 평가표. 없으면 체크리스트 없이 분석 |

**Response** `202`: `Report` (요약, `stage: QUEUED`)

**Errors**: `409 VIDEO_NOT_READY`, `409 ANALYSIS_IN_PROGRESS`, `400 EVALUATION_TABLE_NOT_CONFIRMED`

## 진행 상태 구독 (SSE) `초안`

`GET /api/v1/reports/{reportId}/events`

- 권한: 프로젝트 멤버
- `Accept: text/event-stream`. 연결하면 현재 단계를 한 번 보내고, 바뀔 때마다 보냅니다. `completed`나 `failed`를 보내면 서버가 연결을 닫습니다.

| event | data |
|---|---|
| `stage` | `{ "reportId": 123, "stage": "TRANSCRIBING", "progress": 0.4 }` |
| `completed` | `{ "reportId": 123 }` |
| `failed` | `{ "reportId": 123, "errorCode": "NO_AUDIO" }` |

```
event: stage
data: {"reportId":123,"stage":"TRANSCRIBING","progress":0.4}

event: completed
data: {"reportId":123}
```

`progress`는 0~1, 선택 필드입니다. SSE 없이 `GET /reports/{id}`를 폴링해도 같은 정보를 얻을 수 있습니다.

### 실패 코드 `초안`

| errorCode | 뜻 | 다시 시도 |
|---|---|---|
| `NO_AUDIO` | 음성이 없음 | 불가 |
| `VIDEO_DECODE_FAILED` | 영상을 읽을 수 없음 | 불가 |
| `VIDEO_TOO_LONG` | 허용 길이 초과 | 불가 |
| `STT_FAILED` | 전사 실패 | 가능 |
| `INTERPRET_FAILED` | LLM 해석 실패 | 가능 |
| `TIMEOUT` | 처리 시간 초과 | 가능 |

## 리포트 목록 (리허설별) `초안`

`GET /api/v1/rehearsals/{rehearsalId}/reports`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{ "items": [ /* Report 요약, version 내림차순 */ ] }
```

## 리포트 조회 `초안`

`GET /api/v1/reports/{reportId}`

- 권한: 프로젝트 멤버
- 완료 전에는 상세 필드가 비어 있고 `stage`만 의미가 있습니다.

**Response** `200`: `Report` (상세)

## 전사문 조회 `초안`

`GET /api/v1/reports/{reportId}/transcript`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{
  "items": [
    { "sequenceNo": 1, "startMs": 0, "endMs": 4200, "text": "안녕하십니까, ...", "confidence": 0.94 }
  ]
}
```

## 타임라인 (구간별 측정값·코칭) `초안`

`GET /api/v1/reports/{reportId}/timeline`

- 권한: 프로젝트 멤버
- 영상 시점과 연결된 문제 구간과 코칭 문장입니다.

**Query**

| 이름 | 설명 |
|---|---|
| `eventType` | 선택. `METRIC` / `FEEDBACK` |
| `metricCode` | 선택 |

**Response** `200`

```json
{
  "items": [
    {
      "sequenceNo": 1,
      "eventType": "METRIC",
      "metricCode": "SPEECH_RATE",
      "startMs": 134000,
      "endMs": 152000,
      "numericValue": 430.0,
      "unit": "syllables_per_min",
      "feedback": null,
      "payload": { "level": "TOO_FAST" }
    },
    {
      "sequenceNo": 2,
      "eventType": "FEEDBACK",
      "metricCode": "SPEECH_RATE",
      "startMs": 134000,
      "endMs": 152000,
      "numericValue": null,
      "unit": null,
      "feedback": "도입 효과를 설명한 뒤 한 박자 쉬면 숫자와 메시지를 이해하기 쉬워집니다.",
      "payload": {}
    }
  ]
}
```

## 체크리스트 판정 수정 `초안`

`PATCH /api/v1/reports/{reportId}/checklist/{checklistResultId}`

- 권한: 발표자 본인
- LLM 판정을 사용자가 바로잡을 때 씁니다. 사유는 필수입니다.

**Request**

```json
{ "status": "WEAK", "changeReason": "예시만 들고 근거 수치는 없음" }
```

**Response** `200`: 체크리스트 항목 하나

> 결정 필요: 판정을 바꾸면 `overallScore`를 다시 계산할지

---

## 회차 비교 `초안`

`GET /api/v1/projects/{projectId}/trends`

- 권한: 프로젝트 멤버
- 같은 프로젝트 안의 완료된 리포트만 비교합니다. 리허설마다 가장 최근 버전 리포트를 씁니다.

**Query**

| 이름 | 설명 |
|---|---|
| `presenterId` | 선택. 생략하면 요청한 사용자 |
| `metricCodes` | 선택. 쉼표 구분. 예: `SPEECH_RATE,FRONT_GAZE` |

**Response** `200`

```json
{
  "projectId": 12,
  "presenterId": 1,
  "points": [
    {
      "rehearsalId": 43,
      "rehearsalTitle": "1차 리허설",
      "reportId": 120,
      "completedAt": "2026-10-20T05:00:00Z",
      "overallScore": 61.0,
      "metrics": { "SPEECH_RATE": 55.0, "FRONT_GAZE": 70.0 }
    }
  ]
}
```
