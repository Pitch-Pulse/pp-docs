# 프로젝트 · 멤버

관련 엔티티: `Project`, `ProjectMember` (pp-core `domain/project`)

## 공통 객체

### Project

```json
{
  "id": 12,
  "title": "금융권 AI 고객 상담 플랫폼",
  "description": "OO은행 차세대 상담 플랫폼 제안",
  "status": "ACTIVE",
  "createdBy": { "id": 1, "displayName": "김지민" },
  "myRole": "PRESENTER",
  "memberCount": 5,
  "rehearsalCount": 3,
  "latestScore": 82.0,
  "createdAt": "2026-11-01T01:00:00Z",
  "updatedAt": "2026-11-08T05:15:00Z"
}
```

| 필드 | 설명 |
|---|---|
| `status` | `DRAFT` / `ACTIVE` / `ARCHIVED` |
| `myRole` | 조회한 사용자의 역할. `PRESENTER` / `REVIEWER` |
| `latestScore` | 가장 최근 완료된 리포트의 `overallScore`. 없으면 `null` |

> 결정 필요: 화면(`pp-client/src/data/workspace.ts`)에 있는 `category`, `due`(마감일), `progress`, 최근 활동을 서버에서 줄지. 지금 ERD에는 없음

### Member

```json
{
  "id": 30,
  "user": { "id": 2, "email": "seoyeon@example.com", "displayName": "이서연" },
  "role": "REVIEWER",
  "status": "ACTIVE",
  "joinedAt": "2026-11-02T01:00:00Z"
}
```

---

## 프로젝트 목록 `초안`

`GET /api/v1/projects`

- 권한: 로그인 사용자. 내가 멤버로 참여 중(`ACTIVE`)인 프로젝트만 나옵니다.

**Query**

| 이름 | 설명 |
|---|---|
| `status` | 선택. `DRAFT` / `ACTIVE` / `ARCHIVED` |
| `page`, `size`, `sort` | [공통 규칙](../conventions.md#5-성공-응답) |

**Response** `200`: `Project` 페이지 목록

## 프로젝트 생성 `초안`

`POST /api/v1/projects`

- 권한: 로그인 사용자. 생성자는 자동으로 `PRESENTER` 멤버가 됩니다.

**Request**

```json
{
  "title": "금융권 AI 고객 상담 플랫폼",
  "description": "OO은행 차세대 상담 플랫폼 제안"
}
```

| 필드 | 규칙 |
|---|---|
| `title` | 필수, 200자 이하 |
| `description` | 선택 |

**Response** `201`: `Project`

## 프로젝트 조회 `초안`

`GET /api/v1/projects/{projectId}`

- 권한: 프로젝트 멤버

**Response** `200`: `Project`

**Errors**: `404 PROJECT_NOT_FOUND`, `403 FORBIDDEN`

## 프로젝트 수정 `초안`

`PATCH /api/v1/projects/{projectId}`

- 권한: 프로젝트 생성자
- 보관 처리도 이 API로 합니다 (`"status": "ARCHIVED"`).

**Request**: 바꿀 필드만 보냅니다.

```json
{
  "title": "금융권 AI 상담 플랫폼 (2차)",
  "description": "...",
  "status": "ARCHIVED"
}
```

**Response** `200`: `Project`

---

## 멤버 목록 `초안`

`GET /api/v1/projects/{projectId}/members`

- 권한: 프로젝트 멤버

**Response** `200`

```json
{ "items": [ /* Member */ ] }
```

## 멤버 추가 `초안`

`POST /api/v1/projects/{projectId}/members`

- 권한: 프로젝트 생성자
- 이미 가입한 사용자를 이메일로 추가합니다.

**Request**

```json
{
  "email": "seoyeon@example.com",
  "role": "REVIEWER"
}
```

**Response** `201`: `Member`

**Errors**: `404 USER_NOT_FOUND`, `409 ALREADY_MEMBER`

> 결정 필요: 가입하지 않은 사람 초대(초대 링크·메일)를 할지

## 멤버 역할 변경 `초안`

`PATCH /api/v1/projects/{projectId}/members/{memberId}`

- 권한: 프로젝트 생성자

**Request**

```json
{ "role": "PRESENTER" }
```

**Response** `200`: `Member`

## 멤버 제외 · 나가기 `초안`

`DELETE /api/v1/projects/{projectId}/members/{memberId}`

- 권한: 프로젝트 생성자, 또는 본인(나가기)
- 실제로 지우지 않고 `status`를 `LEFT`로 바꿉니다.

**Response** `204`

**Errors**: `409 OWNER_CANNOT_LEAVE`
