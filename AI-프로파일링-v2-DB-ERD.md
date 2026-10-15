# AI 프로파일링 v2 — DB 표 구조 (ERD)

| | |
|---|---|
| 무엇 | AI 프로파일링 서버가 쓰는 PostgreSQL 표 7개의 구조와, 각 표가 왜 있고 무엇을 담는지 |
| 기준 | 마이그레이션 **`0008`** (상품 · 카테고리 표의 키 = Backend 번호) |
| 처음이면 | §1 한눈에 → §2 · §3 에서 궁금한 표 → §8 자주 묻는 것 |
| 함께 보기 | [AI 프로파일링](AI-프로파일링) · [통합 안내](AI-프로파일링-v2-통합-안내-2026-10-15) |

> 구현 세부(함수 · 잠금 · 시험 · 변경 이력)는 AI 팀 정본 문서에 있다. 이 페이지는 읽는 사람 기준의 요약판이다.

---

## 1. 한눈에

프로파일링이 하는 일은 하나다.

> Backend 가 받는 사람의 **비선호 카테고리 · 취향 문장 · 리뷰**를 보내면(7.6), 카탈로그에서 **상품 30개**를 골라 돌려준다(7.7).

이 일을 하려고 표가 일곱 개 있다.

| 표 | 한 행은 | 담는 것 |
|---|---|---|
| `ai_profile.recipient_profiles` | 받는 사람 1명 (최신만) | 태그 · 추천 30개 · 취향 문장 정리본 · 비선호 사본 · 소분류별 별점 |
| `ai_profile.recipient_reviews` | (받는 사람, 상품) 1건 | 리뷰 최대 10개의 별점 · 지문 · 정리본 |
| `ai_profile.profile_runs` | 요청 1건 | 처리 상태 · 보낸 콜백 본문 · 오류 · 태그 상태 · LLM 비용 |
| `ai_catalog.catalog_versions` | 카탈로그 적재 1회 | 어느 판을 언제 넣었나 (활성은 늘 1개) |
| `ai_catalog.categories` | 카테고리 1개 | 대분류 10 · 소분류 57 |
| `ai_catalog.products` | 상품 1개 | 상품 4,231개 |
| `public.alembic_version` | 1행뿐 | 적용된 마이그레이션 번호 |

![AI DB ERD](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/01-erd.png)

**그림 읽는 법**

- **실선은 DB 가 강제하는 연결(FK)** 이다. 셋뿐이다 — 상품 → 카테고리, 소분류 → 대분류, 리뷰 → 프로필.
- **점선은 DB 가 강제하지 않는 약속**이다. 왜 그런지는 §4.
- `ai_profile` · `ai_catalog` 는 스키마다. 한 DB 안에서 "프로파일링 것"과 "카탈로그 것"을 폴더처럼 나눈다.

---

## 2. 프로파일링 표 (`ai_profile`)

먼저 헷갈리기 쉬운 두 표의 차이.

| | `profile_runs` | `recipient_profiles` |
|---|---|---|
| 질문 | 요청 한 건을 어디까지 처리했나 | 이 사람에 대해 지금 무엇을 아나 |
| 같은 사람에게 요청이 세 번 오면 | **세 행** (기록) | **한 행** (최신이 덮음) |

### 2.1 `recipient_profiles` — 받는 사람의 최신 프로필

**왜 있나** — Backend 에는 상품 번호 30개만 보낸다. 분석에서 나온 태그는 AI 가 갖고 있다가 챗봇이 읽는다. 그 저장소가 이 표다.

