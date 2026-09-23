# 1. ERD 다이어그램

<img width="auto" height="auto" alt="image" src="https://github.com/user-attachments/assets/c58ca07d-c134-42b3-a88d-84cf6c6687c3" />

---

# 2. 테이블 정의서

## 1. users

- 사용자 계정 및 개인정보, 공개 설정을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 ID | `id` | BIGINT | N | Auto Increment | PK |
| 이메일 | `email` | VARCHAR(255) | N | 없음 | UNIQUE |
| 비밀번호 | `password` | VARCHAR(255) | N | 없음 |  |
| 이름 | `name` | VARCHAR(100) | N | 없음 |  |
| 생년월일 | `birth` | DATE | N | 없음 |  |
| 사용자 상태 | `status` | VARCHAR(255) | N | ‘ACTIVE’ |  |
| 생일 공개 여부 | `is_birthday_public` | BOOLEAN | N | false |  |
| 최초 로그인 여부 | `is_first_login` | BOOLEAN | N | true |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드 필요 이유

- `id` : 다른 모든 도메인이 사용자를 참조하는 식별자
- `email` : 로그인과 회원 식별에 사용
- `password` : 사용자가 회원가입 시 입력한 비밀번호
    - 저장 시에는 단방향 해시를 적용하여 암호화하여 저장
- `name` : 회원가입 시, 사용자가 입력하는 이름으로 친구 목록, 알림, 선물 화면 등에 표시
- `birth` : 친구 생일 표시 기능에 사용
- `status` : 사용자 계정의 활성 상태를 표시하는데 사용 (확장 지점)
    - ACTIVE : 일반적으로 활성 상태의 사용자
    - DELETED : 탈퇴한 사용자
        - soft delete로 인해 탈퇴한 사용자의 이메일로 신규 유저가 회원가입 시도 할 때를 고려하여 탈퇴 유저의 email은 user_id를 포함한 문자열로 덮을 필요가 있을 거 같음
        - ex) [user_1_kakao@kakao.co.kr](mailto:user_1_kakao@kakao.co.kr) 등
- `is_birthday_public` : 생일을 타 사용자에게 공개하는지에 대한 여부 판단
- `is_first_login` : 만약 회원가입 이후 최초 로그인이라면 약관 동의 페이지로 이동해야 한다.
- `created_at`  : row 생성 일시(사용자 회원 가입 일시)
- `updated_at`  : row 수정 일시(회원정보 수정 일시)
- `deleted_at`  : row 삭제 일시(사용자 탈퇴 일시)

#### **`id`를 `pk`로 사용하는 이유**

- 기획상 회원가입 ID를 이메일로 사용하고, 이메일 수정 기능을 제공하지 않아 유저를 식별하는 고윳값으로 사용이 가능하다.
- 하지만, 이메일을 pk로 사용하게 될 경우 모든 fk의 크기가 커지는 문제점이 존재한다.
    - BIGINT로 사용하는 id에 비해 email은 보통 더 큰 바이트를 가진다.
    - JOIN, FK 인덱스, 정렬, 대량 데이터 조회 등의 작업에서 작은 크기의 fk가 유리하다.
    - 선물, 리뷰, 알림 등 많은 테이블에서 users 테이블의 pk를 사용하게 되므로 이 차이가 누적될 수 있음.
- 이메일은 개인정보이므로 관계 테이블에 반복 저장을 피하는 것이 좋다고 판단하였다.
- 이메일 비교 규칙을 모든 fk에서 반복하지 않아도 된다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 회원을 고유하게 식별 |
| `UNIQUE (email)` | 이메일의 중복 가입을 방지 |
| `NOT NULL (email, password, name, birth_date)` | 회원가입 필수값을 보장 |
| `CHECK (status IN ('ACTIVE', 'DELETED'))` | 허용된 회원 상태만 저장 |
| `DEFAULT 'ACTIVE'` | 신규 회원을 활성 상태로 생성 |
| `DEFAULT false (is_birthday_public)` | 별도 동의 전에는 친구 목록에 생일 비공개 |
| `DEFAULT true (is_first_login)` | 회원가입 후, 로그인 전까지 최초 로그인 true |

## 2. terms

- 서비스 약관의 종류와 버전을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 약관 ID | `id` | BIGINT | N | Auto Increment | PK |
| 약관 코드 | `term_code` | VARCHAR(50) | N | 없음 | 복합 UNIQUE |
| 약관 버전 | `version` | VARCHAR(20) | N | 없음 | 복합 UNIQUE |
| 약관 제목 | `title` | VARCHAR(200) | N | 없음 |  |
| 약관 내용 | `content` | TEXT | N | 없음 |  |
| 필수 여부 | `is_required` | BOOLEAN | N | `false` |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드 필요 이유

- `id`: 다른 테이블에서 특정 약관을 참조하는 내부 식별자
- `term_code`: 서비스 이용약관, 개인정보 처리방침 등 약관 종류를 구분
- `version`: 동일한 약관의 개정 버전을 구분
- `title`: 사용자 화면에 표시할 약관 제목
- `content`: 사용자가 확인하고 동의해야 하는 약관 본문
- `is_required`: 회원가입 시 반드시 동의해야 하는 약관인지 구분
- `created_at`: row 생성 시점(약관 버전이 등록된 시점을 추적)
- `updated_at`: row 수정 시점(약관 버전이 수정된 시점을 추적)
- `deleted_at` : row가 삭제된 시점

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 약관을 고유하게 식별 |
| `UNIQUE (term_code, version)` | 동일 약관의 동일 버전 중복 등록을 방지 |
| `NOT NULL (term_code, version, title, content)` | 약관 식별과 표시를 위한 필수값 |
| `DEFAULT true (is_required)` | 필수 약관을 기본값으로 처리 |

## 3. term_consents

- 사용자의 약관 동의 정보와 동의 시점을 관리하는 테이블
    - 같은 사용자가 동일 버전의 같은 약관에 중복하여 동의할 수 없음.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 약관 동의 ID | `id` | BIGINT | N | Auto Increment | PK |
| 사용자 ID | `user_id` | BIGINT | N |  | FK → `users.id` |
| 약관 ID | `term_id` | BIGINT | N |  | FK → `terms.id` |
| 동의 여부 | `is_agreed` | BOOLEAN | N | `true` |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드 필요 이유

- `id` : 약관 동의를 식별하기 위한 대리키이자 PK
- `user_id`: 약관에 동의한 사용자를 식별하며 `users.id`를 참조
- `term_id`: 사용자가 동의한 약관을 식별하며 `terms.id`를 참조
- `is_agreed`: 사용자의 약관 동의 여부를 저장
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점(약관 동의 여부 변경 시점)
- `deleted_at` : row 삭제 시점

### **키, 제약 설정 이유**

- `user_id + term_id`: 한 사용자가 동일 약관에 중복으로 동의 기록을 생성하지 않도록 UNIQUE 제약
- `user_id`: 회원 식별을 위해 `users.id`를 외래키로 참조
- `term_id`: 약관 식별을 위해 `terms.id`를 외래키로 참조

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 약관 동의에 대한 고윳값 식별 |
| `FOREIGN KEY (user_id)` | 존재하는 회원의 동의만 저장 |
| `FOREIGN KEY (term_id)` | 존재하는 약관의 동의만 저장 |
| `NOT NULL (user_id, term_id, agreed_at)` | 동의 주체·약관·버전·시각을 필수로 저장 |

## 4. friends

- 사용자 간 친구 관계를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 친구관계 ID | `id` | BIGINT | N | Auto Increment | PK |
| 관계 등록자 ID | `user_id` | BIGINT | N | 없음 | FK → `users.id` |
| 친구 대상 ID | `friend_user_id` | BIGINT | N | 없음 | FK → `users.id`, UNIQUE(user_id, friend_user_id) |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드 필요 이유

- `id` : 친구 관계 자체를 식별하는 대리키 — 복합키 대신 대리키를 사용해 ORM 엔티티 매핑과 참조를 단순화 (`user_dislike_categories`와 동일한 설계 방침)
- `user_id` : 친구를 등록한 사용자 식별, 단방향 친구 관계에서의 시작점
- `friend_user_id` : 친구로 등록된 사용자 식별, 실제 친구 대상이 누구인지를 의미
- `created_at` : row 생성 시점(친구 관계가 등록된 시점을 기록)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 키 설정 이유

