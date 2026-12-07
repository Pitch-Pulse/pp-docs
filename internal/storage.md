# S3 경로 · 파일 형식

## 1. 경로 규칙

| 파일 | 경로 | 쓰는 쪽 |
|---|---|---|
| 자료 원본 `구현` | `inputs/{project_id}/{document_id}/v{document_version}/source.{pdf\|pptx}` | React (서명 URL) |
| OCR 결과 `구현` | `results/{job_id}/{owner}/manifest.json`, `.../page-{0001}.json`, `.../page-{0001}.raw.json` | OCR 워커 |
| 리허설 영상 | `rehearsals/{rehearsal_id}/video.{ext}` | React (서명 URL) |
| 비언어 특징 파일 | `rehearsals/{rehearsal_id}/vision.json` | React (서명 URL) |
| 측정 결과 | `derived/{report_id}/measure.json` | 분석 워커 |
| 질문 음성 | `qa/{question_id}/audio.wav` | Spring (TTS 결과 저장. 합성 입력과 `X-Voice-Version`·`X-Config-Id`를 같이 기록하고, 같으면 다시 합성하지 않음) |
| 음성 답변 원본 | `qa/answers/{answer_id}/audio.{ext}` | Spring (저장 여부 결정 필요) |

- 자료 원본 key의 파일 이름은 항상 `source.{확장자}`입니다. 사용자가 올린 파일 이름은 DB(`original_filename`)에 두고, 내려받을 때 그 이름으로 줍니다.
- 자료 원본과 OCR 결과는 **같은 버킷**을 씁니다. pp-core `PP_STORAGE_S3_BUCKET`과 pp-ocr `PP_OCR_S3_BUCKET`을 같은 값으로 설정합니다. pp-ocr은 다른 버킷을 가리키는 메시지를 거절합니다.
- 브라우저가 직접 올리므로 버킷 CORS에 프론트 origin의 `PUT`·`GET`과 `Content-Type` 헤더를 허용해야 합니다(pp-core README 예시).
- 버킷 버전 관리를 켜면 Spring이 객체 버전을 기록하고 OCR 요청에 `version_id`로 보냅니다. 꺼져 있어도 동작합니다.

> 결정 필요: 리허설 영상 등 다른 파일도 같은 버킷을 쓸지, 환경별(dev/prod) prefix

## 실시간 비전 원본

실시간 자산은 `pitchpulse.live-vision/1`이다. `sessionId, startMs, endMs, chunks`와 30초씩 묶은 프레임별 로그를 보관한다. 30초는 파일 분할 단위이며 개별 랜드마크 프레임에는 원래 관측 시각이 있다. 실시간 화면은 약 5초마다 특징 배치를 보내고 Core가 이를 합산한다. 종료 분석은 검증된 원본 로그를 다시 읽는다. [업로드 제한과 상태](live-artifacts.md)

## 2. 업로드 분석용 비언어 특징 파일 (`vision.json`) `초안`

브라우저의 MediaPipe가 만듭니다. 영상 프레임이나 좌표 전체가 아니라 **1초 단위 요약값**만 올립니다. 10분 영상이면 600줄입니다. 이 형식은 업로드 영상의 분석 초안입니다.

```json
{
  "schema": "vision-features/v1",
  "source": "upload",
  "duration_ms": 612000,
  "windows": [
    {
      "start_ms": 0,
      "end_ms": 1000,
      "face_detected": 1.0,
      "front_ratio": 0.8,
      "head_yaw": -4.2,
      "head_pitch": 3.1,
      "hand_visible": 0.6,
      "hand_motion": 0.12
    }
  ]
}
```

| 필드 | 설명 |
|---|---|
| `source` | `upload` / `live` |
| `face_detected` | 구간 안에서 얼굴이 잡힌 비율 (0~1) |
| `front_ratio` | 정면을 본 비율 (0~1) |
| `head_yaw`, `head_pitch` | 평균 고개 각도 (도) |
| `hand_visible` | 손이 보인 비율 (0~1) |
| `hand_motion` | 손 움직임량 (정규화, 0~1) |

출처: `pp-core/docs/architecture-communication.md` 5.6
