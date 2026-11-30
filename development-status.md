# 개발 현황과 실시간 리허설 구현 계획

기준일: 2026-11-29

현재는 브라우저 비전 리허설, 내부 STT·TTS API, 문서 업로드·OCR, LLM 평가 서비스가 각각 구현되어 있습니다. 마이크 입력부터 실시간 전사·음성 코칭, 서버 저장, 통합 리포트 재조회까지 이어지는 E2E 흐름은 아직 연결되지 않았습니다.

우선 목표는 **로컬에서 실제 입력과 실제 서비스를 연결해 실시간 리허설을 끝까지 사용하는 것**입니다. CI/CD와 운영 배포는 후순위로 둡니다. 기존 코드와 화면을 재사용하고, 연결되지 않은 부분을 단계별로 구현합니다.

현재 착수 범위는 **세 자료 업로드·OCR·LLM Q&A 초안 → 실시간 전사·영상 처리·Spring 점수 계산·LLM 질문 수정 → 종료 후 확정 질문 TTS·클라이언트 재생**입니다. 영상 저장·재생도 포함하고 HLS 여부는 검토합니다. 통합 리포트·CI/CD·운영 배포는 후순위입니다. 아래 구현 현황은 그대로 참고하되, 현재 개발 순서와 서비스 책임은 [통합 아키텍처 검토안](integration-architecture.md)을 기준으로 확인합니다.

## 1. 범위와 상태 기준

이번 구현 범위는 다음 흐름입니다.

```text
실제 프로젝트 선택
  → 발표자료·제안요청서·제안서 업로드·OCR
  → LLM Q&A 초안 생성·저장
  → LIVE 리허설 생성·입장권 발급
  → 공유 카메라·마이크 입력
  → 비전 분석 + PCM·VAD + 실시간 전사
  → Spring 점수 계산·규칙 코칭 + LLM 질문 수정
  → 마지막 발화 처리·최종 질문 확정
  → TTS 질문 합성·클라이언트 재생
  → 영상·비전 로그·전사·점수·질문 서버 저장 및 재조회
```

| 상태 | 의미 |
|---|---|
| 구현됨 | 해당 범위의 코드가 존재함. 실시간 E2E 완성이나 실제 장비 정확도 검증을 뜻하지 않음 |
| 일부 구현 | 엔티티·서비스·화면 등 일부만 있고 API 또는 다른 서비스와의 연결이 남음 |
| 미구현 | 현재 기준 코드에 해당 실행 경로가 없음 |
| 검증 필요 | 코드와 별개로 실제 모델·장비·외부 서비스 또는 장애 상황의 확인이 남음 |

API 문서의 `초안`·`보류` 표기와 이슈의 열림·닫힘만으로 구현 여부를 판단하지 않습니다. 아래 현황은 다음 코드 버전을 기준으로 합니다.

| 저장소 | 기준 커밋 | 현재 역할 |
|---|---|---|
| pp-client | `44208e6` | 워크스페이스 화면, 브라우저 비전·녹화·로컬 기록 |
| pp-core | `eac0b7d` | 업무 DB, 자료·OCR 연동, 평가표·LLM 판정·Q&A 초안 서비스 |
| pp-stt | `e3ff1fc` | 전사 엔진, 내부 전사 REST API |
| pp-tts | `4e1100a` | 합성 엔진, 목소리 은행 코드, 내부 합성 API |
| pp-ocr | `84fa3a6` | OCR 요청 소비·추론·저장·결과 발행 |
| pp-gpu | `64e3064` | 기존 공통 서버·목업·계약 골격 |
| pp-docs | `87da410` | 이번 현황 문서 추가 전 API·서비스 계약 |

## 2. 현재 구현된 부분

### 2.1 브라우저 비전 리허설

| 구현된 부분 | 현재 동작과 한계 |
|---|---|
| 워크스페이스·인증 화면 | 화면은 있으나 로그인·회원가입은 미리보기이며 실제 인증 요청을 보내지 않음. 프로젝트 등 워크스페이스 데이터도 예시 데이터 중심 |
| 비전 입력·추론 | 웹캠·영상 파일 입력, MediaPipe 기반 얼굴·자세 분석, 보정, 비전 관측·알림·평가 로직이 있음 |
| 녹화·결과 화면 | 녹화, 영상 재생, 비전 점수·측정 품질·관측 구간 표시, 파일 다운로드가 있음 |
| 로컬 기록 | IndexedDB에 결과·로그·영상 Blob을 보관하고 재조회함. 서버 저장은 아님 |
| 공유 입력을 위한 API | `VisionSession`에 외부 `mediaStream`·`timeOriginMs` 주입과 트랙 소유권 구분이 있음. 상위 리허설 세션의 음성 입력과는 아직 연결되지 않음 |