- `id` : 친구 관계를 독립적으로 식별하기 위한 대리키. `(user_id, friend_user_id)` 복합키 대신 단일 PK를 사용해 ORM 매핑과 관계 수정·참조를 단순화
- `user_id` : 친구를 등록한 사용자를 연결하기 위해 참조하는 외래키
- `friend_user_id` : 친구 대상 사용자가 실제 회원인지 보장하기 위해 참조하는 외래키
- `user_id + friend_user_id` : 동일한 사용자가 같은 친구를 중복 등록하지 않도록 UNIQUE 제약 사용, 본인이 본인을 친구로 등록할 수 없도록 CHECK 제약 병행
    - `UNIQUE (user_id, friend_user_id)`
    - `CHECK (user_id <> friend_user_id)`
    - 소프트 삭제(`deleted_at`) 후 동일 대상 재등록 시 UNIQUE 제약에 걸리므로, 애플리케이션에서 기존 row를 찾아 `deleted_at`을 NULL로 되돌리는 upsert 처리가 필요

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 친구 관계를 대리키로 고유하게 식별 |
| `UNIQUE (user_id, friend_user_id)` | 동일한 방향의 친구 관계 중복을 방지 |
| `FOREIGN KEY (user_id)` | 관계 등록자가 실제 회원인지 확인 |
| `FOREIGN KEY (friend_user_id)` | 친구 대상이 실제 회원인지 확인 |
| `CHECK (user_id <> friend_user_id)` | 자기 자신을 친구 추가 불가 |
| `NOT NULL (user_id, friend_user_id, created_at)` | 관계의 양쪽 사용자와 등록 시각을 필수 |

## 5. categories

- 상품 카테고리를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 카테고리 ID | `id` | BIGINT | N |  | PK |
| 카테고리명 | `name` | VARCHAR(100) | N | 없음 | UNIQUE |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요 한 이유

- `id` : 상품과 사용자 비선호 카테고리 테이블에서 카테고리를 참조하기 위한 고유 식별자
- `name` : 상품 필터링과 비선호 카테고리 설정 화면에 표시할 카테고리 명칭
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 키 설정 이유

- `id` : 각 카테고리를 고유하게 식별하기 위한 기본키

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 카테고리를 고유하게 식별 |
| `UNIQUE (name)` | 같은 이름의 카테고리 중복 생성을 방지 |
| `NOT NULL (name)` | 카테고리명이 없는 데이터를 방지 |
| `CHECK (CHAR_LENGTH(TRIM(name)) > 0)` | 공백만으로 된 카테고리를 방지 |

### 상품 테이블과 분리한 이유

- 카테고리명이 변경되는 경우 동일한 카테고리를 갖는 상품의 카테고리명을 하나하나 모두 수정해야 함.
- 상품의 카테고리를 사용자의 비선호 카테고리 선택에도 사용하기 위해서

## 6. products

- 판매 상품의 정보와 가격, 재고, 판매량을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 상품 ID | `id` | BIGINT | N | Auto Increment | PK |
| 카테고리 ID | `category_id` | BIGINT | N | 없음 | FK → `categories.id` |
| 상품명 | `name` | VARCHAR(255) | N | 없음 |  |
| 브랜드명 | `brand` | VARCHAR(255) | N | 없음 |  |
| 상품 설명 | `description` | TEXT | Y | NULL |  |
| 현재 가격 | `price` | NUMERIC(12,0) | N | 없음 |  |
| 상품 재고 | `quantity` | INTEGER | N | NULL |  |
| 상품 조회 수 | `views` | INTEGER | N | 0 |  |
| 상품 판매량 | `sales` | INTEGER | N | 0 |  |
| 생성일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id`  : 상품을 시스템 내부에서 고유하게 식별
- `cateogory_id`  : 상품이 어떤 카테고리에 포함되는지 식별
- `name`  : 상품의 이름 (선물 목록, 선물 상세, 보낸 선물, 받은 선물 등의 화면 표시에 사용)
- `brand`  : 상품 브랜드의 이름 (선물 상세, 보낸 선물 상세, 받은 선물 상세 등의 화면 표시에 사용)
- `description`  : 상품의 상세 설명을 저장하여 상품 상세 화면에 표시
- `price`  : 상품의 현재 가격을 저장하고, 선물 완료 시 해당 시점 기준으로 가격을 저장
- `quantity`  : 상품의 현재 재고 수량
- `views`  : 상품 조회 수
    - 상품 목록에서 “인기순” 정렬 시 조회수를 기준으로 상품 목록을 제공하기 위해 사용
    - 사용자별 중복 조회 집계 여부는 `product_views` 테이블을 통해 관리
    - 동일 사용자의 동일 상품 조회는 마지막 집계 시각으로부터 24시간이 지난 경우에만 다시 조회 수에 반영
- `sales`  : 상품 판매량
    - 상품 목록에서 “구매순” 정렬 시, 상품 판매량을 기준으로 상품 목록을 화면에 보여주기 위해 사용
- `created_at`  : row 생성 시점(상품 정보 등록 일시)
- `updated_at`  : row 수정 시점(상품 정보 수정 일시)
- `deleted_at`  : row 삭제 시점(상품 삭제 일시)

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 상품을 고유하게 식별 |
| `FOREIGN KEY (category_id)` | 존재하는 카테고리만 상품에 연결 |
| `NOT NULL (category_id, name, brand, price)` | 상품 필수정보를 보장 |
| `CHECK (price >= 0)` | 음수 가격을 방지 |
| `CHECK (CHAR_LENGTH(TRIM(name)) > 0)` | 빈 상품명을 방지 |
| `DEFAULT 0 (views, sales)` | 조회수와 판매량을 0에서 시작 |
| `CHECK (views >= 0 AND sales >= 0)` | 조회수·판매량 음수를 방지 |

## 7. product_images

- 상품 이미지를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 상품 이미지 ID | `id` | BIGINT | N | Auto Increment | PK |
| 상품 ID | `product_id` | BIGINT | N | 없음 | FK → `products.id` |
| S3 object key | `object_key` | VARCHAR(255) | N | 없음 |  |
| 표시 순서 | `sort_order` | INTEGER | Y | NULL |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

## 각 필드 필요 이유

- `id` : 이미지 한 건을 구분하기 위한 기본키
- `product_id` : 해당 이미지가 어느 상품에 속하는지 표현
- `object_key` : S3를 사용하여 이미지 저장 및 조회를 할 때 필요한 object key를 저장하는 필드
- `sort_order` : 한 상품에 여러 개의 이미지가 존재하는 경우, 화면 표시 순서를 저장하는 필드
- `created_at` : 상품 이미지 최초 저장 시각
- `updated_at` : 상품 이미지 수정 시각
- `deleted_at` : 상품 이미지 삭제 시각

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 이미지를 고유하게 식별 |
| `FOREIGN KEY (product_id)` | 이미지가 연결된 상품을 보장 |
| `NOT NULL (product_id, object_key)` | 이미지 소유 상품과 스토리지 키 필수 |
| `UNIQUE (object_key)` | 동일한 S3 오브젝트를 중복 등록 불가 |
| `CHECK (sort_order >= 0)` | 이미지 순서가 음수 불가 |
| `UNIQUE (product_id, sort_order)` | 한 상품에서 같은 표시 순서를 중복 사용 불가 |

### 상품 테이블과 상품 이미지 테이블을 나눈 이유

- 한 상품마다 한 장이 아닌 여러 장의 이미지를 가지고 있을 수 있기 때문에, 관리를 용이하게 하기 위해서 상품 테이블과 상품 이미지 테이블을 따로 나누게 되었다.
- 상품 테이블에 상품 이미지 필드를 넣어 관리하는 경우, 해당 테이블 내에서 상품 ID 하나 당 여러 개의 이미지 저장이 어려움

## 7.1 product_views

- 사용자별 상품 조회 집계 상태를 관리하는 테이블
- 동일 사용자와 동일 상품의 조회 이력은 하나의 행만 유지한다.
- 마지막 집계 시각으로부터 24시간이 지난 경우에만 상품 조회 수를 다시 증가시키기 위한 기준으로 사용한다.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 상품 조회 이력 ID | `id` | BIGINT | N | Auto Increment | PK |
| 사용자 ID | `user_id` | BIGINT | N | 없음 | FK → `users.id` |
| 상품 ID | `product_id` | BIGINT | N | 없음 | FK → `products.id` |
| 마지막 조회 집계 일시 | `last_viewed_at` | DATETIME | N | 없음 |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |

### 각 필드가 필요한 이유

- `id` : 상품 조회 이력 자체를 고유하게 식별하기 위한 대리키
- `user_id` : 상품을 조회한 사용자를 식별
- `product_id` : 사용자가 조회한 상품을 식별
- `last_viewed_at` : 해당 사용자의 해당 상품 조회가 마지막으로 조회 수에 반영된 시각
  - 현재 시각과 비교하여 마지막 집계 시점으로부터 24시간이 지났는지 판단
  - 24시간 이내 재조회 시에는 조회 수를 증가시키지 않고 기존 시각도 유지
  - 24시간이 지난 경우에만 갱신
- `created_at` : 해당 사용자와 상품 조합의 조회 이력이 최초 생성된 시각

### 키 설정 이유

- `id` : ORM 엔티티 매핑과 식별을 단순화하기 위한 대리키
- `user_id` : 실제 존재하는 사용자만 조회 이력을 생성할 수 있도록 `users.id`를 외래키로 참조
- `product_id` : 실제 존재하는 상품만 조회 이력을 생성할 수 있도록 `products.id`를 외래키로 참조
- `(user_id, product_id)` : 동일 사용자의 동일 상품 조회 상태를 하나의 행으로만 유지하기 위해 UNIQUE 제약 적용

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 상품 조회 이력을 고유하게 식별 |
| `FOREIGN KEY (user_id)` | 조회 사용자를 실제 회원과 연결 |
| `FOREIGN KEY (product_id)` | 조회 대상을 실제 상품과 연결 |
| `UNIQUE (user_id, product_id)` | 동일 사용자·상품 조합당 하나의 조회 상태만 유지 |
| `NOT NULL (user_id, product_id, last_viewed_at, created_at)` | 조회 집계 판단에 필요한 값을 항상 보장 |

### 조회 수 집계 정책

- 최초 조회
  - `(user_id, product_id)`에 해당하는 행이 없으면 `product_views` 행을 생성
  - `last_viewed_at`을 현재 시각으로 저장
  - `products.views`를 1 증가

- 24시간 이내 재조회
  - 기존 `last_viewed_at`으로부터 24시간이 지나지 않았다면 아무 값도 변경하지 않음
  - `products.views`도 증가시키지 않음

- 24시간 경과 후 재조회
  - `last_viewed_at`을 현재 시각으로 갱신
  - `products.views`를 1 증가

- `(user_id, product_id)` UNIQUE 제약과 조건부 UPDATE를 이용하여
  동시 요청에서도 하나의 요청만 새로운 조회로 집계되도록 한다.

## 8. user_preferences

- 사용자의 선물 취향 정보를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 선호 ID | `id` | BIGINT | N | Auto Increment | PK |
| 사용자 ID | `user_id` | BIGINT | N | 없음 | FK → `users.id`, UNIQUE |
| 취향 텍스트 | `preference` | TEXT | Y | NULL |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id` : 선물 취향 row 자체를 식별하는 대리키
- `user_id` : 선물 취향을 입력한 사용자를 식별 (UNIQUE로 1인당 1건만 허용)
- `preference` : 사용자가 자신의 선물 취향 자연어를 입력하면 저장하기 위해
    - 타입 선정 이유
        - 이 필드는 사용자가 입력한 선물 취향 자연어를 그대로 AI 모델에 전달하기 위해서만 존재한다. 때문에 검색, 정렬이 필요하지 않고 현재 300자로 비즈니스 제한이 존재하나 추후 변동 가능성이 있어 VARCHAR가 아닌 TEXT를 사용하기로 결정했다.
