# 제안서·발표자료 불일치 점검

발표자료에 적힌 수치·고유명사를 같은 프로젝트 제안서의 같은 대상과 비교합니다. 모델은 같은 대상을 말하는 제안서 줄을 가리키기만 하고, 줄 확인과 값 비교는 코드가 합니다.

관련 코드: pp-core `domain/consistency` (`ProposalCheckService`, `ProposalCheckWorker`, `ProposalPointing`, `ValueComparison`, `NameFacts`, `ConsistencyController`), pp-ocr `pp_ocr/consistency_recheck.py`

관련 이슈: [pp-core#243](https://github.com/Pitch-Pulse/pp-core/issues/243)(점검), [pp-core#244](https://github.com/Pitch-Pulse/pp-core/issues/244)(Q&A·리포트 연결, 이후 제외), [pp-core#294](https://github.com/Pitch-Pulse/pp-core/issues/294)(Q&A·리포트 제외), [pp-ocr#74](https://github.com/Pitch-Pulse/pp-ocr/issues/74)(OCR 재판독)

## 결과를 어디에 쓰는가

> 2026-12-08부터 이 점검 결과는 **OCR 오탐 점검에만** 씁니다([pp-core#295](https://github.com/Pitch-Pulse/pp-core/pull/295)).

- **전제:** 발표자료는 제안서와 맞게 완성됐다고 봅니다. 두 자료의 값이 다르면 발표자의 작성 실수가 아니라 처리 문제로 봅니다. OCR 오독(예: 작은 화면 캡처의 `8 Core`가 `B Core`로 읽힘), 단위·표기 차이(반올림, 요약), 제안서 줄 지목 오류가 그런 경우입니다. 발표자료의 작성 실수를 찾아 고치게 하는 일은 서비스 범위 밖입니다.
- **실시간 Q&A:** 질문 초안은 이 점검을 읽지 않습니다. `proposal_mismatch` 질문을 만들지 않고, `qna_state.proposalConsistency`도 남기지 않습니다. 이미 저장된 질문 세트에 있던 `proposal_mismatch` 질문은 그대로 남습니다.
- **리포트:** findings에 `consistency`가 없습니다. 이전 질문 세트에 `proposalConsistency`가 남아 있어도 읽지 않습니다.
- **화면:** 사용자에게 보여 주지 않습니다. 리허설 준비 화면의 "제안서와 다른 값" 탭은 범위에서 빠졌습니다([pp-client#126](https://github.com/Pitch-Pulse/pp-client/issues/126)).
- **총점:** 넣지 않습니다.
- **OCR 재판독:** 아래 [OCR 재판독](#ocr-재판독-수동-도구) 절의 수동 도구가 이 API의 완료 응답을 입력으로 받습니다.

## 흐름

```
1. 발표자료·제안서 본문 준비(OCR 성공 또는 텍스트 입력)  → 점검 한 줄 대기(PENDING)
2. ProposalCheckWorker가 claim                           → RUNNING
3. 발표자료 사실 → 이름 사실 → 제안서 줄 지목(LLM)         → 실패 시 FAILED + errorCode
4. 가리킨 줄 확인과 값 비교(코드)                           → SUCCEEDED + items
5. GET /projects/{projectId}/consistency                 → 상태와 항목 조회
```

1. **대기열:** 발표자료나 제안서가 본문을 얻으면 점검 한 줄을 만듭니다. 대상은 각 유형의 최신 `ACTIVE` 자료이고, 둘 다 본문이 있어야 합니다.
   - 짝은 (발표자료 문서·본문 해시, 제안서 문서·본문 해시)입니다. 같은 짝은 한 번만 만듭니다.
   - 기능 전에 올린 자료는 조회 API가 처음 불릴 때 대기열에 들어갑니다.
2. **실행:** 워커가 한 번에 하나씩 잠그고 claim합니다(15분 임대). 그사이 자료가 교체됐으면 `DOCUMENT_REPLACED`, 본문이 바뀌었으면 `DOCUMENT_TEXT_CHANGED`로 끝냅니다. 새 짝은 따로 돕니다.
3. **모델 호출:** 세 번 부릅니다. 하나라도 실패하면 항목을 저장하지 않고 오류 코드를 남깁니다.
   - 발표자료 사실(`qna_facts`): 본문별로 저장되어 보통 재사용합니다.
   - 이름 사실(`consistency_names`): 이 기능 전용입니다.
   - 제안서 줄 지목(`consistency_point`) 1회: 줄 번호를 붙인 제안서 전문을 앞에 두어, 같은 제안서면 캐시를 탑니다.
   - 실패한 짝은 자동으로 다시 돌지 않습니다. 어느 한쪽 본문이 바뀌면 새 짝으로 돕니다.
4. **비교:** 코드가 하고 모델 호출은 없습니다. 규칙은 아래 [비교 규칙](#비교-규칙)입니다.

## 비교 규칙

| 대상 | 규칙 |
|---|---|
| 가리킨 줄 | 모델이 가리킨 줄이 제안서에 없으면 받지 않고 `NOT_IN_PROPOSAL`로 둡니다(`unknown_line`). 모델이 해당 줄이 없다고 답하면 메모 없이 `NOT_IN_PROPOSAL`, 모델 답에서 그 사실이 빠지면 `no_answer`입니다. 모델의 말이 그 줄에 없으면 줄 전체로 비교합니다(`said_not_in_line`). |
| 시간 | ms·초·분·시간을 초로 맞춰 비교합니다. |
| 기간 | 일·주·개월·년을 일로 맞춰 비교합니다(1개월=30일, 1년=12개월). |
| 날짜 | 연·월·일을 적힌 단위까지만 비교합니다. |
| %·개수 | 같은 종류끼리 비교합니다. 단위 뒤의 말("10년간", "150종 이상")은 단위를 바꾸지 않습니다. |
| 이름 | 숫자가 없는 값은 이름 목록으로 보고 항목별로 비교합니다. 공백을 무시한 포함 관계이거나, 이름의 낱말이 모두 들어 있으면 같다고 봅니다. 다르면 가리킨 줄의 앞뒤 3줄(같은 쪽)에서 다시 봅니다(`near_line`). |

- 수치 단위 해석(`Quantities`)은 경쟁사 비교와 같이 씁니다.
- 수치는 사실상 같은 값일 때만 같다고 봅니다. "약 30%"와 "29.7%" 같은 반올림은 `MISMATCH`가 됩니다.

## 공통 객체

### 항목 상태 `ItemStatus`

| 값 | 뜻 |
|---|---|
| `MATCH` | 제안서가 같은 대상에 같은 값을 말함 |
| `MISMATCH` | 같은 대상에 다른 값(또는 다른 이름) |
| `UNIT_DIFFERS` | 제안서 줄에 같은 종류의 값이 없음(예: 일 ↔ %) |
| `NOT_IN_PROPOSAL` | 같은 대상을 말하는 제안서 줄을 찾지 못함 |

## 점검 조회 `구현`

`GET /api/v1/projects/{projectId}/consistency`

- 권한: 프로젝트 구성원(읽기)
- 설명: 현재 짝(최신 발표자료 ↔ 최신 제안서)의 상태와 항목을 돌려줍니다. 본문이 있는데 아직 점검이 없는 짝은 이 호출이 대기열에 넣습니다.

**Response** `200` (완료)

```json
{
  "status": "SUCCEEDED",
  "reason": null,
  "checkId": 2,
  "presentationDocumentId": 18,
  "proposalDocumentId": 16,
  "errorCode": null,
  "finishedAt": "2026-12-08T00:00:00Z",
  "counts": { "MATCH": 6, "MISMATCH": 1, "UNIT_DIFFERS": 0, "NOT_IN_PROPOSAL": 1 },
  "items": [
    {
      "code": "F05",
      "subject": "서버 CPU",
      "status": "MISMATCH",
      "presentationValue": "B Core",
      "presentationPage": 26,
      "presentationLineIds": ["P26-07"],
      "presentationQuote": "Intel Xeon B Core 이상",
      "proposalLineId": "L1204",
      "proposalPage": 41,
      "proposalQuote": "CPU: Intel Xeon 8 Core 이상, 메모리 32GB 이상",
      "proposalSaid": "8 Core",
      "note": null
    }
  ]
}
```

**Response** `200` (준비 전)

```json
{
  "status": "NOT_READY",
  "reason": "TEXT_NOT_READY",
  "checkId": null,
  "presentationDocumentId": 18,
  "proposalDocumentId": 16,
  "errorCode": null,
  "finishedAt": null,
  "counts": {},
  "items": []
}
```

| 필드 | 설명 |
|---|---|
| `status` | `NOT_READY`, `PENDING`(대기), `RUNNING`(진행), `SUCCEEDED`(완료), `FAILED`(실패) |
| `reason` | `NOT_READY`일 때: `NO_PRESENTATION`, `NO_PROPOSAL`, `TEXT_NOT_READY`(OCR 전), `NO_TEXT`(본문 없음) |
| `checkId`, `presentationDocumentId`, `proposalDocumentId` | 현재 짝 |
| `errorCode` | `FAILED`일 때: LLM 오류 코드, `DOCUMENT_REPLACED`, `DOCUMENT_TEXT_CHANGED`, `PROPOSAL_TOO_LONG`, `CHECK_FAILED` 등 |
| `finishedAt` | 끝난 시각 |
| `counts` | 상태별 항목 수. 아래 합치기 뒤 기준입니다. |
| `items[].code` | `F01`…(수치 사실), `N01`…(이름 사실) |
| `items[].subject` | 비교 대상 |
| `items[].status` | [`ItemStatus`](#항목-상태-itemstatus) |
| `items[].presentationValue`·`presentationPage`·`presentationLineIds`·`presentationQuote` | 발표자료 값·쪽·줄 id·인용 |
| `items[].proposalLineId`·`proposalPage`·`proposalQuote` | 제안서 줄 id·쪽·줄 전체. `NOT_IN_PROPOSAL`이면 `null` |
| `items[].proposalSaid` | 비교한 제안서의 말. `NOT_IN_PROPOSAL`이면 `null` |
| `items[].note` | `unknown_line`, `no_answer`, `said_not_in_line`, `near_line` 또는 `null` |

- **합치기:** 같은 발표자료 쪽·값이 같은 제안서 줄의 같은 말을 가리키는 항목은 하나만 보여 줍니다. 사실과 그 이름 사실이 둘 다 뽑힌 경우이고, 앞의 것(보통 `F…`)을 남깁니다. 저장된 항목은 그대로입니다. 제안서에 없는 항목은 합치지 않습니다.
- **진행 중:** `PENDING`·`RUNNING`이면 다시 불러 상태를 확인합니다.

**Errors**: `401 UNAUTHORIZED`, `403 FORBIDDEN`(프로젝트 구성원 아님). 자료가 없거나 본문이 준비되지 않은 경우는 오류가 아니라 `NOT_READY`와 `reason`으로 알려 줍니다.

## OCR 재판독 (수동 도구)

pp-ocr의 검증 명령입니다. 서비스가 자동으로 부르지 않습니다. 위 API의 완료 응답과 발표자료 원본, 같은 OCR 작업의 페이지 JSON을 받아, 불일치 항목의 발표자료 위치를 다시 읽습니다. 첫 OCR 값과 점검 판정은 바꾸지 않습니다.

```bash
uv run python -m pp_ocr.consistency_recheck \
  --comparison consistency.json --source deck.pdf --page page-*.json --output recheck.json
```

**대상과 위치 찾기**

- **대상:** `MISMATCH`·`UNIT_DIFFERS` 항목 중 수치가 있는 값입니다. 숫자가 없는 값은 3자 이하 영문을 닮은 숫자(B→8, O→0, I·l→1, S→5 등)로 바꿨을 때 제안서 값과 그대로 같아지는 경우만 다룹니다(`candidateReason: digit_lookalike`).
- **위치:** 인용과 값이 한 OCR 영역에 대응해야 합니다.
  - 원래 영역에서 문맥을 못 찾으면 같은 높이의 옆 열이나 바로 위아래 텍스트 영역에서 찾습니다(`originalBbox`에 처음 위치를 남김).
  - 찾지 못하면 `region_not_unique`로 남깁니다.
- **다시 읽기:** 영역 보완 모델(PP-OCRv5 검출·인식)로 그 영역을 읽어 `lines`에 남깁니다.

**원본 캡처 읽기**
- **조건:** 위치가 렌더링보다 작은 해상도로 들어간 그림(화면 캡처) 하나 안에 있을 때만 읽습니다.
- **방법:** 원본 픽셀을 Lanczos로 최대 4배 키운 뒤, VL 모델의 OCR 프롬프트로 한 번 더 읽습니다.
  - 값이 있는 영역 보완 줄이 하나면 그 줄만 자르고, 아니면 위치 전체를 자릅니다.
- **결과:** `nativeRead`에 읽은 글, 원본 좌표, 배율, 발표자료·제안서 값 포함 여부를 남기고, 처리 결과는 `nativeReadStatus`에 남깁니다.
- **끄는 법:** `--no-native-read`를 주면 원본 캡처 읽기를 하지 않습니다.

**출력 (`recheck.json`)**

| 필드 | 설명 |
|---|---|
| `checkId`, `presentationDocumentId`, `documentVersion`, `ocrJobId` | 입력 점검과 OCR 작업 |
| `seconds`, `pages[]` | 전체·쪽별 시간. 쪽별로 읽은 영역 수 `regions`, 원본 캡처 읽기 수 `nativeReads` |
| `items[]` | 입력 항목의 근거 필드 + `reviewStatus`, `bbox`, `lines`, `candidateReason`, `originalBbox`, `nativeReadStatus`, `nativeRead` |
| `items[].reviewStatus` | `needs_review`(다시 읽은 줄 있음), `no_text`, `region_not_unique`, `page_result_missing`, `page_image_changed`, 모델 오류 코드 |
| `items[].nativeReadStatus` | `read`, `no_enlarged_image`(원본 캡처 아님), 모델 오류 코드 |

**검증 결과 (AWS L4, 2026-12-08)**

- **34건 비교:** 정상값 대조군 28, 위치 오류 4, 이전 오독 2로 구성했습니다.
  - 근거를 찾은 건수는 처음 24/34에서 옆 열·위아래 보완 후 27/34가 됐습니다.
  - 원본 캡처 읽기를 더하면 정상값 대조군 근거가 25/28이고, 위치 오류 4건을 모두 찾았습니다.
  - 대조군에서 재판독이 제안서 값을 지지한 경우는 0건이었고, 34건 재판독은 44초가 걸렸습니다.
- **복구된 오독:** 640px 캡처의 `B Core`는 `Xeon 8 Core`로 읽혔습니다. `2592 x 1944`, `6개월`·`1년`도 원본 캡처 읽기로 복구됐습니다.
- **한계:** 표 칸은 값이 있는 줄을 못 찾아 표 전체를 읽습니다. 그러면 두 값이 함께 나와 판단할 수 없습니다. 영문 날짜(KMAC)는 복구하지 못했습니다.

## 설정

- **워커:** `pp.live.enabled=true`이고 `pp.consistency.worker-enabled`(기본 `true`)일 때 돕니다. 주기는 `pp.consistency.poll-interval`(기본 2s)입니다.
- **지목 호출:** 시간 한도는 `PP_LLM_CONSISTENCY_TIMEOUT`(기본 180s)입니다. 제안서 줄 번호 본문이 15만 자를 넘으면 `PROPOSAL_TOO_LONG`입니다(후보 줄 방식은 아직 없음).
- **DB:** 운영 DB에는 Core 배포 전에 `db/proposal-checks.sql`을 적용합니다.
- **비용(사전 시험):** 제안서 58쪽(입력 약 24k 토큰)과 사실 29개로 잰 값입니다. 한 짝 처음 실행에 지목 약 $0.034·12초, 이름 사실 약 $0.003이 들었습니다.