현재 웹캠 마이크 요청은 녹화 옵션에 묶여 있습니다. 녹화 없이 음성을 분석하는 경로, PCM 추출, VAD, 음성 WebSocket은 미구현입니다. 비전 로그는 **30초 단위 원본 프레임 조각**이며, 실제 사람 촬영에서의 정확도·임계값 검증은 남아 있습니다.

근거: [VisionSession][client-vision], [RehearsalSession][client-session], [로컬 기록 저장소][client-store], [비전 결과 화면][client-report], [로그 조각][client-chunks], [인증 화면][client-auth].

### 2.2 문서 업로드와 OCR

| 구현된 부분 | 현재 동작과 한계 |
|---|---|
| 자료 업로드 API | 서명 URL 발급, 업로드 완료 확인, 자료 목록·상세·추출 본문 조회가 있음. 자료 등록의 사용자 식별은 임시 `X-User-Id` 방식 |
| OCR 요청 | 업로드 확인 후 추출 작업과 요청 이벤트를 같은 트랜잭션에서 저장하고 Outbox로 RabbitMQ에 발행 |
| OCR 워커 | PDF/PPTX 처리, structure/vl/hybrid 어댑터·결합, 실행 상태·체크포인트, 재시도·격리·결과 Outbox 코드가 있음 |
| OCR 결과 반영 | Core가 결과 이벤트를 소비하고 객체 크기·해시 등을 검증해 추출 상태와 페이지 본문을 저장 |

이 경로는 실시간 리허설의 평가표 입력에 재사용합니다. OCR GPU 품질·자원·장시간 부하, 실제 운영 환경의 종단 간 검증은 별도입니다. OCR 이슈 일부의 “main에 코드 없음”·“Spring 연동 미구현” 설명은 현재 코드보다 오래되었으므로 그대로 재구현 목록으로 사용하지 않습니다.

근거: [DocumentController][core-documents], [OCR 요청][core-ocr-request], [OCR 결과 반영][core-ocr-result], [OCR 검증 기록][ocr-validation].

### 2.3 STT와 TTS

| 구현된 부분 | 현재 동작과 한계 |
|---|---|
| STT 엔진 | `SttEngine` 인터페이스와 faster-whisper 어댑터. 완성된 PCM 입력을 받는 블로킹 전사 함수 |
| 내부 전사 API | `POST /internal/v1/stt`: 16kHz·모노·16bit PCM WAV 입력, 전사·어절·태그·품질 응답, Bearer 인증, `qa`/`batch` 대기열 |
| STT 모델 상태 | 모델 적재·예열·준비·실패 상태와 운영 상태 API |
| TTS | Qwen3 계열 어댑터, 목소리 은행 코드, 목소리 목록·합성 REST API, 우선순위 대기열 |
| 컨테이너 기반 코드 | STT·TTS 이미지·모델 미리 받기·GPU Compose 구성은 이미 존재함. 실시간 E2E 기능이 구현되었다는 뜻은 아님 |

