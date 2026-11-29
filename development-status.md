# 실시간 리허설 개발 현황

기준일: 2026-11-30. 아래 구현은 각 저장소의 **Draft PR 개발 브랜치** 기준이다. 아직 main에 머지하지 않았으며, 전체 사용자 흐름의 실제 E2E 검증까지 완료됐다는 뜻은 아니다. 기능별 이슈·PR 색인은 [implementation-issues.md](implementation-issues.md)를 따른다.

현재 **실제 샘플 입력 → VAD → STT → Spring 전사 저장 → 종료 → 영상·비전 로그 저장 → MP4 변환·구간 탐색**을 native Chrome에서 확인했다. OCR 실제 CPU 추론과 TTS 실제 합성도 각각 확인했다. **세 문서 업로드 → OCR 워커 → 실제 LLM 초안 → 확정 질문 TTS**를 한 번에 잇는 전체 브라우저 검증은 아직 남아 있다.

## 구현한 부분

| 영역 | 개발 브랜치에 추가한 동작 | 실제 검증 범위 |
|---|---|---|
| 사용자·프로젝트 | 명시적 개발 로그인, Bearer 인증, 프로젝트·멤버·발표자 권한, 실제 DB API | 실제 Chrome 로그인·프로젝트 생성·재조회. 변조·만료·권한 자동 테스트 |
| 세 자료·OCR UI | PRESENTATION/RFP/PROPOSAL 등록·서명 업로드·완료 확인·본문 조회·추출 상태 표시·버전 교체 | Core/OCR 계약·처리 테스트, OCR VL CPU 모델 실제 4블록·97자 추론. 실제 broker/DB E2E는 미검증 |
| Q&A 초안 | 세 문서의 성공한 추출 버전 스냅샷, 비동기 LLM 초안·저장·조회·실패 재시도 | Core H2·대체 어댑터 테스트. 실제 세 자료 전체 흐름은 미검증 |
| 공유 입력 | 단일 카메라·마이크 스트림, PCM16 16kHz resampling, MediaPipe·녹화 시간축 공유 | 도형 영상·실제 합성 음성으로 Chrome 실행. 실제 사용자 장치 정확도는 미검증 |
| VAD | 로컬 번들 Silero V5, 선행 음성·침묵·최대 발화·마지막 짧은 입력 처리 | 실제 ONNX의 무음·잡음·톤·생성 음성 시험, 브라우저 실제 VAD/STT |
| STT | 입장권/origin, 세션 버퍼·확정/중간 전사, 제한된 추론 큐, SQLite Outbox·Core ACK | 실제 Whisper small과 Spring 저장, 취소·재입장·중복·순서·장애 자동 테스트 |
| 세션 종료·복구 | READY/RUNNING/PAUSED/DRAINING/CLOSED/CANCELLED, 연속 저장 지점과 마지막 청크 확인 | Chrome 일시정지·재개·최종 전사 저장. 재연결은 자동 계약 테스트, 실제 네트워크 단절 시험은 남음 |
| Spring 점수 | 원시 비전·음향 특징의 멱등 배치 저장, 교체 가능한 `development-gaze-v1`, 확정 전사 최근 200구간 발화 지표 | 실제 특징 저장·지표 표시, 측정 부족·권한·멱등 테스트. 얼굴 없는 샘플은 점수 null |
| 질문 수정·확정 | 확정 전사만 합쳐 경량 어댑터 호출, 버전·반영 지점, 실패 시 기존 질문 유지, 최종 저장 후 FROZEN | Core 상태·종료·실패 테스트. 빈 전사는 LLM 호출 없이 반영 지점만 갱신 |
| 질문 TTS | 확정 버전에만 합성, 음색/모델/설정/텍스트 캐시, WAV 검증·S3 저장·질문별 재시도·클라이언트 재생 차단 | 실제 Qwen readiness·WAV 합성 1.76초, Core 저장 경계·클라이언트 빌드 테스트. 전체 질문 브라우저 경로는 미검증 |
| 상태 구독 | Bearer fetch SSE, 최신 점수·질문·음성·영상 상태, 연결 공유·정리·REST 복구 | native Chrome의 `실시간 상태 연결됨` 및 서버 지표 수신. 연결 제한·파서 테스트 |
| 영상·로그 | 원본과 로그 별도 저장·크기/종류/해시 검증, FFmpeg H.264/AAC MP4 faststart, 변환 실패 재시도 | 실제 약 24초 Chrome 녹화 업로드·로그 저장·MP4 생성, 00:21 구간 버튼 → 0:21/0:24 확인 |
| 환경·문서 | Core .env 읽기, 서비스별 최소 설정 생성, 비밀값 분리, 실행·계약·검증 문서 | 설정 생성 멱등·보존·비밀값 범위 테스트. 실제 .env는 ignored/권한 600 |

LLM 질문 판단은 `LiveQuestionAdapter`, 점수는 `LiveScoreAdapter` 경계에 두었다. 이번 작업에서 고급 평가 알고리즘·통합 리포트는 구현하지 않았다. 기본 `/`·`/projects`·프로젝트 상세 탭과 `/login`을 실제 서비스에 연결했다. 기존 목업/로컬 비전은 `/preview/*`로 명시적으로 분리했다. `/live`는 기본 실제 홈의 호환 진입 경로다.

