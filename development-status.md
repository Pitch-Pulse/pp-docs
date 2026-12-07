# 실시간 리허설 개발 현황

## 2026-12-07 · 종료 리포트와 복구

- 실제 Chrome에서 HTTPS → WSS → Whisper small CPU → Core/PostgreSQL → 원본 영상·비전 로그 → 종료 리포트 → 새 탭 재조회까지 연속 3회 통과했다. 확정 전사 13개, 발화 종료부터 final까지 p50 1,941ms·p95 3,528ms였다. 초기 시험에서 확정 추론 큐 포화를 관측했고, 개선 뒤 정상과 복구를 다시 실행했다. 발표자는 원본 저장 후 리포트를 생성하고 실패한 버전을 재시도할 수 있다. [리포트 UI](https://github.com/Pitch-Pulse/pp-client/pull/88) · [실제 서비스 시험·화면](https://github.com/Pitch-Pulse/pp-client/pull/92)
- 로컬 프록시 재시작과 STT 교체 뒤 저장 지점부터 재개해 각각 같은 회차의 전사 3개·4개를 재조회했다. 별도로 두 세션을 열고 세 번째 입장 포화, 슬롯 해제, 125초 연결 유지와 재입장, 최종 Core CLOSED를 확인했다. [STT 운영 점검·원인별 지표](https://github.com/Pitch-Pulse/pp-stt/pull/56)
- VAD는 합성 필러와 작은 목소리를 검출했다. 4초 악기음 중 앞 1.248초는 발화로 오검출했다. 사람이 표시한 촬영 자료를 기다리는 비전 정확도 시험과 원격 L4 실시간 검증은 별도 이슈에서 추적한다. [VAD 측정](https://github.com/Pitch-Pulse/pp-client/pull/90) · [사람 촬영 검증](https://github.com/Pitch-Pulse/pp-client/issues/16) · [L4 배포·검증](https://github.com/Pitch-Pulse/pp-stt/issues/13)


기준일: 2026-11-30. 아래 구현은 각 저장소의 **main** 기준이다. 코드 PR 38건(Core 15·Client 13·STT 6·TTS 2·OCR 2)과 문서 PR 7건을 반영했고, main의 파일 트리가 검증한 최종 개발 브랜치와 일치함을 확인했다. 전체 사용자 흐름의 실제 E2E 검증은 남아 있다. 기능별 이슈·머지 기록은 [implementation-issues.md](implementation-issues.md), 이후 작업의 우선순위·완료 기준은 [next-steps.md](next-steps.md)를 따른다.

현재 **실제 샘플 입력 → VAD → STT → Spring 전사 저장 → 종료 → 영상·비전 로그 저장 → MP4 변환·구간 탐색**을 native Chrome에서 확인했다. OCR 실제 CPU 추론과 TTS 실제 합성도 각각 확인했다. **세 문서 업로드 → OCR 워커 → 실제 LLM 초안 → 확정 질문 TTS**를 한 번에 잇는 전체 브라우저 검증은 아직 남아 있다.

## 구현한 부분

| 영역 | main에 구현된 동작 | 실제 검증 범위 |
|---|---|---|
| 사용자·프로젝트 | 명시적 개발 로그인, Bearer 인증, 프로젝트·멤버·발표자 권한, 실제 DB API | 실제 Chrome 로그인·프로젝트 생성·재조회. 변조·만료·권한 자동 테스트 |
| 세 자료·OCR UI | PRESENTATION/RFP/PROPOSAL 등록·서명 업로드·완료 확인·본문 조회·추출 상태 표시·버전 교체 | Core/OCR 계약·처리 테스트, OCR VL CPU 모델 실제 4블록·97자 추론. 실제 broker/DB E2E는 미검증 |
| Q&A 초안 | 세 문서의 성공한 추출 버전 스냅샷, 비동기 LLM 초안·저장·조회·실패 재시도 | Core H2·대체 어댑터 테스트. 실제 세 자료 전체 흐름은 미검증 |
| 공유 입력 | 단일 카메라·마이크 스트림, PCM16 16kHz resampling, MediaPipe·녹화 시간축 공유 | 도형 영상·실제 합성 음성으로 Chrome 실행. 실제 사용자 장치 정확도는 미검증 |
| VAD | 로컬 번들 Silero V5, 선행 음성·침묵·최대 발화·마지막 짧은 입력 처리 | 실제 ONNX의 무음·잡음·톤·생성 음성 시험, 브라우저 실제 VAD/STT |
| STT | 입장권/origin, 세션 버퍼·확정/중간 전사, 제한된 추론 큐, SQLite Outbox·Core ACK, 선택 가능한 SeloWhisper transformers 엔진 | 실제 Whisper small과 Spring 저장, 취소·재입장·중복·순서·장애 자동 테스트. 새 엔진의 LIVE·GPU·장시간·정답 대조는 남음 |
| 세션 종료·복구 | READY/RUNNING/PAUSED/DRAINING/CLOSED/CANCELLED, 연속 저장 지점과 마지막 청크 확인 | Chrome 일시정지·재개·최종 전사 저장. 재연결은 자동 계약 테스트, 실제 네트워크 단절 시험은 남음 |
| Spring 점수 | 원시 비전·음향 특징의 멱등 배치 저장, 교체 가능한 `development-gaze-v1`, 확정 전사 최근 200구간 발화 지표 | 실제 특징 저장·지표 표시, 측정 부족·권한·멱등 테스트. 얼굴 없는 샘플은 점수 null |
| 질문 수정·확정 | 확정 전사만 합쳐 경량 어댑터 호출, 버전·반영 지점, 실패 시 기존 질문 유지, 최종 저장 후 FROZEN | Core 상태·종료·실패 테스트. 빈 전사는 LLM 호출 없이 반영 지점만 갱신 |
| 질문 TTS | 확정 버전 합성·캐시·S3 저장·질문별 재시도·입력 중 재생 차단, 모든 계열의 목소리 사전 검사, QA/batch 대기 제한과 취소·시간 초과 구분 | 실제 Qwen readiness·WAV 합성 1.76초를 별도 확인. 준비 실패 원인·추론 시작 전/후 재시도·HTTP 오류 경계 자동 테스트. 실제 전체 질문 브라우저 경로는 미검증 |
| 상태 구독 | Bearer fetch SSE, 최신 점수·질문·음성·영상 상태, 연결 공유·정리·REST 복구 | native Chrome의 `실시간 상태 연결됨` 및 서버 지표 수신. 연결 제한·파서 테스트 |
| 영상·로그 | 원본과 로그 별도 저장·크기/종류/해시 검증, FFmpeg H.264/AAC MP4 faststart, 변환 실패 재시도 | 실제 약 24초 Chrome 녹화 업로드·로그 저장·MP4 생성, 00:21 구간 버튼 → 0:21/0:24 확인 |
| 환경·문서 | Core .env 읽기, 서비스별 최소 설정 생성, 비밀값 분리, 실행·계약·검증 문서 | 설정 생성 멱등·보존·비밀값 범위 테스트. 실제 .env는 ignored/권한 600 |

LLM 질문 판단은 `LiveQuestionAdapter`, 점수는 `LiveScoreAdapter` 경계에 두었다. 이번 작업에서 고급 평가 알고리즘·통합 리포트는 구현하지 않았다. 기본 `/`·`/projects`·프로젝트 상세 탭과 `/login`을 실제 서비스에 연결했다. 기존 목업/로컬 비전은 `/preview/*`로 명시적으로 분리했다. `/live`는 기본 실제 홈의 호환 진입 경로다.

## 남은 구현·검증

| 항목 | 상태와 다음 작업 | 이슈 |
|---|---|---|
| OCR DB·broker·Spring 전체 흐름 | 현재 에이전트의 worker/init-db loopback 연결이 `Operation not permitted`로 막혔다. 허용된 실행 환경에서 워커를 실행하고 세 종류의 PDF/PPTX 업로드·결과 반영·재시도를 확인해야 함 | OCR #15/#16, Client #15 |
| 실제 Q&A 전체 브라우저 흐름 | 위 OCR 완료 자료로 실제 LLM 초안·마지막 전사 반영·최종 질문·TTS 재생을 확인해야 함. 목업 성공으로 대체하지 않음 | Core #45/#46/#47/#48, Client #20/#21/#15 |
| 필러·반복 태그 | 기본 faster-whisper는 미지원. SeloWhisper transformers 선택 기능은 STT #30으로 머지됨. 실제 LIVE 입력에서 태그·정답 어절 시각·긴 음성·GPU 품질 비교는 남음 | STT #22 |
| 음성 운율 측정 | Client RMS/클리핑은 구현됨. STT의 무음 구간·음높이·음량 측정과 Core 집계 계약·연결은 추가 구현 대상 | STT #29, Core #34 |
| 실제 사용자 정확도 | 얼굴 거리·조명·의상·움직임, 실제 발음·음악·잡음과 필러 품질, 브라우저/모바일 장치 시험 | Client #16, STT #22 |
| 장시간·장애·자동 브라우저 | 현재 녹화는 Blob 메모리 보관 및 단일 PUT이며 1GiB 이하. 장시간 지속 보관·multipart·새로고침 후 미업로드 복구・다중 프로세스 lease/outbox·부하 시험이 남음. GitHub CI의 브라우저 38개는 통과했으나 실제 서비스 전체 브라우저 E2E는 별도 | Client #14/#15, Core #35, STT #20/#23 |
| 실제 사용자 인증 | 개발 로그인·Bearer·프로젝트 권한은 구현됨. 실제 사용자 가입/로그인 방식 확정·연결은 남음 | Core #31, Client #18 |

## 이번 범위의 검증 기록

| 레포 | 확인한 최신 결과 | 실행 출처·범위 |
|---|---|---|
| Core | **116개 통과, 환경 조건부 42개 건너뜀**, 실패 0 | 로컬 Java 25 `./gradlew test`의 158개 결과. FFmpeg WebM→H.264/AAC MP4·faststart 시험 포함. 제외 목록에는 문서 업로드/OCR 결과·DB 등 통합 시험이 포함됨. 실제 LLM `qualityTest` 미실행 |
| Client | 단위 **55개**, 인증/워크스페이스 브라우저 **20개**, 리허설 브라우저 **18개 통과**. build·lint 통과 | [main CI](https://github.com/Pitch-Pulse/pp-client/actions/runs/46332378842). 대부분 API/입력 경계 fixture이며 실제 MediaPipe 모델/WASM smoke도 포함. 실제 Core를 사용하는 `tests/live`는 별도 설정이므로 전체 서비스 E2E로 계산하지 않음 |
| STT | **138개 통과, 모델 표식 8개 제외**, ruff 통과 | [main CI](https://github.com/Pitch-Pulse/pp-stt/actions/runs/46331860870). 실시간 전사와 새 transformers 엔진이 병합된 트리. 별도 실제 Whisper small→Spring smoke와 구분 |
| TTS | **186개 통과, 모델 표식 6개 제외**, ruff 통과 | [main CI](https://github.com/Pitch-Pulse/pp-tts/actions/runs/46331901966). 목소리 공통 검사·대기/취소/시간 초과 HTTP 경계 포함. 새 실제 모델 smoke는 참조 폴더 미지정으로 skip했으며 이전 단독 합성 기록과 구분 |
| OCR | unit **100개 통과·4개 건너뜀**, 별도 integration job **104개 통과**, API/worker 이미지 검사 통과 | [머지 전 PR CI](https://github.com/Pitch-Pulse/pp-ocr/actions/runs/46272892613). 두 job의 시험 범위는 겹칠 수 있어 합산해 고유 테스트 개수로 표현하지 않음. [main CI](https://github.com/Pitch-Pulse/pp-ocr/actions/runs/46331923052)는 확인 시점 pending |

Core 결과는 로컬 시험이며, CI가 있는 다른 서비스의 결과와 실행 환경이 다르다. 모델 표식 제외와 조건부 건너뜀은 통과 개수에 포함하지 않는다. 위 개수는 코드 커버리지나 제품 완성도 백분율이 아니다.

2026-11-30 P0 착수 시 Core `667c2ed`의 강제 재실행도 **116개 통과·42개 조건부 제외·실패 0**이었다. Client 실제 서비스 정상 흐름 자동화는 [Draft PR #40](https://github.com/Pitch-Pulse/pp-client/pull/40)에서 준비했지만 Chrome launch SIGABRT로 로그인 전에 중단됐다. OCR 워커의 일반 터미널 실행 착수와 실제 처리 성공을 구분하며, 전체 실제 E2E·장애 반복·제외 통합 시험 실행은 계속 미완료다. [착수 기록](next-steps.md#2026-11-30-p0-착수-기록)을 따른다.

실제 샘플 리허설·저장·21초 탐색·SSE, OCR CPU 실제 추론, TTS 단독 합성은 앞 절의 실행 기록이다. 모델·원본 추출문·사용자 영상·환경 비밀값은 PR에 게시하지 않았다. Client [페이지 전용 캡처](https://github.com/Pitch-Pulse/pp-client/actions/runs/46330736380/artifacts/15338355337)는 API 계약 fixture 화면이며 실제 사용자 자료 화면으로 해석하지 않는다.

## 후순위

CI/CD, 운영 배포, 통합 리포트(Core #37), 평가표 업무 API 고도화(Core #38), HLS/ABR, GPU 자원·품질·장시간 부하는 이번 로컬 연결 작업의 완료로 닫지 않는다. 녹화 다시 보기는 현재 **MP4 + HTTP Range + native currentTime**을 사용한다.

[다음 개발·검증 계획](next-steps.md) · [구현 아키텍처](integration-architecture.md) · [실행 방법](internal/local-development.md) · [음성 계약](internal/live-protocol.md) · [질문·특징·자산 계약](internal/live-artifacts.md)

## 기본 클라이언트 연결 보완 (2026-11-30)

[Client #37](https://github.com/Pitch-Pulse/pp-client/issues/37): 실제 API를 별도 /live에만 연결하고 기본 워크스페이스를 목업에 남긴 문제를 수정했다. 기본 홈의 프로젝트 생성 응답 ID→자료 업로드→질문→리허설→저장 기록을 같은 프로젝트 URL로 연결했다. 직접 접근·새로고침·뒤로 가기, 인증 만료, 입력·파일 저장 중 화면 이동, 숨겨진 질문 음성 중단도 연결했다. 일정 API는 미준비 상태로 표시한다.

native Chrome 기본 경로에서 실제 로그인·새 프로젝트 생성·자료 탭 이동, 기존 프로젝트의 테스트 PDF 업로드·등록 유지, 새 프로젝트의 약 24초 실제 샘플 리허설·Core 전사/영상/로그 저장·해당 완료 세션 자동 선택·MP4/SSE 표시를 확인했다. 실제 문서→OCR 워커→LLM→최종 질문 TTS 전체 검증은 이 결과와 구분한다. 상세 경로/관찰은 pp-client `docs/connected-workspace.md`를 따른다.
