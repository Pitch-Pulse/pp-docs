# LIVE 질문·측정·저장 계약

기준은 Draft 개발 브랜치이며 [개발 현황](../development-status.md)과 함께 읽는다. 인증·권한은 [live-auth.md](live-auth.md), 음성 시간축·종료는 [live-protocol.md](live-protocol.md)를 따른다. 모든 경로의 공통 prefix는 `/api/v1/live`다. 세션에 연결된 원본·질문·지표는 Report 생성과 독립적이다.

## 세 문서와 질문 초안

기존 `/api/v1/projects/{project}/documents`, `/api/v1/documents/{id}/upload-complete`, `/text`를 사용한다. 세 문서가 모두 같은 프로젝트의 활성 버전이고 OCR이 성공했으며 본문이 비어 있지 않아야 한다.

- `POST /projects/{project}/drafts`: `{ "requestId": "UUID", "documentIds": [1,2,3] }`, 202. PRESENTATION/RFP/PROPOSAL을 각각 하나 지정한다. 같은 requestId는 같은 입력에 멱등이며 자료 변경 시 새 requestId를 쓴다.
- 경쟁사 자료는 위 3종과 함께 최대 5개까지 선택할 수 있다. 예를 들어 `documentIds: [1,2,3,4]`에서 4는 같은 프로젝트의 활성 경쟁사 자료다. 파일을 OCR한 자료와 본문으로 등록한 자료를 모두 쓸 수 있다. 본문 등록은 기존 문서 생성 경로에 `{"documentType":"COMPETITOR","title":"비교 메모","textContent":"지원 시간은 12시간입니다."}`를 보낸다. 교체할 때는 `replacesDocumentId`를 추가한다. 본문 자료는 `hasText=true`, `extractStatus=NONE`이다.
- `GET /projects/{project}/drafts`, `GET /projects/{project}/drafts/{id}`: 초안 상태·문서 버전·질문 목록.
- `POST /projects/{project}/drafts/{id}/retry`: 실패한 초안만 재시도.
- `QUEUED → GENERATING → READY/FAILED`. 3종류의 본문과 버전을 스냅샷으로 보관한다. 문맥은 최대 90,000자이며 초과/미준비 자료를 조용히 생략하지 않는다.
- 질문은 `{ id, text, answerDirection }`. 초안 기본 5개, 검증 상한 15개다. 질문 본문 500자, 답변 방향 1,000자 상한이다.

세션 생성 시 `{ "consent": true, "title": "리허설", "draftId": 1 }`로 준비된 초안을 고정한다. 개발용 입력 경로 시험에서는 draftId 없이 세션을 만들 수 있지만 질문을 가짜로 만들지 않는다.

## 질문 수정·확정

- `GET /sessions/{id}/questions`: `{ sessionId, version, state, throughSequence, processingSequence, questions, errorCode, frozenAt }`.
- `GET /sessions/{id}/questions/revisions`: 실제 변경된 질문 버전 스냅샷.
- `POST /sessions/{id}/questions/retry`, `/finalize`: 실패한 수정 재시도, 또는 마지막 전사까지 반영한 CLOSED 세션의 질문 확정.
- `READY → REFINING → READY/FAILED`, 마지막 확정 시 `FROZEN`. 변경 없음은 질문 version을 늘리지 않고 throughSequence만 전진한다.
- 연속 저장된 `transcript.final`만 읽는다. 최소 10초 간격, 작업당 최대 최근 미반영 200구간/60,000자, 자동 실패 재시도 최대 3회. partial·PCM마다 호출하지 않는다. 빈 전사는 호출 없이 반영 지점을 전진한다.
- `LiveQuestionAdapter`는 기존 LLM 클라이언트를 호출하는 얇은 경계다. 점수·리포트·고급 평가 알고리즘을 넣지 않는다. 실패하면 이전 질문을 보존하며 실패를 표시한다.
- Core 세션이 CLOSED이며 throughSequence가 최종 연속 전사 순번과 같아야 확정한다. LLM 작업은 DB 트랜잭션 밖에서 수행한다.

## 리허설 기록의 Q&A 복기

세션을 조회할 수 있는 프로젝트 멤버가 `GET /sessions/{id}/questions?includeAnswers=true`를 요청하면 확정된 질문 세트(`FROZEN`)에 `answers`가 추가된다. 저장된 답변이 없으면 빈 배열이다. 질문이 확정되기 전이나 옵션을 생략한 일반 조회에서는 이 필드가 생략된다.

