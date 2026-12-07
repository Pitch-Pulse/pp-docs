# 평가표

RFP에서 평가항목을 뽑아(Spring AI) 평가표를 만들고, 사용자가 확인·수정한 뒤 확정합니다. 확정된 평가표가 리포트의 체크리스트 기준이 됩니다.

관련 엔티티: `EvaluationTable`, `EvaluationItem`, `EvaluationElement` (pp-core `domain/evaluation`)

```
EvaluationTable (프로젝트별, 버전 있음)
└── EvaluationItem (평가 항목, 예: "사업 이해도")
    └── EvaluationElement (확인할 요소, 예: "현행 시스템 문제점 언급")
```

## 공통 객체

### EvaluationTable

```json
{
  "id": 7,
  "projectId": 12,
  "version": 2,
  "status": "DRAFT",
  "extractStatus": "SUCCEEDED",
  "sourceDocumentId": 40,
  "reviewNotes": null,
  "confirmedAt": null,
  "createdBy": { "id": 1, "displayName": "김지민" },
  "items": [ /* EvaluationItem */ ],
  "createdAt": "2026-11-08T02:00:00Z",
  "updatedAt": "2026-11-08T02:10:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `status` | `DRAFT` / `CONFIRMED` |
| `extractStatus` | LLM 추출 상태. `RUNNING` / `SUCCEEDED` / `FAILED` |
| `reviewNotes` | 추출 시 LLM이 남긴 확인 필요 사항 |

### EvaluationItem

```json
{
  "id": 70,
  "code": "A-1",
  "kind": "CRITERION",
  "section": "기술 부문",
  "category": "사업 이해도",
  "name": "사업 목표 및 추진 전략의 적정성",
  "checkText": "사업 목표와 추진 전략이 RFP 요구와 맞는지",
  "scoringType": "QUALITATIVE",
  "weight": 10.0,
  "sourceQuote": "사업 목표 및 추진 전략의 적정성 (10점)",
  "sourceLineStart": 120,
  "sourceLineEnd": 122,
  "sortOrder": 1,
  "elements": [
    { "id": 700, "name": "현행 시스템 문제점 언급", "sortOrder": 1, "userEdited": false }
  ]
}
```

| 필드 | 설명 |
|---|---|
| `kind` | `CRITERION` (배점 있는 평가 기준) / `REQUIRED_CASE` (반드시 다뤄야 하는 내용, 배점 없음) |
| `scoringType` | `QUALITATIVE` / `QUANTITATIVE` / `PRICE` / `EXTERNAL_RATING` |
| `weight` | 배점. `REQUIRED_CASE`는 `null` |
| `elements[].userEdited` | 사용자가 추가·수정한 요소인지 |

---

## 평가표 추출 요청 `구현`

`POST /api/v1/projects/{projectId}/evaluation-tables`

- 권한: `PRESENTER`
- RFP 자료의 글자 추출이 끝나 있어야 합니다. 추출은 비동기로 돌고, 생성된 평가표 ID를 바로 돌려줍니다.

**Request**

```json
{ "sourceDocumentId": 40 }
```

**Response** `202`

```json
{ "id": 7, "version": 2, "status": "DRAFT", "extractStatus": "RUNNING" }
```

**Errors**: `400 NOT_RFP_DOCUMENT`, `409 DOCUMENT_TEXT_NOT_READY`

## 평가표 목록 `구현`

`GET /api/v1/projects/{projectId}/evaluation-tables`

- 권한: 프로젝트 멤버

**Response** `200`: `items` 없는 `EvaluationTable` 목록 (버전 내림차순)

```json
{ "items": [ { "id": 7, "version": 2, "status": "DRAFT", "...": "..." } ] }
```

## 평가표 조회 `구현`

`GET /api/v1/evaluation-tables/{tableId}`

- 권한: 프로젝트 멤버
- 추출 중이면 `extractStatus: RUNNING`, `items: []`가 나옵니다. 화면은 몇 초 간격으로 다시 조회합니다.

**Response** `200`: `EvaluationTable`

## 평가 항목 수정 `구현`

`PATCH /api/v1/evaluation-tables/{tableId}/items/{itemId}`

- 권한: `PRESENTER`. `DRAFT` 상태에서만 가능합니다.

**Request**: 바꿀 필드만

```json
{ "name": "...", "checkText": "...", "weight": 15.0, "sortOrder": 2 }
```

**Response** `200`: `EvaluationItem`

**Errors**: `409 TABLE_ALREADY_CONFIRMED`

같은 본문으로 생성 요청을 반복하면 진행 중인 초안을 돌려준다. 실패 후 재요청하면 같은 ID에서 재시도한다. 확정된 버전은 리포트의 입력 스냅샷에 보존한다.

`POST /api/v1/evaluation-tables/{tableId}/elements/regenerate`는 편집 가능한 표의 선택된 항목 중 비어 있는 확인 요소를 생성한다. [구현 및 접근 권한 테스트](https://github.com/Pitch-Pulse/pp-core/pull/231)

## 평가 항목 추가 · 삭제 `초안`

- `POST /api/v1/evaluation-tables/{tableId}/items` → `201 EvaluationItem`
- `DELETE /api/v1/evaluation-tables/{tableId}/items/{itemId}` → `204`

## 확인 요소 추가 · 수정 · 삭제 `초안`

- `POST /api/v1/evaluation-items/{itemId}/elements` `{ "name": "...", "sortOrder": 3 }` → `201`
- `PATCH /api/v1/evaluation-elements/{elementId}` `{ "name": "..." }` → `200`
- `DELETE /api/v1/evaluation-elements/{elementId}` → `204`

수정·추가된 요소는 `userEdited: true`가 됩니다.

## 평가표 확정 `구현`

`POST /api/v1/evaluation-tables/{tableId}/confirm`

- 권한: `PRESENTER`
- 확정 후에는 수정할 수 없습니다. 바꾸려면 새 버전을 추출하거나 복제합니다.

**Request**: 없음

**Response** `200`: `EvaluationTable` (`status: CONFIRMED`, `confirmedAt` 채워짐)

> 결정 필요: 확정된 평가표를 복제해서 새 DRAFT를 만드는 API가 필요한지
