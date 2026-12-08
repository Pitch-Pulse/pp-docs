# 경쟁사 자료 비교 (리허설 전, 제안서 기준)

리허설 전에 프로젝트의 **경쟁사 자료**에 적힌 항목(실적 수치, 인증 등)을 우리 **제안서**와 자동으로 비교해 항목마다 유리·불리를 보여 줍니다. 총점에는 넣지 않는 준비용 정보입니다. 논의와 결정은 [pp-docs#36](https://github.com/Pitch-Pulse/pp-docs/issues/36), [Core #280](https://github.com/Pitch-Pulse/pp-core/issues/280)에 있습니다.

관련 코드: pp-core `domain/competitor` (`CompetitorProposalService`, `CompetitorProposalWorker`, `CompetitorComparison`, `CompetitorClaims`, `CompetitorController`), 수치 읽기 `domain/qna/service/Quantities`. Core 쪽 문서는 `domain/competitor/competitor-api.md`입니다.

> **실시간 Q&A와 기준이 다릅니다.** 실시간 Q&A의 경쟁사 질문과 리포트 7절은 지금처럼 **발표자료** 기준입니다([live-artifacts.md](../internal/live-artifacts.md)). 이 비교는 **제안서** 기준이라 둘이 다르게 말할 수 있습니다. 예를 들어 제안서에 있는 인증이 발표자료에서 빠지면 이 비교는 "동일", Q&A는 "귀사는요?"라고 묻습니다. 오류가 아니라 발표에서 빠진 강점이라는 신호이므로, 화면에 "제안서 기준"을 적습니다.

## 1. 언제, 무엇을 비교하나

| 항목 | 내용 |
|---|---|
| 시점 | 제안서나 경쟁사 자료가 본문을 얻으면(OCR 결과 반영 또는 글 직접 입력) 자동으로 대기열에 들어갑니다. 따로 시작하는 API는 없습니다. |
| 대상 | 현재 제안서(최신 `ACTIVE`) 1개 × 현재 경쟁사 자료(최신 `ACTIVE` 5건)를 자료마다 따로 비교합니다. |
| 다시 비교 | 짝은 (제안서 문서·본문 해시, 경쟁사 문서·본문 해시)입니다. 같은 짝은 한 번만 비교합니다. 어느 한쪽이 새 버전으로 바뀌거나 본문이 달라지면 새 짝으로 비교합니다. 이전 짝의 결과는 남아 있지만 조회에는 현재 짝만 나옵니다. |
| 기능 전 자료 | 이 기능 전에 올린 자료는 조회 API가 처음 불릴 때 대기열에 들어갑니다. |
| 실패 | 실패한 짝은 자동으로 다시 돌지 않습니다. 자료가 바뀌면 새 짝으로 비교합니다. |

경쟁사 파일도 OCR 대상입니다([documents.md](documents.md)). 글로 직접 입력한 경쟁사 자료는 그 본문을 씁니다.

## 2. AI와 코드의 역할

미리 정한 파트만 골라 비교하지 않습니다. 경쟁사 자료와 제안서를 **통째로** 줄 번호를 붙여 AI에 줍니다. AI는 비교할 항목을 뽑고 제안서에서 같은 대상의 줄을 가리키기만 합니다. 줄 확인, 수치 읽기, 판정은 코드가 합니다.

| 단계 | 하는 쪽 | 하는 일 | 코드가 확인하는 것 |
|---|---|---|---|
| ① 경쟁사 항목 뽑기 | AI (`competitor_claims`) | 경쟁사 자료 전체에서 회사별로 항목·값·단위·방향·근거 줄 번호를 뽑습니다(회사당 최대 20개). 본문별로 저장해 같은 본문이면 다시 부르지 않습니다(Q&A와 공유). | 줄 번호가 실제로 있는지, 근거 줄이 3개 이하이고 한 쪽 안에 있는지, 값과 회사 이름이 그 줄에 글자 그대로 있는지. 어긋나면 그 항목을 버립니다. 같은 회사·항목·값은 한 번만 씁니다. |
| ② 제안서 줄 지목 | AI (`competitor_proposal_match`, 짝마다 1회) | 제안서 전문과 ①의 항목 목록(방향이 "순서 없음"인 항목 제외)을 받아, 항목마다 같은 대상이 적힌 제안서 줄 번호와 그 줄의 표현을 돌려줍니다. 판단과 비교는 하지 않도록 지시합니다. | 그 줄이 실제로 있는지, AI가 말한 표현이 그 줄에 실제로 있는지. 아니면 제안서에 없는 것으로 봅니다. |
| ③ 수치 읽기 | 코드 (`Quantities`) | 양쪽 값에서 수와 단위를 읽고 한 척도로 바꿉니다. | §3 |
| ④ 판정 | 코드 | 항목 방향과 두 값으로 판정 6종 중 하나를 정합니다. | §3 |

항목의 방향은 ①에서 AI가 정합니다: 낮을수록 좋음(기간·비용·오류율), 높을수록 좋음(실적·인원·정확도), 보유 여부(인증·수상·특허 보유·기능 지원), 순서 없음(소재지·이름).

②의 프롬프트는 제안서 전문을 앞에 두어, 같은 제안서면 모델 쪽 프롬프트 캐시가 적용됩니다. 질문 문장은 만들지 않습니다.

**AI가 결과를 좌우하는 곳.** 계산은 코드가 하지만 무엇과 무엇을 비교할지는 AI가 정하므로, 다음은 AI가 틀리면 결과도 틀립니다.

- **항목과 방향:** 같은 본문이어도 실행마다 달라질 수 있습니다. 운영 시험에서 "분석 기간"이 한 번은 비교되고 한 번은 순서 없음으로 뽑혀 관계없음이 되었습니다.
- **같은 대상인지:** "사업 기간"과 "구축 기간"처럼 대상을 바꾸는 앞말, 전체와 일부, 합계와 구성은 다른 대상이라고 지시하지만, 코드는 줄과 표현이 실제로 있는지만 확인할 뿐 정말 같은 대상인지는 확인하지 못합니다.
- **보유 항목:** AI가 가리킨 줄에 그 표현이 있으면 바로 "동일"입니다. 코드가 항목 이름까지 맞춰 보지는 않습니다.

**AI가 바꿀 수 없는 것.** 원문 줄에 없는 값이나 표현은 버리므로 값을 지어낼 수 없습니다. 수의 크기 비교와 유리·불리 판단은 코드가 합니다. 종류가 다른 수는 비교하지 않습니다.

## 3. 판정 규칙

| 항목 방향 | 제안서 줄을 찾았을 때 | 못 찾았을 때 |
|---|---|---|
| 보유 여부 | `EQUAL` | `MISSING` |
| 낮을수록 / 높을수록 좋음 | 수 비교 → `STRONGER` / `WEAKER` / `EQUAL`. 비교할 수가 없으면 `NOT_COMPARED` | `NO_VALUE` |
| 순서 없음 | ②에 보내지 않고 `NOT_COMPARED` | `NOT_COMPARED` |

| `verdict` | `label` | 뜻 |
|---|---|---|
| `WEAKER` | 불리 | 수치가 우리에게 불리 |
| `STRONGER` | 유리 | 수치가 우리에게 유리 |
| `EQUAL` | 동일 | 수치가 같거나, 보유 항목이 제안서에도 있음 |
| `MISSING` | 불리(제안서에 없음) | 경쟁사가 보유한 것(인증·수상 등)이 제안서에 없음 |
| `NO_VALUE` | 제안서에 값 없음 | 수치 항목인데 제안서에 같은 대상이 없음 |
| `NOT_COMPARED` | 관계없음 | 순서 없는 항목, 또는 단위가 달라 비교하지 않음(`ours`는 있을 수 있음) |

`label`은 제안서 기준 문구입니다. 리포트 7절의 같은 판정 문구("불리(우리 자료에 없음)", "우리 값 없음")는 바꾸지 않았습니다.

수치 읽기(제안서↔발표자료 불일치 점검과 같은 `Quantities`, [Core #288](https://github.com/Pitch-Pulse/pp-core/pull/288)):

- 아는 단위는 수 바로 뒤에서만 읽고, 그 뒤의 말은 무시합니다. "10년간" → 10년, "36개월에" → 36개월, "150종 이상" → 150종.
- 시간(ms·초·분·시간)은 초로, 기간(일·주·개월·년)은 일로 바꿉니다. 1개월 = 30일, 1년 = 12개월이라 "3년"과 "36개월"은 같습니다. "2024년"처럼 1900 이상의 년, "월", 월 바로 뒤의 "일"은 날짜로 읽습니다.
- 같은 종류일 때만 비교합니다: 같은 단위, 같은 종류로 환산되는 시간·기간·%, 둘 다 세는 단위(건·편·개·종·회·곳·개소·가지·번), 한쪽이 단위 없는 수. 날짜나 종류가 다른 수는 비교하지 않습니다(`NOT_COMPARED`).
- 제안서 줄에 수가 여럿이면 같은 단위(또는 같은 종류의 시간·기간·%) → 다른 세는 단위 → 단위 없는 수 순서로 고릅니다. 예: 경쟁사 200종, 제안서 "합계 72개 150종" → 150종과 비교([Core #292](https://github.com/Pitch-Pulse/pp-core/pull/292)).
- 같은지는 상대 오차 1e-9 안이면 같다고 봅니다.
- 제안서 값에 단위가 안 적혀 있으면 화면용 `ours.value`에 경쟁사 단위를 붙입니다.

## 4. 비교 결과 조회 `구현`

`GET /api/v1/projects/{projectId}/competitor-comparison`

- 권한: 프로젝트 멤버(읽기). 로그인 없으면 `401`, 멤버가 아니면 `403`.
- 비교가 안 된 현재 짝이 있으면 이 호출이 대기열에 넣습니다. 진행 중이면 몇 초 뒤 다시 조회합니다.

응답 `200`:

```json
{
  "proposalDocumentId": 16,
  "reason": null,
  "materials": [
    {
      "competitorDocumentId": 21,
      "status": "SUCCEEDED",
      "reason": null,
      "errorCode": null,
      "finishedAt": "2026-12-09T01:02:03Z",
      "companies": [
        {
          "company": "A회사",
          "counts": { "WEAKER": 1, "STRONGER": 0, "EQUAL": 0, "MISSING": 1, "NO_VALUE": 0, "NOT_COMPARED": 1 },
          "items": [
            {
              "code": "C01",
              "item": "개발기간",
              "verdict": "WEAKER",
              "label": "불리",
              "theirs": { "value": "36개월", "page": 1, "quote": "A회사 개발기간 36개월" },
              "ours": { "value": "45개월", "page": 1, "lineId": "P1-01", "quote": "사업 기간: 계약 후 45개월" }
            },
            {
              "code": "C02",
              "item": "ISO 27001 인증",
              "verdict": "MISSING",
              "label": "불리(제안서에 없음)",
              "theirs": { "value": "취득", "page": 1, "quote": "A회사 ISO 27001 인증 취득" },
              "ours": null
            },
            {
              "code": "C03",
              "item": "본사",
              "verdict": "NOT_COMPARED",
              "label": "관계없음",
              "theirs": { "value": "서울", "page": 1, "quote": "A회사 본사 서울" },
              "ours": null
            }
          ]
        }
      ]
    }
  ]
}
```

비교할 자료가 없을 때:

```json
{ "proposalDocumentId": 16, "reason": "NO_COMPETITOR", "materials": [] }
```

| 필드 | 설명 |
|---|---|
| `proposalDocumentId` | 현재 제안서. 없으면 `null` |
| `reason` | 목록 전체를 볼 수 없을 때만: `NO_PROPOSAL`(제안서 없음), `NO_COMPETITOR`(경쟁사 자료 없음). 이때 `materials`는 `[]` |
| `materials[]` | 현재 경쟁사 자료(최신 5건을 올린 순서로) |
| `materials[].status` | `NOT_READY`(아래 `reason`), `PENDING`(대기), `RUNNING`(진행), `SUCCEEDED`(완료), `FAILED`(실패, `errorCode`) |
| `materials[].reason` | `NOT_READY`일 때: `TEXT_NOT_READY`(제안서나 경쟁사 자료의 OCR 전), `NO_TEXT`(본문 없음) |
| `materials[].errorCode` | `FAILED`일 때: LLM 오류 코드(`timeout` 등), 경쟁사 항목 오류(`not_extracted`, `no_text` 등), `DOCUMENT_REPLACED`(비교 전 자료 교체), `DOCUMENT_TEXT_CHANGED`(비교 전 본문 변경), `PROPOSAL_TOO_LONG`(제안서 줄 번호 본문 15만 자 초과), `COMPARISON_FAILED`(그 밖의 실패) |
| `materials[].finishedAt` | 끝난 시각. 끝나기 전에는 `null` |
| `companies[]` | 경쟁사 자료에 적힌 회사별. 완료 전이나 실패 시 `[]` |
| `companies[].counts` | 판정별 항목 수. 여섯 판정이 모두 나옵니다(0 포함) |
| `items[].code` | 경쟁사 항목 코드(자료·본문 안에서 `C01`…) |
| `items[].verdict` · `label` | §3 표 |
| `items[].theirs` | 경쟁사 값(`value`), 쪽(`page`), 그 줄의 원문(`quote`) |
| `items[].ours` | 제안서에서 비교한 말(`value`), 쪽(`page`), 줄 번호(`lineId`, `P쪽-번호`), 줄 전체(`quote`). 제안서에 없으면 `null` |

## 5. 저장·운영

- 표: `competitor_proposal_checks`(짝마다 비교 한 건, 네 키로 유일), `competitor_proposal_items`(항목별 판정). 운영 DB는 pp-ops `hosts/macmini/postgres/migrations/010-competitor-proposal-checks.sql`로 배포 때 적용됩니다([ops #106](https://github.com/Pitch-Pulse/pp-ops/pull/106)).
- 실행: `CompetitorProposalWorker`가 한 번에 하나씩 잠그고 15분 임대로 가져갑니다(제안서↔발표자료 불일치 점검 워커와 같은 방식). 모델 호출은 트랜잭션 밖에서 하고, 결과는 가져간 작업만 저장합니다. 하나라도 실패하면 항목을 저장하지 않습니다.
- 설정: `pp.live.enabled=true`이고 `pp.competitor-proposal.worker-enabled`(기본 `true`)일 때 돕니다. 주기 `pp.competitor-proposal.poll-interval`(기본 `2s`), 지목 호출 시간 한도 `PP_LLM_COMPETITOR_PROPOSAL_TIMEOUT`(기본 `180s`).

## 6. 검증

- pp-core 단위: `CompetitorComparisonTest`(제안서 지목·판정), `CompetitorQuantityCasesTest`(회귀 사례 22건, 케이스 v2, 운영 시험 자료에서 나온 사례 포함), `ValueComparisonTest`(수치 읽기).
- pp-core 통합(PostgreSQL 17): `CompetitorProposalIntegrationTest`. 짝마다 한 번 비교, 제안서 교체 시 재비교와 경쟁사 항목 재사용, 호출 실패 시 저장 없음, 교체된 자료는 모델을 부르지 않음.
- 권한: `ApiAuthorizationTest`(401·200·403).
- 운영(12/8): 가상 경쟁사 텍스트 자료로 실행해 약 20초 만에 완료, 7항목 중 6개가 의도대로 나왔습니다. 어긋난 1개("최근 10년" ↔ "10년간")는 [Core #288](https://github.com/Pitch-Pulse/pp-core/pull/288), 재확인 중 찾은 표 합계 줄 문제는 [Core #292](https://github.com/Pitch-Pulse/pp-core/pull/292)로 고쳤습니다.

## 7. 한계

- 제안서 줄 번호 본문이 15만 자를 넘으면 비교하지 않습니다(후보 줄만 골라 주는 방식은 아직 없음).
- 단위가 달라 비교하지 못한 항목도 `NOT_COMPARED`(관계없음)로 묶입니다.
- 띄어 쓴 금액("90만 원")은 아직 금액으로 읽지 않습니다.
- 화면 연결은 [Client #126](https://github.com/Pitch-Pulse/pp-client/issues/126)에서 합니다.
