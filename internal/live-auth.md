# 실시간 API 인증

로그인과 토큰 계약은 [api/auth.md](../api/auth.md)를 봅니다. 이 문서는 Core 안의 인증·인가 구조와 설정을 적습니다. 구현 이슈: [Core #68](https://github.com/Pitch-Pulse/pp-core/issues/68)·[#69](https://github.com/Pitch-Pulse/pp-core/issues/69)·[#70](https://github.com/Pitch-Pulse/pp-core/issues/70)·[#71](https://github.com/Pitch-Pulse/pp-core/issues/71)·[#72](https://github.com/Pitch-Pulse/pp-core/issues/72)·[#78](https://github.com/Pitch-Pulse/pp-core/issues/78), [Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46).

기능은 `pp.live.enabled=true`로 켭니다. 기본값은 꺼짐이며, 꺼져 있으면 로그인과 권한 검사가 없습니다(인증 없이 열림). 켜져 있을 때는 아래 조건이 맞지 않으면 Core가 시작하지 않습니다.

- `pp.auth.token-signing-key`와 `pp.live.signing-key`: 각각 32자 이상, 서로 다른 값
- `pp.live.internal-token`: 24자 이상
- `pp.live.development-login=true`: `local` 또는 `test` 프로필에서만

실제 값은 환경 설정에만 보관합니다.

## 필터 체인

Spring Security `SecurityFilterChain`이 경로별로 인증합니다. 401/403 본문은 `{code, message, retryable}` 형식입니다.

| 순서 | 경로 | 인증 | 세션 |
|---|---|---|---|
| 1 | `/internal/v1/live/**` | 내부 서비스 토큰(`pp.live.internal-token`), 상수 시간 비교 | 없음 |
| 2 | `/api/v1/auth/oauth2/**`, `/api/v1/auth/login/oauth2/**` | Google OAuth2 Login. 누구나 | 로그인 중 인가 요청 상태만(`pp_login`) |
| 3 | `/api/**` | Access Token(`aud=pp-core`). 개발 로그인·재발급·로그아웃은 공개 경로 | `STATELESS` |
| 4 | 그 밖 | 없음 | 없음 |

- 재발급·로그아웃은 Access Token 대신 Refresh Token 쿠키와 `Origin` 검사로 처리합니다.
- 실시간 상태 SSE를 완료할 때의 async dispatch가 인증에서 막히지 않도록 SecurityContext를 request attribute에 둡니다.
- 생성 비밀번호를 가진 기본 메모리 사용자는 만들지 않습니다(`UserDetailsServiceAutoConfiguration` 제외).

## 권한

각 `/api` 핸들러가 `@PreAuthorize("@authz...")`로 필요한 권한을 선언합니다(`LiveAuthorization`). 선언이 없는 `/api` 핸들러가 생기면 `ApiAuthorizationTest`가 실패합니다.

| 선언 | 허용 |
|---|---|
| `@authz.signedIn()` | 로그인 사용자(내 정보, 내 프로젝트 목록, 프로젝트 생성) |
| `@authz.project(#id, false)` / `true` | 프로젝트 읽기 / 쓰기 |
| `@authz.document(#id, false)` / `true` | 자료가 속한 프로젝트의 읽기 / 쓰기 |
| `@authz.session(#id, false)` / `true` | 세션 프로젝트의 읽기 / 쓰기 + 세션 발표자 |
| `@authz.report(#id)` | 리포트가 속한 프로젝트의 읽기 |
| `permitAll()` | 개발 로그인, 재발급, 로그아웃, Google 미설정 리다이렉트 4개뿐 |

- 프로젝트 생성자는 읽기·쓰기를 할 수 있습니다.
- 활성 PRESENTER는 읽기·쓰기를, 활성 REVIEWER는 읽기만 할 수 있습니다. 탈퇴 멤버는 거절됩니다.
- STT 입장권 발급·재발급, 세션 제어와 자산 저장은 발표자 소유권까지 확인합니다(`발표자만 제어할 수 있습니다.`).
- 거절은 `401 UNAUTHORIZED`, `403 FORBIDDEN`, 없는 대상은 `404 PROJECT_NOT_FOUND`·`DOCUMENT_NOT_FOUND`·`SESSION_NOT_FOUND`입니다. 없는 리포트는 리포트 API의 404를 그대로 줍니다.
- 형식이 잘못된 요청 본문은 권한 검사보다 먼저 400이 됩니다.
- `X-User-Id`는 로그인한 요청에서 무시합니다. 로그인이 꺼진 환경에서만 자료 등록이 이 헤더로 업로더를 받습니다.

세션 상태·저장 지점은 [live-protocol.md](live-protocol.md), 질문·자산·SSE는 [live-artifacts.md](live-artifacts.md)를 따릅니다.

## 서명 키

Access Token과 STT 입장권의 서명 키를 나눴습니다([Core #69](https://github.com/Pitch-Pulse/pp-core/issues/69)).

| 키 | 환경 변수 | 쓰는 곳 | 가진 곳 |
|---|---|---|---|
| `pp.auth.token-signing-key` | `PP_AUTH_TOKEN_SIGNING_KEY` | Access Token(`aud=pp-core`) 발급·검증 | Core만 |
| `pp.live.signing-key` | `PP_LIVE_SIGNING_KEY` | STT 입장권(`aud=pp-stt`) 발급 | Core, pp-stt(`PP_STT_LIVE_SIGNING_KEY`) |

- `aud`는 서명된 내용 안의 값이라, 키를 가진 쪽은 어느 audience로든 토큰을 만들 수 있습니다. 키를 나눠 STT 서버에서 입장권 키가 노출돼도 Core Access Token을 만들 수 없게 합니다.
- pp-stt의 설정 이름과 코드는 바뀌지 않았습니다. 내부 호출은 `/internal/v1/live/**`의 내부 토큰을 씁니다.
- 키를 바꾸면 이전에 발급한 Access Token은 모두 무효가 되어 다시 로그인해야 합니다.

## 개발 로그인

`POST /api/v1/live/dev/session`은 이메일·표시 이름으로 개발 사용자를 만들거나 재사용하고, Google 로그인처럼 Refresh Token 쿠키를 설정한 뒤 `accessToken`, `tokenType`, `expiresAt`, `user`를 반환합니다. 이메일만으로 그 사용자의 토큰을 받을 수 있으므로 `pp.live.development-login=true`와 `local`(개발)·`test`(자동 테스트) 프로필일 때만 켜집니다. 다른 프로필에서 켜면 Core가 시작하지 않고, 꺼져 있으면 이 경로는 404입니다. Client의 개발 로그인 UI는 `VITE_LIVE_DEV_LOGIN_ENABLED=true`일 때만 보입니다.

## 설정

로컬 값은 [local-development.md](local-development.md#google-로그인-로컬-시험)를 봅니다.

| 속성 | 환경 변수 | 운영 값·기본값 |
|---|---|---|
| `pp.auth.token-signing-key` | `PP_AUTH_TOKEN_SIGNING_KEY` | 32자 이상 임의 값. `pp.live.signing-key`와 달라야 함 |
| `pp.auth.access-ttl` | `PP_AUTH_ACCESS_TTL` | `15m` |
| `pp.auth.refresh-ttl` | `PP_AUTH_REFRESH_TTL` | `14d` (마지막 회전부터) |
| `pp.auth.refresh-max-age` | `PP_AUTH_REFRESH_MAX_AGE` | `30d` (로그인부터) |
| `pp.auth.cookie-secure` | `PP_AUTH_COOKIE_SECURE` | 기본 `true`. 로컬 HTTP에서만 `false`. `pp_refresh`·`pp_login` 쿠키 모두에 적용 |
| `pp.auth.google.client-id` | `PP_AUTH_GOOGLE_CLIENT_ID` | 운영용 OAuth 클라이언트. 비어 있으면 Google 로그인 꺼짐 |
| `pp.auth.google.client-secret` | `PP_AUTH_GOOGLE_CLIENT_SECRET` | 운영용 OAuth 클라이언트 |
| `pp.auth.google.redirect-uri` | `PP_AUTH_GOOGLE_REDIRECT_URI` | `https://pitch-pulse.kr/api/v1/auth/login/oauth2/code/google`. 경로가 다르면 시작 실패 |
| `pp.auth.signup-enabled` | `PP_AUTH_SIGNUP_ENABLED` | 기본 `false`(신규가입 닫힘). 닫혀 있으면 처음 보는 Google 계정은 `SIGNUP_CLOSED`. 로컬은 `true` |
| `pp.auth.refresh-cleanup-interval` | (속성만) | `1h`. 만료·폐기 계열 정리 주기 |
| `pp.live.allowed-origin` (기존) | `PP_LIVE_ALLOWED_ORIGIN` | `https://pitch-pulse.kr`. STT 입장권 origin, 로그인 후 리다이렉트 대상, 재발급·로그아웃 `Origin` 검사 |

새 테이블은 `auth_refresh_tokens`(토큰 해시만 저장), `auth_user_identities`(`(provider, subject)`)이며 pp-core `src/main/resources/db/auth-*.sql`에 있습니다. 로컬 개발은 Hibernate update로 만듭니다.

## 검증

`./gradlew test`의 다음 시험이 인증·인가를 다룹니다. 테스트는 가짜 테스트 키와 H2를 쓰고 실제 `.env`·Google·LLM을 호출하지 않습니다.

| 시험 | 범위 |
|---|---|
| `LiveTokensTest` | 변조·만료·audience 혼용, 입장권 키로 만든 Access Token 거절, 키 길이·중복 |
| `LiveSecurityTest`, `OpenSecurityTest` | 체인별 401 본문, 내부 토큰 전용 경로, SSE 인증·헤더, 실시간 비활성 시 열린 경로 |
| `AuthApiTest` | Refresh Token 쿠키 속성·해시 저장·회전·재사용 감지·로그아웃·Origin·만료·정리 |
| `GoogleLoginTest`, `GoogleLoginSettingsTest` | 시작 리다이렉트·`returnTo`·취소·실패, 계정 연결 규칙(OIDC 사용자 모의), redirect URI 검증 |
| `GoogleSignupClosedTest` | 신규가입이 닫혔을 때 새 계정 거부, 연결된 계정·미리 등록된 사용자 로그인 |
| `DevelopmentLoginGuardTest` | 개발 로그인 프로필 제한 |
| `ApiAuthorizationTest` | 권한 선언 누락, 역할별 401·403·404, `X-User-Id` 무시 |
| `UserControllerTest` | 내 정보 조회 |