- `updated_at`  : 선물 취향 텍스트 수정 일시
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 비선호 카테고리와 분리한 이유

- 자유 텍스트로 입력하는 사용자의 취향과 카테고리별로 선택하는 비선호의 데이터 구조가 다르기 때문

## 9. user_dislike_categories

- 사용자의 비선호 카테고리를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 비선호 카테고리 ID | `id`  | BIGINT | N | Auto Increment | PK |
| 사용자 ID | `user_id` | BIGINT | N | 없음 | FK → `users.id` |
| 카테고리 ID | `category_id` | BIGINT | N | 없음 | FK → `categories.id` |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id` : 사용가자 선택한 비선호 카테고리
- `user_id` : 비선호 카테고리를 등록한 사용자를 식별
- `category_id` : 체크한 비선호 카테고리를 식별, 한 사용자가 여러 개의 비선호 카테고리 선택이 가능
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 대리키를 기본키로 설정한 이유

`id`는 사용자와 카테고리 간 비선호 관계를 독립적으로 식별하기 위한 대리키이다. `(user_id, category_id)` 복합키 대신 단일 pk를 사용하게 된 이유는 ORM의 엔티티 매핑, 관계 수정 및 참조를 단순화하기 위해 결정하였다.

추가로 동일한 사용자가 동일 카테고리를 중복 등록하는 문제를 방지하기 위해 `(user_id, category_id)`에 유니크 제약을 걸었다.

## 10. gift_histories

- 상품 선물 주문과 처리 상태를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 선물 ID | `id` | BIGINT | N | Auto Increment | PK |
| 발신자 ID | `sender_id` | BIGINT | N | 없음 | FK → `users.id` |
| 수신자 ID | `recipient_id` | BIGINT | N | 없음 | FK → `users.id` |
| 상품 ID | `product_id` | BIGINT | N | 없음 | FK → `products.id` |
| 선물 수량 | `quantity` | INTEGER | N |  |  |
| 완료 당시 단가 | `product_price_snapshot` | NUMERIC(12,0) | N | 없음 |  |
| 완료 당시 상품명 | `product_name_snapshot` | VARCHAR(255) | N | 없음 |  |
| 선물 상태 | `status` | VARCHAR(20) | N | `'PROCESSING'` |  |
| 완료일시 | `completed_at` | DATETIME | Y | NULL |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id`: 선물 건을 고유하게 식별
    - 선물 상세, 리뷰, 알림, 이력 조회에서 사용
- `sender_id`: 선물을 보내는 사용자를 식별
- `recipient_id`: 선물을 받는 사용자를 식별
- `product_id`: 어떤 상품을 선물했는지 식별
- `quantity`: 선물할 상품 수량을 저장
    - 요구사항상 1개 이상 999개 이하로 제한
- `product_price` : 선물 완료 당시 상품의 개별 가격을 저장
    - 이후 상품 가격이 변경되어도 과거 이력을 유지 가능
- `product_name`: 선물 완료 당시 상품명을 저장
    - 이후 상품명이 변경되거나 상품이 판매 중지되어도 이력에 당시 이름 표시 가능
- `status`: 선물 처리 상태를 관리
    - `PROCESSING`, `COMPLETED`, `FAILED`
- `completed_at`: 선물 처리가 실제로 완료된 시점을 기록
    - 아직 완료되지 않은 경우 NULL
- `created_at`: row 생성 시점(선물 완료 요청이 생성된 시점)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 키 선정 이유

- product_id, sender_id, recipent_id 모두 한 선물 이력에서 발신자, 수신자, 선물 상품 식별을 위해 외래키를 참조하도록 하였다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 선물 이력 건을 고유하게 식별 |
| `FOREIGN KEY (sender_id)` | 발신자를 실제 회원과 연결 |
| `FOREIGN KEY (recipient_id)` | 수신자를 실제 회원과 연결 |
| `FOREIGN KEY (product_id)` | 실제 상품만 선물 가능 |
| `CHECK (sender_id <> recipient_id)` | 자기 자신에게 선물 불가 |
| `CHECK (quantity BETWEEN 1 AND 999)` | 상품 재고 수량 범위를 보장 |
| `CHECK (product_price_snapshot >= 0)` | 스냅샷 가격 음수 방지 |
| `CHECK (status IN ('PROCESSING', 'COMPLETED', 'FAILED'))` | 선물 상태를 제한 |
| `NOT NULL (sender_id, recipient_id, product_id, quantity, product_price_snapshot, product_name_snapshot)` | 완료 이력에 필요한 값 보장 |