| 열 | 타입 | 뜻 |
|---|---|---|
| `recipient_user_id` | bigint, **PK** | 받는 사람 번호 (Backend 사용자 번호 그대로) |
| `source_version` | bigint | 이 행을 만든 요청 번호. **낮은 번호가 늦게 와도 덮지 않는다** |
| `preferred_tags` | jsonb | 선호 태그 목록 (아래 예) |
| `disliked_categories` | jsonb | 요청에서 받은 비선호 카테고리 사본 `[{category_id, category_name}]` |
| `category_scores` | jsonb | 소분류별 별점 누적 `[{category_id, n, score_sum}]` (아래) |
| `gift_preference_hash` | char(64) | 취향 문장 원문의 지문 — 바뀌었는지만 판정 |
| `gift_preference_clean` | text | 취향 문장 **정리본** (§2.4) |
| `guard_version` | varchar(16) | 정리 규칙 판 (지금 `g4`) |
| `tag_status` | varchar(40) | 태그 단계 결과 (아래) |
| `prompt_version` · `validator_version` | varchar | 태그를 뽑은 프롬프트 · 모델 · 검증기 판 |
| `recommended_product_ids` | jsonb | 추천 상품 번호 **최대 30개, 순서 = 순위** (Backend 에 보낸 것과 같다) |
| `catalog_version_id` | uuid | 30개를 고른 카탈로그 판 |
| `created_at` · `updated_at` | timestamptz | |

**선호 태그 한 개**

```json
{"axis": "브랜드", "tag": "조말론런던", "source": "preference", "ref": "pref"}
```

- `axis` — 태그 종류. v2 는 카테고리 · IP · 브랜드 세 가지.
- `source` · `ref` — 근거가 취향 문장인지(`preference` · `pref`) 몇 번째 리뷰인지(`review_text` · `r1`, `r2` …).

**소분류별 별점 누적** — 점수 = 별점 − 3 (5점 +2 … 1점 −2). 읽을 때 **편향 = 점수 합 ÷ (리뷰 수 + 2)** 를 계산해 그 소분류 상품의 순위를 올리거나 내린다. 요청마다 그때 받은 리뷰로 새로 계산해 덮는다.

**`tag_status` — 태그가 비었을 때 이유**

| 값 | 뜻 |
|---|---|
| `ok` | 태그를 뽑았다 |
| `empty` | 뽑았지만 검증기가 전부 버렸다 |
| `bad_json` · `no_tags_list` | LLM 답이 형식에 안 맞았다 |
| `fail:<종류>` | LLM 호출 실패 (`timeout` · `http_429` …) — 그래도 30개는 보낸다 |
| `skip_no_signal` | 정리 뒤 취향 문장도, 4~5점 리뷰도 없어 LLM 을 안 불렀다 |
| `off` | 태그 추출기가 꺼져 있다 |
| `skip` | 취향 문장 · 리뷰가 둘 다 없다 |

### 2.2 `profile_runs` — 요청 한 건의 처리 기록

**왜 있나** — 재시작해도 못 보낸 결과를 다시 보내고, 같은 요청이 두 번 와도 다시 분석하지 않기 위해서다. **작업 큐는 아니다** (앱은 이 표를 폴링하지 않는다).

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | uuid, **PK** | 실행 ID |
| `recipient_user_id` · `source_version` | bigint | 받는 사람 · 요청 번호. **둘을 합쳐 유일** |
| `input_hash` | text | 요청 본문의 지문 — 같은 번호에 다른 본문이 왔는지 판정 |
| `status` | text | 처리 상태 5가지 (아래 그림) |
| `attempt` | int | 분석 시도 횟수 |
| `callback_payload` · `callback_hash` | jsonb · text | Backend 에 보낸(보낼) 콜백 본문과 지문. **재전송은 이 본문 그대로** |
| `callback_attempts` | int | 콜백을 실제로 보낸 횟수 |
| `error` | jsonb | `{code, reason}` — 실패 · 못 보냄 · 폐기일 때 |
| `catalog_version_id` | uuid | 이 실행이 쓴 카탈로그 판 |
| `tag_status` · `prompt_version` · `validator_version` | varchar | 이 실행의 태그 결과 · 판 |
| `llm_cost_usd` | numeric | 외부 LLM 실제 청구액 (안 불렀으면 비어 있음) |
| `created_at` · `updated_at` | timestamptz | `updated_at` 이 300초 넘게 그대로인 처리 중 행은 "끊긴 실행"으로 본다 |

![실행 상태](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/02-run-status.png)