## 남은 구현·검증

| 항목 | 상태와 다음 작업 | 이슈 |
|---|---|---|
| OCR DB·broker·Spring 전체 흐름 | 현재 에이전트의 worker/init-db loopback 연결이 `Operation not permitted`로 막혔다. 허용된 실행 환경에서 워커를 실행하고 세 종류의 PDF/PPTX 업로드·결과 반영·재시도를 확인해야 함 | OCR #15/#16, Client #15 |
| 실제 Q&A 전체 브라우저 흐름 | 위 OCR 완료 자료로 실제 LLM 초안·마지막 전사 반영·최종 질문·TTS 재생을 확인해야 함. 목업 성공으로 대체하지 않음 | Core #45/#46/#47/#48, Client #20/#21/#15 |
| 필러·반복 태그 | 기본 Whisper 어댑터는 미지원. 화면과 지표는 null/미지원으로 표시. SeloWhisper transformers 어댑터·품질 비교가 남음 | STT #22 |
| 실제 사용자 정확도 | 얼굴 거리·조명·의상·움직임, 실제 발음·음악·잡음과 필러 품질, 브라우저/모바일 장치 시험 | Client #16, STT #22 |
| 장시간·장애·자동 브라우저 | 현재 녹화는 Blob 메모리 보관 및 단일 PUT이며 1GiB 이하. 장시간 지속 보관·multipart·새로고침 후 미업로드 복구·다중 프로세스 lease/outbox·부하 시험이 남음. Playwright 실행은 현재 loopback 제한으로 미완료 | Client #14/#15, Core #35, STT #20/#23 |
| 검토·머지 | 각 PR은 선행 브랜치 위에 쌓은 Draft. 작성자 외 승인 및 필수 검증 후 순서대로 반영 | 각 레포 PR |

## 이번 범위의 검증 기록

- Core: `./gradlew test` **116개 통과, 환경 조건부 42개 건너뜀**. 실제 FFmpeg 1초 WebM→H.264/AAC MP4 및 faststart 인덱스 순서 시험 포함. 실제 LLM 평가 qualityTest는 실행하지 않았다.
- Client: `npm test` **55개 통과**, build·lint 통과. 실제 native Chrome 샘플 리허설·저장·21초 탐색·SSE를 확인. Playwright 자동 실행 통과를 주장하지 않는다.
- STT: 컨테이너 시험 제외 **116개 통과, 실제 모델 시험 표식 5개 제외**, ruff 통과. 별도 실제 Whisper small WebSocket→Spring 저장 smoke 및 Chrome 생성 음성 전사 확인.
- TTS: 컨테이너 시험 제외 **168개 통과, 모델 시험 표식 6개 제외**, ruff 통과. 별도 실제 Qwen Base/생성 중립 음색 readiness·합성 확인.
- OCR: 이번 변경 관련 **30개 통과**, 변경 파일 ruff 통과. 별도 실제 PaddleOCR-VL CPU 적재·추론 확인. DB/broker 통합 검증과 구분한다.
- 모델·원본 추출문·사용자 카메라/마이크·환경 비밀값을 PR에 게시하지 않았다. native 캡처에 다른 사용자 탭이 포함돼 페이지 전용 캡처는 남은 검증 항목이다.

## 후순위

CI/CD, 운영 배포, 통합 리포트(Core #37), 평가표 업무 API 고도화(Core #38), HLS/ABR, GPU 자원·품질·장시간 부하는 이번 로컬 연결 작업의 완료로 닫지 않는다. 녹화 다시 보기는 현재 **MP4 + HTTP Range + native currentTime**을 사용한다.

[구현 아키텍처](integration-architecture.md) · [실행 방법](internal/local-development.md) · [음성 계약](internal/live-protocol.md) · [질문·특징·자산 계약](internal/live-artifacts.md)

## 기본 클라이언트 연결 보완 (2026-11-30)

[Client #37](https://github.com/Pitch-Pulse/pp-client/issues/37): 실제 API를 별도 /live에만 연결하고 기본 워크스페이스를 목업에 남긴 문제를 수정했다. 기본 홈의 프로젝트 생성 응답 ID→자료 업로드→질문→리허설→저장 기록을 같은 프로젝트 URL로 연결했다. 직접 접근·새로고침·뒤로 가기, 인증 만료, 입력·파일 저장 중 화면 이동, 숨겨진 질문 음성 중단도 연결했다. 일정 API는 미준비 상태로 표시한다.

native Chrome 기본 경로에서 실제 로그인·새 프로젝트 생성·자료 탭 이동, 기존 프로젝트의 테스트 PDF 업로드·등록 유지, 새 프로젝트의 약 24초 실제 샘플 리허설·Core 전사/영상/로그 저장·해당 완료 세션 자동 선택·MP4/SSE 표시를 확인했다. 실제 문서→OCR 워커→LLM→최종 질문 TTS 전체 검증은 이 결과와 구분한다. 상세 경로/관찰은 pp-client `docs/connected-workspace.md`를 따른다.
