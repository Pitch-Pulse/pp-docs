# S3 경로 · 파일 형식

## 1. 경로 규칙 `초안`

| 파일 | 경로 | 쓰는 쪽 |
|---|---|---|
| 자료 원본 | `inputs/{project_id}/{document_id}/v{document_version}/{filename}` | React (서명 URL) |
| OCR 결과 | pp-ocr 설정 (`pp-ocr/docs/storage.md`) | OCR 워커 |
| 리허설 영상 | `rehearsals/{rehearsal_id}/video.{ext}` | React (서명 URL) |
| 비언어 특징 파일 | `rehearsals/{rehearsal_id}/vision.json` | React (서명 URL) |
| 측정 결과 | `derived/{report_id}/measure.json` | 분석 워커 |
| 질문 음성 | `qa/{question_id}/audio.wav` | Spring (TTS 결과 저장) |
| 음성 답변 원본 | `qa/answers/{answer_id}/audio.{ext}` | Spring (저장 여부 결정 필요) |

> 결정 필요: 버킷을 하나로 쓸지 용도별로 나눌지, 환경별(dev/prod) prefix

## 2. 비언어 특징 파일 (`vision.json`) `초안`

브라우저의 MediaPipe가 만듭니다. 영상 프레임이나 좌표 전체가 아니라 **1초 단위 요약값**만 올립니다. 10분 영상이면 600줄입니다. 업로드 영상과 실시간 리허설이 같은 형식을 씁니다.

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
