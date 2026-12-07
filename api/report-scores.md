# 보고서 점수 형식 (비언어 · 음성 · 언어)

실시간 리포트의 영역 점수를 담는 공통 JSON입니다. 세 영역(비언어 `nonverbal`, 음성 `voice`, 언어 `verbal`)이 같은 모양을 씁니다. 논의는 [pp-docs#27](https://github.com/Pitch-Pulse/pp-docs/issues/27)에서 했습니다.

## 1. 만드는 곳과 저장 위치

| 영역 | 지표 | 만드는 곳 |
|---|---|---|
| `nonverbal` | VIS-01~08 | Core가 업로드된 비전 로그(`VISION_LOG`)를 읽어 변환 ([Core #236](https://github.com/Pitch-Pulse/pp-core/issues/236)) |
| `voice` | PAR-01~05 | Core가 pp-stt 응답으로 계산 후 변환 (`VoiceAreaJson`, [Core #185](https://github.com/Pitch-Pulse/pp-core/pull/185)) |
| `verbal` | VER-01·02 | Core가 계산 ([Core #169](https://github.com/Pitch-Pulse/pp-core/pull/169)) |

- 다른 서비스가 새 API·큐로 보내지 않습니다. 모두 Core 안에서 만듭니다.
- 실시간 리포트 단계([Core #227](https://github.com/Pitch-Pulse/pp-core/pull/227))가 영역마다 이 JSON을 `reports.results.analyses.areas.{nonverbal|voice|verbal}`에 저장합니다.
- 보고서 점수·종합 점수·요약은 **이 위치만 읽습니다.** 비어 있으면 그 영역은 '받지 못함'이고 0점으로 넣지 않습니다.
- 대상은 라이브 세션의 리포트입니다. 리허설 화면(파일·웹캠)의 결과는 브라우저에만 저장되어 여기에 들어오지 않습니다.

## 2. 칸

| 단위 | 칸 |
|---|---|
| 영역 | `area`, `score`, `max`, `reason`, `metrics` |
| 지표 | `code`, `score`(받은 점수), `max`(배점), `reason`, `measured`(`{value, unit}`, 없으면 null), `events`, `deductions` |
| 사건 | `id`, `startMs`, `endMs`, `type`, `observed` `{value, text}`, `expected` `{value, from, text}`(기준 없으면 null) |
| 감점 | `type`, `points`, `target`(무엇에 대한 감점), `eventIds` |

규칙:

- **측정하지 못한 것은 0점이 아닙니다.** `score`·`max`를 null로 두고 `reason`에 이유를 적습니다.
- **영역 점수** = 측정한 지표 점수의 합, **영역 `max`** = 측정한 지표 배점의 합입니다(100점 환산은 보여 주는 단계에서 함). 전부 측정하면 `max`는 100입니다.
- **측정 기준:** 영역마다 측정한 지표의 배점 합이 **50 이상**이면 영역 점수를 냅니다. 50 미만이면 영역 `score`·`max`는 null, `reason`은 `insufficient_measurement`입니다. 측정한 지표의 점수는 그대로 남깁니다. 세 영역이 같습니다(음성은 지금 70이라 [Core #240](https://github.com/Pitch-Pulse/pp-core/issues/240)에서 맞춤).
- **시각:** 모든 `startMs`·`endMs`는 **녹화 시작 = 0ms** 기준 밀리초입니다. 순간 사건(VIS-01·04·05)은 `endMs`가 null일 수 있습니다.
  - 비언어: 비전 사건 시각 `t`(초)를 `round(t × 1000) − 로그 startMs`로 바꿉니다.
  - 음성·전사: pp-stt는 자기가 받은 첫 소리를 0으로 셉니다. Core가 녹화 시작부터 소리 전송 시작까지의 차이를 더해 녹화 기준으로 바꾼 뒤 씁니다(작업 [Core #241](https://github.com/Pitch-Pulse/pp-core/issues/241)).
- 점수는 소수점을 허용합니다. 사건은 일부가 아니라 전부 담습니다.
- 감점 방식으로 점수를 정하는 지표만 `deductions`를 씁니다. 비언어·음성은 항상 `[]`입니다.
- 비언어 지표의 `score`는 클라이언트 루브릭이 낸 점수를 그대로 옮깁니다. Core가 다시 계산하지 않습니다.
- 비언어 `measured.unit`은 사건 수 지표면 `"회/분"`, 시간 비율 지표면 `"%"`입니다(클라이언트 루브릭 단위 그대로).
- `expected.from`: 기준이 자료면 `"발표자료 3쪽"`, 앞에서 한 말이면 그 시각 `"03:00"`, 시작 때 잡은 기준 자세면 `"baseline"`.
- 사람이 읽는 이름(지표·사건·감점 종류)은 형식에 넣지 않고 화면에서 §4 표로 바꿔 보여 줍니다.

## 3. 예시

**음성 영역**

```json
{ "area": "voice", "score": 66.25, "max": 100, "reason": null,
  "metrics": [
    { "code": "PAR-02", "score": 0, "max": 25, "reason": null,
      "measured": { "value": 67.273, "unit": "%" },
      "events": [ { "id": "e1", "startMs": 0, "endMs": 30000, "type": "slow",
                    "observed": { "value": "264음절/분", "text": null }, "expected": null } ],
      "deductions": [] },
    { "code": "PAR-05", "score": null, "max": null, "reason": "no_audio",
      "measured": null, "events": [], "deductions": [] } ] }
```

**측정이 모자란 비언어 영역**

```json
{ "area": "nonverbal", "score": null, "max": null, "reason": "insufficient_measurement",
  "metrics": [
    { "code": "VIS-07", "score": 15, "max": 15, "reason": null,
      "measured": { "value": 4.2, "unit": "%" }, "events": [], "deductions": [] },
    { "code": "VIS-06", "score": null, "max": null, "reason": "too_short",
      "measured": null, "events": [], "deductions": [] } ] }
```

**언어 VER-01 지표**

```json
{ "code": "VER-01", "score": 40, "max": 50, "reason": null, "measured": null,
  "events": [
    { "id": "e1", "startMs": 7000, "endMs": 7900, "type": "wrong",
      "observed": { "value": "10건", "text": "실적은 10건입니다" },
      "expected": { "value": "12건", "from": "발표자료 3쪽", "text": "누적 수행 실적 12건" } },
    { "id": "e2", "startMs": 9000, "endMs": 9900, "type": "corrected",
      "observed": { "value": "12건", "text": "정정하면 12건입니다" },
      "expected": { "value": "12건", "from": "발표자료 3쪽", "text": "누적 수행 실적 12건" } } ],
  "deductions": [ { "type": "fixed_in_talk", "points": 2.5, "target": "실적 건수", "eventIds": ["e1", "e2"] } ] }
```

## 4. 코드 목록

### 배점

| 영역 | 지표와 배점 | 합 |
|---|---|---|
| 비언어 | VIS-01 15 · 02 15 · 03 5 · 04 20 · 05 10 · 06 5 · 07 15 · 08 15 | 100 |
| 음성 | PAR-01 25 · 02 25 · 03 20 · 04 15 · 05 15 | 100 |
| 언어 | VER-01 50 · VER-02 50 | 100 |

### 사건 `type`

| 영역 | 코드 | 뜻 |
|---|---|---|
| 비언어 | `hand_repeat` / `face_touch` / `head_tilt` / `sway_side` / `sway_depth` / `frown` / `gaze_down` / `glance` | 반복 손동작(VIS-01) / 얼굴·머리 만지작(02) / 고개 기울임(03) / 좌우 흔들림(04) / 앞뒤 흔들림(05) / 찡그림(06) / 아래 보기(07) / 곁눈질(08) |
| 음성 | `mid_sentence_pause` / `slow` / `fast` / `monotone` / `low_volume_run` / `sentence_end_drop` / `filler_cluster` / `repeat` / `correction` | 문장 중간 멈춤 / 말이 느림 / 말이 빠름 / 억양 단조 / 목소리 작아짐 / 문장 끝 흐림 / 필러 연속 / 반복 / 고쳐 말하기 |
| VER-01 | `wrong` / `corrected` / `same` | 자료와 다르게 말함 / 자료와 같게 바로잡음 / 자료와 같게 말함 |
| VER-02 | `first` / `changed` / `same` | 처음 말함 / 앞과 다르게 말함 / 앞과 같게 말함 |

### 감점 `type` (언어만)

| 지표 | 코드 | 뜻 · 점수 |
|---|---|---|
| VER-01 | `fixed_in_talk` / `reversed_final_right` / `stayed_different` / `reversed_final_wrong` | 발표 중 바로잡음 2.5 / 번복했지만 최종 정답 5 / 끝까지 다름 7.5 / 번복하고 최종 오답 10 |
| VER-02 | `self_corrected` / `changed_once` / `reversed` | 스스로 정정한다고 밝힘 2.5 / 한 번 달라짐 7.5 / 번복 10 |

### `reason`

| 단위 | 코드 | 뜻 |
|---|---|---|
| 영역 | `insufficient_measurement` | 측정 배점 합이 50 미만 |
| 영역 | `no_vision_log` / `invalid_vision_log` | 비전 로그 없음 / 검증 실패 |
| 영역 | `not_received` / `unreadable` | 저장된 결과 없음 / 읽지 못함 |
| 영역(언어) | `no_presentation` / `no_live_state` / `no_transcript` / `no_facts` | 발표자료 없음 / 실시간 발표 아님 / 전사 없음 / 확인할 사실 없음 |
| 지표 | `too_short` / `no_audio` | 측정 시간이 모자람 / 소리 없음 |

## 5. 정할 것

- 실시간 점수 `LiveRuleScore`(`development-gaze-v1`)는 리포트 비언어 점수로 쓰지 않는 쪽을 제안합니다.
