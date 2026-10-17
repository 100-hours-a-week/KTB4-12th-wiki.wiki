# AI 프로파일링 v2 — DB ERD · 테이블 정의서

| | |
|---|---|
| 무엇 | AI 프로파일링 서버가 쓰는 PostgreSQL 표 7개 — 표마다 필드 · 키 · 제약과 **왜 그렇게 만들었는지** |
| 기준 | 마이그레이션 **`0011`** (10-17 확인 — 빈 DB 에 마이그레이션을 돌려 열 · 제약 · 색인을 이 문서와 대조). 🟧 표시는 `0009` · `0010` · `0011` 에서 생긴 것으로, `feature/#11-profiling-v2`(#12 상품 임베딩 · #13 비선호 태그 · #14 상품 축 태그를 합침)에 있고 **develop 에는 아직 머지 전**이다 |
| 형식 | BE [테이블 정의서](Table-Specification)와 같은 순서 — ERD 다이어그램 → 표마다 필드 표 · 필드가 필요한 이유 · 키 설정 이유 · 제약 사항 · 설계 이유 |
| 함께 보기 | [AI 프로파일링](AI-프로파일링) · [통합 안내](AI-프로파일링-v2-통합-안내-2026-10-15) |

**이 문서에 나오는 말**

| 말 | 뜻 |
|---|---|
| 7.6 · 7.7 | API 명세서 번호. 7.6 = BE → AI 분석 요청, 7.7 = AI → BE 결과 콜백(추천 30개) |
| 요청 번호 (`sourceVersion`) | BE 가 받는 사람마다 올리는 번호. 같은 번호 = 같은 요청 |
| 정리본 | 개인정보 · 욕설을 가린 글. 원문 대신 이것만 저장한다 |
| 지문 | 글의 sha256 값. 글은 남기지 않고 "바뀌었는지"만 판정한다 |
| 활성 카탈로그 | 지금 추천에 쓰는 카탈로그 판(늘 1개) |
| 대표 이름 | 같은 것을 가리키는 여러 표기를 하나로 맞춘 이름(예: SONY · 소니플레이스테이션 → 소니) |

---

# 1. ERD 다이어그램

![AI DB ERD (0011)](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/04-erd-0011-ko.png)

**그림 읽는 법**

- 칸마다 **한글 이름 · 실제 열 이름**을 함께 적었다. 코드 · SQL 에서는 실제(영어) 이름을 쓴다.
- **실선은 DB 가 강제하는 연결(FK)** 이다. 셋뿐이다 — 상품 → 카테고리, 소분류 → 대분류, 리뷰 → 프로필.
- **점선은 DB 가 강제하지 않는 약속**이다. 왜 그런지는 [3. 표끼리의 관계](#3-표끼리의-관계).
- `ai_profile` · `ai_catalog` 는 스키마다. 한 DB 안에서 "프로파일링 것"과 "카탈로그 것"을 폴더처럼 나눈다.

**표 목록**

| # | 표 | 한 행은 | 담는 것 |
|---|---|---|---|
| 1 | `ai_profile.recipient_profiles` | 받는 사람 1명(최신만) | 선호 · 🟧비선호 태그 · 추천 30개 · 취향 문장 정리본 · 비선호 카테고리 사본 · 소분류별 별점 |
| 2 | `ai_profile.recipient_reviews` | (받는 사람, 상품) 1건 | 리뷰 최대 10개의 별점 · 지문 · 정리본 |
| 3 | `ai_profile.profile_runs` | 요청 1건 | 처리 상태 · 보낸 콜백 본문 · 오류 · 태그 상태 · LLM 비용 |
| 4 | `ai_catalog.catalog_versions` | 카탈로그 적재 1회 | 어느 판을 언제 넣었나(활성은 늘 1개) · 🟧벡터 판 · 🟧상품 태그 판 |
| 5 | `ai_catalog.categories` | 카테고리 1개 | 대분류 · 소분류 두 단계 |
| 6 | `ai_catalog.products` | 상품 1개 | BE 상품 전체 · 🟧임베딩 벡터 · 🟧축 태그 |
| 7 | `public.alembic_version` | 1행뿐 | 적용된 마이그레이션 번호 |

---

# 2. 테이블 정의서

## 1. recipient_profiles

- 받는 사람 한 명의 **최신** 분석 결과를 담는 표. 같은 사람에게 요청이 여러 번 와도 한 행을 덮어쓴다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 받는 사람 번호 | `recipient_user_id` | BIGINT | N | 없음 | PK |
| 요청 번호 | `source_version` | BIGINT | N | 없음 |  |
| 선호 태그 | `preferred_tags` | JSONB | N | `'[]'` |  |
| 🟧 비선호 태그 | `disliked_tags` | JSONB | N | `'[]'` |  |
| 비선호 카테고리 사본 | `disliked_categories` | JSONB | N | `'[]'` |  |
| 소분류별 별점 누적 | `category_scores` | JSONB | N | `'[]'` |  |
| 취향 문장 지문 | `gift_preference_hash` | CHAR(64) | Y | NULL |  |
| 취향 문장 정리본 | `gift_preference_clean` | TEXT | Y | NULL |  |
| 정리 규칙 판 | `guard_version` | VARCHAR(16) | Y | NULL |  |
| 태그 상태 | `tag_status` | VARCHAR(40) | Y | NULL |  |
| 🟧 프롬프트 판 | `prompt_version` | TEXT | Y | NULL |  |
| 검증기 판 | `validator_version` | VARCHAR(32) | Y | NULL |  |
| 추천 상품 번호 | `recommended_product_ids` | JSONB | N | `'[]'` |  |
| 카탈로그 판 ID | `catalog_version_id` | UUID | Y | NULL |  |
| 생성 일시 | `created_at` | TIMESTAMPTZ | N | `now()` |  |
| 수정 일시 | `updated_at` | TIMESTAMPTZ | N | `now()` |  |

### 각 필드 필요 이유

- `recipient_user_id` : 받는 사람을 식별한다. **BE 사용자 번호 그대로** — AI 가 번호를 만들지 않아야 BE 가 알아듣는다.
- `source_version` : 이 행을 만든 요청 번호. **낮은 번호가 늦게 와도 덮지 않는다**(순서가 뒤집혀 와도 최신이 남는다).
- `preferred_tags` : 선호 태그 `[{axis, tag, source, ref}]`. 추천 30개를 고를 때 쓴 태그 그대로이고, 챗봇이 읽는다.
  - `axis` — 태그 종류. v2 는 카테고리 · IP · 브랜드 세 가지.
  - `source` · `ref` — 근거가 취향 문장인지(`preference` · `pref`) 몇 번째 리뷰인지(`review_text` · `r1`, `r2` …).
  - 예: `{"axis": "브랜드", "tag": "조말론런던", "source": "preference", "ref": "pref"}`
- 🟧 `disliked_tags` : 글에서 **분명히 싫다고 한 것**("소니 상품 싫어", "산리오 질렸어"). 모양은 선호 태그와 같다. 이 태그에 걸리는 상품은 30개를 고르기 **전에** 뺀다. BE 화면에서 고른 비선호 대분류를 다시 말한 것은 담지 않는다(그 대분류는 이미 빠짐).
- `disliked_categories` : 요청에서 받은 비선호 대분류 사본 `[{category_id, category_name}]` — 무엇을 빼고 골랐는지 남긴다.
- `category_scores` : 소분류별 별점 누적 `[{category_id, n, score_sum}]`. 점수 = 별점 − 3(5점 +2 … 1점 −2). 읽을 때 **편향 = 점수 합 ÷ (리뷰 수 + 2)** 로 그 소분류 상품의 순위를 올리거나 내린다.
- `gift_preference_hash` : 취향 문장 원문의 지문 — 원문 없이 "바뀌었는지"만 판정한다.
- `gift_preference_clean` : 취향 문장 **정리본**(아래 설계 이유). 챗봇이 읽는다.
- `guard_version` : 정리 규칙의 판(지금 `g5` — 10-17 글 길이 상한 추가). 규칙이 바뀌면 같은 원문도 정리본이 달라질 수 있어 함께 남긴다.
- `tag_status` : 태그 단계 결과 — 태그가 비었을 때 **왜 비었는지**(아래 표).
- 🟧 `prompt_version` : `<태그 규격>-<프롬프트 해시>@<모델>`(예 `tag3disliked-48f77f25@google/gemini-3.5-flash-lite`). 태그를 안 뽑았으면 NULL. `0011` 에서 글자 수 제한을 없앴다(긴 모델 이름에서 저장이 실패하지 않게).
- `validator_version` : 태그 검증기의 판.
- `recommended_product_ids` : 추천 상품 번호 **최대 30개, 순서 = 순위**. BE 에 보낸 것과 같다.
- `catalog_version_id` : 30개를 고른 카탈로그 판.
- `created_at` · `updated_at` : 처음 만든 시각 · 마지막으로 덮은 시각.

| `tag_status` | 뜻 |
| --- | --- |
| `ok` | 태그를 뽑았다(선호 · 비선호 합쳐 1개 이상) |
| `empty` | 뽑았지만 검증기가 전부 버렸다 |
| `bad_json` · `no_tags_list` | LLM 답이 형식에 안 맞았다 |
| `fail:<종류>` | LLM 호출 실패(`timeout` · `http_429` …) — 그래도 30개는 보낸다 |
| `skip_no_signal` | 정리 뒤 취향 문장도, 4~5점 리뷰도 없어 LLM 을 안 불렀다 |
| `off` | 태그 추출기가 꺼져 있다 |
| `skip` | 취향 문장 · 리뷰가 둘 다 없다 |

### 키 설정 이유

- `recipient_user_id` 를 PK 로 — 이 표는 "사람마다 최신 한 행"이라 사람 번호 하나로 바로 찾는다. 읽기는 늘 PK 한 행이다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (recipient_user_id)` | 받는 사람마다 한 행 |
| `CHECK (jsonb_array_length(recommended_product_ids) <= 30)` | 추천이 30개를 넘지 않게 |
| `NOT NULL DEFAULT '[]' (preferred_tags · disliked_tags · disliked_categories · category_scores · recommended_product_ids)` | 비어 있으면 NULL 이 아니라 빈 목록 — 비어 있는 **이유**는 `tag_status` 로 본다 |
| `GIN (preferred_tags)` · 🟧 `GIN (disliked_tags)` | 태그로 사람을 찾을 일에 대비한 색인(지금 쓰는 질의는 없다) |

### 설계 이유

- **태그는 AI 가 갖는다.** BE 에는 상품 번호 30개만 보낸다(계약을 작게). 태그 · 정리본은 챗봇이 이 표에서 읽는다.
- **원문은 저장하지 않는다.** 취향 문장 · 리뷰 글은 **정리본**만 저장한다 — 원문은 BE 에 있다. 정리본은 LLM 에 들어간 글과 같다.

| 원문 | 저장되는 것 |
| --- | --- |
| 보통 글 | 그대로(가릴 것이 없으면 정리본 = 원문) |
| 전화번호 · 이메일 같은 개인정보 · 욕설이 섞인 글 | 그 부분만 가린 글 |
| 의미 없는 글 · 프롬프트 공격이 의심되는 글 | 비움(`NULL`) |
| 1,000자가 넘는 글 | 앞 1,000자만(`g5`) |

- **최신 한 행만 둔다.** 요청 이력은 [3. profile_runs](#3-profile_runs) 에 있다. 새 번호에서 태그가 실패하면 옛 태그를 남기지 않고 빈 목록으로 덮는다(입력이 바뀐 새 번호에 옛 태그가 붙어 보이지 않게).

## 2. recipient_reviews

- 받는 사람의 리뷰를 **최대 10개** 담는 표. 프로필의 자식이다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 받는 사람 번호 | `recipient_user_id` | BIGINT | N | 없음 | PK, FK |
| 상품 번호 | `product_id` | BIGINT | N | 없음 | PK |
| 별점 | `rating` | SMALLINT | N | 없음 |  |
| 리뷰 지문 | `review_hash` | CHAR(64) | N | 없음 |  |
| 리뷰 순서 | `position` | SMALLINT | N | 없음 |  |
| 리뷰 글 정리본 | `review_text_clean` | TEXT | Y | NULL |  |
| 생성 일시 | `created_at` | TIMESTAMPTZ | N | `now()` |  |
| 수정 일시 | `updated_at` | TIMESTAMPTZ | N | `now()` |  |

### 각 필드 필요 이유

- `recipient_user_id` : 어느 프로필의 리뷰인지. 프로필을 지우면 함께 지워진다.
- `product_id` : 리뷰한 상품(BE 상품 번호). 리뷰한 상품은 이미 받은 선물이라 추천 30개에서 뺀다.
- `rating` : 별점 1~5 — 소분류별 별점 누적의 재료.
- `review_hash` : 리뷰 원문의 지문 — 원문 없이 "바뀌었는지"만 판정.
- `position` : 요청의 리뷰 순서 0~9(0 = 최신).
- `review_text_clean` : 리뷰 글 **정리본**. 글이 없거나 의미 없는 글이면 NULL.
- `created_at` · `updated_at` : 행을 만든 · 바꾼 시각.

### 키 설정 이유

- `(recipient_user_id, product_id)` 복합 PK — 한 사람이 같은 상품에 리뷰를 여러 번 보내도 **상품당 한 행**(가장 최신)만 둔다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (recipient_user_id, product_id)` | 사람 · 상품마다 한 행 |
| `FOREIGN KEY (recipient_user_id) → recipient_profiles ON DELETE CASCADE` | 프로필 없는 리뷰 금지 · 프로필을 지우면 함께 지움 |
| `CHECK (rating BETWEEN 1 AND 5)` | 별점 범위 |
| `CHECK (position BETWEEN 0 AND 9)` | 리뷰는 최대 10개 |

### 프로필 표와 분리한 이유

- 프로필 한 행에 리뷰 10개를 담으면 리뷰마다 지문 · 정리본 · 별점을 다루기 어렵다. 요청마다 **통째로 교체**하고(이번에 안 온 리뷰는 지운다), 프로필과 **한 번에** 저장해 한쪽만 저장되는 일이 없게 한다.
- 상품 번호에 FK 를 걸지 않는다 — 카탈로그에 없는 상품의 리뷰도 행으로는 남긴다(점수 계산에서는 빠짐).

## 3. profile_runs

- 요청(7.6) **한 건**의 처리 기록. 같은 사람에게 요청이 세 번 오면 세 행이다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 실행 ID | `id` | UUID | N | `gen_random_uuid()` | PK |
| 받는 사람 번호 | `recipient_user_id` | BIGINT | N | 없음 | UNIQUE(받는 사람, 요청 번호) |
| 요청 번호 | `source_version` | BIGINT | N | 없음 | UNIQUE(받는 사람, 요청 번호) |
| 요청 지문 | `input_hash` | TEXT | N | 없음 |  |
| 처리 상태 | `status` | TEXT | N | 없음 |  |
| 분석 시도 횟수 | `attempt` | INTEGER | N | 1 |  |
| 카탈로그 판 ID | `catalog_version_id` | UUID | Y | NULL |  |
| 콜백 본문 | `callback_payload` | JSONB | Y | NULL |  |
| 콜백 지문 | `callback_hash` | TEXT | Y | NULL |  |
| 콜백 보낸 횟수 | `callback_attempts` | INTEGER | N | 0 |  |
| 오류 | `error` | JSONB | Y | NULL |  |
| 접수 일시 | `created_at` | TIMESTAMPTZ | N | `now()` |  |
| 수정 일시 | `updated_at` | TIMESTAMPTZ | N | `now()` |  |
| 태그 상태 | `tag_status` | VARCHAR(40) | Y | NULL |  |
| 🟧 프롬프트 판 | `prompt_version` | TEXT | Y | NULL |  |
| 검증기 판 | `validator_version` | VARCHAR(32) | Y | NULL |  |
| LLM 비용(달러) | `llm_cost_usd` | NUMERIC(12,8) | Y | NULL |  |

### 각 필드 필요 이유

- `id` : 실행 하나를 가리키는 식별자.
- `recipient_user_id` · `source_version` : 어느 사람의 몇 번 요청인지. 둘을 합쳐 유일 — 같은 요청을 두 번 분석하지 않는다.
- `input_hash` : 요청 본문의 지문 — 같은 번호에 다른 본문이 왔는지 판정.
- `status` : 처리 상태 5가지(아래).
- `attempt` : 분석 시도 횟수.
- `catalog_version_id` : 이 실행이 쓴 카탈로그 판.
- `callback_payload` · `callback_hash` : BE 에 보낸(보낼) 콜백 본문과 지문. **재전송은 이 본문 그대로** — 다시 분석하면 카탈로그가 바뀌어 다른 30개가 나올 수 있다.
- `callback_attempts` : 콜백을 실제로 보낸 횟수.
- `error` : `{code, reason}` — 실패 · 못 보냄 · 폐기일 때.
- `created_at` · `updated_at` : `updated_at` 이 300초 넘게 그대로인 처리 중 행은 "끊긴 실행"으로 본다.
- `tag_status` · `prompt_version` · `validator_version` : 이 실행의 태그 결과와 판(값은 [1. recipient_profiles](#1-recipient_profiles) 와 같다) — 태그 없이 끝난 건수를 셀 수 있다.
- `llm_cost_usd` : 외부 LLM 실제 청구액(안 불렀으면 NULL).

![실행 상태](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/02-run-status.png)

| `status` | 언제 |
| --- | --- |
| `RUNNING` | 분석을 시작했다 |
| `RESULT_READY` | 30개를 정해 저장했다(**콜백을 보내기 전에** 먼저 저장). 콜백이 5xx · 연결 실패면 이 상태로 남는다 |
| `DELIVERED` | 콜백이 200 |
| `SUPERSEDED` | 콜백이 409 이거나, 같은 사람의 더 새 번호가 반영돼 이 번호는 필요 없어졌다 |
| `FAILED` | 카탈로그 없음 · 처리 오류 · 저장 실패 · 콜백 4xx · 끊긴 실행 |

**같은 요청이 다시 오면**(BE 는 콜백을 못 받으면 같은 번호로 다시 보낸다)

| 기록 | 처리 |
| --- | --- |
| 없음 · 본문이 다름 · `FAILED` · 끊긴 실행 | 새로 분석 |
| `RUNNING`(300초 이내) | 건너뜀 — 지금 돌고 있다 |
| `RESULT_READY` · `DELIVERED` · `SUPERSEDED` | 저장된 본문을 **그대로 재전송**(다시 분석하지 않음) |

### 키 설정 이유

- `id`(UUID)를 PK 로 — 실행 하나를 다른 곳에서 가리키기 쉽게. 업무상 유일성은 **(받는 사람, 요청 번호) 유니크 색인**이 맡는다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 실행 하나를 고유하게 식별 |
| `UNIQUE (recipient_user_id, source_version)` | 같은 요청은 한 행 — 서버가 여러 대여도 한 번만 처리 |
| `CHECK (status IN ('RUNNING','RESULT_READY','DELIVERED','SUPERSEDED','FAILED'))` | 허용된 상태만 |
| `CHECK (결과 상태면 callback_payload · callback_hash 가 있음)` | 결과를 저장했다면서 보낼 본문이 없는 일을 막음 |
| `CHECK (attempt >= 1)` · `CHECK (callback_attempts >= 0)` | 횟수 범위 |
| 🟧 부분 색인 `(status, updated_at) WHERE status IN ('RUNNING','RESULT_READY')` | 열린 실행만 담는 작은 색인 — 상태 확인(`/health`) · 시작 때 정리가 표 전체를 훑지 않게(`0011`) |

### 설계 이유

- **작업 큐가 아니다.** 앱은 이 표를 폴링하지 않는다 — 요청은 메모리 대기열로 처리하고, 이 표는 진행을 남길 뿐이다.
- 서버가 여러 대여도 (받는 사람, 번호) 단위로 DB 잠금을 걸어 한 번만 처리한다.

## 4. catalog_versions

- 카탈로그를 **적재한 이력**. 그중 **활성 판 하나**를 지금 추천에 쓴다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 판 ID | `id` | UUID | N | `gen_random_uuid()` | PK |
| 패키지 이름 | `package_id` | TEXT | N | 없음 |  |
| 분류 체계 판 | `taxonomy_version` | TEXT | N | 없음 |  |
| 상품 수 | `product_count` | INTEGER | N | 없음 |  |
| 카테고리 수 | `category_count` | INTEGER | N | 없음 |  |
| 원본 파일 지문 | `source_sha256` | JSONB | Y | NULL |  |
| 활성 여부 | `is_active` | BOOLEAN | N | false | UNIQUE(참인 행) |
| 적재 일시 | `loaded_at` | TIMESTAMPTZ | N | `now()` |  |
| 🟧 벡터 모델 | `embedding_model` | TEXT | Y | NULL |  |
| 🟧 벡터 모델 지문 | `embedding_model_sha256` | CHAR(64) | Y | NULL |  |
| 🟧 벡터 파일 지문 | `embedding_vectors_sha256` | CHAR(64) | Y | NULL |  |
| 🟧 벡터 적재 일시 | `embedding_loaded_at` | TIMESTAMPTZ | Y | NULL |  |
| 🟧 상품 태그 규칙 판 | `tags_rule` | TEXT | Y | NULL |  |
| 🟧 상품 태그 지문 | `tags_sha256` | CHAR(64) | Y | NULL |  |
| 🟧 상품 태그 적재 일시 | `tags_loaded_at` | TIMESTAMPTZ | Y | NULL |  |

### 각 필드 필요 이유

- `id` : 판 ID — 실행 기록 · 프로필의 `catalog_version_id` 가 이 값("그때 어떤 카탈로그로 골랐나").
- `package_id` : 적재한 묶음 이름. 상품을 이 이름으로 묶는다.
- `taxonomy_version` : 분류 체계 판.
- `product_count` · `category_count` : 묶음이 선언한 개수(적재 검사용).
- `source_sha256` : 원본 파일 지문.
- `is_active` : 지금 쓰는 판인지. **활성은 늘 1개**.
- `loaded_at` : 적재 시각.
- 🟧 `embedding_*` : 이 판에 넣은 상품 벡터의 모델 · 지문 · 적재 시각(`0009`). 모델이 **NULL 이면 이 판에는 벡터가 없다**. 앱의 질의 인코더 모델 지문과 다르면 임베딩을 켜지 않는다.
- 🟧 `tags_rule` · `tags_sha256` · `tags_loaded_at` : 상품 축 태그를 만든 규칙의 판(지금 `vocab-v3`) · 규칙 + 어휘 파일 지문 · 적재 시각(`0011`). **NULL 이면 이 판에는 상품 태그가 없다**. 앱 · 적재 도구의 지문과 같을 때만 DB 의 상품 태그를 쓰고, 다르면 같은 규칙으로 그 자리에서 계산한다(결과 같음).

### 키 설정 이유

- `id`(UUID)를 PK 로 — 적재마다 새 판이 생기고, 다른 표가 "어느 판"을 가리킬 때 쓴다.
- 활성 판은 **`is_active` 가 참인 행만 담는 유니크 색인**으로 하나만 허용한다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 판을 고유하게 식별 |
| `UNIQUE (is_active) WHERE is_active` | 활성 판이 2개가 되지 않게 |
| 🟧 `CHECK (tags_rule · tags_sha256 · tags_loaded_at 이 함께 차거나 함께 빔)` | 반쯤 채운 태그 판이 생기지 않게(`0011`) |

### 설계 이유

- **활성 교체는 트랜잭션 하나다.** 새 판 · 카테고리 · 상품을 넣고, 같은 트랜잭션에서 활성을 옛 판 → 새 판으로 바꾼다.
- 앱은 1초마다 "활성 판이 바뀌었나"만 확인하고, 바뀌면 **재시작 없이** 새 상품을 읽는다.
- **배포 때 다시 돌려도 안전하다** — 적재 도구는 활성 카탈로그 · 벡터가 있으면 건너뛰고(`--if-empty`), 상품 태그는 규칙 · 어휘 지문이 같으면 건너뛴다(`--tags --if-changed`). 벡터 · 태그 정보를 **판 행**에 두어, 새 카탈로그 판은 비어서 시작하므로 낡은 값이 섞이지 않는다.

## 5. categories

- 상품 카테고리를 **대분류 · 소분류 두 단계**로 담는 표.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 카테고리 번호 | `id` | BIGINT | N | 없음 | PK |
| 이름 | `name` | TEXT | N | 없음 |  |
| 단계 | `level` | SMALLINT | N | 없음 |  |
| 상품 수 | `product_count` | INTEGER | N | 없음 |  |
| 분류 체계 판 | `taxonomy_version` | TEXT | N | 없음 |  |
| 수정 일시 | `updated_at` | TIMESTAMPTZ | N | `now()` |  |
| 상위 카테고리 번호 | `parent_id` | BIGINT | Y | NULL | FK |

### 각 필드 필요 이유

- `id` : **BE 카테고리 번호 그대로**. 7.6 의 비선호 `categoryId` 가 이 값이다.
- `name` : BE 와 같은 카테고리 이름.
- `level` : 1 대분류 · 2 소분류.
- `product_count` : 그 카테고리의 상품 수(적재 검사용).
- `taxonomy_version` · `updated_at` : 분류 체계 판 · 바뀐 시각.
- `parent_id` : 소분류의 상위 대분류 번호 — 소분류만 값이 있다.

### 키 설정 이유

- `id` 를 BE 번호로 — BE 와 주고받는 번호(비선호)가 곧 표의 키라 번호 대응표가 필요 없다.
- `parent_id` 는 같은 표의 `id` 를 가리키는 FK — 없는 대분류 밑에 소분류를 달 수 없다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 카테고리를 고유하게 식별 |
| `FOREIGN KEY (parent_id) → categories(id)` | 소분류 → 대분류 |
| `CHECK (level IN (1, 2))` | 두 단계만 |
| `CHECK ((level = 1) = (parent_id IS NULL))` | 대분류는 부모가 없고, 소분류는 반드시 있다 |
| `CHECK (id > 0)` | BE 번호 범위 |
| 색인 `(parent_id)` | 대분류 아래 소분류 찾기 |

### 설계 이유

- **비선호는 대분류로 온다.** 대분류 하나를 고르면 그 아래 소분류 상품이 전부 추천에서 빠진다. 그래서 상품을 읽을 때 소분류와 그 부모 대분류를 함께 읽는다.

## 6. products

- **BE 상품 전체**를 담는 표. 추천 30개를 고르는 재료다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 수집처 상품 ID | `source_product_id` | TEXT | Y | NULL |  |
| 상품 번호 | `id` | BIGINT | N | 없음 | PK |
| 상품명 | `name` | TEXT | N | 없음 |  |
| 브랜드 | `brand` | TEXT | N | 없음 |  |
| 상품 종류 | `product_kind` | TEXT | N | 없음 |  |
| 배송 유형 | `product_type` | TEXT | N | 없음 |  |
| 설명 | `description` | TEXT | N | 없음 |  |
| 속성 | `attributes` | JSONB | N | `'{}'` |  |
| 판매가 | `unit_price` | INTEGER | N | 없음 |  |
| 정가 | `list_price` | INTEGER | Y | NULL |  |
| 통화 | `currency` | TEXT | N | `'KRW'` |  |
| 재고 수량 | `stock_quantity` | INTEGER | Y | NULL |  |
| 재고 상태 | `availability` | TEXT | N | `'unknown'` |  |
| 조회수 | `view_count` | INTEGER | Y | NULL |  |
| 수집처 | `source_provider` | TEXT | N | 없음 |  |
| 원본 상품 URL | `source_product_url` | TEXT | N | 없음 |  |
| 원본 이미지 URL | `source_image_url` | TEXT | N | 없음 |  |
| 이미지 자산 ID | `image_asset_id` | TEXT | Y | NULL |  |
| 패키지 이름 | `package_id` | TEXT | N | 없음 |  |
| 수정 일시 | `updated_at` | TIMESTAMPTZ | N | `now()` |  |
| 소분류 번호 | `category_id` | BIGINT | N | 없음 | FK |
| 🟧 임베딩 벡터 | `embedding` | VECTOR(768) | Y | NULL |  |
| 🟧 상품 축 태그 | `tags` | JSONB | N | `'[]'` |  |

### 각 필드 필요 이유

- `id` : **BE 상품 번호 그대로** — 추천 30개로 이 번호를 보낸다.
- `name` · `brand` · `description` : 상품 정보. 이름 · 브랜드는 BE 와 같다.
- `product_kind` : 상품 종류(예 공용향수 · 헤드폰) — 태그 추출 프롬프트와 비선호 대조에 쓴다.
- `product_type` : `Shipping` 배송 · `Voucher` 교환권 · `Pickup` 매장 수령.
- `attributes` : 상품 속성.
- `unit_price` · `list_price` · `currency` : 가격. 정가는 확인 안 된 상품이 있어 NULL 허용.
- `stock_quantity` · `availability` : 재고. `availability` 는 `available` · `unavailable` · `unknown` — **추천에서 빼는 것은 `unavailable` 뿐**(`unknown` 은 "재고 정보 없음").
- `view_count` : 조회수 — 인기 점수의 재료.
- `source_product_id` · `source_*` · `image_asset_id` : 원본 추적용(키 아님, BE 와 주고받지 않음).
- `package_id` · `updated_at` : 어느 적재분인지 · 바뀐 시각.
- `category_id` : 소분류 번호.
- 🟧 `embedding` : 상품 임베딩 벡터(pgvector, `0009`). 태그와 상품의 유사도를 **DB 에서** 계산한다. 없으면 NULL(유사도 0).
- 🟧 `tags` : 상품 축 태그 `[{axis, tag, via}]`(`0011`) — 브랜드 · IP · 카테고리 묶음의 **대표 이름**. 사람의 비선호 태그를 같은 대표 이름으로 맞춰, 겹치면 30개에서 뺀다. `via` 는 어디서 나왔나(`field` 브랜드 칸 · 분류 / `name` 상품명 / 다음 판 `llm`).
  - 예: `[{"axis":"브랜드","tag":"소니","via":"field"}, {"axis":"카테고리","tag":"음향기기","via":"field"}]`

### 키 설정 이유

- `id` 를 BE 번호로 — BE 와 주고받는 상품 번호가 곧 키라 번호 대응표가 필요 없다.
- `category_id` 는 카테고리 FK — 없는 카테고리의 상품은 넣을 수 없다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 상품을 고유하게 식별 |
| `FOREIGN KEY (category_id) → categories(id)` | 없는 카테고리 금지 |
| `CHECK (unit_price >= 0)` · `CHECK (list_price IS NULL OR list_price >= 0)` | 가격 음수 금지 |
| `CHECK (product_type IN ('Shipping','Pickup','Voucher'))` | 배송 유형 3가지 |
| `CHECK (availability IN ('available','unavailable','unknown'))` | 재고 상태 3가지 |
| `CHECK (id > 0)` | BE 번호 범위 |
| 🟧 `CHECK (jsonb_typeof(tags) = 'array')` | 상품 태그는 목록만(`0011`) |
| 색인 `(category_id)` · `(view_count DESC, id)` | 카테고리별 · 인기순 읽기 |

### 설계 이유

- **앱은 읽기만 한다.** 적재는 도구가 한다 — 카탈로그 · 벡터는 첫 배포 전에 DB 에 미리 넣고, 배포 때는 상품 태그만 규칙이 바뀌었으면 다시 계산한다(`--tags --if-changed`).
- **재적재해도 덮지 않는 열** — `availability` · `view_count`(BE 회신이 채우는 자리), 🟧 `tags`(태그 단계가 채움).
- 🟧 **벡터 · 태그를 상품 표의 열로** 둔 이유 — 표를 늘리지 않고, 상품과 늘 한 행으로 함께 다닌다. 어느 판의 것인지는 [4. catalog_versions](#4-catalog_versions) 에 남긴다.

## 7. alembic_version

- 어느 마이그레이션까지 적용됐는지 담는 1행짜리 표(`public` 스키마, Alembic 이 관리).

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 판 번호 | `version_num` | VARCHAR(32) | N | 없음 | PK |

- 앱은 기동할 때 이 값이 코드가 기대하는 판(**`0011`**) **이상**인지 본다. 낮으면 준비 안 됨(`/readyz` 503)이고, 서버 설정이면 아예 뜨지 않는다.

---

# 3. 표끼리의 관계

**DB 가 강제하는 연결(FK)은 셋뿐이다.**

| 연결 | 뜻 |
| --- | --- |
| 상품 `category_id` → 카테고리 `id` | 없는 카테고리의 상품은 넣을 수 없다 |
| 카테고리 `parent_id` → 카테고리 `id` | 없는 대분류 밑에 소분류를 달 수 없다 |
| 리뷰 → 프로필 | 프로필 없는 리뷰는 넣을 수 없다. 프로필을 지우면 리뷰도 지워진다 |

**나머지는 일부러 연결을 강제하지 않는다.**

| 연결 | 이유 |
| --- | --- |
| 실행 기록 · 프로필 → 카탈로그 판 | 기록이다. 옛 카탈로그를 지워도 기록은 남아야 한다 |
| 실행 기록 ↔ 프로필(받는 사람 번호) | 실패한 실행은 프로필이 없을 수 있다 |
| 추천 30개 → 상품 | 목록(jsonb) 안이라 걸 수 없다. 이미 보낸 번호의 기록이다 |
| 리뷰 상품 → 상품 | 카탈로그에 없는 상품의 리뷰도 행으로는 남긴다(점수 계산에서는 빠짐) |
| 🟧 사람 비선호 태그 ↔ 상품 축 태그 | 같은 대표 이름으로 맞대 보는 약속(코드). 태그는 목록(jsonb) 안이다 |
| 각 번호 → BE | 다른 DB(MySQL)라 DB 끼리는 연결할 수 없다 |

---

# 4. 요청 한 건이 DB 에 남기는 것

![요청 한 건과 표](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/03-request-flow.png)

- 카탈로그가 없으면 1번에서 `503` 으로 돌려보낸다.
- 결과(콜백 본문)는 **보내기 전에 먼저** 저장한다 — 못 보내도 같은 본문을 다시 보낼 수 있게.
- 프로필 1행과 리뷰 행은 **한 번에** 저장된다(한쪽만 저장되는 일이 없다).
- 콜백을 못 보내면(5xx · 연결 실패) `RESULT_READY` 로 남고, BE 가 같은 번호로 다시 요청하면 저장된 본문을 그대로 보낸다.

---

# 5. 자주 묻는 것

**받는 사람 번호 · 상품 번호는 AI 가 만드나?** — 아니다. 전부 BE 번호다. 그래야 BE 가 알아듣는다.

**요청 번호(`sourceVersion`)는 누가 올리나?** — BE 다. 같은 번호가 다시 오면 재전송, 새 번호면 새로 분석한다.

**콜백 본문은 왜 DB 에 저장하나?** — 못 보냈을 때 **같은 본문**을 다시 보내려고. 다시 분석하면 카탈로그가 바뀌어 다른 30개가 나올 수 있다.

**원문을 저장하지 않는데 챗봇은 무엇을 읽나?** — 정리본이다. 원문은 BE 에 있다.

**태그가 비어 있으면 실패인가?** — `tag_status` 를 본다. 태그가 없어도 30개는 별점과 인기로 골라 보낸다.

**비선호 카테고리와 비선호 태그는 무엇이 다른가?** — 비선호 카테고리(`disliked_categories`)는 BE 화면에서 고른 **대분류**, 🟧 비선호 태그(`disliked_tags`)는 글에서 말한 **브랜드 · 캐릭터 · 상품 종류**다. 둘 다 30개에서 뺀다.

**`availability = unknown` 은 품절인가?** — 아니다. "재고 정보 없음"이다. 추천에서 빼는 것은 `unavailable` 뿐이다.

**리뷰한 상품은 왜 추천에 안 나오나?** — 이미 받은 선물이라서다. 그 상품의 별점과 태그는 취향 신호로 쓴다.

**카탈로그를 새로 넣으면 앱을 재시작해야 하나?** — 아니다. 1초 안에 새 판을 읽는다.

**표를 바꾸고 싶으면?** — 새 마이그레이션을 만든다(다음 번호 `0012`). 코드가 기대하는 판 번호도 같은 커밋에서 올린다. 배포 중에는 옛 코드도 새 표에서 돌아야 하므로 **열 추가 → 코드 → 삭제는 다음 판** 순서로 쓴다.

---

# 6. 아직 없는 것

| 무엇 | 메모 |
| --- | --- |
| 챗봇이 프로필을 읽는 조회 API | DB 는 준비됨(🟧 비선호 태그 포함). API 는 토큰 분리가 정해지면 |
| 탈퇴 · 동의 철회 때 삭제 | 팀 논의 중 |
| 리뷰별 태그 결과 재사용 | 같은 리뷰면 LLM 을 다시 부르지 않게 — 후보 |
| 실행 기록 보관 기간 | 기록이 많이 쌓이면 — 후보 |
| jsonb 열의 모양 검사 · 쓰지 않는 GIN 색인 정리 | 다음 마이그레이션 `0012` 후보 |