| 상태 | 언제 |
|---|---|
| `RUNNING` | 분석을 시작했다 |
| `RESULT_READY` | 30개를 정해 저장했다 (**콜백을 보내기 전에** 먼저 저장). 콜백이 5xx · 연결 실패면 이 상태로 남는다 |
| `DELIVERED` | 콜백이 200 |
| `SUPERSEDED` | 콜백이 409 이거나, 같은 사람의 더 새 번호가 반영돼 이 번호는 필요 없어졌다 |
| `FAILED` | 카탈로그 없음 · 처리 오류 · 저장 실패 · 콜백 4xx · 끊긴 실행 |

**같은 요청이 다시 오면** (Backend 는 콜백을 못 받으면 같은 번호로 다시 보낸다)

| 기록 | 처리 |
|---|---|
| 없음 · 본문이 다름 · `FAILED` · 끊긴 실행 | 새로 분석 |
| `RUNNING` (300초 이내) | 건너뜀 — 지금 돌고 있다 |
| `RESULT_READY` · `DELIVERED` · `SUPERSEDED` | 저장된 본문을 **그대로 재전송** (다시 분석하지 않음) |

서버가 여러 대여도 (받는 사람, 번호) 단위로 DB 잠금을 걸어 한 번만 처리한다.

### 2.3 `recipient_reviews` — 리뷰 최대 10개

**왜 있나** — 프로필 한 행에 리뷰 10개를 담을 수 없어 따로 뺐다.

| 열 | 타입 | 뜻 |
|---|---|---|
| `recipient_user_id` | bigint, **PK** · **FK** | 프로필의 자식. 프로필을 지우면 함께 지워진다 |
| `product_id` | bigint, **PK** | 리뷰한 상품 (Backend 상품 번호). 상품당 한 행 |
| `rating` | smallint | 별점 1~5 |
| `review_hash` | char(64) | 리뷰 원문의 지문 |
| `position` | smallint | 요청의 리뷰 순서 0~9 (0 = 최신) |
| `review_text_clean` | text | 리뷰 글 **정리본** (§2.4) |
| `created_at` · `updated_at` | timestamptz | |

- 요청마다 **통째로 교체**한다 — 이번에 안 온 리뷰는 지운다.
- 프로필과 리뷰는 **한 번에** 저장된다 (한쪽만 저장되는 일이 없다).

### 2.4 정리본 — 무엇이 남고 무엇이 가려지나

**원문은 저장하지 않는다.** 정리본은 LLM 에 실제로 들어간 글과 같다.

| 원문에 있던 것 | 정리본 |
|---|---|
| 전화번호 · 이메일 · 링크 · 긴 번호(주민 · 카드 · 계좌 꼴) | `[연락처]` · `[이메일]` · `[링크]` · `[번호]` 로 가림 |
| 욕설 | 그 말만 `[가림]` |
| 의미 없는 글 (`ㅋㅋㅋㅋ` 등) · 지시문 꼴(인젝션 의심) | 정리본을 비움 (별점 · 상품은 남음) |
| 그 밖 | 공백 · 반복 글자만 정리 (`좋아요!!!!!` → `좋아요!!!`) |

알려진 한계: **주소 · 실명은 가리지 않는다.** 반대로 상품 바코드 같은 긴 숫자가 `[번호]` 로 가려지는 경우가 있다.

---

## 3. 카탈로그 표 (`ai_catalog`)

**왜 있나** — 추천 30개를 고르는 재료다. **앱은 읽기만 하고**, 적재는 도구가 한다.

**번호 = Backend 상품 시드 번호.** 카테고리는 1~67(대분류 1~10, 소분류 11~67), 상품은 1~4231 이다. Backend 와 주고받는 번호(비선호 · 리뷰 상품 · 추천 30개)는 모두 이 번호이고, 이 번호가 곧 표의 키다.

| 대분류 번호 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 이름 | 뷰티 | 패션 | 카페·디저트 | 식품 | 생활 | 디지털·가전 | 취미·여가 | 유아·키즈 | 반려동물 | 상품권 |

**넣는 방법** — Backend 번호로 미리 합친 카탈로그 파일 하나를 적재 도구로 넣는다 (서버에서는 비공개 S3 에서 읽는다). 앱은 1초마다 "활성 판이 바뀌었나"만 확인하고, 바뀌면 **재시작 없이** 새 상품을 읽는다.

