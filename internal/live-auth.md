# 실시간 API 인증

기능은 `pp.live.enabled=true`로 켭니다. 기본값은 꺼짐입니다. `pp.auth.token-signing-key`와 `pp.live.signing-key`는 각각 32자 이상이고 서로 달라야 하며, `pp.live.internal-token`은 24자 이상이어야 합니다. 조건이 맞지 않으면 Core가 시작하지 않습니다. 실제 값은 환경 설정에만 보관합니다.

## 개발 로그인

`pp.live.development-login=true`를 별도로 지정한 로컬 환경에서만 `POST /api/v1/live/dev/session`을 사용할 수 있습니다. 이메일·표시 이름으로 개발 사용자를 만들거나 재사용하고 `accessToken`, `expiresAt`, `user`를 반환합니다. 이 경로는 운영 인증을 대체하지 않습니다. 로컬 서버는 loopback 주소에 바인딩합니다.

이메일만으로 그 사용자의 토큰을 받을 수 있으므로 외부에 공개하는 환경에서 켜면 안 됩니다. 운영 로그인은 Google 로그인([api/auth.md](../api/auth.md))이며, 전환 후에는 `local` 프로필에서만 켤 수 있습니다([아래](#google-로그인-전환-초안)).

`GET /api/v1/live/me`와 `/api/v1/**` 요청은 `Authorization: Bearer {accessToken}`을 사용합니다. 기존 자료 등록 API에 필요한 `X-User-Id`를 함께 보낼 때 토큰 사용자와 같아야 합니다. 헤더만 보내서는 인증되지 않습니다.

## 권한과 내부 호출

- 프로젝트 생성자는 읽기·쓰기를 할 수 있습니다.
- 활성 PRESENTER는 읽기·쓰기를, 활성 REVIEWER는 읽기만 할 수 있습니다. 탈퇴 멤버는 거절됩니다.
- 기존 `/api/v1/projects/{id}/...`, `/api/v1/documents/{id}/...`도 같은 프로젝트 접근 검사를 받습니다.
- `/internal/v1/live/**`는 브라우저 Access Token 대신 별도 내부 서비스 토큰을 사용합니다.
- Access Token audience는 `pp-core`, WebSocket 입장권 audience는 `pp-stt`로 분리합니다. STT 입장권을 Core Access Token으로 사용할 수 없습니다.

STT 입장권 발급·재발급, 세션 제어와 자산 저장은 발표자 소유권을 확인합니다. 세션 상태·저장 지점은 [live-protocol.md](live-protocol.md), 질문·자산·SSE는 [live-artifacts.md](live-artifacts.md)를 따릅니다.

## 서명 키

[Core #69](https://github.com/Pitch-Pulse/pp-core/issues/69)에서 Access Token과 STT 입장권의 서명 키를 나눴습니다.

| 키 | 환경 변수 | 쓰는 곳 | 가진 곳 |
|---|---|---|---|
| `pp.auth.token-signing-key` | `PP_AUTH_TOKEN_SIGNING_KEY` | Access Token(`aud=pp-core`) 발급·검증 | Core만 |
| `pp.live.signing-key` | `PP_LIVE_SIGNING_KEY` | STT 입장권(`aud=pp-stt`) 발급 | Core, pp-stt(`PP_STT_LIVE_SIGNING_KEY`) |

- `aud`는 서명된 내용 안의 값이라, 키를 가진 쪽은 어느 audience로든 토큰을 만들 수 있습니다. 키를 나눠 STT 서버에서 입장권 키가 노출돼도 Core Access Token을 만들 수 없게 합니다.
- pp-stt의 설정 이름과 코드는 바뀌지 않았습니다.
- 키를 바꾸면 이전에 발급한 Access Token은 모두 무효가 되어 다시 로그인해야 합니다.

## Google 로그인 전환 `초안`

[api/auth.md](../api/auth.md)의 Google 로그인을 붙이면서 아래를 바꿉니다. 위 절들은 현재 구현된 동작입니다.

| 항목 | 현재 구현 | 전환 후 | 이슈 |
|---|---|---|---|
| 인증 처리 | `LiveWebConfig`의 `HandlerInterceptor` | Spring Security `SecurityFilterChain`. 401/403 응답 형식은 그대로 | [Core #68](https://github.com/Pitch-Pulse/pp-core/issues/68) |
| Access Token | 8시간, Client `sessionStorage` 보관 | 15분, Client 메모리 보관. Refresh Token 쿠키로 재발급 | [Core #70](https://github.com/Pitch-Pulse/pp-core/issues/70), [Client #46](https://github.com/Pitch-Pulse/pp-client/issues/46) |
| 로그인 | 개발 로그인(설정으로 어느 프로필에서나 켤 수 있음) | Google 로그인. 개발 로그인은 `local` 프로필에서만 | [Core #71](https://github.com/Pitch-Pulse/pp-core/issues/71) |
| 프로젝트 권한 | 인터셉터의 URL 정규식 + 컨트롤러의 `LiveAccess` 호출 | 메서드 단위 인가(`@PreAuthorize`). `X-User-Id`는 무시 | [Core #72](https://github.com/Pitch-Pulse/pp-core/issues/72) |

### 필터 체인

| 경로 | 인증 | 세션 |
|---|---|---|
| `/internal/v1/live/**` | 내부 서비스 토큰(`pp.live.internal-token`), 상수 시간 비교 | 없음 |
| `/api/v1/auth/**` | 로그인 시작·콜백은 누구나. 재발급·로그아웃은 Refresh Token 쿠키와 `Origin` 검사 | 로그인 중 인가 요청 상태만 |
| `/api/v1/live/dev/session` | 누구나. `local` 프로필에서 켰을 때만 동작하고 아니면 404 | 없음 |
| 나머지 `/api/**` | Access Token(`aud=pp-core`) | `STATELESS` |

- 개발 로그인 응답도 Refresh Token 쿠키를 설정합니다. Google 없이 재발급·로그아웃·여러 탭 동작을 시험할 수 있습니다.
- `local`이 아닌 프로필에서 `pp.live.development-login=true`이면 Core가 시작하지 않습니다.

### 설정

`pp.auth.token-signing-key`는 구현됐고, 나머지 이름은 `초안`이며 구현에서 확정합니다. 로컬 값은 [local-development.md](local-development.md#google-로그인-로컬-시험)를 봅니다.

| 속성 | 환경 변수 | 운영 값·기본값 |
|---|---|---|
| `pp.auth.token-signing-key` | `PP_AUTH_TOKEN_SIGNING_KEY` | 32자 이상 임의 값. `pp.live.signing-key`와 달라야 함 |
| `pp.auth.google.client-id` | `PP_AUTH_GOOGLE_CLIENT_ID` | 운영용 OAuth 클라이언트 |
| `pp.auth.google.client-secret` | `PP_AUTH_GOOGLE_CLIENT_SECRET` | 운영용 OAuth 클라이언트 |
| `pp.auth.google.redirect-uri` | `PP_AUTH_GOOGLE_REDIRECT_URI` | `https://pitch-pulse.kr/api/v1/auth/login/oauth2/code/google` |
| `pp.auth.cookie-secure` | `PP_AUTH_COOKIE_SECURE` | 기본 `true`. 로컬 HTTP에서만 `false` |
| `pp.auth.access-ttl` | `PP_AUTH_ACCESS_TTL` | `15m` |
| `pp.auth.refresh-ttl` | `PP_AUTH_REFRESH_TTL` | `14d` (마지막 회전부터) |
| `pp.auth.refresh-max-age` | `PP_AUTH_REFRESH_MAX_AGE` | `30d` (로그인부터) |
| `pp.live.allowed-origin` (기존) | `PP_LIVE_ALLOWED_ORIGIN` | `https://pitch-pulse.kr`. 콜백 리다이렉트 대상과 재발급·로그아웃 `Origin` 검사에도 씀 |

## 검증

`./gradlew test --tests 'com.skala.pitchpulse.domain.live.*'`로 변조·만료·audience 혼용, 미인증 요청·위조 사용자 헤더, 읽기 전용·탈퇴 멤버를 검증합니다. 테스트는 가짜 테스트 키와 H2를 사용하며 실제 `.env`·LLM 키를 읽지 않습니다.
