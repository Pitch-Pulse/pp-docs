# main 반영 후 남은 개발·검증 계획

업로드 영상의 전사와 문장 정리 범위는 [업로드 영상 전사와 문장 정리](upload-rehearsal-plan.md)에 정리했다.

기준일: 2026-11-30. 코드 PR 38건과 문서 PR 7건을 main에 반영한 뒤의 계획이다. 현재 구현과 실제 시험 결과는 [개발 현황](development-status.md), 기능별 기존 이슈는 [이슈 색인](implementation-issues.md)을 따른다.

**다음 목표는 실제 세 자료로 시작해 최종 질문 음성 재생과 저장 영상 탐색까지 한 번에 통과하는 로컬 E2E다.** CI/CD·배포·통합 리포트·HLS는 이 목표 뒤에 둔다. LLM 질문 판단과 평가는 교체 가능한 경량 어댑터로 유지하며, 담당자의 고급 알고리즘 구현을 이번 연결 작업에 추가하지 않는다.

## 1. 출발점

| 구분 | 현재 상태 |
|---|---|
| 구현·머지 완료 | 기본 클라이언트의 실제 프로젝트/자료/질문/리허설/저장 기록 연결, VAD/STT·비전 병행, Spring 특징/점수, 질문 수정·확정·TTS, 원본/로그 저장·MP4·구간 탐색·SSE |
| 실제로 이어서 확인 | 개발 로그인·프로젝트 생성, PDF 등록·S3 업로드, 약 24초 샘플 리허설→실제 STT→Core 저장→영상/로그 저장→MP4의 21초 구간 탐색 |
| 구성 요소별 확인 | OCR 실제 CPU 추론, TTS 실제 음색 준비·WAV 합성. STT 엔진 선택 기능은 #30으로 머지됐고 기본 엔진은 faster-whisper |
| 아직 통과 기록이 없는 전체 흐름 | 세 자료→실제 OCR 워커/이벤트→실제 LLM 초안→리허설 마지막 전사 반영→질문 확정→TTS→브라우저 재생 |
| 구현·품질 보완 | 장시간 녹화 보관·재접속 내구성, 실제 장치 정확도, 음성 운율 측정, 실제 사용자 인증. Spring 평가는 현재 임시 시선 점수와 사실 지표 수준 |

PR 머지, 자동 테스트 통과, 실제 모델 단독 실행, 서비스 전체 E2E 통과를 각각 기록한다. 이슈별 완료 조건을 확인한 뒤 닫으며, 남은 검증이 있는 이슈는 유지한다.

## 2. P0 — 현재 구현으로 전체 실제 E2E 완주

아래 순서로 실행하고 발견한 결함을 해당 레포의 기능 이슈에서 수정한다. 검증 전에 이미 머지한 기본 기능을 다시 구현하는 작업부터 시작하지 않는다.

