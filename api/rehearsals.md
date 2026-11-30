# 리허설 · 영상

프로젝트에서 기존 영상 파일을 등록하면 `UPLOAD` 리허설이 생성됩니다. Client는 영상 원본을 Core에 전송하고 Core는 Mac mini의 파일시스템에 저장합니다. 실시간 녹화의 파일 저장 흐름은 [실시간 영상·비전 로그 계약](../internal/live-artifacts.md)을 참고합니다.

## 영상 리허설 등록

`POST /api/v1/projects/{projectId}/rehearsals`

프로젝트 생성자 또는 활성 발표자가 등록할 수 있습니다. 로그인한 등록자가 이 리허설의 발표자가 됩니다.

```json
{
  "title": "3차 리허설",
  "filename": "rehearsal3.mp4",
  "contentType": "video/mp4",
  "sizeBytes": 24351876,
  "consent": true
}
```

| 필드 | 규칙 |
|---|---|
| `title` | 필수, 앞뒤 공백 제거 후 최대 200자 |
| `filename` | 필수, 최대 255자 |
| `contentType` | `video/mp4` 또는 `video/webm` |
| `sizeBytes` | 실제 파일 크기. 기본 상한 50 MiB (`PP_REHEARSAL_VIDEO_MAX_BYTES`) |
| `consent` | 영상 저장 동의, `true` 필수 |

`201` 응답에는 리허설 ID와 아래 영상 기록 필드가 있으며 `uploadStatus`는 `PENDING`, `durationMs`는 `null`입니다. 등록 실패 시 동의 누락은 `400 CONSENT_REQUIRED`, 용량 초과는 `413 VIDEO_TOO_LARGE`, 지원하지 않는 형식은 `415 UNSUPPORTED_VIDEO_TYPE`을 반환합니다.

## 영상 전송

`PUT /api/v1/rehearsals/{rehearsalId}/video`

발표자 본인이 등록 때 지정한 `Content-Type`으로 영상 바이트를 요청 본문에 담아 전송합니다. Core는 크기와 영상 트랙, 재생 시간을 확인하고 원본을 저장한 뒤 DB의 상대 저장 키와 업로드 상태를 반영합니다.

```json
{
  "id": 45,
  "title": "3차 리허설",
  "filename": "rehearsal3.mp4",
  "contentType": "video/mp4",
  "sizeBytes": 24351876,
  "durationMs": 612000,
  "uploadStatus": "READY"
}
```

성공하면 `200`을 반환합니다. 이미 저장된 같은 ID의 전송 요청은 기존 `READY` 기록을 반환합니다. 실패한 전송은 등록한 ID로 다시 요청할 수 있습니다. 전송 중 파일 크기 불일치는 `409 VIDEO_SIZE_MISMATCH`, 동시 전송은 `409 VIDEO_UPLOADING`, 영상으로 읽을 수 없으면 `422 INVALID_VIDEO`를 반환합니다.

## 업로드 리허설 목록

`GET /api/v1/projects/{projectId}/rehearsals`

프로젝트 생성자와 활성 멤버가 사용할 수 있습니다. `200` 응답의 `items`는 위 영상 기록과 같은 형식이며 최근 등록 순으로 정렬합니다. `uploadStatus`는 `PENDING`, `UPLOADING`, `READY`, `FAILED` 중 하나입니다. `maxVideoBytes`는 해당 환경의 최대 업로드 크기입니다. `READY`인 원본을 이후 전사 처리 단계에서 사용할 수 있습니다.

---

## 리허설 상세 응답 모델 `초안`

### Rehearsal

```json
{
  "id": 45,
  "projectId": 12,
  "title": "3차 리허설",
  "sourceType": "UPLOAD",
  "presenter": { "id": 1, "displayName": "김지민" },
  "video": {
    "uploadStatus": "READY",
    "originalFilename": "rehearsal3.mp4",
    "contentType": "video/mp4",
    "fileSizeBytes": 524288000,
    "durationMs": 612000
  },
  "visionFeaturesUploaded": true,
  "latestReport": { "id": 123, "version": 1, "stage": "COMPLETED", "overallScore": 82.0 },
  "startedAt": null,
  "endedAt": null,
  "createdAt": "2026-11-08T05:00:00Z",
  "updatedAt": "2026-11-08T05:20:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `sourceType` | `UPLOAD` / `LIVE` |
| `video.uploadStatus` | `PENDING` / `UPLOADING` / `READY` / `FAILED` |
| `latestReport` | 가장 최근 리포트 요약. 없으면 `null` |
| `startedAt`, `endedAt` | `LIVE`일 때만 |

## 리허설 조회 `초안`

`GET /api/v1/rehearsals/{rehearsalId}`

- 권한: 프로젝트 멤버

**Response** `200`: `Rehearsal` + 재생용 URL

```json
{
  "...": "Rehearsal 필드",
  "video": { "...": "...", "playbackUrl": "https://s3..." }
}
```

## 리허설 수정 `초안`

`PATCH /api/v1/rehearsals/{rehearsalId}`

- 권한: 발표자 본인

**Request**

```json
{ "title": "3차 리허설 (최종)" }
```

**Response** `200`: `Rehearsal`

## 리허설 삭제 `초안`

`DELETE /api/v1/rehearsals/{rehearsalId}`

- 권한: 발표자 본인, 프로젝트 생성자
- 영상·리포트도 함께 삭제됩니다.

**Response** `204`

**Errors**: `409 ANALYSIS_IN_PROGRESS`

---

## 실시간 리허설 `보류`

FR-04 채택 시 사용합니다. 자세한 흐름은 `pp-core/docs/architecture-communication.md` 4.4, 5.5를 봅니다.

### 실시간 세션 시작

`POST /api/v1/rehearsals/{rehearsalId}/live-session`

- 리허설은 `sourceType: LIVE`로 먼저 생성합니다(`video` 생략).

**Response** `201`

```json
{
  "wsUrl": "wss://ai.example.com/ws/live",
  "ticket": "eyJ...",
  "ticketExpiresAt": "2026-11-25T03:01:00Z",
  "thresholds": { "speechRateMax": 380, "silenceMaxMs": 3000 }
}
```

`ticket`은 60초만 유효합니다. React가 `wss://.../ws/live?ticket={ticket}`으로 FastAPI에 직접 연결합니다.

### 실시간 세션 종료

`POST /api/v1/rehearsals/{rehearsalId}/live-session/end`

**Response** `200`: `Rehearsal` + 녹화 영상·특징 파일 업로드 URL. 녹화·특징 파일을 해당 저장소로 전송합니다.