## 11. reviews

- 선물 상품에 대한 리뷰를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 리뷰 ID | `id` | BIGINT | N | Auto Increment | PK |
| 선물 이력 ID | `gift_history_id` | BIGINT | N | 없음 | FK → `gift_histories.id`, UNIQUE |
| 작성자 ID | `user_id` | BIGINT | N | 없음 | FK → `users.id` |
| 별점 | `rating` | SMALLINT | N | 없음 |  |
| 리뷰 텍스트 | `review_text` | TEXT | N | 없음 |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |
- `id` : 리뷰를 고유하게 식별하기 위한 식별자
- `gift_histories_id` : 어떤 선물에 대한 리뷰인지를 연결하기 위한 id
    - 리뷰 작성 권한(받은 사람만 작성 가능)과 “1개 선물 당 1개 리뷰” 검증에 필요
- `user_id` : 리뷰 작성자를 식별
    - 받은 선물의 수신자 본인인지를 확인
    - 본인 리뷰만 조회할 수 있도록 권한 검증에 사용
- `rating` : 사용자가 입력한 리뷰 별점 저장
- `review_text` : 사용자가 작성한 상세 리뷰 저장
    - 타입 선정 이유
        - 이 필드는 사용자가 입력한 상세 리뷰를 그대로 AI 모델에 전달하기 위해서만 존재한다. 때문에 검색, 정렬이 필요하지 않고 현재 300자로 비즈니스 제한이 존재하나 추후 변동 가능성이 있어 VARCHAR가 아닌 TEXT를 사용하기로 결정했다.
- `created_at` : 리뷰 생성 일시
- `updated_at` : 리뷰 수정 일시
- `deleted_at` : 리뷰 삭제 일시

### 키 설정 이유

- `gift_history_id UIQUE` : 선물 이력에 연결하기 위해 참조하는 외래키
    - 존재하지 않는 선물에 리뷰가 등록되는 것을 방지
    - 하나의 선물에는 리뷰를 하나만 작성할 수 있으므로, 유니크 제약 설정
- `user_id` : 리뷰를 작성한 사람을 식별하기 위해 참조하는 외래키
    - 실제 가입된 사용자만 리뷰 작성 가능
    - 작성자 본인 리뷰 조회·수정·삭제 권한 검증 가능

### 제약사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 리뷰를 고유하게 식별 |
| `FOREIGN KEY (gift_history_id)` | 리뷰 대상 선물을 연결 |
| `FOREIGN KEY (user_id)` | 리뷰 작성자를 연결 |
| `UNIQUE (gift_history_id)` | 하나의 선물당 리뷰 한 건만 허용 |
| `CHECK (rating BETWEEN 1 AND 5)` | 별점 범위 1~5로 제한 |
| `CHECK (rating = FLOOR(rating))` | 0.5 단위 별점을 방지 |
| `CHECK (review_text IS NULL OR CHAR_LENGTH(review_text) <= 300)` | 리뷰 최대 300자를 보장 |
| `NOT NULL (gift_history_id, user_id, rating)` | 리뷰의 대상·작성자·별점을 필수 |

## 12. notifications

- 사용자에게 발송되는 알림을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 알림 ID | `id` | BIGINT | N | Auto Increment | PK |
| 수신자 ID | `recipient_id` | BIGINT | N | 없음 | FK → `users.id`  |
| 선물 이력 ID | `gift_history_id` | BIGINT | Y | 없음 | FK → `gift_history.id` |
| 읽은 시각 | `read_at` | DATETIME | Y | NULL |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id` : 알림을 식별하기 위한 식별자
- `recipent_id` : 알림 수신인, 즉 선물을 받은 사람을 식별
- `gift_history_id` : 알림에 기재되는 선물 내역을 식별
- `read_at` : 알림 수신자가 알림을 읽은 시각
- `created_at`: row 생성 시점(알림 생성 시각)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 알림을 고유하게 식별 |
| `FOREIGN KEY (recipient_id)` | 알림을 받을 사용자를 연결 |
| `FOREIGN KEY (gift_history_id)` | 관련 선물 상세 이동을 위해 연결 |
| `CHECK (read_at IS NULL OR read_at >= created_at)` | 생성 전에 읽은 알림 존재 불가 |
| `NOT NULL (recipient_id, created_at)` | 알림 표시 필수값 보장 |

---

## 13. user_sessions

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 세션 ID | `id` | BIGINT | N | Auto increment | PK |
| 사용자 ID | `user_id` | BIGINT | N |  | FK → `users.id` |
| 리프레시 토큰 | `refresh_token` | CHAR(64) | N | 없음 | UNIQUE |
| 토큰 폐기 일시 | `revoked_at` | DATETIME | Y | NULL |  |
| 생성 일시 | `created_at` | DATETIME | N | `now()` |  |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` |  |
| 삭제 일시 | `deleted_at` | DATETIME | Y | NULL |  |

### 각 필드가 필요한 이유

- `id` : 레코드를 식별하기 위한 ID
- `user_id` : 발급 받은 유저를 식별하기 위한 ID
- `refresh_token` : 사용자 로그인 후 JWT 인증을 위해 생성되는 refresh_token을 단방향 해시하여 저장
- `revoked_at` : 리프레시 토큰이 폐기된 시점
- `created_at`: row 생성 시점(리프레시 토큰 생성 시각)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점

### 제약사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (id)` | 레코드를 식별하기 위한 ID |
| `FOREIGN KEY (user_id)` | 발급 받은 유저를 식별하기 위한 ID |
| `UNIQUE (refresh_token)` | 동일한 리프레시 토큰의 중복 저장 방지 |
| `CHECK (expires_at > created_at)` | 생성 전에 만료되는 오류 방지 |
| `CHECK (revoked_at IS NULL OR revoked_at >= created_at)` | 생성 전에 폐기되는 오류 방지 |

---

## 14. `recipient_profiles`

수신자별 AI 추천 프로파일의 처리 상태와 입력 변경 여부, 추천 결과 버전 및 재시도 상태를 관리한다.

사용자 한 명은 최대 하나의 수신자 프로파일을 가진다. 비선호 카테고리가 변경되면 해당 프로파일의 변경 시각을 갱신하고, 스케줄러가 AI 추천 생성 요청 시점을 판단한다.

