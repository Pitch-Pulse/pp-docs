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

## 실시간 리허설 · FR-04

프로젝트의 발표자가 `POST /api/v1/live/projects/{projectId}/sessions`에 녹화 동의를 보내 회차를 만든다. 시작과 입장권 발급은 세션 ID를 사용한다. 브라우저는 발급된 wsUrl에 연결하고 첫 JSON 프레임에 입장권을 담는다. 일시정지 중에도 원본 시간축은 계속된다.

종료 시 STT와 Core에 동일한 마지막 청크 번호를 보내고, Core가 연속 저장을 확인한 뒤 CLOSED가 된다. 영상과 비전 로그는 각각 업로드를 확인한다. 세션 조회의 reportId는 가장 최근 완료한 실시간 분석 리포트 ID이며 완료본이 없으면 null이다.

[메시지 순서와 공통 fixture](../internal/live-protocol.md) · [저장·조회 계약](../internal/live-artifacts.md) · [리포트](reports.md)

## 회차 공유와 영상 개별 삭제

라이브 세션 생성과 업로드 회차 등록 요청에 선택 필드 `sharing`을 보낼 수 있다. 필드를 생략하면 기존 회차와 같이 현재 프로젝트 멤버에게 공개한다. 선택한 회차는 지정한 활성 멤버와 그 회차의 발표자가 볼 수 있다. 회차를 생성한 뒤에도 기록 화면에서 수정할 수 있다.

```json
{"scope":"SELECTED","userIds":[12,18]}
```

| 요청 | 동작 |
| --- | --- |
| `GET /api/v1/rehearsals/{id}/sharing` | 발표자가 관리하는 회차의 현재 범위와 사용자 ID 배열을 반환한다. |
| `PUT /api/v1/rehearsals/{id}/sharing` | 위 JSON으로 대상을 교체한다. 선택 목록이 비면 발표자만 본다. 전체 공유에는 `{"scope":"PROJECT","userIds":[]}`를 보낸다. 다른 프로젝트 멤버나 탈퇴한 사용자를 포함하면 400을 반환한다. |
| `DELETE /api/v1/rehearsals/{id}/video` | 발표자가 영상 원본과 재생본을 개별 삭제한다. 성공과 재요청은 204다. 영상 저장·변환·전사·리포트 분석 중에는 409 `VIDEO_IN_USE`를 반환한다. |

공유 대상에서 제외한 멤버는 회차 목록, 영상, 전사, 댓글과 리포트를 열 수 없다. 프로젝트에서 탈퇴하면 해당 프로젝트에서 받은 회차별 공유 권한도 해제된다. 영상 개별 삭제 후 목록에는 `videoDeleted: true`가 표시되고 기존 회차, 전사, 리포트는 계속 조회할 수 있다.