### 3.1 `catalog_versions` — 적재 이력

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | uuid, **PK** | 판 ID — 실행 기록 · 프로필의 `catalog_version_id` 가 이 값 |
| `package_id` | text | 적재한 묶음 이름. 상품을 이 이름으로 묶는다 |
| `taxonomy_version` | text | 분류 체계 판 |
| `product_count` · `category_count` | int | 선언된 개수 |
| `source_sha256` | jsonb | 원본 파일 지문 |
| `is_active` | boolean | **활성은 늘 1개** |
| `loaded_at` | timestamptz | 적재 시각 |

### 3.2 `categories` — 대분류 10 · 소분류 57

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | bigint, **PK** | Backend 카테고리 번호 (예 `13` 향수). 비선호 `categoryId` 가 이 값 |
| `parent_id` | bigint, **FK** | 상위 대분류 번호 — 소분류만 있다 (예 13 향수 → 1 뷰티) |
| `name` | text | 이름 |
| `level` | smallint | 1 대분류 · 2 소분류 |
| `product_count` | int | 상품 수 |
| `taxonomy_version` · `updated_at` | | |

비선호는 **대분류**로 온다. 대분류 하나를 고르면 그 아래 소분류 상품이 전부 추천에서 빠진다.

### 3.3 `products` — 상품 4,231개

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | bigint, **PK** | Backend 상품 번호 — 추천 30개로 이 번호를 보낸다 |
| `category_id` | bigint, **FK** | 소분류 번호 |
| `name` · `brand` · `description` | text | 이름 · 브랜드 · 설명 |
| `product_kind` | text | 상품 종류 (예 공용향수) — 태그 추출 프롬프트에 쓴다 |
| `product_type` | text | `Shipping` 배송 · `Voucher` 교환권 · `Pickup` 매장 수령 |
| `unit_price` · `list_price` · `currency` | | 가격 |
| `availability` | text | `available` · `unavailable` · `unknown`. **추천에서 빼는 것은 `unavailable` 뿐** |
| `view_count` | int | 조회수 — 인기 점수의 재료 |
| `attributes` | jsonb | 상품 속성 |
| `source_product_id` 외 `source_*` · `image_asset_id` | text | 원본 추적용 (키 아님, Backend 와 주고받지 않음) |
| `package_id` · `updated_at` | | |

---

## 4. 표끼리의 관계

**DB 가 강제하는 연결(FK)은 셋뿐이다.**

| 연결 | 뜻 |
|---|---|
| 상품 `category_id` → 카테고리 `id` | 없는 카테고리의 상품은 넣을 수 없다 |
| 카테고리 `parent_id` → 카테고리 `id` | 없는 대분류 밑에 소분류를 달 수 없다 |
| 리뷰 → 프로필 | 프로필 없는 리뷰는 넣을 수 없다. 프로필을 지우면 리뷰도 지워진다 |

**나머지는 일부러 연결을 강제하지 않는다.**

| 연결 | 이유 |
|---|---|
| 실행 기록 · 프로필 → 카탈로그 판 | 기록이다. 옛 카탈로그를 지워도 기록은 남아야 한다 |
| 실행 기록 ↔ 프로필 (받는 사람 번호) | 실패한 실행은 프로필이 없을 수 있다 |
| 추천 30개 → 상품 | 목록(jsonb) 안이라 걸 수 없다. 이미 보낸 번호의 기록이다 |
| 리뷰 상품 → 상품 | 카탈로그에 없는 상품의 리뷰도 행으로는 남긴다 (점수 계산에서는 빠짐) |
| 각 번호 → Backend | 다른 DB(MySQL)라 DB 끼리는 연결할 수 없다 |

---

## 5. 키 · 제약 요약