다음은 같은 질문에 두 차례 답한 응답의 `answers` 예시다. 배열에는 최초 질문별로 저장된 답변이 차례대로 들어간다. `rootId`가 같은 차례는 같은 질문의 대화다. `prompt`는 그때 들은 질문, `transcript`는 답변 전사, `reason`은 판정 이유다.

```json
{
  "answers": [
    {"rootId":"Q-01","prompt":"장애에 어떻게 대응합니까?","transcript":"담당자가 장애를 모니터링합니다.","reason":"감시 방법을 설명했습니다.","status":"PARTIAL","followUp":false},
    {"rootId":"Q-01","prompt":"대체 방법의 근거는 무엇입니까?","transcript":"대체 방법은 아직 없습니다.","reason":"대체 방안을 제시하지 않았습니다.","status":"UNANSWERED","followUp":true}
  ]
}
```

검증은 Core의 `LiveAnswerApiTest`에서 옵션 생략과 두 차례 답변의 복원을, Client의 `tests/workspace/connected.spec.ts`에서 회차를 다시 열었을 때의 대화를 확인한다.

## 질문 음성

- `GET /sessions/{id}/question-audio`: `{ version, items: [{ id, questionId, state, errorCode, durationMs, playbackUrl?, expiresAt? }] }`.
- `POST /sessions/{id}/question-audio`: 확정된 질문의 누락 작업을 멱등 예약한다. worker도 확정 상태에서 자동 예약한다.
- `POST /sessions/{id}/question-audio/{audioId}/retry`: 실패한 질문만 재시도한다.
- `QUEUED → PROCESSING → READY/FAILED`. 질문 version·텍스트·음색/음색 버전·모델/설정 버전·말투·seed를 캐시 기준에 반영한다. 500자 질문은 서비스 제한에 맞춰 나누고 검증한 PCM을 결합한다.
- 응답은 24kHz mono PCM16 WAV를 검증하며 저장소 쓰기 후 READY다. 합성 실패·시간 초과가 녹화/전사 저장을 막지 않는다.
- Client는 입력 종료와 최종 전사 저장을 확인하기 전에는 재생하지 않는다. 화면 이탈·새 입력 준비 때 재생을 중단한다. 저장소 재생 GET에 Core 토큰을 붙이지 않는다.

## 비전·음향 특징과 개발 지표

`POST /sessions/{id}/features` 예:

```json
{
  "sequence": 0, "configVersion": "vision-config-version", "startMs": 1000, "endMs": 1200,
  "frames": [{ "tMs": 1000, "presence": "face", "gaze": "camera" }],
  "acoustic": [{ "startMs": 1000, "endMs": 1100, "rms": 0.05, "peak": 0.2, "clippedSamples": 0, "totalSamples": 1600 }]
}
```

- 세션의 원본 밀리초 시각, 순번 0부터 연속, 동일 순번·동일 내용 재전송은 멱등 ACK. 충돌·누락·이전 시각 재적용·NaN·범위 밖 값은 거부한다.
- 기본 Client는 약 5초마다 묶어 보내며 실패한 배치를 버리지 않고 같은 입력으로 재시도한다. 대기량은 제한하고 실패를 표시한다. 분석 전송 일시정지 구간은 보내지 않으며 녹화·원본 비전 로그는 계속 보관한다.
- 서버 상한: 배치 60초, 비전 400프레임, 음향 600창, JSON 128KB, 원본 시각 4시간. 음향 한 창은 최대 1초/16,000샘플. 측정값은 PCM16에서 계산한 0..1 RMS·peak와 클리핑 샘플 수다. dB·억양·발음 정확도로 바꾸어 해석하지 않는다.
- `GET /sessions/{id}/score`: `adapterVersion`, `provisional`, `observedMs`, `faceMeasuredMs`, `gazeScore`, `reason`, `featureThroughSequence`, `rms`, `clippedRatio`, `speechWindow`, `speechThroughSequence`, `wordsPerMinute`, `fillerCount`.
- `LiveScoreAdapter`의 현재 구현은 `development-gaze-v1`. 프레임 사이 관측은 최대 300ms로 제한한다. 얼굴 측정 10초 이상이며 전체 관측의 절반 이상일 때 카메라 방향 비율을 0..100으로 표시한다. 부족하면 null이다. 제품 평가 기준의 정확도 검증을 뜻하지 않는다.
- 발화 지표는 연속 확인된 최근 200개 전사 구간의 사실값이다. 10초 미만/어절 없음은 속도 null, STT tags_supported가 없거나 false이면 fillerCount null이다. 기본 Whisper를 필러 지원 모델로 가장하지 않는다.

