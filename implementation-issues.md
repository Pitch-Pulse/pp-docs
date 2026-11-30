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

[개발 현황](development-status.md) · [통합 아키텍처](integration-architecture.md)