| 표 | 키 | DB 가 막는 것 |
|---|---|---|
| `recipient_profiles` | 받는 사람 번호 | 추천이 30개 넘음 |
| `recipient_reviews` | (받는 사람, 상품) | 별점 1~5 밖 · 순서 0~9 밖 |
| `profile_runs` | 실행 ID · (받는 사람, 번호) 유일 | 상태 5가지 밖 · **결과 상태인데 콜백 본문이 없음** |
| `catalog_versions` | 판 ID | 활성 판이 2개 |
| `categories` | Backend 번호 | 대분류에 부모가 있음 · 소분류에 부모가 없음 |
| `products` | Backend 번호 | 가격 음수 · 정해진 값 밖의 배송 유형 · 재고 상태 |

목적은 **"코드가 실수해도 DB 가 막는다"** 이다.

## 6. 계정과 권한

| 계정 | 누가 | 할 수 있는 것 |
|---|---|---|
| 소유자 | 마이그레이션 · 카탈로그 적재 | 전부 |
| **`ai_app`** | 앱 | 프로파일링 표 읽기 · 쓰기, **카탈로그는 읽기만**. 표를 만들거나 지우지 못함 |

- 앱 계정 비밀번호는 코드에 없다. 마이그레이션 때 환경변수로 넣는다.
- 서버에서는 앱이 관리자(슈퍼유저) 계정으로 붙으면 뜨지 않는다.

## 7. 요청 한 건이 DB 에 남기는 것

![코드와 표](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/03-code-tables.png)

1. 요청 접수 — 활성 카탈로그가 있는지 확인 (없으면 503)
2. 실행 기록에 `RUNNING`
3. 분석 — 별점 편향 · LLM 태그 · 30개 고르기
4. 실행 기록에 `RESULT_READY` + 콜백 본문 (**보내기 전에 먼저 저장**)
5. 프로필 1행 + 리뷰 최대 10행을 한 번에 저장
6. 콜백 → 결과에 따라 `DELIVERED` · `SUPERSEDED` · `FAILED`, 못 보내면 `RESULT_READY` 로 남음

## 8. 자주 묻는 것

**받는 사람 번호 · 상품 번호는 AI 가 만드나?** — 아니다. 전부 Backend 번호다. 그래야 Backend 가 알아듣는다.

**요청 번호(`sourceVersion`)는 누가 올리나?** — Backend 다. 같은 번호가 다시 오면 재전송, 새 번호면 새로 분석한다.

**콜백 본문은 왜 DB 에 저장하나?** — 못 보냈을 때 **같은 본문**을 다시 보내려고. 다시 분석하면 카탈로그가 바뀌어 다른 30개가 나올 수 있다.

**원문을 저장하지 않는데 챗봇은 무엇을 읽나?** — 정리본이다. 뜻은 그대로이고 연락처 · 번호 · 욕설만 가려져 있다. 원문은 Backend 에 있다.

**태그가 비어 있으면 실패인가?** — `tag_status` 를 본다(§2.1). 태그가 없어도 30개는 별점과 인기로 골라 보낸다.

**`availability = unknown` 은 품절인가?** — 아니다. "재고 정보 없음"이다. 추천에서 빼는 것은 `unavailable` 뿐이다.

**리뷰한 상품은 왜 추천에 안 나오나?** — 이미 받은 선물이라서다. 그 상품의 별점과 태그는 취향 신호로 쓴다.

**카탈로그를 새로 넣으면 앱을 재시작해야 하나?** — 아니다. 1초 안에 새 판을 읽는다.

**표를 바꾸고 싶으면?** — 새 마이그레이션을 만든다(다음 번호 `0009`). 코드가 기대하는 판 번호도 같은 커밋에서 올린다. 배포 중에는 옛 코드도 새 표에서 돌아야 하므로 **열 추가 → 코드 → 삭제는 다음 판** 순서로 쓴다.

## 9. 아직 없는 것

| 무엇 | 메모 |
|---|---|
| 챗봇이 프로필을 읽는 조회 API | DB 는 준비됨. API 는 다음 작업 |
| 탈퇴 · 동의 철회 때 삭제 | 팀 논의 중 |
| 리뷰별 태그 결과 재사용 | 같은 리뷰면 LLM 을 다시 부르지 않게 — 후보 |
| 실행 기록 보관 기간 | 기록이 많이 쌓이면 — 후보 |
| 임베딩(벡터) 표 | 지금 상품 벡터는 검색기의 파일을 쓴다 |
