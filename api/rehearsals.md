# 리허설 · 영상

현재 구현 범위와 로컬 E2E 우선순위는 [개발 현황과 실시간 리허설 구현 계획](../development-status.md)을 참고합니다.

리허설은 영상 업로드(`UPLOAD`) 또는 실시간 녹화(`LIVE`)로 만듭니다. 영상과 비언어 특징 파일은 브라우저가 S3에 직접 올립니다.

관련 엔티티: `Rehearsal`, `Video` (pp-core `domain/rehearsal`)

## 흐름 (영상 업로드)

```
1. POST /projects/{id}/rehearsals          → 리허설 생성 + 업로드 URL 2개
2. PUT  (S3) 영상                           ┐ 동시에
   MediaPipe → PUT (S3) 비언어 특징 파일      ┘
3. POST /rehearsals/{id}/video/complete    → 업로드 완료
4. POST /rehearsals/{id}/reports           → 분석 요청 (reports.md)
```

## 공통 객체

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

---

## 리허설 목록 `초안`

`GET /api/v1/projects/{projectId}/rehearsals`

- 권한: 프로젝트 멤버

**Query**

| 이름 | 설명 |
|---|---|
| `presenterId` | 선택. 특정 발표자만 |
| `page`, `size`, `sort` | 기본 `createdAt,desc` |

**Response** `200`: `Rehearsal` 페이지 목록

## 리허설 생성 `초안`

`POST /api/v1/projects/{projectId}/rehearsals`

- 권한: `PRESENTER`. 요청한 사람이 발표자가 됩니다.
- 영상 분석 동의가 있어야 생성됩니다.

**Request**

```json
{
  "title": "3차 리허설",
  "sourceType": "UPLOAD",
  "consent": true,
  "video": {
    "filename": "rehearsal3.mp4",
    "contentType": "video/mp4",
    "sizeBytes": 524288000
  }
}
```

| 필드 | 규칙 |
|---|---|
| `title` | 필수, 200자 이하 |
| `consent` | 필수, `true`여야 함 |
| `video.contentType` | `video/mp4`, `video/webm`, `video/quicktime` |
| `video.sizeBytes` | 최대 크기 결정 필요 |

**Response** `201`

```json
{
  "rehearsal": { /* Rehearsal, video.uploadStatus: PENDING */ },
  "videoUpload": {
    "uploadUrl": "https://s3...",
    "method": "PUT",
    "headers": { "Content-Type": "video/mp4" },
    "expiresAt": "2026-11-25T04:00:00Z"
  },
  "visionFeaturesUpload": {
    "uploadUrl": "https://s3...",
    "method": "PUT",
    "headers": { "Content-Type": "application/json" },
    "expiresAt": "2026-11-25T04:00:00Z"
  }
}
```

**Errors**: `400 CONSENT_REQUIRED`, `400 UNSUPPORTED_FILE_TYPE`, `400 FILE_TOO_LARGE`

> 결정 필요: 동의 내역을 어디에 저장할지 (지금 엔티티에 필드 없음). 큰 영상은 S3 multipart 업로드가 필요할 수 있음

## 영상 업로드 완료 `초안`

`POST /api/v1/rehearsals/{rehearsalId}/video/complete`

- 권한: 발표자 본인
- Spring이 S3에서 영상과 비언어 특징 파일이 있는지 확인합니다. 특징 파일이 없어도 완료 처리하고, 분석 때 비언어 지표만 "측정 불가"가 됩니다.

**Request**

```json
{ "durationMs": 612000 }
```

**Response** `200`: `Rehearsal` (`video.uploadStatus: READY`)

**Errors**: `409 UPLOAD_NOT_FOUND`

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

**Response** `200`: `Rehearsal` + 녹화 영상·특징 파일 업로드 URL (리허설 생성 응답과 같은 형식). 이후 흐름은 업로드와 같습니다.
