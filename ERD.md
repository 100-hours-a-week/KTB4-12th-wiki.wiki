# 선잘알 ERD 설계 v0.1

> 작성일: 2026-08-24  
> 상태: 기획 검토용 초안 — API와 화면이 확정되면 v0.2에서 물리 DDL을 고정합니다.  
> 기준 기능: Anti-Wishlist, 실시간 중복 방지, 단체 선물, AI 추천·조합·메시지

## 1. 설계 범위와 전제

현재 확정 근거는 [[프로덕트 백로그|Product‐Backlog]]의 6개 유저스토리입니다. Figma와 API 명세서는 아직 예시 템플릿 단계이므로, 이 문서는 확정되지 않은 제품 정책을 DB 구조로 굳히지 않습니다.

### 확정 요구사항

- 수신자의 비선호 카테고리와 수령 이력을 추천에 반영한다.
- 같은 행사에서 이미 예약·구매·수령된 상품인지 빠르게 확인한다.
- 단체 선물 모임에서 후보, 투표, 참여 예정 금액, 공동 메시지를 관리한다.
- AI가 단일 상품 또는 예산 내 상품 조합과 메시지를 생성한다.

### v0.1 설계 가정

- 원본 데이터 저장소는 PostgreSQL을 사용한다.
- 금액은 부동소수점이 아닌 원 단위 정수(`BIGINT`)로 저장한다.
- 투표는 MVP에서 참여자 1명당 후보 1개를 선택하며, 선택 변경은 허용한다.
- Anti-Wishlist와 전역 중복 검사는 이력 활용에 동의한 가입 수신자에게만 제공한다.
- 비회원 수신자는 단체 선물 내부 별칭으로만 저장하며, 연락처·생일·전역 선물 이력을 만들지 않는다.
- `참여 금액 관리`는 약정 금액까지다. 실제 결제·환불·정산은 별도 원장 설계 후 추가한다.
- 상품은 승인된 카탈로그/API/관리자 수집 경로에서 들어오며 `(provider, external_id)`로 식별한다.
- 중복은 강제 금지가 아니라 경고다. 사용자가 경고를 확인하고 계속 진행한 사실은 남긴다.
- 운영 재현성을 위해 AI 실행의 모델·프롬프트 버전과 성공·실패 메타데이터를 남긴다.

### 이번 설계에서 제외

- 실제 결제 승인·취소·환불·배송 원장
- 카카오 선물하기 이력의 무단 수집 또는 자동 동기화
- 채팅, 댓글, 알림, 친구 관계, 배송지
- 복수 통화, 쿠폰, 재고, 상품 가격 변동 이력
- 실시간 공동 문서 편집(CRDT)
- Redis 캐시와 벡터 인덱스의 내부 구조

## 2. 전체 데이터 경계

| 영역 | 원본 데이터 | 핵심 책임 |
| --- | --- | --- |
| 계정·수신 프로필 | `users`, `oauth_accounts`, `recipient_profiles` | 로그인 주체와 이력 활용 동의 |
| 상품 카탈로그 | `product_categories`, `products`, `product_category_links` | 상품·분류의 현재 상태 |
| 개인화·중복 방지 | `recipient_category_preferences`, `gift_occasions`, `gift_records`, `gift_record_items` | 비선호, 행사 범위, 선물 상태·구성 |
| 단체 선물 | `gift_groups`, `gift_group_members`, `gift_group_invites`, `gift_candidates`, `gift_candidate_items`, `gift_candidate_votes`, `gift_pledges`, `gift_group_messages` | 협업 상태와 동시 쓰기 |
| AI 추천 | `recommendation_requests`, `recommendation_runs`, `recommendation_options`, `recommendation_option_items`, `generated_messages` | 입력, 실행 추적, 결과 스냅샷 |

Redis 캐시와 벡터 DB/pgvector 임베딩은 위 원본에서 다시 만들 수 있는 **파생 데이터**입니다. DB 정합성을 대신하지 않으며, AI 서비스가 원본 DB에 직접 접근하지 않고 백엔드가 허용한 최소 데이터만 전달합니다.

