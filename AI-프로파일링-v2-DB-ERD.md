# AI DB 표 구조 (ERD)

> **위키 게시본(2026-10-15)** — 기준 AI 저장소 `feat/v2-profiling-merge` `8d6ac0e` · 마이그레이션 `0008`. 정본은 AI 팀 비공개 문서이고, 이 페이지는 그 사본이다(문서 사이 링크 중 비공개 문서는 이름만 남겼다).
> 함께 보기: [통합 안내](AI-프로파일링-v2-통합-안내-2026-10-15) · 표 · 열 이름 한글판은 전달용 문서(위키 미게시 — 프로파일링 담당에게)


> 최종 수정 2026-10-15 · 기준 마이그레이션 **`0008`**(다음 번호 `0009`) · 처음 판 2026-09-28
> **`0008`(카탈로그 키 = Backend 번호)과 헬스 체크 · 임베딩 형식 · 바뀜 요약 로그는 머지 브랜치 `feat/v2-profiling-merge` 에 커밋 · 푸시됨(10-15, 원격 `3d57d4b` — develop 은 아직 옛 상태, PR 전).**
> 바뀐 내력은 [부록 A](#부록-a-변경-이력)에 있다.

AI 프로파일링이 가진 DB 표를 정리한 문서다. 표마다 **무엇을 담는지**, **왜 생겼는지**, **어느 코드가 언제 읽고 쓰는지**를 처음 보는 사람 기준으로 적었다.

- **정본**: `profiling/alembic/versions/` 의 마이그레이션 여덟 개. 이 문서의 열 이름과 제약은 그것과 같다.
- **함께 볼 문서**: 요청 한 건이 DB에 무엇을 남기는지는 DB 전환 설명 §3(비공개 문서), HTTP까지 포함한 전체 순서는 시퀀스 전체(비공개 문서).
- **급하면** §0(3분 요약)과 §8(자주 헷갈리는 것)만 읽는다.
- **표 · 열 이름을 한글로 보고 싶으면** 한글판(전달용 문서, 위키 미게시)을 프로파일링 담당에게 받는다.

| 항목 | 값 |
|---|---|
| DB | PostgreSQL 16 + pgvector(`pgvector/pgvector:pg16`) · 데이터베이스 `ai_chat` |
| 계정 | 소유자 `ai_user`(마이그레이션 · 적재 · 시험) · 앱 `ai_app`(§6.1) |
| 로컬 | compose 컨테이너 `profiling-ai-db`, 포트 5432 |
| 시각 | 전부 UTC |
| 스키마 | `ai_profile`(프로파일링 3표) · `ai_catalog`(카탈로그 3표) · `public.alembic_version`(마이그레이션 장부) |

| 마이그레이션 | 한 일 |
|---|---|
| `0001` | `recipient_profiles` 표 |
| `0002` | `profile_runs` 표 |
| `0003` | `ai_catalog` 세 표 |
| `0004` | `profile_runs` 열 주석 정정(동작 변경 없음) |
| `0005` | 리뷰 신호 — `recipient_profiles` 열 둘 + `recipient_reviews` 표(원문 없이 해시만) |
| `0006` | 챗봇이 읽을 프로필 데이터 — 정리본 · 축이 붙은 태그 · 태그 상태 · 판 이름 · 추천 30개 + 실행 기록 열 넷 |
| `0007` | 앱 전용 계정 `ai_app`(권한만, 표 변경 없음) |
| `0008` | `ai_catalog` 키를 **Backend 번호**로 — `categories.id` · `parent_id`, `products.id` · `category_id`(Backend 상품 시드와 같은 번호). 수집처 키 열 삭제 |

적용: `uv run alembic upgrade head`

그림은 본문의 mermaid 를 그대로 그린 것이다(정본 문서에서 함께 고친다).

---

## 0. 3분 요약 — 표가 왜 일곱 개인가

이 서비스가 하는 일은 하나다.

> **Backend가 수신자의 비선호 카테고리 · 리뷰 · 취향 문장을 보내면(7.6), 카탈로그에서 상품 30개를 골라 돌려준다(7.7).**

이 일을 하려면 네 가지를 기억해야 하고, 그래서 표가 생겼다.

| 기억할 것 | 표 | 한 행 = |
|---|---|---|
| ① 어떤 상품이 있나 | `ai_catalog` 세 표(`catalog_versions` · `categories` · `products`) | 적재 1회 / 카테고리 1개 / 상품 1개 |
| ② 어떤 요청을 어디까지 처리했나 | `ai_profile.profile_runs` | 요청(수신자, 버전) 1건 |
| ③ 이 사람에 대해 무엇을 알아냈나 | `ai_profile.recipient_profiles` | 수신자 1명(최신만) |
| ④ 이 사람이 어떤 상품에 몇 점을 줬나 | `ai_profile.recipient_reviews` | (수신자, 상품) 1건 |

여기에 alembic이 만드는 장부 `public.alembic_version`(어느 마이그레이션까지 적용됐나, 1행)을 더해 일곱이다.

**표마다 한 줄**

| 표 | 무엇을 담나 | 왜 생겼나 |
|---|---|---|
| `recipient_profiles` | 축이 붙은 태그 · 추천 30개 · 취향 문장 정리본 · 비선호 사본 · 소분류 별점 누적 | 태그는 Backend에 보내지 않고 AI가 보관하기로 해서(DR-035). 챗봇이 읽을 열은 `0006`(DR-039) |
| `recipient_reviews` | 리뷰 ≤10의 상품 · 별점 · 지문(해시) · 자리 · 글 정리본 | 프로필 한 행에 리뷰 10개를 담을 수 없어서. **원문 그대로는 없다** |
| `profile_runs` | 요청마다의 상태 · 콜백 본문 · 오류 · 태그 상태 · 판 · LLM 비용 | 메모리로는 재시작 뒤 재전송 · 중복 판정이 안 돼서 |
| `catalog_versions` | 적재 이력. 활성은 늘 1개 | 교체하는 순간에도 "버전과 상품"이 한 벌이어야 해서 |
| `categories` | 대분류 10 · 소분류 57 · Backend 번호 | 비선호가 대분류 번호로 오기 때문에 |
| `products` | 상품 4,231 · Backend 번호 · 재고 · 조회수 | 7.7 로 내보낼 번호와 고르는 재료 |
| `alembic_version` | 적용된 마이그레이션 번호 | alembic이 만든다. 앱이 기동 때 읽는다 |

**누가 DB에 붙나**

- **앱 `ai-app`** — `ai_app` 계정. SQLAlchemy Engine 하나, 커넥션 풀 = 슬롯 + `IO_THREADS` + 2(§6.2).
- **마이그레이션 `ai-migrate`** — 소유자 계정. 앱 기동 전에 한 번.
- **도구** — `load_catalog.py` · `import_be_ids.py` · `fetch_export.py` · `be_integration/drive.py`. 소유자 계정, 각자 Engine을 만든다.
- **pytest 통합 시험** — 같은 DB에 직접. 소유자 계정(`ai_app` 권한은 `SET ROLE` 로 따로 본다).

접속 주소는 모두 `PROFILING_DATABASE_URL` 이고 계정만 다르다. **AI 코드는 Backend MySQL에 붙지 않는다**(시험 드라이버만 `docker exec mysql` 로 읽는다).

---

## 1. 한눈에

![AI DB ERD](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/01-erd.png)

<!-- fig: 01-전체 -->
```mermaid
erDiagram
  "ai_catalog.categories" ||--o{ "ai_catalog.products" : "category_id"
  "ai_catalog.categories" ||--o{ "ai_catalog.categories" : "parent_id (대분류→소분류)"
  "ai_profile.recipient_profiles" ||--o{ "ai_profile.recipient_reviews" : "recipient_user_id (CASCADE)"
  "ai_catalog.catalog_versions" ||..o{ "ai_catalog.products" : "package_id"
  "ai_profile.recipient_profiles" ||..o{ "ai_profile.profile_runs" : "recipient_user_id"
  "ai_profile.profile_runs" }o..o| "ai_catalog.catalog_versions" : "catalog_version_id"
  "ai_profile.recipient_profiles" }o..o| "ai_catalog.catalog_versions" : "catalog_version_id"
  "ai_profile.recipient_profiles" }o..o{ "ai_catalog.products" : "recommended_product_ids ≤30"
  "ai_profile.recipient_reviews" }o..o| "ai_catalog.products" : "product_id"

  "ai_profile.recipient_profiles" {
    bigint recipient_user_id PK
    bigint source_version
    jsonb preferred_tags
    jsonb disliked_categories
    timestamptz created_at
    timestamptz updated_at
    char64 gift_preference_hash
    jsonb category_scores
    text gift_preference_clean
    varchar16 guard_version
    varchar40 tag_status
    varchar80 prompt_version
    varchar32 validator_version
    jsonb recommended_product_ids
    uuid catalog_version_id
  }
  "ai_profile.recipient_reviews" {
    bigint recipient_user_id PK,FK
    bigint product_id PK
    smallint rating
    char64 review_hash
    smallint position
    timestamptz created_at
    timestamptz updated_at
    text review_text_clean
  }
  "ai_profile.profile_runs" {
    uuid id PK
    bigint recipient_user_id UK
    bigint source_version UK
    text input_hash
    text status
    int attempt
    uuid catalog_version_id
    jsonb callback_payload
    text callback_hash
    int callback_attempts
    jsonb error
    timestamptz created_at
    timestamptz updated_at
    varchar40 tag_status
    varchar80 prompt_version
    varchar32 validator_version
    numeric llm_cost_usd
  }
  "ai_catalog.catalog_versions" {
    uuid id PK
    text package_id
    text taxonomy_version
    int product_count
    int category_count
    jsonb source_sha256
    bool is_active
    timestamptz loaded_at
  }
  "ai_catalog.categories" {
    text name
    smallint level
    int product_count
    bigint id PK
    text taxonomy_version
    timestamptz updated_at
    bigint parent_id FK
  }
  "ai_catalog.products" {
    text source_product_id
    bigint id PK
    text name
    text brand
    text product_kind
    text product_type
    text description
    jsonb attributes
    int unit_price
    int list_price
    text currency
    int stock_quantity
    text availability
    int view_count
    text source_provider
    text source_product_url
    text source_image_url
    text image_asset_id
    text package_id
    timestamptz updated_at
    bigint category_id FK
  }
```

**그림 읽는 법**

- **실선 = FK**(DB가 강제). 셋뿐이다 — `products → categories`, `categories → categories`, `recipient_reviews → recipient_profiles`(부모를 지우면 함께 지워짐).
- **점선 = DB가 강제하지 않는 약속.** 왜 FK가 아닌지는 §5.
- `ai_profile` 세 표의 맨 아래 열들은 `0006` 에서 붙었다(열을 더하면 표 끝에 붙는다). `categories.parent_id` · `products.category_id` 가 끝에 있는 것도 `0008` 에서 더했기 때문이다. `categories.id` · `products.id` 가 중간에 있는 것은 옛 Backend 번호 열(`backend_*_id`)의 이름을 바꿔 키로 삼았기 때문이다(열 순서는 실제 DB 그대로).
- `ai_profile.` · `ai_catalog.` 는 스키마다. 한 DB 안에서 "프로파일링 것"과 "카탈로그 것"을 폴더처럼 나눴다.

---

## 2. `ai_profile` — 프로파일링이 쓰는 세 표

먼저 두 표의 차이부터 잡는다.

| | `profile_runs` | `recipient_profiles` |
|---|---|---|
| 질문 | 요청 한 건을 어디까지 처리했나 | 이 사람에 대해 지금 무엇을 아나 |
| 한 행 | 요청(수신자, 버전) 1건 | 수신자 1명 |
| 같은 사람에게 요청이 세 번 오면 | **세 행**(시간 순 기록) | **한 행**(최신이 덮음) |

`recipient_reviews` 는 `recipient_profiles` 의 자식 표다(리뷰가 여러 개라서).

`0001` 은 스키마를 만들 때 `CREATE EXTENSION vector` 도 켠다. 지금은 벡터 표가 없지만 임베딩 표가 들어올 자리다.

### 2.1 `recipient_profiles` — 수신자 1명 = 1행

**한 줄로**: 한 사람의 **최신** 프로필. 요청이 여러 번 와도 한 행이고, 더 새 버전만 덮는다.

**왜 생겼나**

- 7.7 콜백으로 Backend에 보내는 것은 **상품 번호 30개뿐**이다(09-16 합의, DR-035).
- 분석에서 나온 태그는 Backend가 받지 않는다. AI가 갖고 있다가 챗봇이 읽는다. 그 저장소가 이 표다(`0001`).
- `0006`(10-13, DR-039)에서 챗봇에 줄 것을 이 행에 모았다 — 취향 문장 정리본, 축이 붙은 태그, 태그 단계 결과, 판 이름, 추천 30개.
- 챗봇은 DB를 직접 읽지 않고 **조회 API**로 읽는다. API는 아직 없다(§10).

**열**

| 열 | 타입 · 기본 | 뜻 |
|---|---|---|
| `recipient_user_id` | bigint **PK** | 수신자 번호. **Backend 번호 그대로**(시퀀스 없음) |
| `source_version` | bigint, NOT NULL | 이 행을 만든 7.6 `sourceVersion`. 낮은 번호가 늦게 와도 덮지 않는다 |
| `preferred_tags` | jsonb, `[]` | **선호 태그** `[{axis, tag, source, ref}]` — 아래 설명 |
| `disliked_categories` | jsonb, `[]` | 7.6 에서 받은 비선호 `[{category_id, category_name}]` 사본. 분석 결과가 아니다. **비선호는 이 열 하나** |
| `gift_preference_hash` | char(64), NULL | 취향 문장 **원문의 지문**(sha256). 바뀌었는지 판정용. 없으면 NULL |
| `gift_preference_clean` | text, NULL | 취향 문장 **정리본**(§2.4). LLM 에 들어간 글과 같다. 없음 · 의미 없음 · 인젝션 의심이면 NULL |
| `guard_version` | varchar(16), NULL | 정리 규칙 판(지금 `g4`) |
| `category_scores` | jsonb, `[]` | 소분류별 별점 누적 `[{category_id, n, score_sum}]`. 편향 `score_sum ÷ (n+2)` 은 읽을 때 계산 |
| `tag_status` | varchar(40), NULL | 태그 단계 결과 — 아래 표 |
| `prompt_version` | varchar(80), NULL | `<태그 규격>-<프롬프트 해시>@<모델>`. 예 `tag3-56098b49@google/gemini-3.5-flash-lite`. 태그를 안 뽑았으면 NULL |
| `validator_version` | varchar(32), NULL | 검증기 판(`v1-skip` · `tag3-v1` · `tag4-v1`) |
| `recommended_product_ids` | jsonb, `[]` | 추천 상품 번호 ≤30, **순서 = 순위**. 7.7 콜백과 같다. CHECK 길이 ≤30 |
| `catalog_version_id` | uuid, NULL | 그 30개를 고른 카탈로그 판(FK 없음, §5) |
| `created_at` · `updated_at` | timestamptz, `now()` | DB가 채운다 |

**`preferred_tags` 한 원소**

```json
{"axis": "IP", "tag": "산리오 한교동", "source": "review_text", "ref": "r2"}
```

- `axis` — 태그 축. v2 운영은 3축(`tag3`: 카테고리 · IP · 브랜드). `tag4` 는 + 특징.
- `source` — 근거가 취향 문장이면 `preference`, 리뷰면 `review_text`.
- `ref` — 근거 자리. `pref` · `r1` · `r2` …(여럿이면 `"pref, r1"`).
- 추천 30개를 고를 때 쓴 태그를 **자르지 않고 그대로** 둔다(DR-040). 태그 추출기를 끄면(`TAGGER=none`, 코드 기본값) `[]`.

**`tag_status` 값** — `preferred_tags` 가 `[]` 일 때 이유를 이것으로 구분한다.

| 값 | 뜻 |
|---|---|
| `ok` | 태그를 뽑았다 |
| `empty` | 뽑았으나 검증기가 전부 버렸다 |
| `bad_json` · `no_tags_list` | LLM 답이 형식에 안 맞았다 |
| `fail:<종류>` | LLM 호출 실패(`timeout` · `http_402` · `http_429` …) |
| `skip_no_signal` | 정리 뒤 취향 문장도, 4~5점 리뷰도 없어 LLM을 안 불렀다 |
| `off` | 태그 추출기가 꺼져 있다 |
| `skip` | 취향 문장 · 리뷰 둘 다 없다 |

**경우별로 어떤 값이 들어가나** (`types.from_outcome()` 이 채운다)

| 경우 | `preferred_tags` | `tag_status` | `prompt_version` | 정리본 | 30개 |
|---|---|---|---|---|---|
| 비선호만 옴 | `[]` | `skip` | NULL | NULL | 인기순 |
| 취향 · 리뷰 있음, 추출기 꺼짐 | `[]` | `off` | NULL | 있음 | 별점 편향 반영 |
| 추출기 켜짐, 성공 | 축 태그 | `ok` | `tag3-…@모델` | 있음 | 태그로 찾은 30개(임베딩이 켜졌을 때 — §11) |
| 추출기 켜짐, LLM 실패 | `[]` | `fail:…` | NULL | 있음 | 태그 없이 고름(콜백은 정상) |
| 세 칸 모두 빔(결정 C) | `[]` | `skip` | NULL | NULL | `[]`(BE가 인기순 대체) |

**규칙**

- **덮어쓰기 규칙은 SQL에 있다.** `INSERT … ON CONFLICT DO UPDATE … WHERE 기존 source_version <= 새 source_version`. 순서가 뒤집혀 와도 DB가 막는다. 막히면 0행이고 경고 로그만 남는다.
- **행 전체를 최신 한 벌로 덮는다.** 새 번호에서 태그 단계가 실패하면 `preferred_tags = []`, `tag_status = fail:…` 로 덮는다. 옛 태그를 남기지 않는다(입력이 바뀐 새 번호에 옛 태그가 붙어 보이지 않게).
- **인덱스**: `preferred_tags` 에 GIN 하나(태그로 사람을 찾을 일에 대비, 지금 쓰는 질의는 없음). 다른 열은 인덱스 없음 — 읽기는 늘 PK 한 행이다.

**코드가 쓰는 곳**

| 언제 | 코드 | 결과 |
|---|---|---|
| 분석이 끝나 콜백 본문을 커밋한 직후 | `pipeline.profile()` 6단계 → `DbRecipientProfileStore.upsert()` | 없으면 만들고, 있으면 버전이 같거나 높을 때만 덮는다 |
| 위 저장이 실패하면 | `pipeline.profile()` | 실행 기록을 `FAILED(STORE_FAILED)` 로 되돌리고 콜백을 보내지 않는다 |
| 읽기 | `DbRecipientProfileStore.get()` | **앱 요청 경로에서는 아직 안 부른다.** 시험 · 하네스 · `drive.py` 만. 챗봇 조회 API가 이 자리에 온다 |
| 읽기 | `pipeline._log_change()` | 바뀜 요약 로그(`profile_change`) — 저장 **직전에** 한 번 읽어 이전 값과 비교한다(10-15 머지 브랜치 커밋) |
| 지우기 | `DbRecipientProfileStore.delete()` | 시험 정리용. 리뷰는 CASCADE 로 함께 |

**직접 보기**

```sql
select recipient_user_id, source_version, tag_status, prompt_version,
       jsonb_array_length(recommended_product_ids) as n30,
       preferred_tags, gift_preference_clean, guard_version, disliked_categories, updated_at
  from ai_profile.recipient_profiles order by updated_at desc;

-- 태그 없이 끝난 사람을 이유별로
select tag_status, count(*) from ai_profile.recipient_profiles group by tag_status order by 2 desc;
```

### 2.2 `profile_runs` — 실행 1건 = 1행

**한 줄로**: "무엇을 언제 어떤 카탈로그로 분석해서 무엇을 보냈나"의 기록.

**작업 큐가 아니다.** 앱은 이 표를 폴링하지 않는다. 7.6 이 오면 메모리 큐(Supervisor)에 들어가 워커가 처리하고, 이 표는 진행을 남길 뿐이다. 이 기록을 되읽는 곳은 두 곳이다.

1. **중복 접수 판정**(§2.2.2)
2. **재전송** — 저장해 둔 콜백 본문을 그대로 다시 보낸다

**왜 생겼나** — 09-22 전에는 실행 기록이 메모리에 있었다. 그래서 세 가지가 안 됐다.

- 재시작하면 콜백을 못 보낸 결과가 사라졌다.
- 같은 (수신자, 버전)이 두 번 오면 "이미 돌고 있다"를 몰랐다.
- 태그를 둘 곳이 없었다.

**열**

| 열 | 타입 · 기본 | 뜻 |
|---|---|---|
| `id` | uuid **PK**, `gen_random_uuid()` | 실행 ID. 앱은 안 쓴다 — 논리 키는 아래 두 열 |
| `recipient_user_id` · `source_version` | bigint, NOT NULL | 수신자 · 7.6 `sourceVersion`. 둘이 합쳐 **유니크** |
| `input_hash` | text, NOT NULL | 정규화한 7.6 본문의 sha256. 같은 번호에 다른 본문이 오면 달라진다 |
| `status` | text, NOT NULL | `RUNNING` · `RESULT_READY` · `DELIVERED` · `SUPERSEDED` · `FAILED` |
| `attempt` | int, `1` | 분석 시도 횟수(`RUNNING` 으로 다시 들어올 때만 +1) |
| `catalog_version_id` | uuid, NULL | 이 실행이 쓴 카탈로그 판(FK 없음) |
| `callback_payload` · `callback_hash` | jsonb · text, NULL | 7.7 본문과 그 해시. 재전송은 이 본문 그대로 |
| `callback_attempts` | int, `0` | 7.7 시도 횟수(즉시 재시도 포함) |
| `error` | jsonb, NULL | `{code, reason}`. 실패(`FAILED`)만이 아니다 — 못 보낸 채 남은 `RESULT_READY`(`CALLBACK_UNREACHABLE`) · 폐기된 `SUPERSEDED`(`CALLBACK_STALE`)에도 채운다. `DELIVERED` 면 NULL |
| `tag_status` · `prompt_version` · `validator_version` | NULL | 이 실행의 태그 단계 결과 · 판(값은 §2.1과 같음). `RESULT_READY` 때 채운다 |
| `llm_cost_usd` | numeric(12,8), NULL | 외부 API 실제 청구액(OpenRouter `usage.cost`, 달러). LLM을 안 불렀으면 NULL |
| `created_at` | timestamptz, `now()` | 접수 시각 |
| `updated_at` | timestamptz, `now()` | **저장할 때마다 갱신.** "끊긴 실행" 판정의 기준(아래) |

**DB가 지키는 규칙 하나** — `ck_profile_runs_result_has_payload`: 상태가 `RESULT_READY` · `DELIVERED` · `SUPERSEDED` 면 `callback_payload` 와 `callback_hash` 가 **반드시** 있어야 한다. "보낼 내용 없이 보냈다고 기록된 행"을 만들 수 없다.

![실행 상태](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/02-run-status.png)

<!-- fig: 02-실행-상태 -->
```mermaid
stateDiagram-v2
  [*] --> RUNNING : 7.6 접수
  RUNNING --> RESULT_READY : 풀 30개 저장
  RUNNING --> FAILED : 저장·카탈로그·업무 오류
  RESULT_READY --> DELIVERED : 7.7 200
  RESULT_READY --> SUPERSEDED : 7.7 409 · 더 새 번호 반영
  RESULT_READY --> FAILED : 7.7 4xx
  note right of RESULT_READY : 7.7 5xx → 재시도, 상태 유지
  DELIVERED --> [*]
  SUPERSEDED --> [*]
  FAILED --> [*]
```

#### 2.2.1 상태가 바뀌는 자리

| 언제 | 코드 | 상태 | 바뀌는 열 |
|---|---|---|---|
| 분석 시작 | `pipeline.profile()` 0단계 | `RUNNING` | 없으면 INSERT. 같은 번호 재분석이면 `attempt + 1`, `input_hash` 갱신 |
| 카탈로그 없음 · 처리 중 예외 · 저장 실패 | `pipeline._fail()` | `FAILED` | `error` — `NO_ACTIVE_CATALOG` · `PIPELINE_ERROR` · `STORE_FAILED` |
| 30개 확정 | `profile()` 5단계 | `RESULT_READY` | 콜백 본문 · 해시 · 카탈로그 판 · 태그 상태 · 판 · 비용. **콜백 보내기 전에 커밋** |
| 7.7 응답 | `intake._send_and_record()` | 200 `DELIVERED` · 409 `SUPERSEDED` · 4xx `FAILED` · 5xx/연결 실패 `RESULT_READY` 유지 | `callback_attempts`. 5xx면 0.5초 · 2초 뒤 최대 3회 |
| 더 새 번호가 `DELIVERED` · `SUPERSEDED` 된 직후 | `stores.save()` → `_SUPERSEDE_OLDER` | 같은 수신자의 **낮은 번호** `RESULT_READY` → `SUPERSEDED` | `error = {CALLBACK_STALE, …}`. Backend가 다시 묻지 않을 번호라 재전송 대상에서 뺀다 |
| 재전송 | `intake.resend_callback()` | 위와 같음 | 저장된 본문으로 **같은 30개**를 보낸다. 재분석 없음 |
| 앱 기동 | `stores.recover_stale_runs()` | `RUNNING` → `FAILED` | `updated_at` 이 300초(`RUNNING_STALE_S`)보다 오래된 것만 |
| `/health` | `undelivered_count()` | 읽기만 | `RESULT_READY` 행 수. 0이 정상 |

`save()` 는 언제나 같은 upsert 한 문장이다(`stores._RUN_UPSERT`). 열마다 덮는 규칙이 다르다.

- `attempt` — `RUNNING` 으로 들어올 때만 +1.
- 카탈로그 판 · 콜백 본문 · 해시 · `0006` 네 열 — 새 값이 NULL이면 기존 값을 지킨다(`coalesce`). 콜백 뒤 저장 · 재전송은 이 값을 싣고 오지 않기 때문이다.
- `callback_attempts` — 큰 쪽을 남긴다(`greatest`).
- `updated_at` — 항상 `now()`.

#### 2.2.2 중복 접수 판정

Backend는 콜백을 못 받으면 같은 `sourceVersion` 으로 다시 보낸다. 그때 `intake.dispatch()` 가 잠금 안에서 그 행을 읽고, `decide()` 가 셋 중 하나를 고른다.

| 읽은 행 | 결정 | 이유 |
|---|---|---|
| 없음 | analyze | 첫 접수 |
| `input_hash` 가 다름 | analyze | 같은 번호인데 본문이 바뀌었다 |
| `RUNNING`, 300초 이내 | skip | 지금 돌고 있다 |
| `RUNNING`, 300초 넘음 | analyze | 죽은 실행으로 본다 |
| `FAILED` | analyze | 다시 시도 |
| `RESULT_READY` · `DELIVERED` · `SUPERSEDED` | resend | 저장된 본문을 그대로 재전송 |

**잠금은 표가 아니다.** PostgreSQL **세션 advisory lock**(`stores.run_lock`)이다.

- (수신자, 버전)을 해시한 64비트 키로 `pg_try_advisory_lock` 을 건다.
- 판정부터 콜백까지 한 잠금 안에서 한다.
- 잠금 커넥션은 AUTOCOMMIT이라 트랜잭션을 열지 않는다(`idle in transaction` 없음).

**직접 보기**

```sql
select recipient_user_id, source_version, status, attempt, callback_attempts,
       error->>'code' as error_code, tag_status, prompt_version, llm_cost_usd, updated_at
  from ai_profile.profile_runs order by updated_at desc limit 20;

-- 부하 시험 · 장애 추적: 태그 단계 결과별 건수와 LLM 비용
select tag_status, count(*), sum(llm_cost_usd) as cost_usd
  from ai_profile.profile_runs where created_at > now() - interval '1 day'
 group by tag_status order by 2 desc;
```

### 2.3 `recipient_reviews` — (수신자, 상품) 1건 = 1행

**한 줄로**: 한 사람의 리뷰 ≤10. 분석마다 **통째로 교체**(스냅샷)한다.

**왜 생겼나**

- v2는 7.6 으로 리뷰(≤10)를 받는다. 별점은 소분류 편향(`category_scores`)이 되고, 글은 LLM 태그의 재료가 된다.
- 프로필 한 행에 리뷰 10개를 담을 수 없어 자식 표를 만들었다(`0005`).

**원문은 없고 정리본만 있다**

- `0005`(10-11)에는 위키 설계("7.6 입력은 저장하지 않음")에 맞춰 글 대신 **지문**(`review_hash`)만 두었다.
- `0006`(10-13, DR-039)에 **정리본**(`review_text_clean`)을 더했다. LLM 에 들어간 글과 같다(§2.4).
- 지문은 원문 기준 그대로라 "리뷰가 바뀌었나" 판정은 원문으로 한다. 원문 정본은 Backend에 있다.

**열**

| 열 | 타입 | 뜻 |
|---|---|---|
| `recipient_user_id` | bigint **PK①** · **FK** | `recipient_profiles` 의 자식. **ON DELETE CASCADE** |
| `product_id` | bigint **PK②** | 리뷰한 상품(Backend 번호). **상품당 한 행** |
| `rating` | smallint | 별점, CHECK 1~5 |
| `review_hash` | char(64) | sha256(상품 · 별점 · 정규화 원문). 별점이 바뀌면 다른 리뷰 |
| `position` | smallint | 7.6 배열 자리, CHECK 0~9(0 = 최신) |
| `review_text_clean` | text, NULL | 리뷰 글 **정리본**. 글 없음 · 의미 없음 · 인젝션 의심이면 NULL |
| `created_at` · `updated_at` | timestamptz | |

태그 근거 `ref` 의 `r1` · `r2` … 는 7.6 리뷰 순서대로 매긴 번호다(카탈로그에 없는 상품은 건너뜀). 보통 `position + 1` 이다.

**코드가 쓰는 곳**

| 언제 | 코드 | 결과 |
|---|---|---|
| 분석이 끝난 직후 | `DbRecipientProfileStore.upsert()` — 프로필과 **한 문장**(아래) | 리뷰 스냅샷 교체 |
| 읽기 | `DbRecipientProfileStore.get()` — 프로필 + 리뷰를 왕복 1번으로 | 시험 · 하네스 |
| 지우기 | 프로필 `DELETE` | FK CASCADE 로 함께 |

**저장은 왜 한 문장이고, 왜 잠금을 따로 거나**

저장은 CTE 한 문장이다(`stores._PROFILE_SAVE`).

```
p  프로필 upsert (버전 가드, RETURNING)
d  이번에 안 온 상품의 리뷰 삭제
u  리뷰 upsert (unnest 배열 다섯: 상품 · 별점 · 해시 · 자리 · 정리본)
```

- **한 문장인 이유** — 이 저장은 잠금 커넥션(AUTOCOMMIT)에서 돈다. 세 문장으로 나누면 따로따로 커밋돼 반쪽 저장이 생길 수 있다. 묶으려고 커넥션을 더 꺼내면 왕복이 5번이 되고 슬롯당 커넥션이 2개가 된다. 한 문장이면 원자적이고 왕복 1번이다.
- **가드에 막히면** `p` 가 0행이라 리뷰도 그대로다. 리뷰 하나라도 CHECK 에 걸리면 문장 전체가 실패하고, 실행 기록은 FAILED 가 된다.
- **수신자 잠금을 더 건 이유(10-13)** — 같은 사람의 두 번호 저장이 겹치면, 뒤 저장의 `d` 가 문장 시작 때의 스냅샷으로 리뷰를 본다. 그래서 앞 저장이 새로 넣은 리뷰를 못 보고 지우지 못했다(이슈 2026-10-13_1706). 지금은 문장 앞뒤로 수신자 잠금(`stores._PROFILE_LOCK`, 키 `sha256("profile:<수신자>")`)을 건다. 잠금을 얻은 **다음에** 문장이 시작되므로 앞 저장의 커밋 뒤를 본다.
  - 왕복은 1 → 3(잠금 · 저장 · 해제)으로 늘고, 슬롯당 커넥션은 그대로 1개다.
  - 기다림의 상한은 `lock_timeout` 2초다.

**직접 보기**

```sql
select recipient_user_id, product_id, rating, position, left(review_hash, 8) as hash8, review_text_clean
  from ai_profile.recipient_reviews order by 1, position;
```

### 2.4 정리본 — 무엇이 남고 무엇이 가려지나

`gift_preference_clean` · `review_text_clean` 은 `guard.clean()` 의 결과다. **LLM 프롬프트에 들어간 글과 같은 글**이라, 저장된 정리본으로 태그를 다시 뽑으면 같은 입력이 된다.

| 원문에 있던 것 | 정리본 | 예 |
|---|---|---|
| 전화번호 · 이메일 · 링크 · 주민/카드/계좌 꼴 번호 | **가림 표시** `[연락처]` · `[이메일]` · `[링크]` · `[번호]` | `010-1234-5678 로 연락 주세요` → `[연락처] 로 연락 주세요` |
| 욕설(사전 · 변형) | 그 말만 `[가림]` | |
| 의미 없는 글(`ㅋㅋㅋㅋ` 등) | NULL(별점 · 상품은 남음) | |
| 인젝션 의심 글(지시문 꼴) | NULL(글 전체를 버림) | |
| 그 밖의 글 | 정규화만(NFKC · 보이지 않는 문자 제거 · 같은 글자 4번 이상 → 3번 · 공백 정리) | `좋아요!!!!!` → `좋아요!!!` |

**주의 — 가리지 않는 것**: **주소 · 실명은 가리지 않는다**(알려진 범위). 주소는 정리본에 그대로 남는다(§11). 반대로 리뷰 글 안의 상품 바코드 · 모델 번호(숫자 12개 이상)는 `[번호]` 로 가려지는 오탐이 있다.

**가림 표시는 지우지 않고 남긴다(10-13 결정)**

- 아끼는 양이 거의 없다 — 시험 입력에서 LLM 입력 전체의 **0.3%**. 입력의 74%는 매번 같은 시스템 프롬프트다.
- 지우면 문장이 깨진다(`" 로 연락 주세요"`).
- "여기에 무언가 있었다"는 정보가 사라진다.
- 비용을 줄일 곳은 따로 있다 — 출력의 근거 문장(`evidence`) · 시스템 프롬프트 캐시 · 1~3점 리뷰 줄 · 판촉 문구.

정리 규칙이 바뀌면 `guard.GUARD_VERSION` 을 올린다(지금 `g4`). 행마다 `guard_version` 이 남아 옛 규칙의 정리본을 구분할 수 있다.

> **원문은?** 운영 DB에는 원문 그대로가 어디에도 없다(DR-039). 10-15 시험 전용 예외로, 시험 브랜치 `test/v2-raw-input-log` 에서만 원문을 **DB가 아니라 JSONL 파일과 로그에** 남긴다(설정 `PROFILING_RAW_INPUT_LOG`, 기본 꺼짐).

---

## 3. `ai_catalog` — 상품 카탈로그 세 표 (`0003`)

**한 줄로**: 7.7 로 내보낼 상품 30개를 고르는 **재료**. **앱은 읽기만 하고, 쓰는 것은 도구뿐**이다.

**왜 생겼나** — 처음(09-22)에는 카탈로그가 JSON 파일이었다. 파일로는 두 가지가 안 됐다.

- 배포 컨테이너 안에는 카탈로그 파일이 없다.
- Backend가 나중에 주는 번호 · 재고 · 조회수를 붙여 둘 자리가 없다.

**데이터가 들어오는 길**

```
Backend 전달 패키지(product-catalog-20260922-v1, JSON — 수집처 ID만 있음)
+ Backend 회신 xlsx 2종(09-25)
   → import_be_ids.py              패키지와 회신을 이름·가격으로 이어 jsonl 3개 (DB를 읽지도 쓰지도 않음)
   → load_catalog.py --package … --id-map … --category-id-map …
                                   세 표 적재 — 키에 Backend 번호를 붙여 넣는다. 번호가 없는 행이 있으면 적재 거부
   → load_catalog.py --metrics     availability · view_count 채움
앱
   → DbCatalogReader.active()      활성 버전 id 폴링(1초 TTL) → 바뀌었을 때만 상품 전체를 다시 읽어 메모리에
   → selection.select_pool()       30개 고르기
```

**번호 기준 = Backend 최신 상품 시드.** 카테고리 · 상품 번호는 Backend develop(`851ae20`, 10-15)의 시드 `V10__seed_product_catalog.sql` 이 정본이다(10-15 대조).

| | Backend 시드 | AI DB |
|---|---|---|
| 카테고리 | `categories.id` 1~67 — 대분류 1~10(뷰티 1 · 패션 2 · 카페·디저트 3 · 식품 4 · 생활 5 · 디지털·가전 6 · 취미·여가 7 · 유아·키즈 8 · 반려동물 9 · 상품권 10), 소분류 11~67(`parent_id` = 대분류 번호) | `categories.id` · `parent_id` 67개 — 번호 · 이름 · 부모 일치 |
| 상품 | `products.id` 1~4231, `category_id` = 소분류 번호, 조회수 102~49,989, 수량 전건 100 | `products.id` · `category_id` 4,231개 — 번호 · 이름 · 소분류 · 가격 · 조회수 일치 (수량은 받지 않음) |

**Backend와 주고받는 번호는 언제나 이 Backend 번호다**(7.6 비선호 · 리뷰 상품, 7.7 추천, 별점 누적 · 비선호 사본의 `category_id`). `0008` 부터 이 번호가 **표의 키 그대로**다(`categories.id` · `products.id`). 패키지의 수집처 상품 ID 는 `products.source_product_id`(키 아님)에 원본 추적용으로만 남는다.

### 3.1 `catalog_versions` — 적재 1회 = 1행

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | uuid **PK** | 이 값이 `profile_runs.catalog_version_id` 가 된다 — "그때 어떤 카탈로그로 골랐나" |
| `package_id` | text | 전달 패키지 이름. **상품을 이 이름으로 묶는다**(§5) |
| `taxonomy_version` | text | 분류 버전(`2026-09-15.final57`) |
| `product_count` · `category_count` | int | 패키지가 선언한 수 |
| `source_sha256` | jsonb | 패키지 원본 파일 해시 |
| `is_active` | boolean | **활성은 늘 최대 1개**(부분 유니크 인덱스) |
| `loaded_at` | timestamptz | |

- **활성 교체는 트랜잭션 하나다.** 새 버전 · 카테고리 · 상품을 넣고, 같은 트랜잭션에서 활성을 옛 행 → 새 행으로 바꾼다.
- **앱은 재시작 없이 따라온다.** 1초(`CATALOG_POLL_TTL_S`)마다 활성 id를 묻고, 바뀌었을 때만 상품을 다시 읽는다.

### 3.2 `categories` — 대분류 10 · 소분류 57

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | bigint **PK** | **Backend `categories.id`(1~67).** 예: `13` 향수. 7.6 비선호 `categoryId` 가 이 값(대분류 1~10) |
| `parent_id` | bigint **FK → 자기 자신** | **Backend `parent_id`.** 소분류만 값이 있다(예 13 향수 → `1` 뷰티) |
| `name` | text | Backend 이름과 같다(예 `향수`) |
| `level` | smallint | 1 대분류 · 2 소분류 |
| `product_count` | int | 소분류의 상품 수(예 13 향수 = 76) |
| `taxonomy_version` · `updated_at` | | |

- CHECK 가 계층을 강제한다 — `level IN (1,2)`, "대분류는 부모가 없고 소분류는 반드시 있다", `id > 0`.
- **비선호는 대분류로 온다(09-27 결정).** 앱은 상품마다 소분류와 그 부모 대분류를 함께 읽는다. 그래서 대분류 하나를 고르면 그 아래 소분류 상품이 전부 빠진다.

### 3.3 `products` — 4,231건

| 열 | 타입 | 뜻 |
|---|---|---|
| `id` | bigint **PK** | **Backend `products.id`(1~4231).** 예: `399` 조말론런던 코롱 30ML(소분류 13 향수 · 110,000원 · 조회수 49,317). 7.7 로 이 번호를 보낸다 |
| `name` · `brand` · `product_kind` · `description` | text | 이름 · 브랜드는 Backend와 같다. `product_kind` 는 태그 추출 프롬프트의 "종류" |
| `category_id` | bigint **FK → categories** | **Backend `category_id`** — 소분류 번호(예 `13`) |
| `source_product_id` | text, NULL | 패키지의 수집처 상품 ID. **키 아님** — 원본 추적 · 옛 형식 상품 벡터 연결용, Backend와 주고받지 않는다 |
| `product_type` | text | `Shipping` 3,824 · `Voucher` 405 · `Pickup` 2 |
| `attributes` | jsonb | |
| `unit_price` · `list_price` · `currency` | | 가격(정가는 확인 안 된 4건이 NULL) |
| `stock_quantity` | int, NULL | 받지 않음(전건 NULL). Backend 시드 수량은 전건 100 |
| `availability` | text | `available` · `unavailable` · `unknown`. 지금 전건 `available` |
| `view_count` | int | Backend `views` 와 같다(102 ~ 49,989). 인기순 정렬 키 |
| `source_provider` · `source_product_url` · `source_image_url` · `image_asset_id` | text | |
| `package_id` | text | 어느 적재분인지 |
| `updated_at` | timestamptz | |

- **재적재해도 덮지 않는 열이 둘** — `availability` · `view_count`. Backend 회신(`--metrics`)이 채우는 자리라서다.
- **앱이 실제로 쓰는 열은 몇 개뿐이다** — Backend 번호 · 이름 · 브랜드 · 설명 · 종류 · 소분류/대분류 번호와 이름 · 가격 · 재고 상태 · 조회수 · `updated_at`. 나머지는 보관용이다.

**코드가 세 표를 쓰는 곳**

| 언제 | 코드 | 표 |
|---|---|---|
| 카탈로그 적재 | `load_catalog.py load()` — 트랜잭션 하나 | 셋 다 |
| 재고 · 조회수 반영 | `load_catalog.py --metrics` | `products` |
| 앱 기동 · `/health` · 7.6 접수 · 분석 시작 | `DbCatalogReader.active()` — 활성 id만(1초 TTL) | `catalog_versions` |
| 활성 버전이 바뀌었을 때만 | `DbCatalogReader._load()` — 버전 + 상품 + 소분류 + 대분류를 한 문장으로 | 셋 다 |
| 임베딩을 켤 때 기동 1회 | `embedding.ProductSearchEmbedding()` — 검색기 벡터(파일)를 Backend 번호에 잇는다 | `products` |

**직접 보기**

```sql
select id, package_id, taxonomy_version, product_count, is_active, loaded_at from ai_catalog.catalog_versions;
select level, count(*), min(id), max(id) from ai_catalog.categories group by level;
select availability, count(*), min(id), max(id) from ai_catalog.products group by availability;
```

---

## 4. 코드 ↔ 표 한 장

### 4.1 요청 한 건이 DB를 만지는 순서

```
7.6 접수(HTTP)  catalog.active()          활성 카탈로그 id (1초 안이면 캐시). 없으면 503
슬롯 안         store.run_lock()           (수신자, 버전) advisory lock — AUTOCOMMIT 커넥션 하나를 끝까지
                store.get_run()            실행 기록 한 행 → 판정: analyze / resend / skip
                store.save(RUNNING)        실행 기록 upsert
                catalog.active()           카탈로그 판 확인, 바뀌었으면 다시 읽기
                store.save(RESULT_READY)   콜백 본문 · 태그 상태 · 판 · 비용 커밋 — 콜백보다 먼저
                recipient_store.upsert()   수신자 잠금 → 프로필 1행 + 리뷰 ≤10행 한 문장 → 해제
7.7 콜백(HTTP)  store.save(최종 상태)      DELIVERED / SUPERSEDED / FAILED / RESULT_READY
                잠금 해제
```

### 4.2 코드 × 표

칸은 그 코드가 그 표에 하는 일이다. 빈 칸은 안 건드린다.

| 코드 | `profile_runs` | `recipient_profiles` | `recipient_reviews` | 카탈로그 3표 | `alembic_version` |
|---|---|---|---|---|---|
| 기동 `main.lifespan` | 오래된 RUNNING → FAILED | | | 활성 id + 전체 로드 | 읽기(없으면 기동 실패) |
| `/health` | RESULT_READY 수 | | | 활성 id | 읽기 |
| 7.6 접수 | | | | 활성 id(없으면 503) | |
| 슬롯 `intake.dispatch` | 잠금 · 한 행 읽기 | | | | |
| 분석 `pipeline.profile` | RUNNING → RESULT_READY / FAILED | upsert(낮은 번호 무시) | 삭제 · upsert(같은 문장) | 활성 id(바뀌면 재로드) | |
| 7.7 뒤 `_send_and_record` | 최종 상태 | | | | |
| `load_catalog.py` | | | | 적재 · 번호 · 재고 | |
| 시험 도구(`drive` · 하네스 · bench) | 읽기 · 자기 번호대 삭제 | 읽기 · 자기 번호대 삭제 | (CASCADE) | 읽기 | |
| `alembic upgrade head` | DDL | DDL | DDL | DDL | 쓰기 |

**규칙 셋**

1. **앱은 `ai_catalog` 를 읽기만 한다.** 쓰는 것은 `load_catalog.py` 뿐이다.
2. **`ai_profile` 은 앱만 쓴다.** 도구는 시험 정리만 한다.
3. **표 구조(DDL)는 alembic만 바꾼다.**

![코드와 표](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/emet/profiling-v2-db-erd/03-code-tables.png)

<!-- fig: 03-코드-상호작용 -->
```mermaid
flowchart LR
  subgraph app["ai-app"]
    direction TB
    A1["접수 · /health<br/>intake · main"]
    A2["처리 (워커)<br/>dispatch → profile → 콜백"]
    C["DbCatalogReader<br/>활성 버전 캐시"]
  end
  subgraph tools["앱 밖"]
    direction TB
    T1["load_catalog.py"]
    T3["alembic upgrade head"]
    T2["be_integration · 하네스<br/>drive · scenario_callback30"]
  end
  subgraph db["PostgreSQL ai_chat"]
    direction TB
    R[("profile_runs")]
    P[("recipient_profiles")]
    RV[("recipient_reviews")]
    V[("catalog_versions")]
    K[("categories")]
    D[("products")]
    M[("alembic_version")]
  end
  A1 --> C
  A1 --> R
  A1 --> M
  A2 --> C
  A2 --> R
  A2 --> P
  A2 --> RV
  C --> V
  C --> K
  C --> D
  T1 --> V
  T1 --> K
  T1 --> D
  T2 --> R
  T2 --> P
  T2 --> RV
  T3 --> M
```

---

## 5. 관계 — FK인 것과 FK가 아닌 것

FK(외래 키)는 "이 값은 저 표에 반드시 있어야 한다"를 DB가 강제하는 것이다. **진짜 FK는 셋뿐이다.**

| FK | 뜻 |
|---|---|
| `products.category_id → categories.id` | 없는 카테고리의 상품을 넣을 수 없다 |
| `categories.parent_id → categories.id` | 없는 대분류 밑에 소분류를 달 수 없다 |
| `recipient_reviews.recipient_user_id → recipient_profiles` | 프로필 없는 리뷰를 넣을 수 없다. **ON DELETE CASCADE** |

**나머지는 일부러 FK를 걸지 않았다.**

| 연결 | 왜 FK가 아닌가 |
|---|---|
| `profile_runs.catalog_version_id → catalog_versions` | 감사 기록이다. 옛 카탈로그를 지워도 실행 기록은 남아야 한다 |
| `recipient_profiles.catalog_version_id → catalog_versions` | 같은 이유 |
| `products.package_id → catalog_versions.package_id` | 상품은 버전 행이 아니라 "적재분"에 속한다. 앱은 이 열로 활성 버전과 상품을 한 문장에서 조인한다. `catalog_versions.package_id` 는 **유니크가 아니다** — 같은 패키지를 다시 적재하면 버전 행이 둘이 되고, 상품은 `source_product_id` 로 덮인다(그림의 `\|\|` 는 "활성 버전 기준 하나"라는 뜻) |
| `profile_runs ↔ recipient_profiles`(수신자 번호) | 둘 다 Backend 번호를 쓴다. 실행은 있는데 프로필이 없을 수 있다(FAILED) |
| `recommended_product_ids[] → products` | jsonb 배열 안이라 FK를 걸 수 없다. 이미 보낸 번호의 기록이다 |
| `recipient_reviews.product_id → products` | 우리 카탈로그에 없는 상품의 리뷰도 행으로는 남는다(편향 · 프롬프트에서는 빠짐) |
| `categories.id` · `products.id` → Backend | 같은 번호지만 다른 DB(MySQL)다. DB끼리는 FK를 못 건다 |

---

## 6. 키 · 인덱스 · 제약

| 표 | PK | 유니크 | 인덱스 | CHECK |
|---|---|---|---|---|
| `recipient_profiles` | `recipient_user_id` | | GIN `preferred_tags` | 추천 ≤30 |
| `recipient_reviews` | (수신자, 상품) | | | 별점 1~5 · 자리 0~9 |
| `profile_runs` | `id` | (수신자, 버전) `unique_profile_source` | | 상태 5값 · `attempt ≥ 1` · `callback_attempts ≥ 0` · **결과 상태면 본문 · 해시 필수** |
| `catalog_versions` | `id` | 활성 1개(부분 유니크) | | |
| `categories` | `id`(Backend 번호) | | 부모 | `level` 1·2 · 대분류만 부모 없음 · `id > 0` |
| `products` | `id`(Backend 번호) | | 카테고리 · 조회수 | 가격 ≥0 · `product_type` 3값 · `availability` 3값 · `id > 0` |

제약의 목적은 **"코드가 실수해도 DB가 막는다"** 이다. 예를 들어 같은 (수신자, 버전)을 두 번 INSERT하면 유니크에 걸린다. 그래서 `save()` 는 upsert다.

### 6.1 계정과 권한 (`0007`)

`0006` 부터 사람마다 정리본 글을 보관하므로, 앱 계정의 권한을 하는 일만큼으로 줄였다.

| 계정 | 누가 | 권한 |
|---|---|---|
| 소유자 `ai_user` | 마이그레이션 · 카탈로그 적재 · 시험 | 전부 |
| **`ai_app`** | 앱 | `ai_profile` 세 표 읽기 · 쓰기 · 삭제 / `ai_catalog` 세 표 **읽기만** / `alembic_version` 읽기. 스키마 생성 · TRUNCATE 없음 |

- **비밀번호는 코드에 없다.** `0007` 을 돌릴 때 `PROFILING_APP_DB_PASSWORD` 가 있으면 그 비밀번호로 로그인 가능, 없으면 로그인 불가로 만든다(운영자가 나중에 `ALTER ROLE ai_app LOGIN PASSWORD '…'`).
- **슈퍼유저 거부.** `PROFILING_DB_REFUSE_SUPERUSER=true`(compose · 서버)면 앱이 슈퍼유저로 접속할 때 기동하지 않는다.
- 앞으로 만드는 표에도 `ai_app` 권한이 자동으로 붙는다(기본 권한).

```sql
select t, has_table_privilege('ai_app', t, 'INSERT') as can_write
  from unnest(array['ai_profile.recipient_profiles', 'ai_catalog.products']) t;
```

### 6.2 접속 설정 — 풀 크기와 시간 상한

| 설정(`PROFILING_`) | 기본 | 왜 |
|---|---|---|
| `DB_POOL_SIZE` | 슬롯 + `IO_THREADS` | 슬롯마다 잠금 커넥션 1개를 **분석 내내**(LLM 대기 포함) 쥔다. 모자라면 기동 거부 |
| `DB_MAX_OVERFLOW` | 2 | 기동 때 적재 등 잠깐 더 쓰는 몫 |
| `DB_POOL_TIMEOUT_S` | 10초 | 풀이 다 찼을 때 기다리는 상한 |
| `DB_STATEMENT_TIMEOUT_MS` | 5000 | 멈춘 문장이 슬롯을 영영 잡지 않게 |
| `DB_LOCK_TIMEOUT_MS` | 2000 | 잠금 대기 상한(수신자 저장 잠금 포함) |
| `DB_IDLE_IN_TX_TIMEOUT_MS` | 60000 | 트랜잭션을 연 채 쉬는 세션을 끊는 안전망 |
| `DB_CONNECT_TIMEOUT_S` | 5 | 접속 상한 |
| `PROFILING_MIGRATE_LOCK_TIMEOUT`(alembic) | `5s` | 마이그레이션이 표 잠금을 오래 기다려 앱 쿼리가 줄줄이 멈추는 것을 막는다 |

- 시간 상한은 접속 옵션(`-c statement_timeout=…`)으로 세션마다 건다. PgBouncer(트랜잭션 모드)를 쓰면 `ALTER ROLE ai_app SET …` 으로 옮긴다.
- 기동 로그 한 줄에 계정 · 풀 · 상한이 찍힌다. 예: `DB 연결 … migration=0007 user=ai_app pool=8+2 timeout=10s statement=5000ms lock=2000ms`.

### 6.3 DB 안의 열 주석이 코드와 어긋난 곳 (10-15 검토 · 동작 영향 없음)

`\d+` 나 DB 도구로 열 주석(`COMMENT ON`)을 보면 아래 다섯 곳이 지금 코드와 다르다. **동작에는 영향이 없다**(주석일 뿐). 고치려면 `0004` 처럼 주석만 바꾸는 마이그레이션을 `0008` 에 묶는다. 그 전까지는 **이 문서가 맞다.**

| 표.열 | DB 주석 | 실제 |
|---|---|---|
| `profile_runs.error` | `{code, message, …}`. FAILED 외에는 NULL | `{code, reason}`. 미전달 `RESULT_READY` · `SUPERSEDED` 에도 채움(§2.2) |
| `profile_runs.callback_attempts` | 최초 1 + 재시도 ≤3 | 한 번 보낼 때 최대 3회(최초 1 + 재시도 2) |
| `profile_runs.status` | RUNNING → RESULT_READY → DELIVERED \| SUPERSEDED | 낮은 번호 정리로도 `SUPERSEDED` 가 된다(§2.2.1) |
| `profile_runs.catalog_version_id` | … FK 없음 (§16.1) | `§16.1` 은 옛 설계 문서 절 — 이 문서 §5 |
| `recipient_reviews`(표 주석) | 원문 없이 상품·별점·지문·자리만 | `0006` 부터 정리본 `review_text_clean` 도 있다 |

`ai_catalog` 쪽 어긋남 넷(Backend 번호 'NULL' 둘 · `availability` · `view_count`)은 `0008` 이 고쳤다. `ai_catalog` 세 표에는 **표 주석이 없다**(열 주석만). `ai_profile` 세 표에는 있다.

---

## 7. 바깥과의 번호 대응

| 우리 열 | 바깥 | 상태 |
|---|---|---|
| `recipient_user_id` | Backend `users.id` | 그대로 쓴다 |
| `products.id` · `category_id` | Backend `products.id` · `category_id` | **같은 번호(표의 키)**, BE 최신 시드(V10, `851ae20`)와 일치 — 7.7 로 이 번호를 보낸다 |
| `categories.id` · `parent_id` | Backend `categories.id` · `parent_id` | **같은 번호(표의 키)**, BE 최신 시드와 일치 — 7.6 비선호 번호(대분류 1~10) |
| `products.source_product_id` | (패키지 수집처 ID) | 키 아님. Backend와 주고받지 않는다 |
| `catalog_versions.id` | (AI 내부) | 7.7 에 안 나간다 |
| (없음) | 팀원 검색기 `snapshotId` | 대응표 없음 — 검색 연결 때 정한다 |

`0008` 부터 **임시 번호는 없다.** 표의 키가 Backend 번호라 번호 없는 상품은 적재 자체가 안 된다(`load_catalog.py` 가 거부). 그래서 `/health` 의 `provisional_ids` 표시도 없앴다.

---

## 8. 자주 헷갈리는 것

**`profile_runs` 는 작업 큐인가?**
아니다. 앱은 이 표를 폴링하지 않는다. 일은 메모리 큐(상한 200)에서 워커가 처리하고, 이 표는 기록일 뿐이다.

**수신자 번호 · 상품 번호는 왜 우리가 안 만드나?**
Backend가 정본이다. 7.6 · 7.7 의 번호가 전부 Backend 번호여야 Backend가 알아듣는다.

**`sourceVersion` 은 누가 올리나?**
Backend다. Backend는 바뀐 사람에게 7.6 을 보낼 때 번호를 올린다. 같은 번호가 다시 오면 재전송(재분석 없음), 새 번호면 새 실행 행이다.

**콜백 본문은 왜 DB에 저장하나?**
못 보냈을 때 **같은 본문**을 다시 보내려고. 다시 분석하면 카탈로그가 바뀌어 다른 30개가 나올 수 있다.

**원문을 저장하지 않는데 챗봇은 무엇을 읽나?**
정리본이다(§2.4). 뜻은 그대로이고 연락처 · 번호 · 이메일 · 욕설만 가려져 있다. 원문 정본은 Backend에 있다.

**태그가 `[]` 이면 실패인가?**
`tag_status` 를 본다(§2.1). 신호 없음 · 추출기 꺼짐 · 검증기가 전부 버림 · LLM 실패 중 하나다. 실패해도 30개는 태그 없이 골라 보낸다.

**`updated_at` 은 왜 중요한가?**
RUNNING 이 300초 넘게 그대로면 "죽은 실행"으로 본다. 중복 판정은 다시 분석하고, 기동 정리는 FAILED 로 내린다.

**카탈로그를 새로 넣으면 앱을 재시작해야 하나?**
아니다. 1초마다 활성 id를 묻고 바뀌면 다시 읽는다.

**`availability = unknown` 은 품절인가?**
아니다. "재고 정보 없음"이다. 추천에서 빼는 것은 `unavailable` 뿐이다.

**리뷰한 상품은 왜 추천에 안 나오나?**
이미 받은 선물이라서다(10-12 결정). 그 상품의 별점과 태그는 취향 신호로 그대로 쓴다.

**통합 시험이 DB를 건드리나?**
그렇다. 같은 DB에 직접 쓰고 지운다. 503 시험은 활성 카탈로그를 잠깐 꺼다 되돌린다. 나누고 싶으면 시험 때 `PROFILING_DATABASE_URL` 을 다른 DB로 준다.

**표를 바꾸고 싶으면?**
`alembic/versions/` 에 새 리비전을 만든다(다음 `0009`). 열 주석 하나도 마이그레이션으로 한다. 되돌릴 수 있게 작게 쓴다.
새 마이그레이션을 더하면 `main.EXPECTED_MIGRATION`(지금 `"0008"`)도 **같은 커밋에서** 올린다. 안 올리면 새 DB에서 앱이 기동을 거부하거나(`STRICT_STARTUP=true`) `/readyz` 가 503 이 된다.

**시각은 왜 UTC인가?**
컨테이너가 `TZ=UTC` 이고 시각 열은 DB `now()` 가 채운다. 시간 비교가 전부 DB 시각 기준이다.

**지금 상태는 어디서 보나?**
`curl :8000/health` — 활성 카탈로그(`catalog.*`), DB 연결 · 마이그레이션 판 · 미전달 수(`store.*`). 표는 각 절의 "직접 보기" SQL로.

**공유 로컬 DB에서 시험끼리 서로 지우지 않으려면?**
도구마다 수신자 번호대를 나눠 그 범위만 지운다. 같은 번호대를 쓰는 둘을 **동시에** 돌리면 서로의 행을 지운다.

| 수신자 번호 | 누가 | 지우는 범위 |
|---|---|---|
| 1 · 2 | BE 연동 드라이버(`drive_v07.py reset`) · BE 콘솔 | 1 · 2 통째로 |
| 990,001 ~ 990,011 | 통합 시험(`test_db_stores` · `test_e2e_app`) | 시험마다 그 번호 |
| 9,000,001 ~ | 통합 시험(`test_db_recipient_profiles`) | 그 번호 |
| 9,100,000 ~ | 로컬 실측 하네스(`e2e_v2.py`) | 그 범위 |
| 9,300,000 ~ 9,319,999 | 30개 콜백 검증 하네스 + 그 통합 시험 | 그 범위 |
| 9,400,000 ~ 9,401,010 | 시간 백분위 측정(`tools/bench/percentiles.py`) | 그 범위 |
| 9,500,001 ~ 9,500,010 | 통합 시험(`test_db_app_role`) | 그 범위 |
| 9,700,001 ~ 9,720,000 | 부하 시험(`tools/loadtest`) | 시나리오마다 그 구간 |

---

## 9. 팀원 검색기 표 (참고 — 소관이 다름)

**우리 DB에는 `ai_search` 스키마가 없다.** 팀원의 옛 워크벤치(`workbench/dylan/schema.sql`)가 같은 DB 이름에 `ai_search.products`(열 6개)를 만들도록 되어 있었고, 우리 초기 코드가 그 이름을 참조했던 흔적이다. 지금 팀원 검색 서비스(`product-search/`)는 **DB를 쓰지 않는다**(파일 스냅샷).

우리 코드에 남은 참조는 셋이고 정리 예정이다 — `SearchResult.catalog_version_id` 주석, `fetch_export.py --compare-db`, 그 시험.

---

## 10. 아직 없는 것

| 무엇 | 언제 | 메모 |
|---|---|---|
| **챗봇 조회 API** | 다음 작업 | DB는 `0006` 으로 준비됨. 제안서 「AI 챗봇 프로필 조회 API」 v0.2(AI 팀 비공개 폴더) |
| **탈퇴 · 동의 철회 시 삭제** | 팀 논의(OPEN-13) | `delete()` 는 있지만 앱이 부르지 않음. `profile_runs` 삭제 · 끝점 없음 |
| 리뷰별 추출 결과 캐시(`extraction`) | 같은 `review_hash` 면 LLM을 다시 안 부르게 | `0009` 후보. 지금은 사람 단위로 매번 뽑는다 |
| `profile_runs.status` 인덱스 · 보관 정책 | 실행 기록이 쌓여 `/health` 집계가 느려질 때 | `0009` 후보(§11) |
| `vocab_version`(태그 어휘 판) | 어휘를 고정 목록으로 관리할 때 | `0009` 후보 |
| `recipient_profiles.profile_run_id`(FK) | 급하지 않음 | (수신자, 버전)으로 실행 기록을 찾을 수 있다 |
| 임베딩 표(pgvector) | 서비스 반영 때 | 지금 상품 벡터는 검색기의 **파일**이고 앱은 `EMBEDDING_DIR` 로 읽는다. 모델 라이선스(CC BY-NC) 확인 뒤 결정 |
| Backend 번호 · 재고 · 조회수 다시 채우기 | 다음 Backend 회신 때 | 7.9 export 자동 경로는 아직 안 씀 |

---

## 11. 운영 합병 검토(10-15) — DB 관련 지적 (조치 전)

팀원 브랜치(검색 · 챗봇)와 우리 `feat/v2-profiling-merge`(f275ca8)를 로컬에서 main 에 합쳐 보고, 운영에 올라가면 무엇이 빠지는지 검토했다.

- 충돌은 루트 README 한 곳뿐이었다.
- 합친 트리에서 profiling 단위 시험 339개가 통과했다.
- 지적마다 반박 검증을 한 번씩 거쳤다.

이 절은 그중 **DB에 관한 것만** 모았다. 전체 결과는 운영 합병 검토 보고서에 있다.

### 11.1 중 — 먼저 볼 것

**① 기동 때 마이그레이션 판을 비교하지 않는다**
- `main._connect_db` 는 `alembic_version` 을 읽어 **로그에만** 남긴다. 코드가 기대하는 `0007` 과 비교하지 않는다.
- 소유자 계정으로 옛 DB(0004 · 0005)에 붙으면 이렇게 된다: 7.6 은 202 로 받음 → RUNNING 저장이 "열 없음"으로 실패 → **콜백이 안 나감.** 그런데 `/health` 는 정상(`store.connected=true`)이다.
- `ai_app` 으로 붙으면 `0007` 전 DB에서는 권한 부족으로 기동이 거부된다. 다만 이것은 head가 마침 권한 마이그레이션이라 생긴 **우연**이다. `0008` 부터는 이 보호가 없다.
- **할 일**: 기동 때 head 비교(다르면 거부), `/health` 에 판 일치 여부.
- **조치함(10-15, 머지 브랜치 `fee97bd`, 10-15 푸시)**: `main.EXPECTED_MIGRATION = "0008"` 과 비교해 `STRICT_STARTUP=true` 면 기동 거부, 아니면 경고. `/readyz` 는 판이 다르면 503, `/health` 에 `migration_expected` 를 더한다.

**② compose 의 DB 포트가 열려 있고 비밀번호가 고정이다**
- DB 5432 를 모든 인터페이스에 연다. 소유자 계정 비밀번호가 로컬 compose 의 공개 기본값으로 고정돼 있다.
- `PROFILING_APP_DB_PASSWORD` · `SERVICE_TOKEN` 은 값이 없으면 공개 기본값으로 대체된다. 기본값이면 기동을 막는 검사가 없다.
- **합병 때문에 생긴 문제는 아니다.** v1 main 부터 같았고, 합병본은 `ai_app` + 슈퍼유저 거부로 오히려 나아졌다.
- 앱 8000 은 BE가 불러야 하므로 열어 둔다(보안 그룹으로 BE만 허용).
- **할 일**: 운영 compose · env 에서 DB 포트 닫기, 비밀번호 주입, 기본값이면 기동 거부.
- **조치함(10-15, 같은 커밋)**: `PROFILING_STRICT_STARTUP=true` 가 기본 토큰 · 기본 DB 비밀번호 · `CATALOG_SOURCE≠db` 면 기동을 거부한다. DB 포트 · 비밀번호 주입은 인프라 전달 문서(v0.1, 미전달)에 넣었다.

**③ 정리본에 주소가 남는다**
- 가드레일 g4가 가리는 것은 이메일 · 링크 · 주민번호 · 긴 숫자 · 전화번호뿐이다. **주소는 정리본에 그대로 남는다.** 태그를 켜면 외부 LLM 으로도 나간다.
- 이미 알려진 범위다(가드레일 시험결과 §5, DR-039 이유 2).
- 반대로 상품 바코드 · 모델 번호가 `[번호]` 로 가려지는 오탐이 있다.
- **할 일**: 주소 패턴을 넣을지 결정(넣으면 `guard_version` g5).

### 11.2 하 — 알아 둘 것

| 지적 | 내용 | 할 일 |
|---|---|---|
| `/health` 미전달 수가 실행 기록을 전부 훑는다 | `status` 인덱스 · 보관 정책이 없다. 6개월 12만 행이면 수십 MB 라 지금은 작다(추정). 수백만 행이 되어 5초를 넘기면 `/health` 가 DB 끊김으로 보이고 BE가 틱을 건너뛴다 | `0008` 후보 · 시나리오 v2.0 M(12만 행)으로 실측 |
| 풀 계산에 카탈로그 폴링 커넥션이 빠져 있다 | 슬롯은 잠금 커넥션을 쥔 채 하나를 더 꺼낸다. 기본값(12 + 2)에서는 고갈되지 않는다. 그러나 풀을 딱 슬롯 + IO 로 맞추면 시간 초과가 날 수 있고, 그것이 **"활성 카탈로그 없음"으로 잘못 분류**된다 | 기동 검사를 `<=` 로, 시간 초과는 따로 분류 |
| 리뷰를 고치거나 지워도 정리본이 남는다 | BE 리뷰 수정 · 삭제는 재분석을 안 건다(요청서 v1.2 합의, v3). 다음 7.6 까지 옛 별점 · 정리본이 남는다 | v3 연동 때 |
| 탈퇴 시 삭제 경로가 없다 | OPEN-13 미결 | 팀 결정 |
| 바뀜 요약 로그로 분석 1건당 DB 읽기가 1번 는다 | 10-15 머지 브랜치에 커밋(`fdd138f`). 그 전에 잰 부하 시험은 이 읽기 1번만큼 적게 잰 것 | 다음 부하 시험에서 다시 잼 |

### 11.3 DB 밖이지만 DB 결과를 바꾸는 것

- **배포 compose 에 v2 태그 설정이 없다.** `ai-app` 환경에 `PROFILING_TAGGER` · `TAG_SPEC` · `TAGGER_MODEL` · `OPENROUTER_API_KEY` 가 없다. 그대로 올리면 `TAGGER=none` 으로 뜬다. 그러면 `preferred_tags` 는 비고 `tag_status` 는 `off` 가 된다.
- **이미지에 임베딩 자산이 없다.** 임베딩이 꺼지면 태그는 **저장만** 되고 추천 30개에는 반영되지 않는다.
- 운영에서 `tag_status` 에 `off` 가 보이면 이 두 가지부터 확인한다.

---

## 부록 A. 변경 이력

| 날짜 | 바뀐 것 |
|---|---|
| 09-28 | 처음 판. `ai_profile` 2표 + `ai_catalog` 3표 + 장부(다섯) |
| 10-11 | `0005` 리뷰 신호 — `recipient_profiles` 에 `gift_preference_hash` · `category_scores`, `recipient_reviews` 표. 원문 대신 해시(결정 B) |
| 10-12 | 스키마 그대로. 쓰는 방식이 바뀜 — ① 태그 추출기를 켜면 `preferred_tags` 에 LLM 태그 ② 앱이 `products.product_kind` 를 읽음 ③ 30개는 D로 고르고 리뷰한 상품을 뺌 ④ 임베딩을 켜면 기동 때 `products` 번호 대응을 읽음 ⑤ 시험 도구별 수신자 번호대(§8) |
| 10-13 | `0006` 챗봇 조회용 프로필 데이터(DR-039 · DR-040) — 정리본(가림 표시 유지) · 축이 붙은 `preferred_tags` · `disliked_tags` 삭제 · `tag_status` · 판 이름 · 추천 30개 · 실행 기록에 태그 상태 · 판 · 비용 |
| 10-13 | DB 검토 반영 — ① 수신자 저장 잠금(지운 리뷰가 남던 결함, 이슈 2026-10-13_1706) ② `0007` 앱 전용 계정 `ai_app` ③ 시간 상한(문장 5초 · 잠금 2초 · 트랜잭션 쉼 60초 · 마이그레이션 표 잠금 5초) ④ 풀 크기 = 슬롯 + `IO_THREADS`, 모자라면 기동 거부 |
| 10-15 | **`0008` 카탈로그 키 = Backend 번호**(머지 브랜치 `2917c59`, 10-15 푸시) — `categories.id` · `parent_id`, `products.id` · `category_id`, 수집처 카테고리 키 삭제 · `source_product_id` 는 키 아닌 열, 임시 번호 · `provisional_ids` 삭제, 적재는 번호표 필수. 실제 4,231 데이터 이전 · 빈 DB 위아래 · 시험 419 통과 |
| 10-15 | **번호를 Backend 최신 상품 시드 기준으로** — §3 에 BE 시드(develop `851ae20` V10) 대조표, `categories` · `products` 예시를 BE 번호로(13 향수 · 399 상품), `source_*` 는 AI 내부 적재 키로 정리, §7 대응표 |
| 10-15 | **실제 DB 대조 검토** — 0007 을 빈 DB에 올려 열 78 · 제약 25 · 인덱스 14를 뽑아 이 문서와 맞춤. 열 · 타입 · 기본값 · 제약은 일치. 고친 것: `error` 열 뜻(미전달 · 폐기에도 채움) · 낮은 번호 `SUPERSEDED` 정리(§2.2.1 · 그림 02) · `package_id` 유니크 아님(§5) · DB 열 주석 어긋남 9곳(§6.3) · §11 조치 상황 · 한글판 한글판(전달용 문서) |
| 10-15 | 스키마 그대로. ① 바뀜 요약 로그(`profile_change`, 머지 브랜치 `fdd138f`)가 저장 직전 프로필을 한 번 읽음 ② DR-039 시험 전용 예외 — 원문은 DB가 아니라 시험 JSONL에만 ③ 운영 합병 검토의 DB 지적(§11) ④ 이 문서 가독성 정리(절 번호는 그대로) |

**행 수 기록**: 09-25 기준 상품 4,231 · 카테고리 67 · 활성 카탈로그 1. 10-12 기준 `ai_profile` 세 표 0행(시험 도구는 자기 번호대만 쓰고 지운다).

## 부록 B. 시험

| 대상 | 시험 |
|---|---|
| `recipient_profiles` | `tests/integration/test_db_recipient_profiles.py`(스키마 · 열 순서 · 버전 가드) · `test_db_stores.py::test_profile_store_upsert_get_delete_and_version_guard` · `::test_pipeline_writes_both_tables` · `::test_pipeline_with_tagger_stores_chatbot_profile_data`(정리본 · 축 태그 · 상태 · 판 · 30개 · 비용, 원문 전화번호가 어디에도 없음) · `tests/unit/test_recipient_profile.py` |
| `profile_runs` | `test_db_stores.py`(생애주기 · attempt · run_lock · recover_stale_runs · undelivered_count · 0004 주석 · 0006 열) · `test_db_recipient_profiles.py::test_profile_runs_*` · `test_e2e_app.py`(진짜 HTTP로 500 → 200 재시도 뒤 `DELIVERED`) |
| `recipient_reviews` | `test_db_stores.py::test_profile_store_*`(스냅샷 교체 · 낮은 번호 무시 · 원자성 · CASCADE · **겹친 두 번호 저장에도 지운 리뷰가 안 남음**) · `::test_pipeline_with_reviews_writes_scores_and_review_rows` · `test_db_recipient_profiles.py::test_recipient_reviews_*` · `::test_no_raw_text_columns_stored` · 하네스 필수 검사 "원문 그대로는 없고 정리본만 있음" |
| `ai_catalog` | `tests/integration/test_db_catalog.py` · `test_db_catalog_reader.py` · `tests/unit/test_load_catalog.py` |
| 계정 · 권한 | `tests/integration/test_db_app_role.py`(`SET ROLE ai_app` 으로 운영 경로를 실제로 돌리고, 카탈로그 쓰기 · 표 만들기 · TRUNCATE 거부 확인) |
