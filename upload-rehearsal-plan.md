# 업로드 영상 전사와 문장 정리

업로드 리허설(`UPLOAD`)에서 저장이 끝난 MP4·WebM을 배치 STT로 전사한다. Core는 전사 전문을 한 요청으로 LLM에 보내 띄어쓰기·구두점·문단을 정리한다. 원본과 정리본은 같은 영상 기록에서 조회한다. 평가 지표와 리포트 생성은 후속 [리포트 API 계획](api/reports.md)에서 다룬다.

## 기능과 책임

| 구간 | 처리 |
| --- | --- |
| 영상 저장 | 기존 등록·전송 API와 진행률, 저장 확인, 재시도를 사용한다. |
| 전사 | Core가 저장 영상에서 16kHz 모노 16비트 PCM WAV를 추출해 내부 `POST /internal/v1/stt`를 `X-Priority: batch`로 호출한다. 원본 텍스트와 영상 시작 기준 밀리초 구간을 저장한다. |
| 문장 정리 | 저장된 원본 전문을 분할 없이 LLM에 보낸다. 정리 요청은 시도당 한 번이며 OpenAI SDK의 자동 재호출을 끈다. 원본과 타임스탬프를 유지하고 정리본을 별도로 저장한다. |
| 조회 | 영상 기록의 **영상 전사**에서 진행 상태, 정리본, 원본을 연다. 진행 중인 작업은 상태 API로 확인할 수 있다. |

실시간 세션은 [실시간 프로토콜](internal/live-protocol.md)의 `/api/v1/live/sessions/*`와 `/ws/live`를 사용한다. 업로드 전사는 `rehearsalId`로 독립된 REST 경로를 사용한다.

## 업로드 전사 API

| 메서드와 경로 | 응답 |
| --- | --- |
| `POST /api/v1/rehearsals/{rehearsalId}/transcription` | 해당 영상의 발표자가 저장 완료된 영상을 요청하면 `202`. 진행 중이거나 완료된 작업에는 기존 상태를 반환한다. 재시도 가능한 실패는 같은 경로로 다시 요청한다. |
| `GET /api/v1/rehearsals/{rehearsalId}/transcription` | 프로젝트 멤버에게 `200`과 `state`, `canStart`, `retryable`, `errorCode`, `originalText`, `segments`, `cleanedText`를 반환한다. 시작 전 상태는 `NOT_STARTED`다. |

`segments`는 `startMs`, `endMs`, `text` 배열이다. 정리본 전에는 `cleanedText`가 `null`이다. 준비되지 않은 영상의 전사 요청은 `409 VIDEO_NOT_READY`로 응답한다. 영상의 재생 시간이 5,400,000ms(1시간 30분) 이하면 전사를 접수한다. 길이를 알 수 없거나 한도를 넘으면 `422 VIDEO_TOO_LONG`으로 응답한다. 문장 정리 입력은 40,000자까지 받으며, 이를 넘겨도 STT 원본과 시각 구간은 조회할 수 있다.

## 실행과 복구

`QUEUED → TRANSCRIBING → CLEANING → COMPLETED`

워커가 한 작업을 선점하고 오디오 변환과 외부 호출을 트랜잭션 밖에서 실행한다. 전사 전문을 저장한 뒤 정리 단계로 이동한다. 전사 이후 작업이 실패하면 원본과 구간을 그대로 제공하고 기존 전사를 재사용해 정리부터 다시 실행한다. 중단된 작업은 유효 기간이 지난 뒤 재시도 가능 상태로 표시한다.

운영 사용에는 맥미니 호스트 환경의 `PP_UPLOAD_TRANSCRIPTION_ENABLED=true`, GPU의 STT 인증 토큰과 LLM 제공자 설정이 필요하다. [맥미니 배포 설정](https://github.com/Pitch-Pulse/pp-ops/blob/main/docs/macmini-web.md)

## 검증 기준

- 경계 검증 v1(요구사항 [pp-core #383](https://github.com/Pitch-Pulse/pp-core/issues/383)). 영상 등록은 5,368,709,120바이트까지 허용하며 1바이트를 더하면 `413 VIDEO_TOO_LARGE`를 반환한다. 저장된 영상의 전사 요청은 5,400,000ms까지 접수하고 1ms를 더하면 `422 VIDEO_TOO_LONG`을 반환한다.
- 저장 전 요청, 발표자가 아닌 사용자의 시작, 다른 프로젝트의 조회를 거절한다.
- 같은 영상에서 중복 시작 요청은 같은 작업으로 처리한다.
- LLM 입력에 STT 전체 전사가 담기고 시도당 요청이 한 번 실행된다.
- 정리 실패 뒤에는 같은 전사 전문과 구간을 유지하며 STT를 다시 호출하지 않는다.
- 업로드 기록을 새로 열어도 원본과 정리본을 조회한다.

[Core 작업](https://github.com/Pitch-Pulse/pp-core/issues/113) · [Client 작업](https://github.com/Pitch-Pulse/pp-client/issues/59) · [운영 연결 작업](https://github.com/Pitch-Pulse/pp-ops/issues/27)