## 3. 계정·상품·Anti-Wishlist ERD

```mermaid
erDiagram
    USERS {
        uuid id PK
        varchar nickname UK
        varchar status
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }

    OAUTH_ACCOUNTS {
        uuid id PK
        uuid user_id FK
        varchar provider
        varchar provider_subject
        timestamptz created_at
    }

    RECIPIENT_PROFILES {
        uuid user_id PK,FK
        varchar public_alias
        boolean history_signal_enabled
        varchar share_token_hash UK
        timestamptz share_expires_at
        bigint profile_version
        timestamptz updated_at
    }

    PRODUCT_CATEGORIES {
        bigint id PK
        bigint parent_id FK
        varchar name
        smallint depth
        boolean is_active
    }

    PRODUCTS {
        uuid id PK
        varchar provider
        varchar external_id
        varchar name
        varchar brand
        bigint current_price_krw
        varchar product_url
        varchar image_url
        varchar status
        timestamptz catalog_updated_at
    }

    PRODUCT_CATEGORY_LINKS {
        uuid product_id PK,FK
        bigint category_id PK,FK
        boolean is_primary
    }

    RECIPIENT_CATEGORY_PREFERENCES {
        uuid recipient_user_id PK,FK
        bigint category_id PK,FK
        varchar preference_type
        smallint strength
        timestamptz updated_at
    }

    GIFT_OCCASIONS {
        uuid id PK
        uuid recipient_user_id FK
        uuid created_by_user_id FK
        varchar occasion_type
        varchar title
        varchar dedupe_key
        date starts_on
        date ends_on
        varchar status
        timestamptz created_at
    }

    GIFT_RECORDS {
        uuid id PK
        uuid occasion_id FK
        uuid sender_user_id FK
        uuid recorded_by_user_id FK
        uuid group_id FK
        varchar source_type
        varchar record_status
        boolean duplicate_override
        timestamptz reservation_expires_at
        timestamptz received_at
        timestamptz created_at
        timestamptz updated_at
    }

    GIFT_RECORD_ITEMS {
        uuid gift_record_id PK,FK
        uuid product_id PK,FK
        integer quantity
        bigint unit_price_snapshot_krw
        varchar product_name_snapshot
        integer position
    }

    USERS ||--o{ OAUTH_ACCOUNTS : authenticates
    USERS ||--o| RECIPIENT_PROFILES : owns
    RECIPIENT_PROFILES ||--o{ RECIPIENT_CATEGORY_PREFERENCES : sets
    PRODUCT_CATEGORIES ||--o{ PRODUCT_CATEGORIES : contains
    PRODUCT_CATEGORIES ||--o{ PRODUCT_CATEGORY_LINKS : labels
    PRODUCTS ||--o{ PRODUCT_CATEGORY_LINKS : classified_as
    PRODUCT_CATEGORIES ||--o{ RECIPIENT_CATEGORY_PREFERENCES : targeted_by
    RECIPIENT_PROFILES ||--o{ GIFT_OCCASIONS : receives_for
    GIFT_OCCASIONS ||--o{ GIFT_RECORDS : scopes
    USERS o|--o{ GIFT_RECORDS : sends
    GIFT_RECORDS ||--|{ GIFT_RECORD_ITEMS : contains
    PRODUCTS ||--o{ GIFT_RECORD_ITEMS : recorded_as
```

### 핵심 테이블과 규칙

