# 실시간 음성 세션 계약

관련 작업: [Core #33](https://github.com/Pitch-Pulse/pp-core/issues/33), [Core #36](https://github.com/Pitch-Pulse/pp-core/issues/36), [STT #11](https://github.com/Pitch-Pulse/pp-stt/issues/11), [STT #12](https://github.com/Pitch-Pulse/pp-stt/issues/12), [STT #23](https://github.com/Pitch-Pulse/pp-stt/issues/23), [Client #13](https://github.com/Pitch-Pulse/pp-client/issues/13).

## 세션과 입장권

인증·권한은 [live-auth.md](live-auth.md)를 따릅니다. `POST /api/v1/live/projects/{projectId}/sessions`에 `{ "consent": true, "title": "리허설" }`을 보내면 독립 세션과 기존 Rehearsal 참조를 만듭니다. 리포트는 만들지 않습니다. 프로젝트 멤버는 조회할 수 있고 세션 생성자만 상태를 변경합니다.

- `POST /api/v1/live/sessions/{id}/start`, `/pause`, `/resume`, `/cancel`
- `POST /api/v1/live/sessions/{id}/end`: `{ "lastChunkSequence": 12 }`
- `GET /api/v1/live/sessions/{id}`
- `GET /api/v1/live/projects/{projectId}/sessions`
- `POST /api/v1/live/sessions/{id}/ticket`: `{ "wsUrl", "ticket", "expiresAt", "sessionId" }`

상태는 READY → RUNNING ↔ PAUSED → DRAINING → CLOSED입니다. CANCELLED는 취소 상태입니다. 종료 요청은 DRAINING을 뜻하며, 마지막 음성 청크와 마지막 연속 전사가 모두 저장되어야 CLOSED가 됩니다. 질문 확정·TTS·영상 저장은 독립 상태이며 [live-artifacts.md](live-artifacts.md)를 따릅니다.

입장권은 `pp-stt` audience, 세션·사용자·프로젝트·Rehearsal·epoch·origin·jti·만료를 포함합니다. `resume_from_sequence`와 `resume_from_chunk`는 Core에 연속으로 저장된 확정 전사 다음 지점입니다. 역순으로 먼저 도착한 결과만으로 체크포인트를 건너뛰지 않습니다. 입장권의 기본 수명은 60초이며 연결 후 만료로 실행 중인 리허설을 중단하지 않습니다. 연결당 한 번만 사용할 수 있고 같은 세션의 동시 연결을 거절합니다. 현재 구현은 단일 STT 프로세스 기준이며 멀티 워커에서는 공유 lease 저장소가 필요합니다.

## WebSocket `live-v1`

URL은 `ws://127.0.0.1:8001/ws/live`입니다. 토큰은 URL·쿼리에 넣지 않고 연결 후 5초 안에 첫 JSON 메시지로 보냅니다. 브라우저 Origin은 입장권의 origin과 STT 허용 origin에 일치해야 합니다.

```json
{ "type": "start", "protocol": "live-v1", "ticket": "발급받은 입장권" }
```

모델이 준비되고 입장권이 유효하면 `ready`를 반환합니다.

```json
{
  "type": "ready", "session_id": "UUID",
  "sample_rate": 16000, "max_segment_ms": 60000,
  "next_chunk_sequence": 0, "next_segment_sequence": 0,
  "tags_supported": false
}
```

VAD 발화마다 아래 순서를 지킵니다. 침묵은 음성 바이트로 보낼 필요가 없지만 `start_sample`은 리허설의 원본 시간축을 유지합니다.

1. `{ "type": "segment_start", "segment_id": "고유 ID", "start_sample": 16000 }`
2. 바이너리 청크: little-endian `uint32 chunk_sequence` + `uint64 start_sample` + mono 16 kHz signed PCM16LE
3. `{ "type": "segment_end", "segment_id": "동일 ID", "end_sample": 17600 }`

청크 번호는 세션 전체에서 연속 증가합니다. 헤더는 12바이트이며 청크 하나는 최대 1초, 발화 하나는 최대 60초입니다. 발화 내부의 sample 위치는 연속이어야 합니다. 발화 사이의 원본 sample 위치는 침묵 길이만큼 건너뛸 수 있습니다. 동일 내용의 최근 중복 청크는 무시하지만 번호 누락·내용 충돌·발화 중첩은 실패입니다. 제어 JSON은 최대 16 KiB이며 원본 시간은 최대 4시간입니다.

- `audio.received`의 `chunk_sequence`는 메모리 수신 확인입니다. 영속 저장 확인이 아닙니다.
- `transcript.partial`은 교체 가능한 임시 가설입니다. 저장하거나 LLM 입력으로 쓰지 않습니다.
- `transcript.final`은 디스크 Outbox에 기록된 확정 결과입니다. `sequence`, `segment_id`, `start_ms`, `end_ms`, `last_chunk_sequence`, `result`, `delivery: "pending"`을 포함합니다.
- `result`는 기존 STT REST 응답 형식을 따릅니다. `text`, `words`의 `word`·`prob`, `segments`, `tags`와 `tags_supported`를 유지하고 모든 timestamp를 세션 원본 시간축의 밀리초로 변환합니다.
- `transcript.persisted`는 Core의 저장 ACK가 확인된 이벤트입니다. 연결이 먼저 종료되면 REST 전사 목록에서 확인합니다.
- `delivery.failed`의 `quarantined`는 저장 성공이 아닙니다. 실패를 표시하고 서버의 보존 이벤트를 확인해야 합니다.

한 세션에는 확정 추론 최대 2건이 대기하며, 부분 추론은 한 건만 실행합니다. 늦게 끝난 부분 결과가 이미 확정된 문장을 덮지 않습니다. 확정 추론은 순서대로 처리하고 직전 전사의 마지막 300자만 문맥으로 사용합니다. STT는 점수 계산이나 LLM 호출을 하지 않습니다. API와 WS는 동일 모델·추론 큐를 공유합니다.

## 일시정지·종료·재연결

`pause`는 현재까지 받은 짧은 발화도 flush하고 `paused`를 응답합니다. 일시정지 동안 PCM은 거절합니다. `resume` 후 `resumed`를 받으면 원본 시간축을 유지하며 전송합니다. Core 상태 변경 요청도 함께 수행해야 합니다.

종료할 때 클라이언트는 마지막 PCM을 보낸 다음 `{ "type": "stop", "last_chunk_sequence": 12 }`를 보냅니다. STT는 활성 발화를 flush하고 모든 확정 추론과 Outbox 쓰기를 마친 후 `speech.closed`를 Outbox에 넣습니다. 응답은 `delivery: "pending"`이며 소켓은 닫힙니다. 동시에 Core에 같은 번호로 `/end`를 요청하고 CLOSED를 조회해야 합니다. 소켓 종료·`speech.closed` 수신만으로 성공을 표시하면 안 됩니다.

비정상 연결 종료 시에도 이미 수신된 활성 발화는 가능한 한 확정하고 보존합니다. 정상 `speech.closed`는 만들지 않습니다. ASGI 요청 취소와 독립된 drain 작업을 유지하며 프로세스 종료 시 최대 10초 기다립니다. 프로세스 강제 종료 전에 디스크 기록이 끝나지 않은 PCM은 클라이언트의 미확인 재전송 버퍼로 복구해야 합니다.

새 입장권의 체크포인트부터 미확인 발화·PCM을 재전송합니다. 수신 ACK만으로 재전송 버퍼를 지우지 않습니다. Core의 저장 확인 이후 삭제하며 재전송 원본을 잃었으면 자동 성공 처리하지 말고 명시적인 복구 실패를 표시합니다. 체크포인트·버퍼가 맞지 않는 연결은 중단합니다.

`{ "type": "ping" }`에는 `pong`으로 응답하며 120초 동안 메시지가 없으면 연결을 종료합니다. 오류는 `error` 메시지로 반환합니다. 입장권 오류는 `UNAUTHORIZED`, 세션 수 포화는 `CAPACITY_REACHED`, 처리 실패는 `LIVE_FAILED`입니다. 빈 슬롯이 생기면 새 입장권으로 재입장합니다. 오류 이후에는 저장된 전사를 먼저 확인합니다.

## STT → Core 내부 이벤트

`POST /internal/v1/live/events`에는 별도 서비스 Bearer Token이 필요합니다. `event_id`는 세션·epoch·이벤트 타입·확정 번호 기반의 안정적인 UUID입니다. 동일 ID·동일 내용의 재시도는 멱등 처리하며 내용 충돌은 409입니다.

```json
{
  "type": "transcript.final", "event_id": "UUID", "session_id": "UUID", "epoch": 1,
  "sequence": 0, "segment_id": "고유 ID", "start_ms": 1000, "end_ms": 1100,
  "last_chunk_sequence": 0,
  "result": { "text": "발표 내용", "words": [], "tags": [] }
}
```

`speech.closed`는 같은 공통 필드와 `last_chunk_sequence`, `last_segment_sequence`를 가집니다. 발화가 없으면 두 번호 모두 -1입니다. Core는 순서가 뒤집힌 전달도 저장하고 연속 번호만 완료 기준으로 올립니다.

ACK는 트랜잭션 commit 후 HTTP 200의 `{ "accepted": true, "session_id": "UUID", "last_transcript_sequence": 0, "state": "RUNNING" }`입니다. STT는 이 ACK의 accepted와 세션이 모두 일치해야 Outbox 행을 삭제합니다. 408·429·5xx·통신 오류는 1~30초 간격으로 최대 50회 재시도하며, 영구 오류와 재시도 초과는 격리해 보존합니다. 기본 Outbox 상한은 2,000건·64 MiB, 이벤트당 256 KiB입니다. 격리 이벤트가 있거나 relay가 멈추면 새 연결을 받지 않습니다.

클라이언트 복구 조회는 `GET /api/v1/live/sessions/{id}/transcript?afterSequence=-1&size=200`입니다. `items`를 번호순으로 병합하고 `lastTranscriptSequence`까지만 연속 저장 확인으로 간주합니다. 개인정보를 포함한 전사 본문·입장권·내부 토큰을 로그에 남기지 않습니다.

## 현재 저장 지점 확인과 종료 중 재입장

STT는 입장권 검증 뒤 별도 내부 토큰으로 `GET /internal/v1/live/sessions/{id}/checkpoint`를 조회한다. 세션/epoch/프로젝트/발표자/Rehearsal 바인딩·현재 상태·resume_from_sequence·resume_from_chunk가 입장권과 일치해야 한다. 오래된 입장권의 지점만 신뢰하지 않는다. 자기 세션의 미전달 Outbox가 있으면 먼저 전달을 마친 뒤 재입장한다.

DRAINING에서도 미확인 음성 꼬리 복구를 위해 새 입장권을 받을 수 있다. `last_chunk_limit`을 넘는 청크는 거부하며 종료 시 확정한 원본 범위를 늘리지 않는다. 취소된 세션의 새 이벤트에 대해 Core는 410/SESSION_CANCELLED를 반환한다. STT는 이를 명시적 취소 폐기로 기록하고 저장 성공으로 표시하지 않으며, 다른 세션의 입장을 막는 poison 이벤트로 남기지 않는다.

Client는 WS final이나 수신 ACK만으로 미확인 PCM을 버리지 않는다. Core의 연속 저장을 확인한 앞부분만 지우고 나머지 꼬리를 원본 청크 번호·sample 위치로 재전송한다. 최종 저장된 세션의 전사는 [질문·측정·자산 계약](live-artifacts.md)과 함께 조회한다.

## 공유 예제와 연결 예산

[fixture-1](../fixtures/live-v1.json)은 원본 1000~1100ms 한 구간을 고정한다. audio는 12바이트 헤더 뒤에 16비트 PCM 값을 sample_count번 반복한다. 예시 전사 문구는 전송 계약을 검증하는 고정 응답이다. 모델 정확도 시험에는 실제 음성 입력을 사용한다.

| 흐름 | 클라이언트 요청과 관찰할 응답 |
| --- | --- |
| 정상 | start → ready → segment_start → audio → audio.received → segment_end → transcript.final → stop → speech.closed. 부분 결과가 있으면 같은 sequence의 final로 교체한다. final과 closed는 WebSocket에서 delivery=pending이다. |
| 저장 | STT는 fixture의 final과 closed를 내부 POST로 전달한다. Core는 영속화 뒤 ACK한다. 아직 소켓이 열려 있으면 transcript.persisted를 받을 수 있다. |
| 일시정지 | Core pause와 소켓 `{"type":"pause"}` → `{"type":"paused"}`. Core resume와 `{"type":"resume"}` → `{"type":"resumed"}`. |
| 취소 | fixture의 cancel 경로 호출 → CANCELLED. 브라우저가 소켓·트랙을 해제하고 Core는 뒤늦은 이벤트에 410을 반환한다. |
| 끊김·재입장 | 저장 전 단절이면 새 ticket → start → ready의 두 커서에서 미확인 PCM을 재전송한다. 예제 구간 저장 뒤의 커서는 reconnect와 같다. |
| 오류·연결 확인 | 승인 실패는 UNAUTHORIZED, 스트림 처리 실패는 fixture의 error. `{"type":"ping"}`에는 `{"type":"pong"}`이 온다. |

브라우저의 ready 대기는 10초, 종료 대기는 90초, 미확인 PCM 상한은 2MiB, 소켓 송신 대기 상한은 256KiB다. STT는 부분 추론을 최대 2초마다 시도한다. 초기 검증 목표는 ready 10초 이내와 stop 90초 이내이며 실제 모델과 네트워크 지연은 환경별로 기록한다. 엔진 단독 추론과 Core 저장 완료는 별도 측정한다.

같은 fixture로 Client의 pcmPacket 헤더와 실제 STT AudioBuffer의 종료 sample을 대조하고, Core 내부 이벤트에 final과 closed를 차례로 보낼 때 fixture의 세션 ID를 시험 세션으로 치환한다. [Client 전송](https://github.com/Pitch-Pulse/pp-client/issues/13) · [STT 수신](https://github.com/Pitch-Pulse/pp-stt/pull/55) · [Core 저장](https://github.com/Pitch-Pulse/pp-core/issues/36)