| 한글명 | 컬럼명 | 타입 | NULL 허용 | 기본값 | 키/제약조건 | 설명 |
| --- | --- | --- | --- | --- | --- | --- |
| 프로파일 ID | `id` | BIGINT | N | Auto Increment | PK | 수신자 프로파일 식별자 |
| 수신자 ID | `recipient_id` | BIGINT | N | - | FK → `users.id`, UNIQUE | 추천 결과가 적용되는 사용자 ID |
| 프로파일 상태 | `profile_status` | VARCHAR(20) | N | `NONE` | CHECK | AI 추천 프로파일 처리 상태 |
| 마지막 전송 시도 버전 | `source_version` | BIGINT | N | `0` | CHECK (`source_version >= 0`) | AI 서버에 전송한 입력 데이터의 최신 버전 |
| 현재 저장된 추천 결과 버전 | `analyzed_source_version` | BIGINT | N | `0` | CHECK (`analyzed_source_version >= 0`) | BE에 정상적으로 저장된 추천 결과의 버전 |
| 재시도 횟수 | `retry_count` | TINYINT UNSIGNED | N | `0` | CHECK (`retry_count BETWEEN 0 AND 2`) | 현재 `source_version`의 AI 요청 재시도 횟수 |
| 마지막 비선호 변경 시각 | `last_changed_at` | DATETIME | Y | NULL | - | 사용자의 비선호 카테고리가 마지막으로 변경된 시각 |
| 최초 미반영 변경 시각 | `window_started_at` | DATETIME | Y | NULL | - | 아직 AI 추천에 반영되지 않은 변경 구간의 최초 시작 시각 |
| 현재 PENDING 시작 시각 | `pending_since` | DATETIME | Y | NULL | - | 현재 버전의 AI 추천 요청이 PENDING 상태로 시작된 시각 |
| 생성 일시 | `created_at` | DATETIME | N | `now()` | - | 프로파일 생성 시각 |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` | - | 프로파일 수정 시각 |

### 각 필드가 필요한 이유

- `id`
  - 수신자 프로파일 자체를 고유하게 식별하기 위한 대리키
  - `recipient_id`를 PK로 직접 사용하는 대신 별도의 PK를 두어 ORM 엔티티 식별과 향후 확장을 단순화

- `recipient_id`
  - AI 추천 대상이 되는 사용자를 식별
  - `users.id`를 외래키로 참조
  - 사용자 한 명당 하나의 수신자 프로파일만 생성되도록 UNIQUE 제약 적용

- `profile_status`
  - 해당 수신자의 AI 추천 처리 상태를 관리
  - `NONE`, `PENDING`, `COMPLETED`, `FAILED` 상태를 통해 추천 요청 및 처리 결과를 구분

- `source_version`
  - AI 서버에 전달하는 추천 입력 데이터의 버전
  - 취향 및 비선호 데이터 변경에 따라 새로운 추천 요청을 생성할 때 증가
  - 동일 요청의 재시도에서는 기존 버전을 유지

- `analyzed_source_version`
  - 현재 BE에 정상적으로 저장된 추천 결과가 어떤 입력 버전을 기준으로 생성되었는지 저장
  - `source_version`과 비교하여 현재 추천 결과가 최신 상태인지 판단

- `retry_count`
  - 현재 `source_version`에 대한 AI 추천 요청 재시도 횟수
  - 최대 재시도 횟수를 제한하고 최종 실패 여부를 판단하기 위해 사용

- `last_changed_at`
  - 사용자의 비선호 카테고리가 마지막으로 변경된 시각
  - 마지막 변경 이후 일정 시간이 지났는지 확인하여 AI 추천 요청 시점을 결정하는 데 사용

- `window_started_at`
  - 아직 AI 추천에 반영되지 않은 변경이 최초 발생한 시각
  - 변경이 반복되는 경우에도 최대 대기 시간을 판단하기 위한 기준으로 사용

- `pending_since`
  - 현재 추천 요청이 `PENDING` 상태로 시작된 시각
  - 일정 시간 이상 처리되지 않은 요청의 재시도 여부를 판단하는 데 사용

- `created_at`
  - 수신자 프로파일이 최초 생성된 시각

- `updated_at`
  - 수신자 프로파일 상태 또는 버전 정보가 마지막으로 수정된 시각

### `profile_status`

| 상태 | 설명 |
| --- | --- |
| `NONE` | 아직 AI 추천 생성 요청이 없거나 초기 상태 |
| `PENDING` | AI 서버에 추천 생성을 요청했고 결과를 기다리는 상태 |
| `COMPLETED` | 현재 요청 버전의 추천 결과가 정상적으로 저장된 상태 |
| `FAILED` | 재시도 한도를 초과했거나 추천 생성에 최종 실패한 상태 |

### 주요 컬럼 관리 기준

#### `source_version`

AI 서버에 요청하는 추천 입력 데이터의 버전이다.

- 새로운 입력 변경을 AI 서버에 요청하기 직전에 1 증가시킨다.
- 같은 입력에 대한 재시도에서는 증가시키지 않는다.
- AI 요청과 콜백에 동일한 `sourceVersion`을 사용한다.
- 새로운 비선호 변경이 발생하여 새 추천 요청을 생성할 때만 다음 버전으로 증가한다.

#### `analyzed_source_version`

BE에 정상적으로 저장된 추천 결과의 버전이다.

- AI 콜백 결과와 추천 상품 목록이 모두 정상적으로 저장된 경우에만 갱신한다.
- 저장에 실패하면 기존 값을 유지한다.
- 정상 저장 시 콜백의 `sourceVersion` 값으로 갱신한다.
- 항상 `analyzed_source_version <= source_version`을 만족해야 한다.

#### `retry_count`

현재 `source_version` 요청의 재시도 횟수이다.

- 최초 요청 시 `0`으로 초기화한다.
- 동일한 `source_version`으로 재요청할 때마다 1 증가시킨다.
- 최대 재시도 횟수는 2회이다.
- 추천 결과가 정상적으로 저장되면 `0`으로 초기화한다.
- 새 `source_version` 요청이 시작되면 이전 버전의 재시도 횟수와 관계없이 `0`으로 초기화한다.
- 최대 재시도 횟수를 초과하면 `profile_status`를 `FAILED`로 변경한다.

재시도 상태를 DB에 저장함으로써 서버가 재시작되거나 여러 BE 인스턴스가 동시에 동작하더라도 동일한 재시도 횟수를 기준으로 처리할 수 있다.

#### `last_changed_at`

사용자의 비선호 카테고리가 마지막으로 변경된 시각이다.

- 비선호 카테고리가 변경될 때마다 현재 시각으로 갱신한다.
- 마지막 변경 이후 일정 시간이 지나야 AI 추천 요청 대상이 된다.
- 요청에 포함된 변경 사항만 존재하면 AI 요청이 정상 접수된 후 NULL로 초기화한다.

#### `window_started_at`

아직 추천 결과에 반영되지 않은 변경 구간의 최초 시작 시각이다.

- 미반영 변경이 처음 발생했을 때만 현재 시각을 저장한다.
- 같은 변경 대기 구간에서 비선호 카테고리가 다시 변경되더라도 기존 값을 유지한다.
- 장기간 변경이 반복되는 경우에도 최대 대기 시간을 판단하는 기준으로 사용한다.
- 요청에 포함된 변경 사항만 존재하면 AI 요청이 정상 접수된 후 NULL로 초기화한다.

#### `pending_since`

현재 버전의 추천 요청이 시작된 시각이다.

- AI 서버가 요청을 정상 접수하면 현재 시각을 저장한다.
- 추천 결과가 정상적으로 저장되면 NULL로 초기화한다.
- 일정 시간 이상 PENDING 상태가 유지되면 재시도 대상을 조회하는 기준으로 사용한다.
- 최종 실패 처리 시에도 NULL로 초기화한다.

### 재시도 정책

1. BE가 AI 서버로 새로운 추천 생성 요청을 보내기 전에 `source_version`을 증가시킨다.
2. AI 서버가 요청을 정상 접수하면 다음과 같이 변경한다.
   - `profile_status = PENDING`
   - `pending_since = now()`
   - `retry_count = 0`
3. AI 결과 저장에 실패하면 기존 추천 결과와 `analyzed_source_version`을 유지한다.
4. 정해진 재시도 대기 시간이 지난 후 동일한 `source_version`으로 재요청한다.
5. 재요청 직전에 `retry_count`를 1 증가시킨다.
6. 최대 2회까지 재시도한다.
7. 추천 결과가 정상적으로 저장되면 다음과 같이 변경한다.
   - `analyzed_source_version = source_version`
   - `profile_status = COMPLETED`
   - `pending_since = NULL`
   - `retry_count = 0`
8. 최대 재시도 횟수를 초과하면 다음과 같이 변경한다.
   - `profile_status = FAILED`
   - `pending_since = NULL`
   - 기존 추천 결과는 유지

### 기본키 설계

`recipient_id`를 기본키로 직접 사용하지 않고 별도의 `id`를 대리키로 사용한다.

- `id`
  - 테이블 내부 식별을 위한 PK
  - ORM 엔티티 매핑과 식별을 단순화

- `recipient_id`
  - `users.id`를 참조하는 FK
  - 한 사용자당 최대 하나의 수신자 프로파일만 생성되도록 UNIQUE 제약 적용

### 제약조건

```sql
CONSTRAINT uk_recipient_profiles_recipient
    UNIQUE (recipient_id),

CONSTRAINT chk_recipient_profiles_status
    CHECK (
        profile_status IN ('NONE', 'PENDING', 'COMPLETED', 'FAILED')
    ),

CONSTRAINT chk_recipient_profiles_source_version
    CHECK (source_version >= 0),

CONSTRAINT chk_recipient_profiles_analyzed_version
    CHECK (
        analyzed_source_version >= 0
        AND analyzed_source_version <= source_version
    ),

CONSTRAINT chk_recipient_profiles_retry_count
    CHECK (retry_count BETWEEN 0 AND 2)
```

### 권장 인덱스

```sql
CREATE INDEX idx_recipient_profiles_last_changed_at
    ON recipient_profiles (last_changed_at);

CREATE INDEX idx_recipient_profiles_window_started_at
    ON recipient_profiles (window_started_at);

