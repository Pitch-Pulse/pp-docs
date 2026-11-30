# 인증 · 사용자

Google 계정으로 로그인합니다. 로그인은 pp-core가 Spring Security OAuth2 Login으로 처리하고, 이후 API 인증에는 pp-core가 발급한 Access Token을 씁니다. 별도 인증 서버는 두지 않습니다. 로그인 제공자는 Google 하나이며 이메일+비밀번호 가입·로그인은 두지 않습니다.

관련 작업: [pp-docs#15](https://github.com/Pitch-Pulse/pp-docs/issues/15), 구현 [Core #68](https://github.com/Pitch-Pulse/pp-core/issues/68)·[#69](https://github.com/Pitch-Pulse/pp-core/issues/69)·[#70](https://github.com/Pitch-Pulse/pp-core/issues/70)·[#71](https://github.com/Pitch-Pulse/pp-core/issues/71)·[#72](https://github.com/Pitch-Pulse/pp-core/issues/72), [Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46).

> 현재 구현된 로그인은 로컬 개발 로그인(`POST /api/v1/live/dev/session`)뿐입니다([internal/live-auth.md](../internal/live-auth.md)). 아래 계약은 `초안`이며 Client·Core가 합의하면 `확정`으로 바꿉니다.

## 환경별 주소

| 환경 | Client origin | Google redirect URI |
|---|---|---|
| 운영 | `https://pitch-pulse.kr` | `https://pitch-pulse.kr/api/v1/auth/login/oauth2/code/google` |
| 로컬 | `http://127.0.0.1:5173` | `http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google` |

- 인증 경로는 모두 `/api/v1/auth/` 아래에 둡니다. 운영 Caddy와 로컬 Vite 개발 프록시의 기존 `/api/*` 규칙이 그대로 Core로 넘깁니다. 로컬에서도 브라우저는 Core(18080)가 아니라 Vite(5173) 주소만 씁니다.
- redirect URI와 Client origin은 요청 헤더(`Host`, `X-Forwarded-*`)로 만들지 않고 환경 설정으로 고정합니다. Cloudflare Tunnel → Caddy → Core를 거치며 scheme·host가 바뀌어도 Google에 등록한 값과 같게 하기 위해서입니다.
- 로컬은 `localhost`가 아니라 `127.0.0.1`로 엽니다. 쿠키와 origin 검사는 호스트 이름이 정확히 같아야 합니다.
- Google OAuth 클라이언트(웹 애플리케이션)는 운영용과 로컬용을 따로 만듭니다. 개발자에게는 로컬용 secret만 공유합니다.
- 운영용 클라이언트는 OAuth 동의 화면의 승인된 도메인에 `pitch-pulse.kr`을 등록하고, 게시 상태를 프로덕션으로 바꿉니다. 테스트 상태에서는 테스트 사용자로 등록한 계정만 로그인할 수 있습니다.

## 흐름

```
1. 브라우저 → GET /api/v1/auth/oauth2/authorization/google?returnTo=/projects/12
              → 302 Google 로그인 화면
2. Google   → GET /api/v1/auth/login/oauth2/code/google?code=...&state=...
              → Core: ID Token 검증, 계정 확인·연결, Refresh Token 쿠키 설정
              → 302 {Client origin}{returnTo}
3. Client   → POST /api/v1/auth/refresh (쿠키)        → Access Token
4. Client   → /api/v1/** 요청에 Authorization: Bearer {accessToken}
5. 만료 전  → POST /api/v1/auth/refresh 로 다시 받음
6. 로그아웃 → POST /api/v1/auth/logout
```

- Access Token은 응답 본문으로만 받고 Client 메모리에만 둡니다. URL, `localStorage`, `sessionStorage`에 넣지 않습니다.
- 앱을 처음 열거나 새로고침하면 Client는 3번부터 시작합니다. 실패하면 로그인 화면을 보여 줍니다.

## 로그인 시작 `초안`

`GET /api/v1/auth/oauth2/authorization/google`

- 권한: 누구나
- 설명: 브라우저를 이 주소로 이동시킵니다(`fetch`가 아니라 페이지 이동). Core가 Google 로그인 화면으로 `302` 리다이렉트합니다.

| 쿼리 | 필수 | 설명 |
|---|:---:|---|
| `returnTo` | | 로그인 후 돌아갈 Client 경로. `/`로 시작하고 `//`로 시작하지 않는 경로만 받습니다. 없거나 규칙에 맞지 않으면 `/projects` |

- Google에는 scope `openid email profile`을 요청합니다.
- 인가 요청 상태(`state`, `nonce`, `returnTo`)는 로그인하는 동안만 Core가 보관합니다. 이 상태를 가리키는 쿠키는 `HttpOnly; SameSite=Lax`이고 운영에서는 `Secure`를 붙입니다. Google에서 돌아오는 이동은 다른 사이트에서 시작된 이동이므로 `Strict`이면 쿠키가 실리지 않아 로그인이 실패합니다.
- `/api/v1/**`의 다른 API는 세션을 만들지 않습니다(`STATELESS`).

## Google 콜백 `초안`

`GET /api/v1/auth/login/oauth2/code/google`

- 권한: Google 리다이렉트 (Client가 직접 호출하지 않음)
- 설명: Core가 인가 코드를 토큰으로 바꾸고 ID Token을 검증한 뒤 아래 규칙으로 사용자를 찾거나 만듭니다.

**성공**: Refresh Token 쿠키를 설정하고 `302 {Client origin}{returnTo}`. URL에 토큰을 넣지 않습니다.

**실패**: `302 {Client origin}/login?error={code}`

| code | 상황 |
|---|---|
| `OAUTH_CANCELLED` | 사용자가 Google 화면에서 취소함 (`error=access_denied`) |
| `OAUTH_FAILED` | state 불일치, 코드 교환 실패, ID Token 검증 실패, 로그인 시간 초과 |
| `EMAIL_NOT_VERIFIED` | Google이 `email_verified=false`를 줌 |
| `ACCOUNT_CONFLICT` | 같은 이메일의 사용자가 이미 다른 Google 계정과 연결됨 |

Client는 `error` 값으로 보여 줄 메시지를 고르고, 쿼리를 주소창에서 지웁니다.

### 계정 연결 규칙

1. `(provider=google, subject=ID Token의 sub)`로 연결된 사용자를 찾습니다. 있으면 그 사용자로 로그인합니다.
2. 없으면 `email_verified=true`인지 확인합니다. 아니면 `EMAIL_NOT_VERIFIED`입니다.
3. 같은 이메일(소문자로 비교)의 사용자가 있으면:
   - 그 사용자에게 Google 연결이 없으면 연결합니다.
   - 이미 다른 Google 계정이 연결돼 있으면 `ACCOUNT_CONFLICT`입니다.
4. 같은 이메일의 사용자도 없으면 새로 만듭니다. `email`은 Google 이메일, `displayName`은 `name` claim(없으면 이메일의 `@` 앞부분)입니다.

- 사용자는 이메일이 아니라 `(provider, subject)`로 식별합니다. 이메일은 바뀔 수 있습니다.
- 이후 로그인에서는 이메일과 이름을 덮어쓰지 않습니다. 사용자가 바꾼 이름을 유지합니다.
- 로그인했다고 프로젝트 권한이 생기지는 않습니다. 프로젝트 접근은 멤버십으로만 정해집니다([공통 규칙 4](../conventions.md#4-권한)).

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

- 현재 구현된 `GET /api/v1/live/me`(`id`, `email`, `displayName`)는 Client가 이 경로로 옮길 때까지([Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46)) 유지하고, 그 뒤 제거합니다.

## 내 정보 수정 `초안`

`PATCH /api/v1/users/me`

- 권한: 로그인 사용자
- 이번 인증 작업 범위에는 포함하지 않습니다.

**Request**: 바꿀 필드만 보냅니다.

```json
{ "displayName": "김지민" }
```

**Response** `200`: 내 정보와 같은 형식
