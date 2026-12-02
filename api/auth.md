# 인증 · 사용자

Google 계정으로 로그인합니다. 로그인은 pp-core가 Spring Security OAuth2 Login으로 처리하고, 이후 API 인증에는 pp-core가 발급한 Access Token을 씁니다. 별도 인증 서버는 두지 않습니다. 로그인 제공자는 Google 하나이며 이메일+비밀번호 가입·로그인은 두지 않습니다.

관련 작업: [pp-docs#15](https://github.com/Pitch-Pulse/pp-docs/issues/15), 구현 [Core #68](https://github.com/Pitch-Pulse/pp-core/issues/68)·[#69](https://github.com/Pitch-Pulse/pp-core/issues/69)·[#70](https://github.com/Pitch-Pulse/pp-core/issues/70)·[#71](https://github.com/Pitch-Pulse/pp-core/issues/71)·[#72](https://github.com/Pitch-Pulse/pp-core/issues/72), [Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46).

> 아래 계약은 `구현`되었습니다. 내 정보 수정은 범위 밖이라 `초안`입니다. Core 구조·설정은 [internal/live-auth.md](../internal/live-auth.md), 로컬에서 시험하는 방법은 [internal/local-development.md](../internal/local-development.md#google-로그인-로컬-시험)를 봅니다. 개발 로그인(`POST /api/v1/live/dev/session`)은 `local`·`test` 프로필에서만 켜집니다.

## 환경별 주소

| 환경 | Client origin | Google redirect URI |
|---|---|---|
| 운영 | `https://pitch-pulse.kr` | `https://pitch-pulse.kr/api/v1/auth/login/oauth2/code/google` |
| 로컬 | `http://127.0.0.1:5173` | `http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google` |

- 인증 경로는 모두 `/api/v1/auth/` 아래에 둡니다. 운영 Caddy와 로컬 Vite 개발 프록시의 기존 `/api/*` 규칙이 그대로 Core로 넘깁니다. 로컬에서도 브라우저는 Core(18080)가 아니라 Vite(5173) 주소만 씁니다.
- redirect URI와 Client origin은 요청 헤더(`Host`, `X-Forwarded-*`)로 만들지 않고 환경 설정으로 고정합니다. Cloudflare Tunnel → Caddy → Core를 거치며 scheme·host가 바뀌어도 Google에 등록한 값과 같게 하기 위해서입니다.
- 로컬은 `localhost`가 아니라 `127.0.0.1`로 엽니다. 쿠키와 origin 검사는 호스트 이름이 정확히 같아야 합니다.
- Google OAuth 클라이언트(웹 애플리케이션)는 운영용과 로컬용을 따로 만듭니다. 개발자에게는 로컬용 secret만 공유합니다. 로컬 설정과 확인 순서는 [internal/local-development.md](../internal/local-development.md#google-로그인-로컬-시험)를 봅니다.
- 운영용 클라이언트는 OAuth 동의 화면의 승인된 도메인에 `pitch-pulse.kr`을 등록하고, 게시 상태를 프로덕션으로 바꿉니다.
- External 앱이 `openid email profile` 범위만 요청하면 게시 상태가 Testing이어도 테스트 사용자 등록 없이 로그인할 수 있습니다. [Google Auth Platform 문서](https://support.google.com/cloud/answer/15549945?hl=ko#publishing-status)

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

## 로그인 시작 `구현`

`GET /api/v1/auth/oauth2/authorization/google`

- 권한: 누구나
- 설명: 브라우저를 이 주소로 이동시킵니다(`fetch`가 아니라 페이지 이동). Core가 Google 로그인 화면으로 `302` 리다이렉트합니다.

| 쿼리 | 필수 | 설명 |
|---|:---:|---|
| `returnTo` | | 로그인 후 돌아갈 Client 경로. `/`로 시작하고 `//`로 시작하지 않는 경로만 받습니다. 없거나 규칙에 맞지 않으면 `/projects` |

- Google에는 scope `openid email profile`을 요청합니다.
- 인가 요청 상태(`state`, `nonce`, `returnTo`)는 로그인하는 동안만 Core가 보관합니다. 이 상태를 가리키는 쿠키는 `HttpOnly; SameSite=Lax`이고 운영에서는 `Secure`를 붙입니다. Google에서 돌아오는 이동은 다른 사이트에서 시작된 이동이므로 `Strict`이면 쿠키가 실리지 않아 로그인이 실패합니다.
- `/api/v1/**`의 다른 API는 세션을 만들지 않습니다(`STATELESS`).

## Google 콜백 `구현`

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
| `SIGNUP_CLOSED` | 신규가입이 닫혀 있는데 연결된 계정도, 같은 이메일의 사용자도 없음 |

Client는 `error` 값으로 보여 줄 메시지를 고르고, 쿼리를 주소창에서 지웁니다.

### 계정 연결 규칙

1. `(provider=google, subject=ID Token의 sub)`로 연결된 사용자를 찾습니다. 있으면 그 사용자로 로그인합니다.
2. 없으면 `email_verified=true`인지 확인합니다. 아니면 `EMAIL_NOT_VERIFIED`입니다.
3. 같은 이메일(소문자로 비교)의 사용자가 있으면:
   - 그 사용자에게 Google 연결이 없으면 연결합니다.
   - 이미 다른 Google 계정이 연결돼 있으면 `ACCOUNT_CONFLICT`입니다.
4. 같은 이메일의 사용자도 없으면:
   - 신규가입이 닫혀 있으면(`pp.auth.signup-enabled=false`, 기본값) 사용자를 만들지 않고 `SIGNUP_CLOSED`입니다. 쿠키도 설정하지 않습니다.
   - 열려 있으면 새로 만듭니다. `email`은 Google 이메일, `displayName`은 `name` claim(없으면 이메일의 `@` 앞부분)입니다.

- 신규가입이 닫혀 있어도 1·3번은 그대로입니다. 이미 연결된 계정은 로그인하고, 운영자가 `users`에 미리 넣어 둔 이메일의 사용자는 첫 로그인에서 연결됩니다.
- 사용자는 이메일이 아니라 `(provider, subject)`로 식별합니다. 이메일은 바뀔 수 있습니다.
- 이후 로그인에서는 이메일과 이름을 덮어쓰지 않습니다. 사용자가 바꾼 이름을 유지합니다.
- 로그인했다고 프로젝트 권한이 생기지는 않습니다. 프로젝트 접근은 멤버십으로만 정해집니다([공통 규칙 4](../conventions.md#4-권한)).

## 토큰 `구현`

| 항목 | Access Token | Refresh Token |
|---|---|---|
| 형식 | JWT (HS256, `aud=pp-core`) | 추측할 수 없는 임의 문자열 (256비트) |
| 수명 | 15분 | 마지막 회전부터 14일, 로그인부터 최대 30일 |
| 전달 | 응답 본문 → 요청의 `Authorization: Bearer` | `HttpOnly` 쿠키 |
| Client 보관 | 메모리 | 브라우저 쿠키 (스크립트에서 읽을 수 없음) |
| 서버 저장 | 저장하지 않음 | 해시만 저장 |
| 무효화 | 만료될 때까지 유효 | 로그아웃·재사용 감지·만료 시 폐기 |

- Access Token 서명 키는 Core만 가지며 STT 입장권 서명 키와 다릅니다([internal/live-auth.md](../internal/live-auth.md)).
- 로그아웃해도 이미 발급한 Access Token은 만료(최대 15분)까지 유효합니다. 수명을 짧게 두어 이 위험을 줄입니다.
- 로그인부터 30일이 지나면 Google로 다시 로그인합니다.

### Refresh Token 쿠키

```http
Set-Cookie: pp_refresh={token}; Path=/api/v1/auth; HttpOnly; Secure; SameSite=Strict; Max-Age=1209600
```

- `Path=/api/v1/auth`이므로 재발급·로그아웃 요청에만 실리고 다른 API에는 실리지 않습니다.
- `SameSite=Strict`이므로 다른 사이트에서 시작한 요청에는 실리지 않습니다. 콜백 응답이 설정한 쿠키는 그 뒤 같은 사이트 페이지의 `fetch`에 실립니다.
- 로컬(`http://127.0.0.1:5173`)은 HTTP이므로 `Secure`만 끕니다(Core 설정값). 나머지 속성은 운영과 같습니다.

### 회전과 재사용 감지

- 재발급할 때마다 Refresh Token을 새로 발급하고 이전 토큰은 사용 처리합니다.
- 한 번의 로그인에서 이어지는 토큰들은 같은 계열(family)입니다.
- 이미 사용 처리된 토큰이 다시 오면 탈취로 보고 그 계열 전체를 폐기합니다(`REFRESH_REUSED`). 그 브라우저는 다시 로그인해야 합니다. 다른 브라우저의 로그인(다른 계열)은 영향을 받지 않습니다.
- 서버는 직전 토큰의 유예 시간을 두지 않습니다. 같은 브라우저의 여러 탭이 동시에 재발급하는 경우는 Client가 직렬화해서 막습니다(아래 Client 규칙).
- 재발급 응답을 받지 못하면(네트워크 단절) 브라우저에 이전 토큰이 남아 다음 재발급이 재사용으로 처리됩니다. 이 경우는 다시 로그인하는 것으로 둡니다.

### Client 재발급 규칙

- 재발급 요청은 한 번에 하나만 보냅니다.
  - 같은 탭: 진행 중인 재발급이 있으면 새로 보내지 않고 그 결과를 같이 기다립니다.
  - 여러 탭: Web Locks API(`navigator.locks.request('pp-auth-refresh', ...)`)로 순서대로 보냅니다. 잠금을 얻은 뒤에 보내므로 앞 탭이 회전한 새 쿠키가 실립니다.
- Access Token 만료 1분 전에 미리 재발급합니다.
- API가 `401`을 주면 한 번 재발급한 뒤 원래 요청을 다시 보냅니다. 재발급도 실패하면 로그인 화면으로 갑니다.
- 실시간 상태 SSE는 다시 연결할 때 그 시점의 Access Token을 씁니다.

## 토큰 재발급 `구현`

`POST /api/v1/auth/refresh`

- 권한: Refresh Token 쿠키
- 설명: 쿠키의 Refresh Token을 검증해 새 Access Token을 주고 Refresh Token을 회전합니다. 본문은 보내지 않습니다.
- `Origin` 헤더가 Client origin과 정확히 같아야 합니다(CSRF 방어). 같은 origin의 `fetch` POST에는 브라우저가 `Origin`을 붙입니다.

**Response** `200` + 새 Refresh Token `Set-Cookie`

```json
{
  "accessToken": "eyJhbGciOi...",
  "tokenType": "Bearer",
  "expiresAt": "2026-11-25T03:15:00Z",
  "user": {
    "id": 1,
    "email": "jimin@example.com",
    "displayName": "김지민"
  }
}
```

- 현재 개발 로그인 응답의 필드(`accessToken`, `expiresAt`, `user`)에 `tokenType`을 더한 형식입니다.

**Errors**: `401`이면 쿠키를 지우는 `Set-Cookie`(`Max-Age=0`)를 함께 보냅니다.

| HTTP | code | 상황 |
|---|---|---|
| 401 | `REFRESH_REQUIRED` | 쿠키 없음 |
| 401 | `REFRESH_INVALID` | 모르는 토큰, 만료, 폐기된 계열, 로그인 후 30일 초과 |
| 401 | `REFRESH_REUSED` | 이미 사용한 토큰이 다시 옴. 계열 전체를 폐기함 |
| 403 | `ORIGIN_NOT_ALLOWED` | `Origin` 없음 또는 불일치 |

Client는 `401`이면 모두 로그인 화면으로 갑니다. `REFRESH_REUSED`이면 "보안을 위해 로그아웃되었습니다. 다시 로그인해 주세요."처럼 이유를 알립니다.

## 로그아웃 `구현`

`POST /api/v1/auth/logout`

- 권한: Refresh Token 쿠키 (없어도 됨)
- 설명: 쿠키가 가리키는 계열을 폐기하고 쿠키를 지웁니다. 쿠키가 없거나 이미 폐기됐어도 `204`입니다.
- `Origin` 검사는 재발급과 같습니다.

**Response** `204` + 쿠키 삭제 `Set-Cookie`(`Max-Age=0`)

- Client는 메모리의 Access Token을 지우고 로그인 화면으로 갑니다.
- 같은 브라우저의 다른 탭은 다음 재발급에서 `401`을 받고 로그인 화면으로 갑니다. 바로 이동시키려면 `BroadcastChannel`로 로그아웃을 알립니다.

**Errors**: `403 ORIGIN_NOT_ALLOWED`

## 내 정보 `구현`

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

- Client는 이 경로를 씁니다([Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46)). 이전 경로 `GET /api/v1/live/me`(`id`, `email`, `displayName`)는 호환용으로 남아 있으며, 새 코드는 쓰지 않습니다.

## 내 정보 수정 `초안`

`PATCH /api/v1/users/me`

- 권한: 로그인 사용자
- 이번 인증 작업 범위에는 포함하지 않습니다.

**Request**: 바꿀 필드만 보냅니다.

```json
{ "displayName": "김지민" }
```

**Response** `200`: 내 정보와 같은 형식