| 테이블 | 목적 | 주요 규칙 |
| --- | --- | --- |
| `users` | 서비스 사용자 | `nickname` 유일, 탈퇴 시 개인정보 비식별화 |
| `oauth_accounts` | OAuth 식별자 | `UNIQUE(provider, provider_subject)`, 인증 토큰 원문은 저장하지 않음 |
| `recipient_profiles` | 수신자용 공개 프로필·동의 | 사용자당 최대 1개. 추측 가능한 사용자 ID 대신 폐기 가능한 고엔트로피 공유 토큰 사용 |
| `product_categories` | 계층형 상품 분류 | 자기 참조 `parent_id`; 상위 `DISLIKE`는 하위 분류에도 조회 규칙으로 적용 |
| `products` | 현재 상품 카탈로그 | `UNIQUE(provider, external_id)`, 가격은 0 이상, 참조 후 물리 삭제 금지 |
| `product_category_links` | 상품의 복수 분류 | 상품당 `is_primary=true`는 최대 1개 |
| `recipient_category_preferences` | 선호·비선호 | `PRIMARY KEY(recipient_user_id, category_id)`, `LIKE` 또는 `DISLIKE` |
| `gift_occasions` | 중복 판정 기간 | `UNIQUE(recipient_user_id, dedupe_key)`, `starts_on <= ends_on` |
| `gift_records` | 선물 예약·주문·수령 헤더 | 출처와 상태를 관리하고 경고 무시 여부를 감사 기록으로 보존 |
| `gift_record_items` | 단품·선물 세트 구성 | 상품 가격·이름을 당시 값으로 스냅샷 저장 |

`dedupe_key`는 예를 들어 `BIRTHDAY:2026`처럼 같은 수신자의 동일 행사 범위를 안정적으로 식별합니다. 생년월일 전체를 공개하거나 다른 사용자끼리 비회원 이름을 합쳐 식별하지 않습니다.

### 선물 상태

```mermaid
stateDiagram-v2
    [*] --> RESERVED
    RESERVED --> ORDERED
    ORDERED --> RECEIVED
    RESERVED --> CANCELLED
    RESERVED --> EXPIRED
    ORDERED --> CANCELLED
    RECEIVED --> [*]
    CANCELLED --> [*]
    EXPIRED --> [*]
```

- `RESERVED`: 발신자 또는 단체가 선택했으며 `reservation_expires_at`까지 유효
- `ORDERED`: 외부 구매를 완료했다고 사용자가 확인
- `RECEIVED`: 수신자가 실제 수령했다고 확인
- `CANCELLED` / `EXPIRED`: 활성 중복 판정에서 제외

같은 상품을 여러 번 받는 것이 항상 오류는 아니므로 유일 제약으로 차단하지 않습니다. 동일 `occasion_id`의 `RESERVED`, `ORDERED`, `RECEIVED` 상품을 조회해 경고하고, 계속 진행하면 `duplicate_override=true`를 남깁니다.

## 4. 단체 선물 ERD