## 원본 영상·비전 로그

- `POST /sessions/{id}/assets`: `{ kind: "VIDEO" | "VISION_LOG", contentType, sizeBytes, startMs, endMs }`.
- 응답은 `{ id, sessionId, kind, state, replayState, sizeBytes, startMs, endMs, durationMs, errorCode, upload? }`. `upload`는 `{ url, method: "PUT", headers, expiresAt }`이며 Core 인증 헤더를 저장소로 복사하지 않는다.
- `POST /sessions/{id}/assets/{asset}/complete`: 객체 존재·정확한 크기·종류·해시 확인 후 `UPLOADED`. 네트워크 검증은 DB 잠금 밖에서 수행한다.
- `GET /sessions/{id}/assets`, `GET /sessions/{id}/assets/{asset}`, `POST /sessions/{id}/assets/{asset}/retry`.
- 세션당 VIDEO/VISION_LOG 각각 하나. 같은 메타데이터 재등록과 완료 재시도는 멱등이다. 입력을 마친 DRAINING/CLOSED에서 등록하고 취소 세션은 완료를 거부한다.
- 영상은 video/webm 또는 video/mp4, 최대 1GiB. 로그는 application/json 최대 32MiB, schema=`pitchpulse.live-vision/1`, 같은 sessionId, chunks 배열을 검증한다. Client는 기존 gzip 비전 조각을 풀어 원본 JSON들을 보관한다.
- 영상 재생 상태: `NONE → QUEUED → PROCESSING → READY/FAILED`. 원본의 받아들인 SHA를 다시 확인한 뒤 별도 로컬 FFmpeg 프로세스로 H.264/AAC, yuv420p, faststart MP4를 만든다. 원본은 유지한다. 소스·출력은 private 임시 폴더에서 처리하고 종료 시 지운다. 프로세스에는 애플리케이션 비밀 환경 변수를 넘기지 않는다.
- 변환 기본 제한 15분·출력 1GiB·해상도 1920x1080 이내. 실제 출력의 코덱·길이와 신고 길이를 검증하며 실패한 파일을 READY로 표시하지 않는다. 영상 변환은 질문/OCR 작업과 별도 스케줄러다.
- READY에서만 `playbackUrl`, `expiresAt`을 반환한다. Client native video가 MP4를 Range 재생하며, 구간 이동은 `max(0,(구간 원본 ms - startMs)/1000)`을 currentTime에 적용한다. URL 갱신 때 현재 위치를 유지한다. HLS/ABR은 추가하지 않았다.
- 현재 녹화는 브라우저 메모리 Blob과 단일 PUT이다. 장시간 multipart·새로고침 후 미업로드 복구는 후속이다. 저장 확인 전 현재 탭을 떠나면 아직 업로드하지 못한 파일을 잃을 수 있다.

## 인증된 상태 구독

`GET /sessions/{id}/events`는 Bearer 헤더의 fetch SSE다. `event: snapshot`에 `{ session, score, questions, audio, assets }` 최신 상태를 보낸다. 변경 없는 내용은 중복 전송하지 않고 약 10초마다 heartbeat를 보낸다. 질문/음성/영상 세부 조회와 서명 URL은 기존 REST 경로를 사용한다.

연결마다 최신 스냅샷부터 시작한다. 이벤트 ID는 내용 해시이며 영속 이벤트 커서를 뜻하지 않는다. 멤버 권한을 다시 확인하고 토큰 만료 이내 최대 45초 후 닫는다. 사용자당 2개, 프로세스 전체 32개로 제한하며 종료·끊김·앱 종료 시 자원을 정리한다. Client 패널은 같은 세션의 연결을 공유하고 실패 시 backoff로 재연결하는 동안 REST 조회를 사용한다. 토큰은 URL에 넣지 않는다.

## 확정 음성 코칭

Core는 연속 저장된 각 발화에 `live-speech-v1`을 적용한다. 10초 이상인 한 발화에서 분당 150어절을 넘으면 FAST_SPEECH, 같은 발화 안 두 단어 사이가 2초 이상이면 LONG_WORD_GAP이다. 같은 규칙의 다음 알림은 이전 종료 시각에서 30초 이상 지난 뒤 기록한다. 세션 score와 SSE의 speechAlerts에는 최근 연속 200개 발화의 알림 ID·규칙 버전·원본 구간이 있다. 리포트는 분석 대상 전체의 근거를 보존한다. [Core 구현과 테스트](https://github.com/Pitch-Pulse/pp-core/pull/229)
