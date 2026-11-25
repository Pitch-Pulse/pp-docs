# 자료

RFP, 제안서, 발표자료, 경쟁사 자료를 프로젝트에 등록합니다. 파일은 S3에 직접 올리고([공통 규칙 7](../conventions.md#7-파일-업로드)), PDF·PPTX는 등록 후 pp-ocr이 글자를 뽑습니다([internal/mq.md](../internal/mq.md#2-ocr-구현)).

관련 엔티티: `ProjectDocument` (pp-core `domain/project`)

## 공통 객체

### Document

```json
{
  "id": 40,
  "projectId": 12,
  "documentType": "RFP",
  "title": "OO은행 차세대 상담 플랫폼 RFP",
  "status": "ACTIVE",
  "uploadStatus": "READY",
  "extractStatus": "SUCCEEDED",
  "originalFilename": "rfp.pdf",
  "contentType": "application/pdf",
  "fileSizeBytes": 5033164,
  "hasText": true,
  "replacesDocumentId": null,
  "uploadedBy": { "id": 1, "displayName": "김지민" },
  "createdAt": "2026-11-08T01:00:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `documentType` | `RFP` / `PROPOSAL` / `PRESENTATION` / `COMPETITOR` |
| `status` | `ACTIVE` / `REPLACED` (새 버전으로 교체됨) |
| `uploadStatus` | `PENDING` / `READY` / `FAILED` |
| `extractStatus` | 글자 추출 상태. `NONE` / `QUEUED` / `RUNNING` / `SUCCEEDED` / `PARTIAL_FAILED` / `FAILED` |
| `hasText` | 추출 또는 직접 입력한 본문이 있는지 |
| `replacesDocumentId` | 이 자료가 교체한 이전 자료 ID |

> 결정 필요: `uploadStatus`, `extractStatus`는 지금 엔티티에 없음. 추가할지, 다른 방식으로 표현할지

---

## 자료 목록 `초안`

`GET /api/v1/projects/{projectId}/documents`

- 권한: 프로젝트 멤버

**Query**

| 이름 | 설명 |
|---|---|
| `documentType` | 선택 |
| `includeReplaced` | 선택. 기본 `false`. 교체된 이전 버전까지 볼 때 `true` |

**Response** `200`

```json
{ "items": [ /* Document */ ] }
```

## 자료 등록 (업로드 URL 발급) `초안`

`POST /api/v1/projects/{projectId}/documents`

- 권한: `PRESENTER`
- 파일 없이 글만 등록할 때(제안 전략 직접 입력)는 `file` 대신 `textContent`를 보냅니다. 이 경우 바로 `READY`가 됩니다.

**Request**: 파일 업로드

```json
{
  "documentType": "RFP",
  "title": "OO은행 차세대 상담 플랫폼 RFP",
  "file": {
    "filename": "rfp.pdf",
    "contentType": "application/pdf",
    "sizeBytes": 5033164
  },
  "replacesDocumentId": null
}
```

**Request**: 글 직접 입력

```json
{
  "documentType": "PROPOSAL",
  "title": "제안 전략 메모",
  "textContent": "핵심 차별점은 ..."
}
```

| 필드 | 규칙 |
|---|---|
| `title` | 필수, 200자 이하 |
| `file.contentType` | `application/pdf`, `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| `file.sizeBytes` | 최대 크기 결정 필요 (예: 50MB) |

**Response** `201`

```json
{
  "document": { /* Document, uploadStatus: PENDING */ },
  "upload": {
    "uploadUrl": "https://s3...",
    "method": "PUT",
    "headers": { "Content-Type": "application/pdf" },
    "expiresAt": "2026-11-25T03:15:00Z"
  }
}
```

글 직접 입력이면 `upload`는 `null`입니다.

**Errors**: `400 UNSUPPORTED_FILE_TYPE`, `400 FILE_TOO_LARGE`

## 업로드 완료 `초안`

`POST /api/v1/documents/{documentId}/upload-complete`

- 권한: 업로드한 사용자
- Spring이 S3 파일을 확인하고 해시·크기를 기록한 뒤 OCR 작업을 요청합니다.

**Request**: 없음

**Response** `200`: `Document` (`uploadStatus: READY`, `extractStatus: QUEUED`)

**Errors**: `409 UPLOAD_NOT_FOUND` (S3에 파일 없음)

## 자료 조회 `초안`

`GET /api/v1/documents/{documentId}`

- 권한: 프로젝트 멤버

**Response** `200`: `Document` + `downloadUrl`

```json
{
  "...": "Document 필드",
  "downloadUrl": "https://s3..."
}
```

## 자료 본문(추출 텍스트) 조회 `초안`

`GET /api/v1/documents/{documentId}/text`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{
  "documentId": 40,
  "extractStatus": "SUCCEEDED",
  "pages": [
    { "pageNo": 1, "text": "1. 사업 개요 ..." }
  ]
}
```

> 결정 필요: 페이지 단위로 줄지, `textContent` 하나로 줄지. 평가표의 `sourceLineStart`/`sourceLineEnd`와 맞춰야 함

## 자료 삭제 `초안`

`DELETE /api/v1/documents/{documentId}`

- 권한: 업로드한 사용자, 프로젝트 생성자

**Response** `204`

**Errors**: `409 DOCUMENT_IN_USE` (확정된 평가표나 리포트가 참조 중)