```mermaid
erDiagram
    USERS {
        uuid id PK
    }

    GIFT_OCCASIONS {
        uuid id PK
    }

    PRODUCTS {
        uuid id PK
    }

    GIFT_GROUPS {
        uuid id PK
        uuid owner_user_id FK
        uuid occasion_id FK
        varchar recipient_alias
        varchar title
        bigint target_amount_krw
        timestamptz deadline_at
        varchar status
        bigint version
        timestamptz created_at
        timestamptz updated_at
    }

    GIFT_GROUP_MEMBERS {
        uuid group_id PK,FK
        uuid user_id PK,FK
        varchar role
        varchar membership_status
        timestamptz joined_at
        timestamptz left_at
    }

    GIFT_GROUP_INVITES {
        uuid id PK
        uuid group_id FK
        varchar token_hash UK
        integer max_uses
        integer used_count
        timestamptz expires_at
        timestamptz revoked_at
    }

    GIFT_CANDIDATES {
        uuid id PK
        uuid group_id FK
        uuid proposed_by_user_id FK
        uuid recommendation_option_id FK
        varchar source_type
        varchar status
        varchar title
        bigint total_price_snapshot_krw
        varchar content_hash
        timestamptz created_at
    }

    GIFT_CANDIDATE_ITEMS {
        uuid candidate_id PK,FK
        uuid product_id PK,FK
        integer quantity
        bigint unit_price_snapshot_krw
        varchar product_name_snapshot
        integer position
    }

    GIFT_CANDIDATE_VOTES {
        uuid group_id PK,FK
        uuid voter_user_id PK,FK
        uuid candidate_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    GIFT_PLEDGES {
        uuid group_id PK,FK
        uuid user_id PK,FK
        bigint amount_krw
        varchar status
        bigint version
        timestamptz updated_at
    }

    GIFT_GROUP_MESSAGES {
        uuid group_id PK,FK
        text content
        bigint version
        uuid updated_by_user_id FK
        timestamptz updated_at
    }

    USERS ||--o{ GIFT_GROUPS : owns
    GIFT_OCCASIONS o|--o{ GIFT_GROUPS : scopes
    GIFT_GROUPS ||--o{ GIFT_GROUP_MEMBERS : has
    USERS ||--o{ GIFT_GROUP_MEMBERS : joins
    GIFT_GROUPS ||--o{ GIFT_GROUP_INVITES : issues
    GIFT_GROUPS ||--o{ GIFT_CANDIDATES : considers
    GIFT_CANDIDATES ||--|{ GIFT_CANDIDATE_ITEMS : contains
    PRODUCTS ||--o{ GIFT_CANDIDATE_ITEMS : included_as
    GIFT_CANDIDATES ||--o{ GIFT_CANDIDATE_VOTES : receives
    GIFT_GROUP_MEMBERS ||--o| GIFT_CANDIDATE_VOTES : casts
    GIFT_GROUP_MEMBERS ||--o| GIFT_PLEDGES : pledges
    GIFT_GROUPS ||--o| GIFT_GROUP_MESSAGES : owns
```

가입 수신자는 `occasion_id`로 연결하고, 비회원 수신자는 모임 안에서만 쓰는 `recipient_alias`를 사용합니다.

### 핵심 제약조건

| 규칙 | DB 표현 |
| --- | --- |
| 가입 수신자 행사 또는 비회원 별칭 중 하나만 존재 | `CHECK ((occasion_id IS NULL) <> (recipient_alias IS NULL))` |
| 한 사용자는 같은 모임에 한 번만 가입 | `PRIMARY KEY(group_id, user_id)` |
| 그룹 생성자는 같은 트랜잭션에서 `OWNER/JOINED` 멤버로 삽입 | 서비스 트랜잭션 + 소유자 부분 유일 인덱스 |
| 투표는 사용자당 후보 하나 | `PRIMARY KEY(group_id, voter_user_id)`, 변경 시 `candidate_id` UPSERT |
| 투표 후보와 투표자는 같은 그룹 소속 | 후보에 `UNIQUE(group_id, id)`를 두고 `(group_id, candidate_id)` 및 `(group_id, voter_user_id)` 복합 FK 사용 |
| 모임별 최종 선택 후보는 최대 한 개 | `status='SELECTED'` 대상 부분 유일 인덱스 |
| 완전히 같은 상품 조합 후보의 중복 등록 방지 | `UNIQUE(group_id, content_hash)` |
| 후보 구성은 첫 투표 이후 변경 불가 | 새 후보를 생성하고 기존 후보를 비활성화 |
| AI 추천안을 후보로 채택할 때 결과를 복사 | 추천 옵션 참조는 계보용이며 후보·상품 스냅샷이 투표의 원본 |
| 약정 금액은 음수가 될 수 없음 | `CHECK (amount_krw >= 0)` |
| 초대 링크 원문 유출 방지 | 초대 토큰 원문이 아닌 `token_hash`만 저장 |

### 모임 상태

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> OPEN
    OPEN --> DECIDED
    DECIDED --> CLOSED
    DRAFT --> CANCELLED
    OPEN --> CANCELLED
    DECIDED --> CANCELLED
    CLOSED --> [*]
    CANCELLED --> [*]