CREATE INDEX idx_recipient_profiles_status_pending
    ON recipient_profiles (profile_status, pending_since);
```

---

## 15. `recipient_recommended_products`

수신자별 AI 추천 상품과 추천 순서를 저장하는 테이블이다.

AI 서버가 전달한 상품 ID 배열의 순서를 `rank_order`로 저장하며, 하나의 수신자에게 최대 30개의 추천 상품을 저장한다.

추천 결과의 과거 버전을 누적하지 않고, 새로운 추천 결과가 생성되면 기존 추천 결과를 전체 교체하여 최신 결과만 유지한다.

| 한글명 | 컬럼명 | 타입 | NULL 허용 | 기본값 | 키/제약조건 | 설명 |
| --- | --- | --- | --- | --- | --- | --- |
| AI 추천 상품 ID | `id` | BIGINT | N | Auto Increment | PK | 추천 상품 행 식별자 |
| 수신자 ID | `recipient_id` | BIGINT | N | - | FK → `recipient_profiles.recipient_id` | 추천 결과가 적용되는 사용자 ID |
| 상품 ID | `product_id` | BIGINT | N | - | FK → `products.id` | AI가 추천한 상품 ID |
| 배열 순위 | `rank_order` | TINYINT UNSIGNED | N | - | CHECK (`rank_order BETWEEN 1 AND 30`) | AI 서버가 반환한 배열 내 상품 순위 |
| 결과 생성 버전 | `source_version` | BIGINT | N | - | CHECK (`source_version >= 0`) | 해당 추천 결과를 생성한 입력 데이터 버전 |
| 생성 일시 | `created_at` | DATETIME | N | `now()` | - | 추천 결과 생성 시각 |
| 수정 일시 | `updated_at` | DATETIME | N | `now()` | - | 추천 결과 수정 시각 |

### 각 필드가 필요한 이유

- `id`
  - AI 추천 상품 관계 자체를 고유하게 식별하기 위한 대리키
  - `(recipient_id, product_id)`를 복합 PK로 사용하는 대신 단일 PK를 사용하여 ORM 엔티티 매핑과 식별을 단순화

- `recipient_id`
  - 추천 결과의 대상이 되는 수신자를 식별
  - `recipient_profiles.recipient_id`를 외래키로 참조

- `product_id`
  - AI가 해당 수신자에게 추천한 상품을 식별
  - `products.id`를 외래키로 참조

- `rank_order`
  - AI 서버가 반환한 추천 상품 배열의 순서를 저장
  - 1~30 범위의 값을 사용하여 상품 목록을 AI 추천순으로 정렬

- `source_version`
  - 해당 추천 결과가 어떤 수신자 데이터 버전을 기준으로 생성되었는지 저장
  - 추천 결과 이력을 구분하기 위한 키가 아니라 현재 추천 결과가 어떤 입력 버전을 기반으로 생성되었는지 확인하기 위해 사용

- `created_at`
  - 해당 추천 상품 결과가 최초 저장된 시각

- `updated_at`
  - 추천 상품 결과가 마지막으로 수정된 시각

### 대리키를 기본키로 설정한 이유

`id`는 하나의 AI 추천 상품 관계를 독립적으로 식별하기 위한 대리키이다.

`(recipient_id, product_id)`를 복합 PK로 사용하는 대신 단일 PK를 사용하여 ORM 엔티티 매핑과 관계 관리를 단순화하였다.

동일한 수신자에게 동일한 상품이 중복 추천 결과로 저장되는 것은 허용하지 않으므로 `(recipient_id, product_id)`에는 별도로 UNIQUE 제약을 적용한다.

### 저장 정책

- AI 서버가 반환한 `recommendedProductIds` 배열 순서를 `rank_order`로 변환하여 저장한다.
- 배열의 첫 번째 상품은 `rank_order = 1`로 저장한다.
- 한 수신자에게 최대 30개의 상품을 저장한다.
- 동일한 수신자와 상품 조합은 중복 저장할 수 없다.
- AI 서버에서 추천 상품 배열과 정상적인 `rank_order`를 보장한다고 가정한다.
- 따라서 `(recipient_id, rank_order)`에는 별도의 UNIQUE 제약을 두지 않는다.
- 콜백의 `sourceVersion`이 현재 처리 대상 버전과 일치하는 경우에만 추천 결과를 반영한다.
- 추천 상품 전체 저장과 `recipient_profiles` 상태 변경은 하나의 트랜잭션으로 처리한다.
- 일부 상품만 저장되는 경우 전체 저장 실패로 간주하고 롤백한다.

### 추천 결과 교체 정책

추천 결과는 버전별 이력을 누적하지 않고 수신자별 최신 결과만 유지한다.

새로운 추천 결과를 저장할 때는 다음과 같이 처리한다.

1. `recipient_profiles` 행을 조회하고 현재 처리 대상 `sourceVersion`인지 검증한다.
2. AI 서버가 전달한 추천 상품 ID 배열을 검증한다.
3. 해당 수신자의 기존 추천 상품 데이터를 삭제한다.
4. 새로운 추천 결과를 `rank_order` 순서와 함께 저장한다.
5. 전체 추천 상품 저장이 성공한 경우에만 프로파일 상태를 갱신한다.
   - `analyzed_source_version = sourceVersion`
   - `profile_status = COMPLETED`
   - `pending_since = NULL`
   - `retry_count = 0`
6. 처리 도중 오류가 발생하면 전체 트랜잭션을 롤백하여 기존 추천 결과를 유지한다.

### `source_version`을 UNIQUE 조건에 포함하지 않는 이유

추천 결과는 과거 버전별 데이터를 누적하는 방식이 아니라 새로운 결과가 생성될 때 기존 데이터를 전체 교체하는 방식이다.

따라서 하나의 수신자에 대해 동시에 여러 `source_version`의 추천 결과가 존재하지 않는다.

`source_version`은 추천 상품 행의 유일성을 결정하기 위한 값이 아니라, 해당 결과가 어떤 입력 데이터 버전을 기준으로 생성되었는지 확인하기 위한 용도로 사용한다.

따라서 추천 상품 중복 방지는 다음 제약으로 처리한다.

```sql
UNIQUE (recipient_id, product_id)
```

### 제약조건

```sql
CONSTRAINT uk_recipient_recommended_product
    UNIQUE (recipient_id, product_id),

CONSTRAINT chk_recipient_recommended_rank_order
    CHECK (rank_order BETWEEN 1 AND 30),

CONSTRAINT chk_recipient_recommended_source_version
    CHECK (source_version >= 0)
```

### 권장 인덱스

수신자별 AI 추천 상품을 `rank_order` 순서로 조회하는 것이 주요 조회 패턴이므로 다음 인덱스를 사용한다.

```sql
CREATE INDEX idx_recipient_recommended_products_recipient_rank
    ON recipient_recommended_products (
        recipient_id,
        rank_order
    );
```

`UNIQUE (recipient_id, product_id)`는 동일 상품의 중복 저장을 막기 위한 정합성 제약이고,

`(recipient_id, rank_order)` 인덱스는 특정 수신자의 추천 상품을 추천 순서대로 조회하기 위한 조회 성능 최적화 목적이다.

### 조회 기준

현재 추천 상품 결과는 최신 결과만 유지하기 때문에 특정 수신자의 데이터를 `rank_order` 순서로 조회한다.

```sql
SELECT
    product_id,
    rank_order,
    source_version
FROM recipient_recommended_products
WHERE recipient_id = :recipientId
ORDER BY rank_order ASC;
```

추천 상품에 품절, 삭제 또는 판매 중지된 상품이 포함된 경우 해당 상품을 제외하고 반환한다.

부족한 상품 수를 일반 상품으로 보충할지는 상품 탐색 API의 추천 정렬 정책에 따라 처리한다.

---

## 복합 인덱스 추가

```sql
-- 수신자 AI 추천 프로파일

CREATE UNIQUE INDEX uk_recipient_profiles_recipient
    ON recipient_profiles (recipient_id);

CREATE INDEX idx_recipient_profiles_last_changed_at
    ON recipient_profiles (last_changed_at);

CREATE INDEX idx_recipient_profiles_window_started_at
    ON recipient_profiles (window_started_at);

