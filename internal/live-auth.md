# 실시간 API 인증

기능은 `pp.live.enabled=true`로 켭니다. 기본값은 꺼짐입니다. `pp.live.signing-key`는 32자 이상, `pp.live.internal-token`은 24자 이상이어야 합니다. 실제 값은 환경 설정에만 보관합니다.

## 개발 로그인

`pp.live.development-login=true`를 별도로 지정한 로컬 환경에서만 `POST /api/v1/live/dev/session`을 사용할 수 있습니다. 이메일·표시 이름으로 개발 사용자를 만들거나 재사용하고 `accessToken`, `expiresAt`, `user`를 반환합니다. 이 경로는 비밀번호 로그인이나 운영 인증을 대체하지 않습니다. 로컬 서버는 loopback 주소에 바인딩합니다.

`GET /api/v1/live/me`와 `/api/v1/**` 요청은 `Authorization: Bearer {accessToken}`을 사용합니다. 기존 자료 등록 API에 필요한 `X-User-Id`를 함께 보낼 때 토큰 사용자와 같아야 합니다. 헤더만 보내서는 인증되지 않습니다.

## 권한과 내부 호출

- 프로젝트 생성자는 읽기·쓰기를 할 수 있습니다.
- 활성 PRESENTER는 읽기·쓰기를, 활성 REVIEWER는 읽기만 할 수 있습니다. 탈퇴 멤버는 거절됩니다.
- 기존 `/api/v1/projects/{id}/...`, `/api/v1/documents/{id}/...`도 같은 프로젝트 접근 검사를 받습니다.
- `/internal/v1/live/**`는 브라우저 Access Token 대신 별도 내부 서비스 토큰을 사용합니다.
- Access Token audience는 `pp-core`, WebSocket 입장권 audience는 `pp-stt`로 분리합니다. STT 입장권을 Core Access Token으로 사용할 수 없습니다.

STT 입장권 발급·재발급, 세션 제어와 자산 저장은 발표자 소유권을 확인합니다. 세션 상태·저장 지점은 [live-protocol.md](live-protocol.md), 질문·자산·SSE는 [live-artifacts.md](live-artifacts.md)를 따릅니다.

## 검증

`./gradlew test --tests 'com.skala.pitchpulse.domain.live.*'`로 변조·만료·audience 혼용, 미인증 요청·위조 사용자 헤더, 읽기 전용·탈퇴 멤버를 검증합니다. 테스트는 가짜 테스트 키와 H2를 사용하며 실제 `.env`·LLM 키를 읽지 않습니다.