```

후보 확정은 하나의 트랜잭션으로 처리합니다.

1. `gift_groups`를 행 잠금하거나 `version`으로 충돌을 검사한다.
2. 선택 후보가 같은 그룹 소속이고 기존 `SELECTED` 후보가 없는지 확인한다.
3. 후보를 `SELECTED`, 모임을 `DECIDED`로 변경한다.
4. 가입 수신자인 경우 후보와 상품 스냅샷을 `gift_records`·`gift_record_items`의 `RESERVED` 기록으로 복사한다.

## 5. AI 추천·조합 ERD

```mermaid
erDiagram
    USERS {
        uuid id PK
    }

    RECIPIENT_PROFILES {
        uuid user_id PK
    }

    GIFT_OCCASIONS {
        uuid id PK
    }

    GIFT_GROUPS {
        uuid id PK
    }

    PRODUCTS {
        uuid id PK
    }

    RECOMMENDATION_REQUESTS {
        uuid id PK
        uuid requester_user_id FK
        uuid recipient_user_id FK
        uuid occasion_id FK
        uuid group_id FK
        varchar relationship_type
        varchar occasion_type
        bigint budget_min_krw
        bigint budget_max_krw
        jsonb context
        text raw_prompt
        varchar status
        varchar idempotency_key
        timestamptz created_at
        timestamptz completed_at
    }

    RECOMMENDATION_RUNS {
        uuid id PK
        uuid request_id FK
        integer attempt_no
        varchar model_provider
        varchar model_name
        varchar prompt_version
        varchar status
        integer latency_ms
        integer input_tokens
        integer output_tokens
        varchar error_code
        timestamptz started_at
        timestamptz finished_at
    }

    RECOMMENDATION_OPTIONS {
        uuid id PK
        uuid run_id FK
        integer rank
        varchar option_type
        bigint total_price_snapshot_krw
        decimal score
        varchar duplicate_risk_level
        text reason
    }

    RECOMMENDATION_OPTION_ITEMS {
        uuid option_id PK,FK
        uuid product_id PK,FK
        integer quantity
        bigint unit_price_snapshot_krw
        varchar product_name_snapshot
        integer position
    }

    GENERATED_MESSAGES {
        uuid id PK
        uuid requester_user_id FK
        uuid recommendation_request_id FK
        uuid group_id FK
        varchar tone
        varchar model_name
        varchar prompt_version
        text content
        timestamptz created_at
    }

    USERS ||--o{ RECOMMENDATION_REQUESTS : requests
    RECIPIENT_PROFILES o|--o{ RECOMMENDATION_REQUESTS : personalizes
    GIFT_OCCASIONS o|--o{ RECOMMENDATION_REQUESTS : checks_duplicates_in
    GIFT_GROUPS o|--o{ RECOMMENDATION_REQUESTS : contextualizes
    RECOMMENDATION_REQUESTS ||--o{ RECOMMENDATION_RUNS : retries_as
    RECOMMENDATION_RUNS ||--o{ RECOMMENDATION_OPTIONS : produces
    RECOMMENDATION_OPTIONS ||--|{ RECOMMENDATION_OPTION_ITEMS : contains
    PRODUCTS ||--o{ RECOMMENDATION_OPTION_ITEMS : included_as
    RECOMMENDATION_REQUESTS o|--o{ GENERATED_MESSAGES : suggests
    GIFT_GROUPS o|--o{ GENERATED_MESSAGES : suggests_for
```

### 저장 원칙

- 관계·목적·예산은 추천 요청마다 달라지므로 영구적인 친구 관계 테이블을 만들지 않습니다.
- 안정된 검색 필드는 컬럼으로, 계속 바뀔 수 있는 부가 조건은 `context JSONB`에 저장합니다.
- 한 요청에서 재시도·모델 비교가 가능하도록 요청과 실행을 분리하고 `UNIQUE(request_id, attempt_no)`를 둡니다.
- 추천 옵션과 구성 상품은 생성 후 수정하지 않는 append-only 스냅샷입니다.
- 단일 상품과 묶음은 같은 옵션·아이템 구조로 표현합니다.
- AI 추천안을 단체 후보로 채택할 때 `gift_candidate_items`로 복사해 향후 모델·카탈로그 변경이 기존 투표에 영향을 주지 않게 합니다.
- AI 메시지는 후보이며 사용자가 적용·편집한 확정 메시지만 `gift_group_messages`에 저장합니다.
- 자유 입력에 타인의 개인정보가 포함될 수 있으므로 `raw_prompt`는 짧은 보관 기간을 정하고 삭제합니다.

## 6. 주요 API 흐름과 데이터

현재 API 시트는 회원가입 예시만 있는 템플릿이므로, 다음 흐름을 기준으로 API와 ERD를 함께 구체화합니다.

| 흐름 | 예시 API | 원본 데이터 |
| --- | --- | --- |
| 수신 프로필·비선호 | `GET/PATCH /me/gift-profile`, `PUT/DELETE /me/disliked-categories/{id}` | `recipient_profiles`, `recipient_category_preferences` |
| 상품 탐색 | `GET /products`, `GET /categories` | `products`, `product_categories`, `product_category_links` |
| 행사 생성·프로필 공유 | `POST /gift-occasions`, `POST /me/gift-profile/share-link` | `gift_occasions`, `recipient_profiles` |
| AI 추천 | `POST /recommendations` | 요청 컨텍스트 + 허용된 프로필·비선호·이력 + 상품 후보 |
| 중복 검사 | `POST /duplicate-checks` | `gift_occasions`, `gift_records`, `gift_record_items` |
| 선물 예약·확정 | `POST /gifts/reservations`, `POST /gifts/{id}/order`, `DELETE /gifts/{id}/reservation` | `gift_records`, `gift_record_items` |
| 모임 생성·참여 | `POST /gift-groups`, `POST /gift-groups/{id}/join` | `gift_groups`, `gift_group_members`, `gift_group_invites` |
| 후보·투표 | `POST /gift-groups/{id}/candidates`, `PUT /gift-groups/{id}/vote` | 후보·후보 상품·투표 |
| 금액·메시지 | `PUT /gift-groups/{id}/pledge`, `PATCH /gift-groups/{id}/message` | `gift_pledges`, `gift_group_messages` |
| 최종 확정 | `POST /gift-groups/{id}/finalize` | 선택 후보를 선물 예약으로 복사하고 모임 상태 변경 |

중복 검사 응답에는 발신자, 단체명, 정확한 수령일, 전체 이력을 노출하지 않고 `EXACT_DUPLICATE`, `DISLIKED_CATEGORY`, 대체 상품처럼 최소한의 판정만 반환합니다.

## 7. 인덱스·동시성·정합성

### 주요 인덱스

| 사용 흐름 | 권장 인덱스 |
| --- | --- |
| 활성 중복 조회 | `gift_records(occasion_id, record_status, id)` + `gift_record_items(product_id, gift_record_id)` |
| 개인화 추천 | `recipient_category_preferences(recipient_user_id, preference_type)` + 행사별 최근 수령 이력 |
| 가격 범위 상품 검색 | `products(status, current_price_krw)` + `product_category_links(category_id, product_id)` |
| 사용자의 모임 목록 | `gift_group_members(user_id, membership_status, joined_at DESC)` |
| 후보 득표 집계 | `gift_candidate_votes(group_id, candidate_id)` |
| 추천 요청 내역 | `recommendation_requests(requester_user_id, created_at DESC)` |

### 동시성 규칙

- 투표는 `(group_id, voter_user_id)` PK 기반 UPSERT로 한 표만 유지합니다.
- 공동 메시지, 모임 상태, 약정 금액은 `UPDATE ... WHERE version = ?` 방식의 낙관적 잠금을 사용하고 충돌 시 `409 Conflict`와 최신 값을 반환합니다.
- 완료·취소된 모임은 후보·투표·약정·메시지를 변경할 수 없습니다.
- 후보 확정과 선물 예약 생성은 한 트랜잭션으로 묶습니다.
- AI 생성 요청은 `UNIQUE(requester_user_id, idempotency_key)`로 네트워크 재시도 중복을 막습니다.
- 합계와 득표수는 원본 컬럼으로 중복 저장하지 않습니다. 측정 후 캐시 또는 집계 프로젝션을 추가합니다.
- 모든 상품 구성의 `quantity > 0`, 금액은 `>= 0`, 추천 예산은 `budget_min_krw <= budget_max_krw`를 검사합니다.
- `gift_records.source_type='GROUP'`이면 `group_id`가 필수이고, 수동 이력은 기록자와 출처를 명시합니다.

### 중복 확인의 경쟁 조건

사전 중복 조회 결과만 믿고 예약을 만들면 두 사용자가 동시에 같은 상품을 예약할 수 있습니다. 예약 생성 트랜잭션 안에서 다시 검사해야 합니다.

1. `(occasion_id, product_id)` 순서로 잠금 키를 정렬한다.
2. PostgreSQL advisory lock 또는 작은 `gift_duplicate_guards(occasion_id, product_id)` 행을 잠근다.
3. 활성 `RESERVED`, `ORDERED`, `RECEIVED` 아이템을 다시 조회한다.
4. 중복이고 사용자가 아직 경고를 승인하지 않았다면 개인정보가 제거된 중복 신호를 반환한다.
5. 사용자가 명시적으로 계속 진행하면 `duplicate_override=true`인 예약을 만든다.

예약 만료 작업과 WebSocket/캐시 갱신이 필요하면 트랜잭션 outbox를 추가합니다. DB가 원본이며 캐시나 실시간 채널은 정합성 원본이 아닙니다.

## 8. 개인정보·권한 원칙

- 수신자 이력은 수신자가 가입하고 `history_signal_enabled=true`로 동의한 경우에만 사용합니다.
- 공유 링크는 폐기 가능한 토큰으로 만들고 DB에는 해시만 저장합니다.
- 비회원 수신자를 이름·전화번호로 합치지 않습니다. 그러면 서로 모르는 발신자에게 이력이 노출될 수 있습니다.
- 사용자는 자신의 비선호와 수령 이력을 조회·정정·삭제할 수 있어야 합니다.
- OAuth 토큰이 필요하면 암호화 저장소를 사용하고 일반 테이블·로그에 원문을 남기지 않습니다.
- AI 로그에는 인증 토큰, 연락처, 배송지와 같은 민감정보를 기록하지 않습니다.

## 9. 구현 순서

1. 사용자·수신 프로필 → 카테고리·상품 → 비선호
2. 행사 → 선물·구성 상품 → 중복 확인·예약 트랜잭션
3. 단체 모임 → 멤버·초대 → 후보·상품 조합 → 투표·약정·공동 메시지
4. 추천 요청·실행 → 옵션·상품 조합 → 메시지 후보
5. 실제 트래픽 측정 후 Redis 캐시, outbox, 벡터 인덱스 추가

## 10. v0.2 전에 팀이 결정할 항목

| 결정 항목 | 선택이 필요한 이유 |
| --- | --- |
| 수신자 가입·동의·공유 방식 | 누가 어떤 범위의 비선호·이력 신호를 볼 수 있는지 결정해야 함 |
| 상품 카탈로그 제공 경로 | `provider`, 갱신 주기, 외부 ID 안정성이 달라짐 |
| 중복 행사 기간·예약 만료 | 생일·기념일별 범위와 `RESERVED` 만료 정책이 필요함 |
| 단체 투표 규칙 | 현재 초안은 1인 1후보이며 복수 투표면 키 구조가 달라짐 |
| 실제 결제 포함 여부 | 포함하면 결제·환불·정산 원장이 별도로 필요함 |
| 인증 제공자 | Kakao OAuth 등 제공자와 필수 프로필 범위가 달라짐 |
| AI 입력·결과 보관 기간 | 개인정보, 비용 분석, 재현성 사이의 균형이 필요함 |

이 항목들이 결정되기 전에는 물리 DDL과 API 요청·응답을 최종 확정하지 않습니다.