실시간 WebSocket, 세션별 연속 입력 버퍼, 중간 전사 갱신·확정 정책은 없습니다. 현재 faster-whisper에 SeloWhisper 변환 모델을 그대로 넣는 경로는 비교 시험에서 기대 태그 14개 중 0개를 반환했습니다. 필러 기능에는 [STT #22](https://github.com/Pitch-Pulse/pp-stt/issues/22)의 transformers 엔진 연결이 필요합니다.

근거: [STT 엔진 계약][stt-engine], [STT API][stt-api], [모델 비교 결과][stt-comparison], [TTS API][tts-api].

### 2.4 평가표와 LLM 판정

| 구현된 부분 | 현재 동작과 한계 |
|---|---|
| LLM 공통 호출 | 설정·동시성·시간 제한·오류 처리와 공급자 호출 코드가 있음 |
| 평가표 서비스 | RFP 텍스트를 인자로 받아 평가표·요소 생성, 항목 선택, 누락 요소 생성, 확정 가능. 저장된 OCR 본문 자동 연결과 HTTP API는 남음 |
| 전사문 판정 | 전사문을 평가 요소와 비교하는 1차 판정·내용 확인·규칙 로직이 있음 |
| 체크리스트 저장·조회 | 판정 결과·전사 구간·항목 지표 저장 서비스와 `GET /api/reports/{reportId}/checklist`가 있음 |
| Q&A 초안 | 발표자료 OCR 본문과 확정 평가표로 질문 초안을 생성하는 서비스가 있음. 반환만 하며 질문 저장·HTTP API·실시간 Q&A는 별도 |

현재 `ChecklistReportService`는 체크리스트 처리 뒤 리포트 전체를 완료 처리합니다. 비전·음성까지 합치려면 분석별 상태를 보존하고 전체 완료를 관리하는 상위 흐름이 필요합니다. 체크리스트의 점수는 발표 전체의 종합 점수로 취급하지 않습니다.

근거: [평가표 서비스][core-evaluation], [체크리스트 처리][core-checklist], [체크리스트 조회 API][core-checklist-api], [Q&A 초안][core-qna].

## 3. 미구현 부분과 필요한 작업

### 3.1 사용자·프로젝트·세션

| 현재 상태 | 필요한 구현 | 관련 이슈 |
|---|---|---|
| 사용자·프로젝트·멤버 엔티티는 있으나 실시간 API용 인증 경계 없음 | 공통 principal, 프로젝트·발표자 권한 검사, 로컬 개발 사용자 진입 방식. 기존 자료·리포트 API의 사용자·권한 처리도 함께 연결 | [Core #31](https://github.com/Pitch-Pulse/pp-core/issues/31) |
| 클라이언트가 예시 프로젝트 ID 사용 | 실제 프로젝트 목록·생성·상세·역할 API, 개발용 seed, 실제 ID 기반 화면 진입 | [Core #32](https://github.com/Pitch-Pulse/pp-core/issues/32) |
| LIVE 엔티티의 시작·종료 메서드만 존재 | 리허설 생성·목록·조회, 세션 상태, 서명 입장권·만료·재발급, 중복 시작·종료 처리 | [Core #33](https://github.com/Pitch-Pulse/pp-core/issues/33) |

### 3.2 입력·실시간 전사·음성 코칭

| 현재 상태 | 필요한 구현 | 관련 이슈 |
|---|---|---|
| 비전 세션이 입력을 열며 마이크는 녹화 옵션에 종속 | 상위 리허설 세션의 스트림 소유, 카메라·마이크 공유, AudioWorklet·연속 리샘플링·PCM 청크 | [Client #11](https://github.com/Pitch-Pulse/pp-client/issues/11) |
| 클라이언트 VAD 없음 | 발화 시작·끝, 앞뒤 여유, 긴 발화 분할, 원본 시작 샘플과 무음·일시정지 시간 유지 | [Client #12](https://github.com/Pitch-Pulse/pp-client/issues/12) |
| 완성된 음성만 전사 | 세션별 버퍼, 전송 주기와 추론 주기 분리, 중간 가설·확정 결과·revision, 겹침 제거, 제한된 추론 큐 | [STT #12](https://github.com/Pitch-Pulse/pp-stt/issues/12) |
| 실시간 연결 경로 없음 | WebSocket, 입장권·origin·입력 검증, 수신과 추론 분리, stop drain, 확인 위치·오류 처리 | [STT #11](https://github.com/Pitch-Pulse/pp-stt/issues/11) |
| transformers 엔진 없음 | 기존 `SttEngine`을 따르는 SeloWhisper 어댑터, 선택 설치·설정, 어절·필러·반복 태그 | [STT #22](https://github.com/Pitch-Pulse/pp-stt/issues/22) |
| 비전 알림만 존재 | 속도·휴지·성량·억양·필러 계산, 측정 불가, 기준 버전·시간 창·쿨다운·중복 억제, 결과 전달 | [Core #34](https://github.com/Pitch-Pulse/pp-core/issues/34) |
| 음성 상태·전사 UI 없음 | SpeechSocket, ready 이후 전송, partial 갱신·final 누적, 비전·음성 알림 통합, 종료 확인 | [Client #13](https://github.com/Pitch-Pulse/pp-client/issues/13) |

### 3.3 서버 저장·평가표·리포트

| 현재 상태 | 필요한 구현 | 관련 이슈 |
|---|---|---|
| 영상·비전 결과는 브라우저에만 저장 | 영상·로그 업로드 URL, manifest·조각·해시·시간·크기 검증, 업로드 완료·재생·로그 조회 | [Core #35](https://github.com/Pitch-Pulse/pp-core/issues/35) |
| 실시간 전사·음성 결과의 서버 간 수신 없음 | 확정 결과 수신, event/segment/revision 기반 중복 제거·순서 처리, 영속 저장·조회, 마지막 처리 위치와 종료 정합성 | [Core #36](https://github.com/Pitch-Pulse/pp-core/issues/36) |
| 평가표는 서비스 호출로만 생성·확정 | OCR 본문 조회 연결, 생성·조회·선택/수정·확정 API, 권한·준비 상태·버전 고정 | [Core #38](https://github.com/Pitch-Pulse/pp-core/issues/38) |
| 체크리스트 단독 완료 처리 | 비전·음성·체크리스트별 분석 상태, 입력 스냅샷, 전체 완료·실패·재시도, 통합 리포트·전사·타임라인 API | [Core #37](https://github.com/Pitch-Pulse/pp-core/issues/37) |
| 기록·분석 화면은 로컬 결과 또는 예시 데이터 | 실제 업로드, 서버 기록·분석 상태 조회, 새로고침 후 재조회, 업로드·분석 실패 재시도 | [Client #14](https://github.com/Pitch-Pulse/pp-client/issues/14) |

## 4. E2E 우선 구현 순서

전체 추적은 [Core #30](https://github.com/Pitch-Pulse/pp-core/issues/30)을 사용합니다. 아래 단계는 여러 이슈에 걸친 실행 경로를 먼저 연결하기 위한 순서입니다. 한 단계가 동작해도 관련 이슈의 나머지 완료 조건은 계속 관리합니다.

| 단계 | 구현 범위 | 완료 조건 |
|---|---|---|
| 1. 계약·개발 진입·자료 연결 | 개발 사용자·프로젝트·권한, 문서 API·OCR 화면·버전·준비 상태 | 실제 세 문서 업로드→추출→본문 조회 |
| 2. Q&A 초안 | 세 문서 문맥 구성, LLM 초안 생성, 질문 저장·조회 | 자료 버전에 연결된 초안을 저장하고 표시 |
| 3. 첫 실시간 E2E | LIVE 세션·입장권, 공유 입력·PCM·VAD, STT 버퍼·WebSocket, Core 전사 수신 | 실제 마이크 전사·비전·녹화 병행, 서버 전사 재조회 |
| 4. Spring 점수 | transformers 태그, 비전/음향/VAD 특징 전달, 서버 점수·규칙 알림 | 원본 시각과 기준 버전이 있는 점수·코칭 표시 |
| 5. 실시간 질문 수정 | 확정 전사 기반 비동기 LLM, 순서·버전·재시도·종료 정합성 | 질문 수정 결과와 마지막 반영 전사 위치 저장 |
| 6. 질문 음성과 기록 | 마지막 전사 반영·질문 확정·TTS, 영상·비전 로그 업로드·기록 UI | 최종 질문 텍스트·음성 재생, 영상·전사·점수·질문 재조회 |
| 7. 장애와 재생 검증 | 재접속·중복·느린 추론·LLM/TTS 실패·마지막 발화·업로드 재시도·장치 정리·HLS 검토 | 잘못된 완료·중복 없이 복구/실패, 대상 브라우저 영상 재생·탐색 |

평가표 API처럼 실시간 전사에 직접 의존하지 않는 작업은 선행 계약·권한이 준비되면 진행할 수 있습니다. 각 단계에서 필요한 단위·계약·브라우저 테스트를 함께 추가하고, 실제 모델·마이크 검증도 별도로 남깁니다.

첫 작업 묶음의 완료 기준은 다음과 같습니다.

- [ ] 개발 사용자·실제 프로젝트 ID로 LIVE 리허설을 생성한다.
- [ ] 녹화 여부와 관계없이 마이크 PCM을 얻고 카메라·마이크를 중복 요청하지 않는다.
- [ ] 유효한 입장권으로 연결한 후 중간·확정 전사를 표시한다.
- [ ] 비전·음성·녹화가 같은 원본 시간 기준을 사용한다.
- [ ] 종료 시 남은 PCM과 마지막 발화를 처리한다.
- [ ] 확정 전사를 Core에 저장하고 새로고침 후 다시 조회한다.
- [ ] 취소·오류·화면 이동 시 스트림·오디오·소켓 자원을 정리한다.

## 5. 구현 전에 고정할 계약

다음은 아직 구현 완료된 계약이 아닙니다. [Docs #1](https://github.com/Pitch-Pulse/pp-docs/issues/1)에서 첫 E2E에 필요한 범위를 먼저 정합니다.

| 항목 | 구현 방향과 결정할 내용 |
|---|---|
| 입력·시간 | 16kHz·모노·s16le를 기준으로 청크 순번·시작 샘플, 세션 epoch, 원본 시각과 일시정지 의미를 고정. 100ms 전송 주기와 추론 호출 주기는 분리 |
| 메시지·종료 | start/ready/audio/발화 경계/partial/final/pause/resume/stop/draining/closed/error의 필드와 상태 전이, 마지막 수신·저장 위치를 정의 |
| 결과 전달 | 중간 전사는 WebSocket 화면 갱신용, 확정 결과는 Core 영속화 대상으로 구분. 기존 RabbitMQ 재사용을 우선 검토하되 스키마·전달 확인·재시도 수단을 계약에서 확정 |
| 측정과 점수 책임 | STT는 전사·어절·태그를 제공하고 Spring이 점수를 계산. 비전 특징은 Client가 전송. 성량·억양에 필요한 PCM 특징의 Client 추출 방식·단위·부하를 검증 |
| 비전 저장 | 현재 30초 원본 프레임 로그와 [storage.md](internal/storage.md)의 1초 요약 초안 차이를 해소. 기존 로그 재사용을 기본안으로 두고 원본·요약·manifest·버전·재계산 책임을 구분 |
| 인증·조회 | 개발 사용자 대체 수단의 범위, 입장권 서명·만료·재발급·재사용·origin 검증, 사용자·프로젝트 권한을 확정. 내부 서비스 토큰을 브라우저에 전달하지 않음 |
| 리포트 | 녹화 종료·전사 확정·파일 업로드·분석 완료를 별도 상태로 관리. 평가표·모델·측정 기준 버전을 고정하고 미측정·생략·실패를 구분 |

리포트 진행 조회는 첫 E2E에서 REST 폴링을 우선 사용할 수 있습니다. SSE와 운영 프록시 구성을 초기 경로의 필수 선행 작업으로 두지 않습니다.

## 6. 기존 이슈에서 정리할 부분

- [STT #20](https://github.com/Pitch-Pulse/pp-stt/issues/20)은 취소된 [#17](https://github.com/Pitch-Pulse/pp-stt/issues/17)의 `/ws/realtime`·`/analyze/*`를 전제로 합니다. 현재 main에는 해당 경로가 없습니다. 실제 구현할 #11의 인증 범위와 맞춰 조정해야 합니다.
- [STT #4](https://github.com/Pitch-Pulse/pp-stt/issues/4)의 변환 비교와 #22의 transformers 구현을 구분합니다. 비교 결과가 있다는 이유로 transformers 어댑터가 이미 구현됐다고 보지 않습니다.
- Client #13의 P0 완료 조건이 Core #34의 P1 코칭에 의존합니다. 첫 E2E에서는 전사 연결을 먼저 검증하고 같은 이슈의 코칭·장애 처리 조건을 후속 단계까지 추적합니다.
- Client #14의 업로드·기록 조회는 가능한 시점부터 연결하고, 통합 리포트 표시는 Core #37과 함께 완성합니다.
- [Core #21](https://github.com/Pitch-Pulse/pp-core/issues/21)의 LLM 판정 안정화는 기존 서비스를 연결하는 작업과 구분해 유지합니다.
- OCR 이슈는 현재 코드 반영 여부와 남은 GPU·품질·외부 서비스 검증을 나누어 갱신해야 합니다. 코드가 있다는 이유로 실제 환경 검증 조건을 닫지 않습니다.

## 7. 검증 현황과 남은 검증

다음은 2026-11-29 코드 동기화 후 실행한 기준선입니다. 실시간 E2E 검증 결과는 아닙니다.

| 대상 | 명령 | 결과와 범위 |
|---|---|---|
| Client | `npm test` | 25개 통과. 비전·세션·로컬 기록 단위 테스트 |
| Client | `npm run build` | 성공 |
| Core | `./gradlew test` | 총 125개 중 83개 통과·42개 건너뜀. PostgreSQL·외부 서비스 등 조건부 테스트 포함. 실제 LLM 품질 시험은 별도 태스크 |
| STT | `.venv/bin/pytest -q` | 91개 통과, 1개 실패·3개 오류. 해당 4개는 테스트용 로컬 포트 바인딩이 실행 환경에서 거절됨. 실제 모델 테스트 5개는 기본 선택에서 제외 |
| TTS | `.venv/bin/pytest -q` | 170개 통과, 1개 실패·3개 오류. 해당 4개는 같은 포트 바인딩 제한. 실제 모델 테스트 6개는 기본 선택에서 제외 |
| STT·TTS | `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` | 모두 통과 |

남은 검증은 다음과 같습니다.

- [Client #15](https://github.com/Pitch-Pulse/pp-client/issues/15): 실제 서비스와 테스트 대체 모델을 구분한 전체 흐름·장애 검증. 마이크→전사→저장→리포트 재조회 자동화.
- [Client #16](https://github.com/Pitch-Pulse/pp-client/issues/16): 실제 촬영의 비전 정확도, PCM·VAD·소켓·녹화 동시 실행 시 프레임·지연·메모리 확인.
- 실제 STT·SeloWhisper로 중간/확정 결과, 필러 태그, 마지막 발화와 시간 정합성 확인. CPU/GPU·모델 조건과 실제 지연을 함께 기록.
- 영상·로그·전사의 누락·중복·순서 역전, 저장 실패·재시도와 잘못된 완료 방지.
- 실제 LLM을 사용하는 평가표·판정 검증은 대체 모델 테스트와 분리하고 호출 비용·환경을 기록.

## 8. 후순위와 별도 범위

| 항목 | 이번 구현에서의 취급 |
|---|---|
| CI/CD·운영 배포 | 로컬 E2E 완성 이후 진행. 이미지 게시, 클라우드 권한, 운영 WSS 프록시, 롤링 배포·알림 체계는 후순위 |
| 기존 로컬 인프라 | PostgreSQL·RabbitMQ·LocalStack S3는 E2E에 필요한 개발 의존성이므로 사용. 클라우드 배포 작업과 구분 |
| GPU 운영 최적화 | 현재 사용할 수 있는 추론 환경으로 기능을 확인하고, GPU 자원 예산·장시간 부하·다중 사용자 운영 튜닝은 후속 검증 |
| Q&A·TTS | 자료 기반 초안, 발표 중 LLM 질문 수정, 종료 후 확정 질문 TTS·재생은 이번 범위. 이후 답변 LLM 평가·통합 리포트는 별도 |
| 일반 워크스페이스 확장 | 초대 이메일·캘린더·전체 조직 관리·소셜 로그인 등은 별도. 리허설 진입에 필요한 사용자·프로젝트·권한은 이번 범위 |
| pp-gpu | 과거 계약·공통 코드 참고용. 현재 pp-stt·pp-tts와 다른 경로·오류 형식을 실시간 구현의 계약으로 혼용하지 않음 |

관련 명세: [인증](api/auth.md), [프로젝트](api/projects.md), [리허설](api/rehearsals.md), [평가표](api/evaluation.md), [리포트](api/reports.md), [내부 API](internal/fastapi.md), [MQ](internal/mq.md), [저장소](internal/storage.md).

[client-vision]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/features/vision/session/VisionSession.ts
[client-session]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/features/rehearsal/RehearsalSession.ts
[client-store]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/features/rehearsal/rehearsalStore.ts
[client-report]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/features/rehearsal/components/RehearsalReport.tsx
[client-chunks]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/features/vision/core/chunkLog.ts
[client-auth]: https://github.com/Pitch-Pulse/pp-client/blob/44208e6/src/pages/LoginPage.tsx
[core-documents]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/project/controller/DocumentController.java
[core-ocr-request]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/project/service/OcrRequester.java
[core-ocr-result]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/project/service/OcrResultService.java
[ocr-validation]: https://github.com/Pitch-Pulse/pp-ocr/blob/84fa3a6/docs/validation.md
[stt-engine]: https://github.com/Pitch-Pulse/pp-stt/blob/e3ff1fc/src/pp_stt/engine.py
[stt-api]: https://github.com/Pitch-Pulse/pp-stt/blob/e3ff1fc/src/pp_stt/api.py
[stt-comparison]: https://github.com/Pitch-Pulse/pp-stt/blob/e3ff1fc/docs/ct2-comparison.md
[tts-api]: https://github.com/Pitch-Pulse/pp-tts/blob/4e1100a/src/pp_tts/api.py
[core-evaluation]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/evaluation/service/EvaluationTableService.java
[core-checklist]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/report/service/ChecklistReportService.java
[core-checklist-api]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/report/controller/ChecklistReportController.java
[core-qna]: https://github.com/Pitch-Pulse/pp-core/blob/eac0b7d/src/main/java/com/skala/pitchpulse/domain/qna/service/QnaDraftService.java
