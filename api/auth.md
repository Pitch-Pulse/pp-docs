# 인증 · 사용자

> 결정 필요: 로그인 방식(이메일+비밀번호 / 소셜), Refresh Token 사용 여부. 아래는 이메일+비밀번호 + Access Token 기준 초안입니다.

## 가입 `초안`

`POST /api/v1/auth/signup`

- 권한: 누구나

**Request**

```json
{
  "email": "jimin@example.com",
  "password": "********",
  "displayName": "김지민"
}
```

| 필드 | 규칙 |
|---|---|
| `email` | 필수, 255자 이하, 중복 불가 |
| `password` | 필수, 8자 이상 |
| `displayName` | 필수, 100자 이하 |

**Response** `201`

```json
{
  "id": 1,
  "email": "jimin@example.com",
  "displayName": "김지민",
  "createdAt": "2026-11-25T03:00:00Z"
}
```

**Errors**: `409 EMAIL_ALREADY_EXISTS`

## 로그인 `초안`

`POST /api/v1/auth/login`

- 권한: 누구나

**Request**

```json
{
  "email": "jimin@example.com",
  "password": "********"
}
```

**Response** `200`

```json
{
  "accessToken": "eyJhbGciOi...",
  "tokenType": "Bearer",
  "expiresIn": 3600,
  "user": {
    "id": 1,
    "email": "jimin@example.com",
    "displayName": "김지민"
  }
}
```

**Errors**: `401 INVALID_CREDENTIALS`

## 내 정보 `초안`

`GET /api/v1/users/me`

- 권한: 로그인 사용자

**Response** `200`

```json
{
  "id": 1,
  "email": "jimin@example.com",
  "displayName": "김지민",
  "createdAt": "2026-11-25T03:00:00Z"
}
```

## 내 정보 수정 `초안`

`PATCH /api/v1/users/me`

- 권한: 로그인 사용자

**Request**: 바꿀 필드만 보냅니다.

```json
{ "displayName": "김지민" }
```

**Response** `200`: 내 정보와 같은 형식
