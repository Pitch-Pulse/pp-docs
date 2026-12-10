# 자료

RFP(제안요청서), 제안서, 발표자료, 경쟁사 자료를 프로젝트에 등록합니다. 파일은 서명 URL로 S3에 직접 올리고([공통 규칙 7](../conventions.md#7-파일-업로드)), RFP·제안서·발표자료·경쟁사 자료 파일은 업로드가 확인되면 pp-ocr이 글자를 뽑습니다([internal/mq.md](../internal/mq.md#2-ocr-구현)).

관련 코드: pp-core `domain/project` (`ProjectDocument`, `DocumentExtraction`, `DocumentPage`, `DocumentService`, `DocumentController`)

> 업로드한 사용자는 Access Token의 사용자입니다. 자료 API는 프로젝트 권한(PRESENTER 쓰기, REVIEWER 읽기)을 검사합니다([internal/live-auth.md](../internal/live-auth.md#권한)). 로그인 기능이 꺼진 환경에서만 임시 `X-User-Id` 헤더로 업로더를 받습니다.

## 흐름

```
1. POST /projects/{projectId}/documents       → 문서 PENDING + 업로드 URL
2. PUT  {uploadUrl}  (브라우저 → S3)           → headers를 그대로 붙여 보냄
3. POST /documents/{documentId}/upload-complete → ACTIVE·READY, extractStatus QUEUED (OCR 요청)
4. GET  /documents/{documentId}                → extractStatus 확인 (SUCCEEDED 등)
5. GET  /documents/{documentId}/text           → 페이지별 본문
```

- 업로드를 확인하기 전 문서는 `PENDING`입니다. 같은 종류의 기존 자료를 밀어내지 않고 목록에도 나오지 않습니다.
- 교체 업로드도 완료될 때까지 이전 버전이 계속 쓰입니다. 완료되면 이전 버전은 `REPLACED`가 됩니다.
- OCR은 비동기입니다. 업로드 완료 응답은 OCR을 기다리지 않습니다. 상태는 조회 API로 확인합니다.
- 발표자료와 제안서 본문이 둘 다 준비되면 Core가 두 자료의 수치·이름 불일치 점검을 자동으로 돌립니다. 결과는 OCR 오탐 점검에만 쓰고 사용자에게 보여 주지 않습니다([api/consistency.md](consistency.md)).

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
  "version": 1,
  "replacesDocumentId": null,
  "uploadedBy": { "id": 1, "displayName": "김지민" },
  "createdAt": "2026-11-08T01:00:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `documentType` | `RFP` / `PROPOSAL` / `PRESENTATION` / `COMPETITOR` |
| `status` | `PENDING`(업로드 확인 전) / `ACTIVE` / `REPLACED`(새 버전으로 교체됨) |
| `uploadStatus` | `PENDING` / `READY` / `FAILED`(올린 파일이 등록한 크기·형식과 다름). 글 직접 입력은 `READY` |
| `extractStatus` | 글자 추출 상태. `NONE`(OCR 대상 아님) / `QUEUED` / `SUCCEEDED` / `PARTIAL_FAILED` / `FAILED` |
| `hasText` | 추출 또는 직접 입력한 본문이 있는지 |
| `version` | 같은 자료의 교체 회차. 1부터 |
| `replacesDocumentId` | 이 자료가 교체한 이전 자료 ID |
| `downloadUrl` | 단건 조회에서 파일이 있을 때만 포함 |

- OCR 대상은 RFP·제안서·발표자료·경쟁사 자료 파일입니다(경쟁사 파일은 [Core #235](https://github.com/Pitch-Pulse/pp-core/pull/235)부터). 글 직접 입력은 `extractStatus: NONE`입니다.
- pp-ocr은 진행 중 상태를 보내지 않아서, 결과가 올 때까지 `QUEUED`입니다(`RUNNING`은 없음).
- 경쟁사 자료는 여러 개를 동시에 둘 수 있고, 나머지 종류는 프로젝트당 활성 자료가 하나입니다.
- 제안서나 경쟁사 자료가 본문을 얻으면 리허설 전 경쟁사 비교가 자동으로 대기열에 들어갑니다([competitor-comparison.md](competitor-comparison.md)).

---

## 자료 목록 `구현`

`GET /api/v1/projects/{projectId}/documents`

- 권한: 프로젝트 멤버(인증 구현 후)
- 최신 등록 순. 업로드 확인 전(`PENDING`) 문서는 나오지 않습니다.

**Query**

| 이름 | 설명 |
|---|---|
| `documentType` | 선택 |
| `includeReplaced` | 선택. 기본 `false`. 교체된 이전 버전까지 볼 때 `true` |

**Response** `200`

```json
{ "items": [ /* Document, downloadUrl 없음 */ ] }
```

**Errors**: `400 INVALID_REQUEST`(알 수 없는 documentType), `404 PROJECT_NOT_FOUND`

## 자료 등록 (업로드 URL 발급) `구현`

`POST /api/v1/projects/{projectId}/documents`

- 권한: 프로젝트 쓰기(생성자·`PRESENTER`)
- 파일 없이 글만 등록할 때(제안 전략 직접 입력)는 `file` 대신 `textContent`를 보냅니다. 이 경우 바로 `ACTIVE`·`READY`입니다.
- 활성 자료가 이미 있는 종류(경쟁사 제외)는 `replacesDocumentId`로 교체해야 합니다.
- 끝내지 않은 이전 교체 시도가 있으면 지우고 새로 시작합니다.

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
| `documentType` | 필수 |
| `title` | 필수, 200자 이하 |
| `file` / `textContent` | 둘 중 하나만 |
| `file.filename` | 필수, 255자 이하 |
| `file.contentType` | `application/pdf`, `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| `file.sizeBytes` | 필수, 최대 50MB (pp-core `PP_DOCUMENTS_MAX_FILE_SIZE`) |
| `replacesDocumentId` | 선택. 같은 프로젝트·같은 종류의 `ACTIVE` 자료 |

**Response** `201`

```json
{
  "document": { /* Document, status: PENDING, uploadStatus: PENDING, extractStatus: NONE */ },
  "upload": {
    "uploadUrl": "https://s3...",
    "method": "PUT",
    "headers": { "Content-Type": "application/pdf" },
    "expiresAt": "2026-11-25T03:15:00Z"
  }
}
```

- 글 직접 입력이면 `upload`는 `null`입니다.
- `PUT`에는 `headers`를 그대로 붙입니다. `Content-Type`이 다르면 S3가 서명 오류(403)로 거절합니다.
- URL은 15분 동안 유효합니다.

**Errors**

| HTTP | code | 상황 |
|---|---|---|
| 400 | `INVALID_REQUEST` | 입력 검증 실패(`errors`에 필드별 사유) |
| 400 | `UNSUPPORTED_FILE_TYPE` | pdf·pptx가 아님 |
| 400 | `FILE_TOO_LARGE` | 최대 크기 초과 |
| 401 | `UNAUTHORIZED` | 로그인하지 않음 |
| 403 | `FORBIDDEN` | 프로젝트 쓰기 권한 없음(`REVIEWER`, 비멤버, 탈퇴 멤버) |
| 404 | `PROJECT_NOT_FOUND` / `USER_NOT_FOUND` / `DOCUMENT_NOT_FOUND` | 대상 없음(교체할 자료 포함) |
| 409 | `DOCUMENT_ALREADY_EXISTS` | 같은 종류의 활성 자료가 있는데 `replacesDocumentId` 없음 |
| 409 | `DOCUMENT_NOT_ACTIVE` | 교체할 자료가 활성 상태가 아님 |
| 503 | `STORAGE_NOT_CONFIGURED` | 서버에 버킷이 설정되지 않음 |

## 업로드 완료 `구현`

`POST /api/v1/documents/{documentId}/upload-complete`

- 권한: 업로드한 사용자(인증 구현 후)
- Spring이 S3의 파일을 확인(크기·Content-Type)하고 SHA-256·객체 버전을 기록한 뒤 `ACTIVE`로 바꿉니다. RFP·제안서·발표자료는 같은 트랜잭션에서 OCR 작업을 등록합니다.
- 이미 완료된 문서에 다시 호출하면 같은 결과를 반환합니다(OCR을 다시 요청하지 않음).

**Request**: 없음

**Response** `200`: `Document` (`status: ACTIVE`, `uploadStatus: READY`, `extractStatus: QUEUED` 또는 `NONE`)

**Errors**

| HTTP | code | 상황 |
|---|---|---|
| 404 | `DOCUMENT_NOT_FOUND` | |
| 409 | `UPLOAD_NOT_FOUND` | S3에 파일 없음. 파일을 올린 뒤 다시 호출하면 됨 |
| 409 | `UPLOAD_MISMATCH` | 크기·형식이 등록 정보와 다름. 문서는 `FAILED`가 되고, 자료를 다시 등록해야 함 |
| 409 | `DOCUMENT_ALREADY_EXISTS` | 그 사이 같은 종류의 다른 자료가 먼저 활성화됨 |
| 409 | `DOCUMENT_NOT_ACTIVE` | 교체하려던 자료가 그 사이 다른 자료로 교체됨 |
| 502 | `STORAGE_UNAVAILABLE` | S3 오류. 다시 시도 |

## 자료 조회 `구현`

`GET /api/v1/documents/{documentId}`

- 권한: 프로젝트 멤버(인증 구현 후)

**Response** `200`: `Document` + `downloadUrl`(업로드된 파일이 있을 때만, 10분 유효, 원래 파일 이름으로 내려받음)

```json
{
  "...": "Document 필드",
  "downloadUrl": "https://s3..."
}
```

**Errors**: `404 DOCUMENT_NOT_FOUND`

## 자료 본문(추출 텍스트) 조회 `구현`

`GET /api/v1/documents/{documentId}/text`

- 권한: 프로젝트 멤버(인증 구현 후)
- 파일은 페이지가 있는 가장 최신 OCR 결과를 반환합니다. `PARTIAL_FAILED`는 읽은 페이지만 있습니다.
- 글 직접 입력은 본문을 1쪽으로 반환합니다.
- 아직 결과가 없으면 `pages`는 빈 배열입니다.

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

- 블록·표·좌표는 pp-ocr 페이지 JSON(S3)에 있고, Spring은 경로(`document_pages.page_key`)만 갖고 있습니다. 평가표의 `sourceLineStart`/`sourceLineEnd`와 맞추는 방식은 평가표 연동 때 정합니다.

**Errors**: `404 DOCUMENT_NOT_FOUND`

## 자료 삭제

`DELETE /api/v1/documents/{documentId}`

- 프로젝트 생성자 또는 현재 프로젝트 멤버인 원래 업로더가 호출합니다.

**Response** `204`

**Errors**: `409 DOCUMENT_IN_USE` (확정된 평가표나 리포트가 참조 중)

삭제된 자료는 목록과 직접 조회에서 제외됩니다. 권한이 없는 멤버는 403을 받습니다.
