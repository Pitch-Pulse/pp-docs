# 검토자 코멘트 `후순위`

검토자가 리허설 영상의 특정 시점에 의견을 남깁니다. 우선순위가 낮아 MVP 이후 구현합니다.

관련 엔티티: `ReviewComment` (pp-core `domain/review`)

## 공통 객체

### Comment

```json
{
  "id": 501,
  "rehearsalId": 45,
  "author": { "id": 2, "displayName": "이서연" },
  "timeOffsetMs": 486000,
  "content": "비용 절감 수치의 산출 기준을 마지막 슬라이드에 정리해 두면 좋겠어요.",
  "createdAt": "2026-11-08T07:00:00Z",
  "updatedAt": "2026-11-08T07:00:00Z"
}
```

`timeOffsetMs`가 `null`이면 특정 시점이 아닌 전체 의견입니다.

---

## 코멘트 목록 `초안`

`GET /api/v1/rehearsals/{rehearsalId}/comments`

- 권한: 프로젝트 멤버

**Response** `200`: `{ "items": [ /* Comment, timeOffsetMs 오름차순 */ ] }`

## 코멘트 작성 `초안`

`POST /api/v1/rehearsals/{rehearsalId}/comments`

- 권한: 프로젝트 멤버

**Request**

```json
{ "timeOffsetMs": 486000, "content": "..." }
```

**Response** `201`: `Comment`

## 코멘트 수정 · 삭제 `초안`

- `PATCH /api/v1/comments/{commentId}` `{ "content": "..." }` → `200 Comment`
- `DELETE /api/v1/comments/{commentId}` → `204`

권한: 작성자 본인