CREATE INDEX idx_recipient_profiles_status_pending
    ON recipient_profiles (
        profile_status,
        pending_since
    );


-- AI 추천 상품

CREATE UNIQUE INDEX uk_recipient_recommended_products_recipient_product
    ON recipient_recommended_products (
        recipient_id,
        product_id
    );

CREATE INDEX idx_recipient_recommended_products_recipient_rank
    ON recipient_recommended_products (
        recipient_id,
        rank_order
    );
```

---

## 테이블 간 관계 추가

| 부모 테이블 | 자식 테이블 | FK | 관계 | 식별 여부 | 이렇게 설정한 이유 |
| --- | --- | --- | --- | --- | --- |
| `users` | `recipient_profiles` | `recipient_id` | 1 : 0..1 | 비식별 | `recipient_profiles`는 자체 PK `id`를 가지며 사용자 한 명당 하나의 수신자 프로파일만 존재하도록 `recipient_id`에 UNIQUE 제약을 적용했기 때문 |
| `recipient_profiles` | `recipient_recommended_products` | `recipient_id` | 1 : 0..N | 비식별 | 하나의 수신자 프로파일에는 여러 AI 추천 상품이 존재할 수 있으며 `recipient_recommended_products`는 자체 PK `id`를 가지기 때문 |
| `products` | `recipient_recommended_products` | `product_id` | 1 : 0..N | 비식별 | 하나의 상품은 여러 수신자에게 추천될 수 있으며 `product_id`는 추천 상품 테이블의 PK가 아닌 일반 FK이기 때문 |

### 전체 관계 구조

```text
users
  1
  │
  │ 0..1
  ▼
recipient_profiles
  1
  │
  │ 0..N
  ▼
recipient_recommended_products
  N
  │
  │ 1
  ▼
products
```

`recipient_profiles`와 `products`는 전체적으로 N:M 관계이며, `recipient_recommended_products`가 두 테이블 사이의 연결 엔티티 역할을 한다.

각 `recipient_recommended_products` 행은 하나의 수신자와 하나의 상품을 연결하지만, 하나의 수신자는 여러 추천 상품을 가질 수 있고 하나의 상품 역시 여러 수신자에게 추천될 수 있다.

### 삭제 정책

- `users`와 연결된 `recipient_profiles` 데이터가 존재하는 상태에서 사용자가 물리적으로 삭제되는 것을 방지하기 위해 `recipient_profiles.recipient_id`에는 `ON DELETE RESTRICT`를 적용한다.
- `recipient_profiles`를 물리적으로 삭제하는 경우 해당 프로파일에 종속된 추천 상품도 함께 삭제할 수 있도록 `recipient_recommended_products.recipient_id`에는 `ON DELETE CASCADE` 적용을 고려할 수 있다.
- `products`는 소프트 삭제를 사용하므로 추천 상품과 연결되어 있더라도 일반적으로 물리 삭제하지 않고 `deleted_at`을 통해 삭제 상태를 관리한다.

---
## 복합 인덱스 선정

```sql
-- 사용자
CREATE UNIQUE INDEX uk_users_email
    ON users (email);
    
CREATE INDEX idx_user_sessions_user
		ON user_sessions (user_id);
		
CREATE INDEX idx_user_sessions_expires
		ON user_sessions (expires_at);
		

-- 친구
ALTER TABLE friends
    ADD UNIQUE (user_id, friend_user_id);

-- 보낸/받은 선물
CREATE INDEX idx_gift_histories_sender_created
    ON gift_histories (sender_id, created_at DESC, gift_history_id DESC);

CREATE INDEX idx_gift_histories_recipient_created
    ON gift_histories (recipient_id, created_at DESC, gift_history_id DESC);
    
CREATE INDEX idx_products_active_views
    ON products (
        deleted_at,
        views DESC,
        product_id DESC
    );

CREATE INDEX idx_products_active_sales
    ON products (
        deleted_at,
        sales DESC,
        product_id DESC
    );

-- 상품 정렬
CREATE INDEX idx_products_category_views
    ON products (
        category_id, deleted_at,
        views DESC, product_id DESC
    );

CREATE INDEX idx_products_category_sales
    ON products (
        category_id, deleted_at,
        sales DESC, product_id DESC
    );
    

-- 알림
CREATE INDEX idx_notifications_recipient_created
    ON notifications (
        recipient_id, created_at DESC, id DESC
    );
    

-- 리뷰
CREATE UNIQUE INDEX uk_reviews_gift
    ON reviews (gift_history_id);

-- 약관
CREATE UNIQUE INDEX uk_terms_code_version
    ON terms (term_code, version);

ALTER TABLE term_consents
    ADD PRIMARY KEY (user_id, term_id);