| 순서 | 레포·관련 이슈 | 다음 작업 | 완료 기준 |
|---|---|---|---|
| 1 | pp-ocr [#15](https://github.com/Pitch-Pulse/pp-ocr/issues/15)·[#16](https://github.com/Pitch-Pulse/pp-ocr/issues/16), pp-core 문서/OCR 연동 | loopback 접근이 가능한 개발 환경에서 OCR DB 초기화·워커를 실행하고 PostgreSQL/RabbitMQ/S3/Core 연결 검증 | 실제 PRESENTATION/RFP/PROPOSAL의 등록→요청 Outbox→OCR 처리→결과 이벤트→Core 본문 저장·조회가 이어짐. 실패·중복 결과도 확인 |
| 2 | pp-client [#19](https://github.com/Pitch-Pulse/pp-client/issues/19), pp-core [#45](https://github.com/Pitch-Pulse/pp-core/issues/45) | 실제 PDF/PPTX 세 자료로 OCR 상태·본문·버전 교체를 확인하고 LLM 초안 생성 | 세 자료의 성공한 추출 버전으로 질문이 저장·표시됨. 실패/처리 중 자료로 성공을 표시하지 않음. 자료 교체 뒤 이전 초안의 사용 여부가 명확함 |
| 3 | pp-client [#13](https://github.com/Pitch-Pulse/pp-client/issues/13)·[#20](https://github.com/Pitch-Pulse/pp-client/issues/20), pp-core [#36](https://github.com/Pitch-Pulse/pp-core/issues/36)·[#46](https://github.com/Pitch-Pulse/pp-core/issues/46) | 실제 초안이 있는 프로젝트에서 음성·비전 병행과 질문 수정 경로 확인 | 전사/특징이 같은 세션·원본 시간축에 저장됨. 확정 전사만 경량 LLM 경계로 전달되고 질문 버전·반영 위치가 저장됨. LLM 지연 중에도 녹화·전사는 계속됨 |
| 4 | pp-core [#47](https://github.com/Pitch-Pulse/pp-core/issues/47)·[#48](https://github.com/Pitch-Pulse/pp-core/issues/48), pp-tts [#17](https://github.com/Pitch-Pulse/pp-tts/issues/17)·[#18](https://github.com/Pitch-Pulse/pp-tts/issues/18), pp-client [#21](https://github.com/Pitch-Pulse/pp-client/issues/21) | 종료 시 마지막 전사→질문 확정→실제 TTS→브라우저 재생을 연결해서 검증 | 마지막 전사 반영 뒤에만 FROZEN이 되고 같은 확정 버전으로 합성됨. S3 음성이 재생되며 발표 중 재생·입력 혼입이 차단됨. 합성 실패·429·504는 실패 상태와 명시적 재시도로 처리됨 |
| 5 | pp-client [#14](https://github.com/Pitch-Pulse/pp-client/issues/14)·[#22](https://github.com/Pitch-Pulse/pp-client/issues/22), pp-core [#35](https://github.com/Pitch-Pulse/pp-core/issues/35)·[#49](https://github.com/Pitch-Pulse/pp-core/issues/49) | 위와 같은 세션에서 원본·로그·MP4·구간 탐색 재검증 | 종료한 세션이 자동 선택되고 새로고침 뒤에도 기록이 조회됨. 시작/중간/끝 구간으로 이동하며 일시정지로 생긴 원본 시간 간격이 유지됨 |
| 6 | pp-client [#15](https://github.com/Pitch-Pulse/pp-client/issues/15), pp-stt [#20](https://github.com/Pitch-Pulse/pp-stt/issues/20)·[#23](https://github.com/Pitch-Pulse/pp-stt/issues/23), pp-core [#52](https://github.com/Pitch-Pulse/pp-core/issues/52) | 실제 서비스 장애·복구 및 조건부 제외 통합 시험 실행 | STT/Core 일시 중단·재접속·토큰 만료·중복 전달·SSE 재연결·업로드 실패 뒤 전사 누락/중복 성공 처리가 없음. PostgreSQL·Docker 등 실행 조건으로 제외된 Core 통합 시험 42개의 실행 결과를 확보 |

이전 에이전트 환경에서는 OCR init-db/worker의 loopback 접근이 `Operation not permitted`로 차단됐다. 자동 시험의 API 대체 응답으로 이 검증을 대신하지 않고, 접근 가능한 개발 셸/서비스 실행 환경에서 진행한다. 인프라 볼륨 초기화·데이터 삭제를 검증의 기본 절차로 사용하지 않는다.

### P0 실행 시나리오와 남길 증거

1. 공개된 테스트 자료 세 개를 준비하고 문서 종류·버전·특정 추출 문구를 정한다. 실제 사용자 자료나 비밀값을 증거에 포함하지 않는다.
2. 기본 클라이언트에서 로그인→프로젝트 생성→세 자료 업로드→OCR 본문 확인→실제 LLM 초안 생성을 실행한다.
3. 초안을 선택해 리허설을 시작하고 전사·비전/음향 특징·Spring 지표·질문 상태를 확인한다. 일시정지·재개를 포함한다.
4. 발표 종료 후 Client의 마지막 전송 청크, STT 처리 위치, Core 연속 저장 위치, 질문 반영 위치가 맞는지 확인한다.
5. 최종 질문 텍스트·버전과 실제 TTS WAV를 확인하고 브라우저에서 질문 음성을 재생한다. 실패한 질문만 재시도하는 경로도 확인한다.
6. 같은 세션의 원본·비전 로그·MP4를 열어 전사 구간을 눌러 이동하고 새로고침 후 다시 조회한다.
7. 위 흐름을 서비스 일시 중단·재연결·업로드 실패 조건에서 반복하고, 원인별 실패 상태와 복구 결과를 기록한다.

실행 기록에는 커밋 SHA, 실행 환경, 모델/설정/음색 버전, 테스트 문서·프로젝트·세션 식별자, 각 상태 전이, 지연 측정, 통과/실패/미실행 이유를 남긴다. 만료 가능한 서명 URL·토큰·원문·사용자 영상은 공개 PR 증거에서 제외한다. 클라이언트의 페이지 전용 캡처와 자동 시험 보고서를 연결한다.

**P0 종료 조건:** 정상 전체 흐름과 위 장애 시나리오의 실제 실행 기록이 있고, 발견한 기능 결함이 해당 레포에서 수정·회귀 검증됐으며, Core의 제외됐던 통합 시험 실행 결과와 남은 실패 원인이 정리되어 있다. API 대체 응답 브라우저 시험은 별도 회귀 시험으로 계속 유지한다.

### 2026-11-30 P0 착수 기록

- Core `667c2ed`에서 `./gradlew test --rerun-tasks --console=plain`을 실행해 116개 통과·42개 조건부 제외·실패 0을 재확인했다. 제외된 PostgreSQL 시험은 별도의 빈 테스트 DB 생성 후 실행해야 한다. 기존 서비스 DB를 시험 대상으로 쓰거나 볼륨을 초기화하지 않는다.
- 에이전트의 OCR `init-db`는 PostgreSQL loopback `Operation not permitted`로 중단됐고 권한 상승 요청은 실행 정책에서 거절됐다. 사용자는 일반 터미널에서 초기화 후 워커를 실행했으며 Paddle 적재 경고까지 공유했다. 실제 문서 처리 완료는 아직 확인하지 않았다.
- Client [#39](https://github.com/Pitch-Pulse/pp-client/issues/39)·[Draft PR #40](https://github.com/Pitch-Pulse/pp-client/pull/40)에 공개 합성 PDF 세 개·PPTX와 실제 서비스 정상 흐름 시나리오를 추가했다. build·lint·시나리오 발견 및 opt-in 없는 skip을 확인했다. 실제 실행은 Chrome 시작 직후 SIGABRT로 중단돼 로그인·업로드·모델 호출에 도달하지 못했다. 일반 터미널에서 실행을 이어가야 한다.
- 이 Mac에는 PPTX 변환기 `soffice`가 없어 기본 정상 흐름은 세 종류의 PDF로 준비했다. PPTX 실제 추출·실패 복구, 문서 교체, 서비스 중단, 실패 질문만 TTS 재시도 등은 별도 실제 검증으로 남아 있다. 위 Draft는 실제 E2E 완료 근거가 아니다. 실행 명령과 증거 범위는 Client `docs/real-service-e2e.md`에 기록했다.

## 3. P1 — 부족한 구현과 실제 사용 품질 보완

| 레포 | 구현·검증할 부분 | 완료 기준·연결 이슈 |
|---|---|---|
| pp-client | 장시간 녹화를 Blob 전량 메모리 보관·단일 PUT에서 중간 보관·분할 업로드·새로고침 후 미업로드 복구로 확장 | 30분 이상 녹화·업로드 실패·새로고침 뒤 복구에서 원본 보존과 메모리 사용 기록 확보. 기존 [#14](https://github.com/Pitch-Pulse/pp-client/issues/14)에 연결하되 영속 보관과 분할 업로드는 각각의 기능 이슈로 분리 |
| pp-core | 위 Client 확장에 맞는 업로드 상태·중복/미완료 업로드 정리·재개 계약, 영상 변환 작업 복구 | 같은 녹화의 중복 저장 방지, 일부 실패에서 재개, 변환 실패·중단 후 상태와 재시도 확인. [#35](https://github.com/Pitch-Pulse/pp-core/issues/35)·[#49](https://github.com/Pitch-Pulse/pp-core/issues/49) |
| pp-stt | SeloWhisper를 실제 LIVE 경로에서 사용해 필러/반복 태그·어절 시각 확인, 장시간·다중 연결·Outbox 재시작 검증 | 기본 faster-whisper와 선택 엔진의 호환성·정확도·지연 기록. 31분 입력과 정답 어절/태그 대조. 미지원 지표를 0으로 표시하지 않음. [#22](https://github.com/Pitch-Pulse/pp-stt/issues/22)·[#23](https://github.com/Pitch-Pulse/pp-stt/issues/23) |
| pp-stt + pp-core | 음성 무음 구간·음높이·음량 측정값 계약 및 계산 연결 | STT [#29](https://github.com/Pitch-Pulse/pp-stt/issues/29)와 Core [#34](https://github.com/Pitch-Pulse/pp-core/issues/34). 현재 Client RMS/클리핑과의 역할을 먼저 정하고 단위·원본 시각·측정 불가·샘플링/버전·중복 집계를 명시. 전사문으로 억양/성량을 추정하지 않음 |
| pp-client + pp-core | 실제 얼굴/자세/시선 검증과 Spring 평가 규칙 연결 | 현재 `development-gaze-v1`은 임시 시선 점수다. Client [#16](https://github.com/Pitch-Pulse/pp-client/issues/16)·[#23](https://github.com/Pitch-Pulse/pp-client/issues/23), Core [#51](https://github.com/Pitch-Pulse/pp-core/issues/51). 조명·거리·움직임·얼굴 없음의 근거 데이터를 확보하고 담당 평가 로직을 어댑터에 연결 |
| pp-tts | 최종 질문 여러 개·음색/말투·캐시·취소·대기 제한의 실제 모델 검증 | 반복 입력 캐시, 다른 음색/설정 버전의 캐시 분리, 실패 질문만 재시도, 추론 시작 뒤 시간 초과의 자동 재요청 방지. [#17](https://github.com/Pitch-Pulse/pp-tts/issues/17)·[#18](https://github.com/Pitch-Pulse/pp-tts/issues/18) |
| pp-ocr | 실제 PDF/PPTX 유형·긴 문서·부분 실패·결과 중복·워커 중단의 회귀 검증과 결함 보완 | 문서/페이지/버전 바인딩, 재시도·DLQ·본문 품질·측정값 기록. [#15](https://github.com/Pitch-Pulse/pp-ocr/issues/15)·[#16](https://github.com/Pitch-Pulse/pp-ocr/issues/16) |
| pp-client + pp-core | 실제 사용자 인증 방식 확정과 연결 | 현재는 명시적 개발 로그인이다. Core [#31](https://github.com/Pitch-Pulse/pp-core/issues/31), Client [#18](https://github.com/Pitch-Pulse/pp-client/issues/18). [인증 API 초안](api/auth.md)을 확정하고 실제 로그인·만료·프로젝트 권한·리뷰어 제한을 검증 |
| pp-client | 실제 카메라/마이크·장치·브라우저 호환성과 입력 정리 | 우선 데스크톱 Chrome·Safari, 모바일 Safari·Chrome에서 권한 거절/회수·백그라운드 전환·재생/녹화·모델 실패를 확인하고 지원 범위를 문서화. [#15](https://github.com/Pitch-Pulse/pp-client/issues/15)·[#16](https://github.com/Pitch-Pulse/pp-client/issues/16) |

각 구현은 해당 레포에서 이슈 하나당 목적 하나로 나눈다. 새 기능은 이슈를 먼저 만들고 작은 커밋·PR로 처리한다. 위 표 전체를 묶는 통합 구현 이슈는 만들지 않는다. 새로운 영속 보관/분할 업로드/작업 lease 등이 필요하면 레포별 이슈를 따로 생성한다.

## 4. P2 — 로컬 E2E 이후 진행

- 통합 리포트와 평가표 업무 API: Core [#37](https://github.com/Pitch-Pulse/pp-core/issues/37)·[#38](https://github.com/Pitch-Pulse/pp-core/issues/38). 현재 실시간 연결·임시 점수와 분리한다.
- LLM 질문 판단·평가 알고리즘의 품질 고도화: 담당 구현을 `LiveQuestionAdapter`·`LiveScoreAdapter` 경계로 교체한다. 현재 작업은 입력/출력·버전·실패 계약을 유지한다.
- HLS/ABR: 현재 MP4 faststart + HTTP Range + `currentTime` 탐색으로 기본 요구를 검증한 뒤, 장시간·여러 화질·네트워크 실측에 따라 도입을 결정한다.
- 운영 배포·CI/CD 확장·GPU 성능/VRAM·부하·다중 프로세스 lease/Outbox·관측 지표: 별도 운영 단계에서 처리한다. 기존 CI의 실패 수리는 필요한 개발 검증에 포함한다.
- 일정 API 등 실시간 리허설 핵심 경로 밖의 제품 기능은 별도 기능 계획으로 관리한다.

## 5. 검증 기준과 갱신 방법

- 최신 수치는 [개발 현황의 검증 표](development-status.md#이번-범위의-검증-기록)에 실행 출처와 함께 기록한다. 테스트 개수를 기능 완성도나 코드 커버리지 백분율로 바꾸지 않는다.
- 실제 모델을 사용하지 않는 CI, 실제 모델 단독 smoke, 실제 서비스 E2E를 구분한다. 모델 표식 제외·Docker 조건부 건너뜀·환경 차단은 각각 이유를 남긴다.
- `qualityTest`와 GPU 품질·성능 시험은 현재 기본 통과 목록에 포함하지 않는다. 범위·환경을 정한 뒤 별도 실행한다.
- 모델 실행·LLM 호출·장시간 녹화의 원문/음성/비밀값은 공개 로그에 남기지 않는다. 루트 README를 바꾸지 않고 이 문서와 관련 계약 문서를 갱신한다.

[현재 구현·테스트](development-status.md) · [실행 환경](internal/local-development.md) · [기능 이슈·머지 기록](implementation-issues.md) · [질문·특징·자산 계약](internal/live-artifacts.md)
