# 저장소별 구현 이슈

통합 구현 이슈를 새로 만들지 않고 기능별 이슈·브랜치·PR로 진행합니다. 커밋은 `type: 한국어 변경 내용` 형식으로 한 가지 변경만 담습니다. 아래 목록은 작업 색인이며 구현 완료를 뜻하지 않습니다.

## 기존 이슈 재사용

| 저장소 | 이슈 | 범위 |
|---|---|---|
| pp-core | [#31](https://github.com/Pitch-Pulse/pp-core/issues/31) | 인증·권한 |
| pp-core | [#32](https://github.com/Pitch-Pulse/pp-core/issues/32) | 프로젝트 API |
| pp-core | [#33](https://github.com/Pitch-Pulse/pp-core/issues/33) | LIVE 세션·입장권 |
| pp-core | [#34](https://github.com/Pitch-Pulse/pp-core/issues/34) | 경량 음성 평가·코칭 연결 |
| pp-core | [#35](https://github.com/Pitch-Pulse/pp-core/issues/35) | 영상·비전 로그 업로드 |
| pp-core | [#36](https://github.com/Pitch-Pulse/pp-core/issues/36) | 리포트 독립 확정 전사 수신 |
| pp-client | [#11](https://github.com/Pitch-Pulse/pp-client/issues/11) | 공유 입력·PCM |
| pp-client | [#12](https://github.com/Pitch-Pulse/pp-client/issues/12) | VAD·발화 경계 |
| pp-client | [#13](https://github.com/Pitch-Pulse/pp-client/issues/13) | WebSocket·전사 UI |
| pp-client | [#14](https://github.com/Pitch-Pulse/pp-client/issues/14) | 업로드·서버 기록 조회 |
| pp-client | [#15](https://github.com/Pitch-Pulse/pp-client/issues/15) | 전체 흐름·장애 검증 |
| pp-stt | [#11](https://github.com/Pitch-Pulse/pp-stt/issues/11) | WebSocket 수명 |
| pp-stt | [#12](https://github.com/Pitch-Pulse/pp-stt/issues/12) | 전사 버퍼·확정 |
| pp-stt | [#20](https://github.com/Pitch-Pulse/pp-stt/issues/20) | 입장권·origin 검증 |
| pp-stt | [#22](https://github.com/Pitch-Pulse/pp-stt/issues/22) | transformers 엔진 |
| pp-stt | [#29](https://github.com/Pitch-Pulse/pp-stt/issues/29) | 음성 무음 구간·음높이·음량 측정값 |
| pp-tts | [#17](https://github.com/Pitch-Pulse/pp-tts/issues/17) | 로컬 모델·목소리 준비 |
| pp-ocr | [#15](https://github.com/Pitch-Pulse/pp-ocr/issues/15) | Spring 업로드·결과 계약 |
| pp-ocr | [#16](https://github.com/Pitch-Pulse/pp-ocr/issues/16) | 결합·장애 검증 |
| pp-docs | [#1](https://github.com/Pitch-Pulse/pp-docs/issues/1) | 공통 통신·저장 계약 |

## 추가한 기능 이슈

| 저장소 | 이슈 | 목적 |
|---|---|---|
| pp-core | [#45](https://github.com/Pitch-Pulse/pp-core/issues/45) | 세 자료 OCR 본문 기반 Q&A 초안 생성·저장 API |
| pp-core | [#46](https://github.com/Pitch-Pulse/pp-core/issues/46) | 확정 전사 기반 질문 수정 어댑터와 버전 관리 |
| pp-core | [#47](https://github.com/Pitch-Pulse/pp-core/issues/47) | 발표 종료 시 최종 전사 기준 질문 확정 |
| pp-core | [#48](https://github.com/Pitch-Pulse/pp-core/issues/48) | 확정 질문 TTS 요청과 음성 캐시·재생 URL API |
| pp-core | [#49](https://github.com/Pitch-Pulse/pp-core/issues/49) | 녹화 영상의 재생용 MP4 변환 작업 |
| pp-core | [#50](https://github.com/Pitch-Pulse/pp-core/issues/50) | 로컬 dotenv 로딩과 서비스 연결 설정 |
| pp-core | [#51](https://github.com/Pitch-Pulse/pp-core/issues/51) | 비전 특징 수신과 경량 서버 평가 어댑터 |
| pp-core | [#52](https://github.com/Pitch-Pulse/pp-core/issues/52) | 실시간 점수와 질문 준비 상태 이벤트 구독 |
| pp-client | [#18](https://github.com/Pitch-Pulse/pp-client/issues/18) | 개발 사용자와 실제 프로젝트 API 연결 |
| pp-client | [#19](https://github.com/Pitch-Pulse/pp-client/issues/19) | 세 자료 업로드와 OCR 상태·본문 조회 화면 |
| pp-client | [#20](https://github.com/Pitch-Pulse/pp-client/issues/20) | Q&A 초안과 실시간 질문 수정 상태 표시 |
| pp-client | [#21](https://github.com/Pitch-Pulse/pp-client/issues/21) | 최종 질문 음성 재생과 발화 입력 제어 |
| pp-client | [#22](https://github.com/Pitch-Pulse/pp-client/issues/22) | 서버 영상 재생과 구간 타임라인 탐색 |
| pp-client | [#23](https://github.com/Pitch-Pulse/pp-client/issues/23) | 비전·음향 특징 전송과 서버 점수 표시 |
| pp-stt | [#23](https://github.com/Pitch-Pulse/pp-stt/issues/23) | 확정 전사 전달 Outbox와 재시도 |
| pp-tts | [#18](https://github.com/Pitch-Pulse/pp-tts/issues/18) | 질문 합성 대기 취소와 시간 제한 처리 |

## 브랜치와 PR 단위

- 브랜치: `type/이슈번호-영문-작업명`. 다른 이슈의 기능은 별도 브랜치와 PR로 나눕니다.
- 선행 기능 위에 쌓는 경우 PR base를 선행 브랜치로 두고 의존성을 명시합니다.
- 각 이슈 안에서도 구현·검증·문서의 논리적 변경을 작은 커밋으로 남깁니다.
- 실제 완료 조건을 충족한 이슈에만 `Closes`를 사용합니다. 기능의 일부만 연결했다면 `Refs`로 남깁니다.
- LLM 질문 판단과 평가는 교체 가능한 얇은 어댑터로 연결하고, 알고리즘 고도화를 이번 연결 작업에 섞지 않습니다.
- 배포·CI/CD·통합 리포트·GPU 품질/부하 검증 이슈는 현 작업 완료로 닫지 않습니다.

[개발 현황](development-status.md) · [다음 개발·검증 계획](next-steps.md) · [통합 아키텍처](integration-architecture.md)

## 기본 워크스페이스 연결 보완

- [Client #37](https://github.com/Pitch-Pulse/pp-client/issues/37) · [PR #38](https://github.com/Pitch-Pulse/pp-client/pull/38): 기본 홈·프로젝트·자료·리허설 메뉴의 실제 서비스 연결. 기존 `/live` 전용 연결을 기본 클라이언트 동선으로 반영한다.

## main 반영 PR 색인

2026-11-30 코드 PR 38건(Core 15·Client 13·STT 6·TTS 2·OCR 2)과 문서 PR 7건을 main에 반영했다. Client #24는 그전에 반영되어 아래에 함께 기록한다. 표의 선행 브랜치는 개발 당시 의존 관계이며 현재 PR base는 main이다. main 반영과 전체 실제 E2E 통과는 별개이고, 남은 검증/구현은 [next-steps.md](next-steps.md)를 따른다. 통합 이슈 Core #44는 not_planned로 닫았으며 기능별 이슈를 사용한다.

### pp-core

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#53](https://github.com/Pitch-Pulse/pp-core/pull/53) | feat: 실시간 API 인증과 프로젝트 접근 권한 연결 | `main` |
| [#54](https://github.com/Pitch-Pulse/pp-core/pull/54) | feat: 실제 프로젝트와 멤버 조회 API 제공 | `feat/31-live-auth` |
| [#55](https://github.com/Pitch-Pulse/pp-core/pull/55) | build: Core 로컬 dotenv와 연결 프로필 구성 | `feat/32-project-api` |
| [#56](https://github.com/Pitch-Pulse/pp-core/pull/56) | feat: LIVE 세션 수명과 STT 입장권 API 추가 | `build/50-local-env` |
| [#57](https://github.com/Pitch-Pulse/pp-core/pull/57) | feat: 확정 전사 수신과 리허설 종료 정합성 보장 | `feat/33-live-sessions` |
| [#58](https://github.com/Pitch-Pulse/pp-core/pull/58) | feat: 세 문서 기반 질문 초안 생성과 저장 | `feat/36-transcript-inbox` |
| [#59](https://github.com/Pitch-Pulse/pp-core/pull/59) | feat: 확정 전사에 따른 실시간 질문 수정 | `feat/45-document-question-drafts` |
| [#60](https://github.com/Pitch-Pulse/pp-core/pull/60) | feat: 최종 전사 반영 후 질문 확정 | `feat/46-live-question-refinement` |
| [#61](https://github.com/Pitch-Pulse/pp-core/pull/61) | feat: 확정 질문 합성과 저장 음성 재생 제공 | `feat/47-finalize-live-questions` |
| [#62](https://github.com/Pitch-Pulse/pp-core/pull/62) | fix: 음성 재입장 최신 저장 위치 검증 지원 | `feat/48-question-audio` |
| [#63](https://github.com/Pitch-Pulse/pp-core/pull/63) | feat: 리허설 원본 영상과 비전 로그 저장 API 추가 | `fix/36-admission-checkpoint` |
| [#64](https://github.com/Pitch-Pulse/pp-core/pull/64) | feat: 원본 보관과 탐색 가능한 MP4 재생본 생성 | `feat/35-live-asset-storage` |
| [#65](https://github.com/Pitch-Pulse/pp-core/pull/65) | feat: 리허설 특징 저장과 경량 개발 점수 제공 | `feat/49-mp4-replay` |
| [#66](https://github.com/Pitch-Pulse/pp-core/pull/66) | fix: 빈 확정 전사의 불필요한 LLM 호출 생략 | `feat/51-live-feature-scoring` |
| [#67](https://github.com/Pitch-Pulse/pp-core/pull/67) | feat: 실시간 점수와 질문 준비 상태 SSE 제공 | `fix/46-empty-transcript-refinement` |

### pp-client

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#24](https://github.com/Pitch-Pulse/pp-client/pull/24) | feat: 실제 사용자와 프로젝트 연결 | `main` |
| [#25](https://github.com/Pitch-Pulse/pp-client/pull/25) | feat: 세 문서 업로드와 OCR 상태 조회 | `feat/18-live-projects` |
| [#26](https://github.com/Pitch-Pulse/pp-client/pull/26) | feat: Q&A 초안 생성과 상태 조회 | `feat/19-document-upload` |
| [#27](https://github.com/Pitch-Pulse/pp-client/pull/27) | feat: 공유 미디어 스트림과 연속 PCM 캡처 | `feat/20-question-drafts-ui` |
| [#28](https://github.com/Pitch-Pulse/pp-client/pull/28) | feat: Silero VAD와 원본 발화 구간 처리 | `feat/11-shared-audio-capture` |
| [#29](https://github.com/Pitch-Pulse/pp-client/pull/29) | feat: 실시간 리허설과 전사 저장 확인 연결 | `feat/12-vad-segments` |
| [#30](https://github.com/Pitch-Pulse/pp-client/pull/30) | feat: 확정 질문 음성 재생과 입력 종료 조건 연결 | `feat/13-live-speech-transport` |
| [#31](https://github.com/Pitch-Pulse/pp-client/pull/31) | feat: 리허설 원본과 비전 로그 서버 저장 | `feat/21-question-audio-playback` |
| [#32](https://github.com/Pitch-Pulse/pp-client/pull/32) | feat: 저장 영상 재생과 전사 구간 탐색 | `feat/14-recording-upload` |
| [#33](https://github.com/Pitch-Pulse/pp-client/pull/33) | feat: 비전 음성 특징 전송과 Spring 지표 표시 | `feat/22-saved-video-timeline` |
| [#34](https://github.com/Pitch-Pulse/pp-client/pull/34) | test: 실제 모델 샘플 리허설과 초기 입력 시계 검증 | `feat/23-live-feature-batches` |
| [#35](https://github.com/Pitch-Pulse/pp-client/pull/35) | feat: 점수와 질문 SSE 구독 및 REST 상태 복구 | `test/15-live-synthetic-input` |
| [#36](https://github.com/Pitch-Pulse/pp-client/pull/36) | fix: 최종 전사 저장 확인 후 반복 조회 종료 | `feat/23-live-state-subscription` |
| [#38](https://github.com/Pitch-Pulse/pp-client/pull/38) | fix: 기본 워크스페이스와 실제 실시간 리허설 흐름 연결 | `fix/13-final-transcript-polling` |

### pp-stt

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#24](https://github.com/Pitch-Pulse/pp-stt/pull/24) | feat: 실시간 입장권과 세션 접속 권한 검증 | `main` |
| [#25](https://github.com/Pitch-Pulse/pp-stt/pull/25) | feat: 실시간 PCM 발화 버퍼와 원본 시간 유지 | `feat/20-live-ticket-auth` |
| [#26](https://github.com/Pitch-Pulse/pp-stt/pull/26) | feat: 확정 전사 보존과 Core 저장 확인 재시도 | `feat/12-streaming-buffer` |
| [#27](https://github.com/Pitch-Pulse/pp-stt/pull/27) | feat: PCM 실시간 전사 WebSocket 연결 | `feat/23-result-outbox` |
| [#28](https://github.com/Pitch-Pulse/pp-stt/pull/28) | fix: 재연결 전 Core 최신 전사 위치 확인 | `feat/11-live-websocket` |
| [#30](https://github.com/Pitch-Pulse/pp-stt/pull/30) | feat: transformers 기반 SeloWhisper 엔진을 설정으로 선택 | `main` |

### pp-tts

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#19](https://github.com/Pitch-Pulse/pp-tts/pull/19) | fix: TTS 목소리 준비 상태 사전 검증 | `main` |
| [#20](https://github.com/Pitch-Pulse/pp-tts/pull/20) | fix: 합성 대기 취소와 제한 시간 처리 | `feat/17-local-tts-readiness` |

### pp-ocr

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#51](https://github.com/Pitch-Pulse/pp-ocr/pull/51) | build: 로컬 CPU OCR 준비와 개발 환경 테스트 격리 | `main` |
| [#52](https://github.com/Pitch-Pulse/pp-ocr/pull/52) | fix: OCR 검증 이미지 사전 확인과 실제 추론 기록 | `feat/15-local-integration` |

### pp-docs

| PR | 기능 | 선행 브랜치 |
|---|---|---|
| [#6](https://github.com/Pitch-Pulse/pp-docs/pull/6) | docs: 실시간 기능 현황과 저장소별 구현 경계 정리 | `main` |
| [#7](https://github.com/Pitch-Pulse/pp-docs/pull/7) | docs: 실시간 인증과 권한 계약 설명 | `docs/realtime-development-status` |
| [#8](https://github.com/Pitch-Pulse/pp-docs/pull/8) | build: 비밀값을 분리한 로컬 설정 도구 제공 | `docs/1-live-auth-contract` |
| [#9](https://github.com/Pitch-Pulse/pp-docs/pull/9) | docs: 실시간 PCM과 확정 전사 저장 계약 | `docs/1-local-env` |
| [#10](https://github.com/Pitch-Pulse/pp-docs/pull/10) | docs: 실시간 구현 현황과 질문 측정 저장 계약 갱신 | `docs/1-live-protocol` |
| [#11](https://github.com/Pitch-Pulse/pp-docs/pull/11) | docs: 기본 워크스페이스 실제 연결과 검증 현황 갱신 | `docs/1-live-implementation-contracts` |
| [#12](https://github.com/Pitch-Pulse/pp-docs/pull/12) | docs: TTS 준비 상태와 대기 제한 계약 보완 | `main` |