```

## 2.1 테이블 간 관계

| 부모 테이블 | 자식 테이블 | FK | 관계 | 식별 여부 | 이렇게 설정한 이유 |
| --- | --- | --- | --- | --- | --- |
| `users` | `user_gift_preferences` | `user_id` | 1 : 0..1 | 비식별 | `user_gift_preferences`는 자체 PK `id`를 가지며 `user_id`는 UNIQUE 제약이 걸린 일반 FK이기 때문 |
| `users` | `terms_consents` | `user_id` | 1 : 0..N | 비식별 | 사용자 한 명이 서로 다른 여러 약관에 동의할 수 있으며, `terms_consents` 의 pk는 대리키를 사용했기 때문 |
| `users` | `friends` | `user_id` | 1 : 0..N | 비식별 | `friends`는 자체 PK `id`를 가지며 `user_id`는 일반 FK이기 때문 |
| `users` | `friends` | `friend_user_id` | 1 : 0..N | 비식별 | `friends`는 자체 PK `id`를 가지며 `friend_user_id`는 일반 FK이기 때문 |
| `users` | `gift_histories` | `sender_id` | 1 : 0..N | 비식별 | 선물이력은 자체 PK `id`로 식별되고 `sender_id`는 일반 FK이기 때문 |
| `users` | `gift_histories` | `recipient_id` | 1 : 0..N | 비식별 | 선물이력은 자체 PK `id`로 식별되고 `recipient_id`는 일반 FK이기 때문 |
| `users` | `reviews` | `user_id` | 1 : 0..N | 비식별 | `user_id`는 리뷰의 PK가 아닌 일반 FK이기 때문 |
| `users` | `notifications` | `recipient_id` | 1 : 0..N | 비식별 | 알림은 자체 PK `id`로 식별되고 `recipient_id`는 일반 FK이기 때문 |
| `users` | `user_dislike_categories` | `user_id` | 1 : 0..N | 비식별 | 한 사용자는 비선호 카테고리를 0개 이상 선택할 수 있고, `user_dislike_categories` 는 대리키로 자체 pk 값을 갖기 때문 |
| `users` | `user_session` | `user_id` | 1 : 0..N | 비식별 | 한 사용자는 세션을 0개 이상 선택할 수 있고, `user_session` 은 대리키로 자체 pk 값을 갖기 때문 |
| `terms` | `terms_consents` | `term_id` | 1 : 0..N | 비식별 | 약관 하나 당 여러 약관 동의가 존재할 수 있으며, `terms_consents` 의 pk는 대리키를 사용했기 때문 |
| `categories` | `products` | `category_id` | 1 : 0..N | 비식별 | `products`는 자체 PK인 `product_id`를 가지고 있고 `category_id`는 일반 FK이기 때문 |
| `categories` | `user_dislike_categories` | `category_id` | 1 : 0..N | 비식별 | 하나의 카테고리는 여러 사용자의 비선호 목록에 포함될 수 있으며, `user_dislike_categories` 는 대리키로 자체 pk 값을 갖기 때문 |
| `products` | `product_images` | `product_id` | 1 : 0..N | 비식별 | `product_images`는 자체 PK인 `product_image_id`를 가지고 있어 `product_id`는 일반 FK이기 때문 |
| `products` | `gift_histories` | `product_id` | 1 : 0..N | 비식별 | `product_id`는 선물이력의 PK가 아니라 일반 FK이기 때문 |
| `gift_histories` | `reviews` | `gift_history_id` | 1 : 0..1 | 비식별 | `reviews`는 자체 PK `id`를 사용하며 `gift_history_id`는 `UNIQUE FK`일 뿐 PK는 아니기 때문 |
| `gift_histories` | `notifications` | `gift_history_id` | 1 : 0..N | 비식별 | `gift_history_id`는 알림의 PK가 아니라 일반 FK이기 때문
 |

---

# 3. 확장

## (1) 기획 측면

### users

- B2B 계약을 맺어 상품을 제공하는 회사에 상품 등록·수정 권한을 부여할 수 있어, `role`(또는 별도 `roles` 테이블)을 두어 관리자·입점사·일반회원을 구분해 관리할 수 있다.
- 소셜 로그인을 지원하게 되면, `users` 테이블에 컬럼을 계속 추가하는 대신 `social_accounts` 테이블을 별도로 두어 한 사용자가 여러 로그인 수단을 연결하도록 확장할 수 있다.
- 프로필 사진 등록 기능이 생기면, `product_images`와 같은 방식으로 `profile_image_key` 필드를 추가해 관리할 수 있다.

### friends

- 현재 친구 관계는 단방향으로 되어 있지만, 친구 요청에 대한 승인 절차가 추가되면 `status`(PENDING/ACCEPTED) 필드를 두어 승인 기반의 양방향 관계로 확장할 수 있다.
- 특정 사용자와의 관계를 차단하는 기능이 추가되면, `friends` 테이블과 독립적으로 `blocked_users` 테이블을 두어 친구 여부와 무관하게 차단을 관리할 수 있다.
- 친구마다 다르게 부를 수 있는 별칭 기능이 추가되면, `friends` 테이블에 `nickname` 필드를 추가해 관리할 수 있다.

### terms / term_consents

- 약관 시행일을 기준으로 현재 유효한 약관만 조회해야 하는 요구사항이 생기면, `terms` 테이블에 `effective_at` 필드를 추가해 관리할 수 있다.

### categories

- 상품 카테고리를 대분류·중분류·소분류로 세분화해야 하면, `categories` 테이블에 자기 자신을 참조하는 `parent_category_id` 필드를 추가해 계층 구조로 관리할 수 있다.
- 관리자 화면에서 카테고리 노출 순서를 조정해야 하면, `display_order` 필드를 추가해 관리할 수 있다.

### products

- 할인·프로모션 판매를 지원하게 되면, `discount_price`, `discount_start_at`, `discount_end_at` 필드를 추가해 관리할 수 있다.
- 재고 소진이나 판매 중지 같은 상품 상태를 구분해야 하면, `status`(ON_SALE/SOLD_OUT/DISCONTINUED) 필드를 추가해 관리할 수 있다.
- 여러 입점 업체가 각자의 상품을 등록하는 마켓플레이스 형태로 확장되면, `seller_id` FK를 추가해 상품별 판매 주체를 구분할 수 있다.
- 상품별 최소·최대 구매 수량 제한 정책이 생기면, `min_order_quantity`, `max_order_quantity` 필드를 추가해 관리할 수 있다.
- 사이즈·색상 같은 옵션이 있는 상품을 취급하게 되면, `product_options` 테이블을 별도로 두어 하나의 상품이 여러 옵션을 갖도록 확장할 수 있다.
- 인기순 정렬 로직을 정교화(기간별·사용자별 중복 집계 방지 등)하게 되면, 현재 `views` 누적 값 대신 `product_view_events` 테이블을 별도로 두어 조회 이벤트를 개별 기록하고 집계할 수 있다.

### gift_histories

- 실제 PG사 결제가 연동되면, `payments` 테이블을 별도로 두어 `gift_histories`와 연결하고 결제 수단·거래번호·상태를 관리할 수 있다.
- 선물에 메시지(손편지)를 남기는 기능이 추가되면, `message` 필드를 추가해 관리할 수 있다.
- 동일 요청의 중복 처리를 방지해야 하면, `idempotency_key` 필드를 추가해 관리할 수 있다.
- 선물 취소·환불 기능이 추가되면, `status`에 CANCELLED/REFUNDED 값을 확장하고 `cancelled_at` 필드를 추가해 관리할 수 있다.
- 선물 포장지나 카드 디자인을 선택하는 기능이 추가되면, `wrap_template_id` FK를 추가해 관리할 수 있다.

### notifications

- 선물 수신 외에 이벤트, 공지 등 다양한 알림 유형이 추가되면, `notification_type` 필드를 추가해 유형별로 구분할 수 있다.
- 알림 화면에 제목·본문을 직접 노출해야 하면, `title`, `content` 필드를 추가해 관리할 수 있다.
- 사용자별로 알림 수신 여부(마케팅 알림 등)를 설정하는 기능이 추가되면, `notification_settings` 테이블을 별도로 두어 관리할 수 있다.
- 앱 푸시 알림을 지원하게 되면, `push_tokens` 테이블을 별도로 두어 기기별 토큰을 관리할 수 있다.

### 전체 구조

- 운영자의 조치(상품 삭제, 계정 정지 등) 이력을 추적해야 하면, `audit_logs` 테이블을 별도로 두어 관리할 수 있다.

## (2) 데이터 증가 측면

### 1. 상품 조회 수·판매량

- 인기 상품에 조회와 구매 요청이 집중되어 `views`, `sales` 컬럼의 동시 수정이 병목이 되면, `product_view_events`와 같은 이벤트 테이블에 개별 기록을 저장한 후 배치로 집계하도록 확장할 수 있다.
- 조회 수와 판매량을 실시간으로 제공해야 하면, Redis와 같은 캐시에 카운터를 저장하고 일정 주기마다 데이터베이스에 동기화하는 방식으로 확장할 수 있다.

### 2. gift_histories / notifications

- 선물 이력과 알림 데이터가 지속해서 증가하면, `created_at`을 기준으로 월별 또는 분기별 파티셔닝을 적용해 조회 및 관리 범위를 분리할 수 있다.
- 파티셔닝을 적용하게 되면, `reviews.gift_history_id`와 같이 파티션 키가 포함되지 않은 UNIQUE 제약은 데이터베이스의 파티션 제약 조건에 맞게 조정할 수 있다.
- 오래된 알림을 계속 보관해야 하면, 일정 기간이 지난 데이터를 별도의 아카이브 테이블이나 콜드 스토리지로 이동해 운영 테이블에는 최근 데이터만 유지할 수 있다.

### 3. 상품 재고

- 인기 상품에 동시 구매 요청이 집중되어 재고 차감 과정에서 락 경합이 발생하면, `version` 필드를 추가하고 낙관적 락을 적용해 충돌한 요청을 재시도하도록 확장할 수 있다.
- 재고 변경 요청이 크게 증가하면, 상품 기본 정보와 재고 정보를 별도 테이블로 분리하거나 캐시를 활용해 재고 관리 부하를 분산할 수 있다.

### 4. 식별자 생성

- 데이터베이스를 여러 샤드로 분리하게 되어 `AUTO_INCREMENT` 값의 충돌 가능성이 생기면, Snowflake와 같은 분산 ID 생성 방식을 도입해 전체 시스템에서 고유한 식별자를 생성할 수 있다.
- 분산 ID가 필요하지 않은 단일 데이터베이스 환경에서는 현재의 `AUTO_INCREMENT` 방식을 유지할 수 있다.

### 5. 소프트 삭제 데이터

- `deleted_at`을 사용하는 상품·상품 이미지·리뷰의 삭제 데이터가 계속 누적되면, 일정 기간이 지난 데이터를 별도의 아카이브 테이블이나 스토리지로 이동해 운영 테이블의 크기를 관리할 수 있다.
- 보존 기간이 지난 데이터의 영구 삭제가 허용되면, 주기적인 배치 작업으로 물리 삭제해 인덱스 크기와 백업 시간을 줄일 수 있다.

### 6. 상품 상세 정보

- 상품 설명과 같은 대용량 `TEXT` 데이터로 인해 상품 목록 조회 비용이 증가하면, `description`을 `product_details`와 같은 별도 테이블로 분리해 관리할 수 있다.
- 상품 정보를 분리하면, 목록 조회 시에는 상품명·가격 등 필요한 데이터만 조회하고 상세 화면에서만 추가 정보를 조회하도록 구성할 수 있다.

### 7. 읽기 부하 분산

- 상품 목록과 알림 목록처럼 읽기 요청이 쓰기 요청보다 크게 증가하면, 읽기 전용 Replica를 두어 조회 부하를 분산할 수 있다.