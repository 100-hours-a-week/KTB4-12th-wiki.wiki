# 1. ERD 다이어그램

<img width="auto" height="auto" alt="image" src="https://github.com/user-attachments/assets/2a2e641a-86b5-4ccc-afe3-9b3364f30300" />

###
<h1>2. 테이블 정의서</h1>
<h2>1. users</h2>
<ul>
<li>사용자 계정 및 개인정보, 공개 설정을 관리하는 테이블</li>
</ul>

한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키
-- | -- | -- | -- | -- | --
사용자 ID | user_id | BIGINT | N | Auto Increment | PK
이메일 | email | VARCHAR(255) | N | 없음 | UNIQUE
비밀번호 | password | VARCHAR(255) | N | 없음 |  
이름 | name | VARCHAR(100) | N | 없음 |  
생년월일 | birth | DATE | N | 없음 |  
사용자 상태 | status | VARCHAR(255) | N | ‘ACTIVE’ |  
생성 일시 | created_at | TIMESTAMP | N | now() |  
수정 일시 | updated_at | TIMESTAMP | N | now() |  
리프레시 토큰 | refresh_token | CHAR(64) | Y | NULL |  
생일 공개 여부 | is_birthday_public | BOOLEAN | N | false |  
이름 공개 여부 | is_name_public | BOOLEAN | N | false |  
최초 로그인 여부 | is_first_login | BOOLEAN | N | true |  


<hr>
<h1>3. 확장</h1>
<h2>users</h2>
<ul>
<li>B2B 계약을 맺어 상품을 제공하는 회사에 상품 등록·수정 권한을 부여할 수 있어, <code>role</code>(또는 별도 <code>roles</code> 테이블)을 두어 관리자·입점사·일반회원을 구분해 관리할 수 있다.</li>
<li>서비스 이용 개선을 위해 회원 탈퇴 기능을 추가할 수 있고, <code>status</code>는 이미 있으니 <code>deleted_at</code> 필드를 추가해 탈퇴 시점을 남기는 방식으로 개선할 수 있다.</li>
<li>소셜 로그인을 지원하게 되면, <code>users</code> 테이블에 컬럼을 계속 추가하는 대신 <code>social_accounts</code> 테이블을 별도로 두어 한 사용자가 여러 로그인 수단을 연결하도록 확장할 수 있다.</li>
<li>여러 기기에서 동시 로그인을 지원하게 되면, 지금처럼 <code>refresh_token</code>을 사용자당 1개만 저장하는 구조 대신 <code>user_sessions</code> 테이블을 분리해 기기별 로그인 이력을 관리할 수 있다.</li>
<li>프로필 사진 등록 기능이 생기면, <code>product_images</code>와 같은 방식으로 <code>profile_image_key</code> 필드를 추가해 관리할 수 있다.</li>
</ul>
<h2>friends</h2>
<ul>
<li>현재 친구 관계는 단방향으로 되어 있지만, 친구 요청에 대한 승인 절차가 추가되면 <code>status</code>(PENDING/ACCEPTED) 필드를 두어 승인 기반의 양방향 관계로 확장할 수 있다.</li>
<li>친구를 그룹으로 나눠 관리하는 기능이 추가되면, <code>friend_groups</code> 테이블을 별도로 두어 친구를 그룹 단위로 분류·관리할 수 있다.</li>
<li>특정 사용자와의 관계를 차단하는 기능이 추가되면, <code>friends</code> 테이블과 독립적으로 <code>blocked_users</code> 테이블을 두어 친구 여부와 무관하게 차단을 관리할 수 있다.</li>
<li>친구마다 다르게 부를 수 있는 별칭 기능이 추가되면, <code>friends</code> 테이블에 <code>nickname</code> 필드를 추가해 관리할 수 있다.</li>
</ul>
<h2>terms / term_consents</h2>
<ul>
<li>약관 시행일을 기준으로 현재 유효한 약관만 조회해야 하는 요구사항이 생기면, <code>terms</code> 테이블에 <code>effective_at</code> 필드를 추가해 관리할 수 있다.</li>
</ul>
<h2>categories</h2>
<ul>
<li>상품 카테고리를 대분류·중분류·소분류로 세분화해야 하면, <code>categories</code> 테이블에 자기 자신을 참조하는 <code>parent_category_id</code> 필드를 추가해 계층 구조로 관리할 수 있다.</li>
<li>관리자 화면에서 카테고리 노출 순서를 조정해야 하면, <code>display_order</code> 필드를 추가해 관리할 수 있다.</li>
</ul>
<h2>products</h2>
<ul>
<li>할인·프로모션 판매를 지원하게 되면, <code>discount_price</code>, <code>discount_start_at</code>, <code>discount_end_at</code> 필드를 추가해 관리할 수 있다.</li>
<li>재고 소진이나 판매 중지 같은 상품 상태를 구분해야 하면, <code>status</code>(ON_SALE/SOLD_OUT/DISCONTINUED) 필드를 추가해 관리할 수 있다.</li>
<li>여러 입점 업체가 각자의 상품을 등록하는 마켓플레이스 형태로 확장되면, <code>seller_id</code> FK를 추가해 상품별 판매 주체를 구분할 수 있다.</li>
<li>상품별 최소·최대 구매 수량 제한 정책이 생기면, <code>min_order_quantity</code>, <code>max_order_quantity</code> 필드를 추가해 관리할 수 있다.</li>
<li>사이즈·색상 같은 옵션이 있는 상품을 취급하게 되면, <code>product_options</code> 테이블을 별도로 두어 하나의 상품이 여러 옵션을 갖도록 확장할 수 있다.</li>
<li>인기순 정렬 로직을 정교화(기간별·사용자별 중복 집계 방지 등)하게 되면, 현재 <code>views</code> 누적 값 대신 <code>product_view_events</code> 테이블을 별도로 두어 조회 이벤트를 개별 기록하고 집계할 수 있다.</li>
</ul>
<h2>gift_histories</h2>
<ul>
<li>실제 PG사 결제가 연동되면, <code>payments</code> 테이블을 별도로 두어 <code>gift_histories</code>와 연결하고 결제 수단·거래번호·상태를 관리할 수 있다.</li>
<li>선물에 메시지(손편지)를 남기는 기능이 추가되면, <code>message</code> 필드를 추가해 관리할 수 있다.</li>
<li>동일 요청의 중복 처리를 방지해야 하면, <code>idempotency_key</code> 필드를 추가해 관리할 수 있다.</li>
<li>선물 취소·환불 기능이 추가되면, <code>status</code>에 CANCELLED/REFUNDED 값을 확장하고 <code>cancelled_at</code> 필드를 추가해 관리할 수 있다.</li>
<li>선물 포장지나 카드 디자인을 선택하는 기능이 추가되면, <code>wrap_template_id</code> FK를 추가해 관리할 수 있다.</li>
</ul>
<h2>reviews</h2>
<ul>
<li>리뷰에 사진을 첨부하는 기능이 추가되면, <code>product_images</code>와 같은 방식으로 <code>review_images</code> 테이블을 별도로 두어 관리할 수 있다.</li>
<li>판매자나 운영자가 리뷰에 답글을 남기는 기능이 추가되면, <code>reply_content</code>, <code>replied_at</code> 필드를 추가해 관리할 수 있다.</li>
<li>부적절한 리뷰를 신고하는 기능이 추가되면, <code>review_reports</code> 테이블을 별도로 두어 관리할 수 있다.</li>
</ul>
<h2>notifications</h2>
<ul>
<li>선물 수신 외에 이벤트, 공지 등 다양한 알림 유형이 추가되면, <code>notification_type</code> 필드를 추가해 유형별로 구분할 수 있다.</li>
<li>알림 화면에 제목·본문을 직접 노출해야 하면, <code>title</code>, <code>content</code> 필드를 추가해 관리할 수 있다.</li>
<li>사용자별로 알림 수신 여부(마케팅 알림 등)를 설정하는 기능이 추가되면, <code>notification_settings</code> 테이블을 별도로 두어 관리할 수 있다.</li>
<li>앱 푸시 알림을 지원하게 되면, <code>push_tokens</code> 테이블을 별도로 두어 기기별 토큰을 관리할 수 있다.</li>
</ul>
<h2>user_preferences</h2>
<ul>
<li>자유 텍스트 취향 외에 AI가 취향을 태그 형태로 구조화해 저장하게 되면, <code>preference_tags</code> 테이블을 별도로 두어 다대다 관계로 관리할 수 있다.</li>
</ul>
<h2>전체 구조</h2>
<ul>
<li>운영자의 조치(상품 삭제, 계정 정지 등) 이력을 추적해야 하면, <code>audit_logs</code> 테이블을 별도로 두어 관리할 수 있다.</li>
</ul>
<!-- notionvc: 7d323317-1417-49dc-bf6f-54eead3001f2 --># 2. 테이블 정의서

## 1. users

- 사용자 계정 및 개인정보, 공개 설정을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 ID | `user_id` | BIGINT | N | Auto Increment | PK |
| 이메일 | `email` | VARCHAR(255) | N | 없음 | UNIQUE |
| 비밀번호 | `password` | VARCHAR(255) | N | 없음 |  |
| 이름 | `name` | VARCHAR(100) | N | 없음 |  |
| 생년월일 | `birth` | DATE | N | 없음 |  |
| 사용자 상태 | `status` | VARCHAR(255) | N | ‘ACTIVE’ |  |
| 생성 일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정 일시 | `updated_at` | TIMESTAMP | N | `now()` |  |
| 리프레시 토큰 | `refresh_token` | CHAR(64) | Y | NULL |  |
| 생일 공개 여부 | `is_birthday_public` | BOOLEAN | N | false |  |
| 이름 공개 여부 | `is_name_public` | BOOLEAN | N | false |  |
| 최초 로그인 여부 | `is_first_login` | BOOLEAN | N | true |  |

### 각 필드 필요 이유

- `user_id` : 다른 모든 도메인이 사용자를 참조하는 식별자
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
- `created_at`  : 사용자 회원 가입 일시
- `updated_at`  : 회원정보 수정 일시 (기획 상 비밀 번호 수정할 경우)
- `deleted_at`  : 사용자 탈퇴 일시
    - 회원탈퇴 기능이 없어졌음.
- `refresh_token`  : 사용자 로그인 후 JWT 인증을 위해 생성되는 refresh_token을 단반향 해시하여 저장
- `is_birthday_public` : 생일을 타 사용자에게 공개하는지에 대한 여부 판단
- `is_name_public` : 이름을 타 사용자에게 공개하는지에 대한 여부 판단
- `is_first_login` : 만약 회원가입 이후 최초 로그인이라면 약관 동의 페이지로 이동해야 한다.

#### **`user_id`를 `pk`로 사용하는 이유**

- 기획상 회원가입 ID를 이메일로 사용하고, 이메일 수정 기능을 제공하지 않아 유저를 식별하는 고윳값으로 사용이 가능하다.
- 하지만, 이메일을 pk로 사용하게 될 경우 모든 fk의 크기가 커지는 문제점이 존재한다.
    - BIGINT로 사용하는 user_id에 비해 email은 보통 더 큰 바이트를 가진다.
    - JOIN, FK 인덱스, 정렬, 대량 데이터 조회 등의 작업에서 작은 크기의 fk가 유리하다.
    - 선물, 리뷰, 알림 등 많은 테이블에서 users 테이블의 pk를 사용하게 되므로 이 차이가 누적될 수 있음.
- 이메일은 개인정보이므로 관계 테이블에 반복 저장을 피하는 것이 좋다고 판단하였다.
- 이메일 비교 규칙을 모든 fk에서 반복하지 않아도 된다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (user_id)` | 회원을 고유하게 식별 |
| `UNIQUE (email)` | 이메일의 중복 가입을 방지 |
| `NOT NULL (email, password, name, birth_date)` | 회원가입 필수값을 보장 |
| `CHECK (status IN ('ACTIVE', 'DELETED'))` | 허용된 회원 상태만 저장 |
| `DEFAULT 'ACTIVE'` | 신규 회원을 활성 상태로 생성 |
| `DEFAULT false (is_birthday_public, is_name_public)` | 별도 동의 전에는 친구 목록에 이름, 생일 비공개 |
| `DEFAULT true (is_first_login)` | 회원가입 후, 로그인 전까지 최초 로그인 true |

## 2. terms

- 서비스 약관의 종류와 버전을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 약관 ID | `term_id` | BIGINT | N | Auto Increment | PK |
| 약관 코드 | `term_code` | VARCHAR(50) | N | 없음 | UNIQUE |
| 약관 버전 | `version` | VARCHAR(20) | N | 없음 |  |
| 약관 제목 | `title` | VARCHAR(200) | N | 없음 |  |
| 약관 내용 | `content` | TEXT | N | 없음 |  |
| 필수 여부 | `is_required` | BOOLEAN | N | `true` |  |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |

### 각 필드 필요 이유

- `term_id`: 다른 테이블에서 특정 약관을 참조하는 내부 식별자
- `term_code`: 서비스 이용약관, 개인정보 처리방침 등 약관 종류를 구분
- `version`: 동일한 약관의 개정 버전을 구분
- `title`: 사용자 화면에 표시할 약관 제목
- `content`: 사용자가 확인하고 동의해야 하는 약관 본문
- `is_required`: 회원가입 시 반드시 동의해야 하는 약관인지 구분
- `created_at`: 약관 버전이 등록된 시점을 추적
- `updated_at`: 약관 버전이 수정된 시점을 추적

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (term_id)` | 약관을 고유하게 식별 |
| `UNIQUE (term_code, version)` | 동일 약관의 동일 버전 중복 등록을 방지 |
| `NOT NULL (term_code, version, title, content)` | 약관 식별과 표시를 위한 필수값 |
| `DEFAULT true (is_required)` | 필수 약관을 기본값으로 처리 |

## 3. term_consents

- 사용자의 약관 동의 정보와 동의 시점을 관리하는 테이블
    - 같은 사용자가 동일 버전의 같은 약관에 중복하여 동의할 수 없음.

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 ID | `user_id` | BIGINT | N |  | PK, FK → `users.user_id` |
| 약관 ID | `term_id` | BIGINT | N |  | PK, FK → `terms.term_id` |
| 동의한 약관 버전 | `term_version` | VARCHAR(20) | N | 없음 |  |
| 동의 여부 | `agreed` | BOOLEAN | N | `true` |  |
| 동의일시 | `agreed_at` | TIMESTAMP | N | `now()` |  |

### 각 필드 필요 이유

- `user_id`: 약관에 동의한 사용자를 식별하며 `users.user_id`를 참조
- `term_id`: 사용자가 동의한 약관을 식별하며 `terms.term_id`를 참조
- `term_version`: 사용자가 동의한 약관의 버전을 기록하여 이후 약관이 변경되어도 동의 당시 버전을 확인하기 위해서 필요
- `agreed`: 사용자의 약관 동의 여부를 저장
- `agreed_at`: 사용자가 약관에 동의한 시점을 기록

### **키 설정 이유**

- `user_id + term_id`: 한 사용자가 동일 약관에 중복으로 동의 기록을 생성하지 않도록 복합 기본키로 사용
- `user_id`: 회원 식별을 위해 `users.user_id`를 외래키로 참조
- `term_id`: 약관 식별을 위해 `terms.term_id`를 외래키로 참조

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (user_id, term_id)` | 한 사용자가 같은 약관에 중복 동의 불가 |
| `FOREIGN KEY (user_id)` | 존재하는 회원의 동의만 저장 |
| `FOREIGN KEY (term_id)` | 존재하는 약관의 동의만 저장 |
| `NOT NULL (user_id, term_id, term_version, agreed_at)` | 동의 주체·약관·버전·시각을 필수로 저장 |

## 4. friends

- 사용자 간 친구 관계를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 관계 등록자 ID | `user_id` | BIGINT | N | 없음 | PK, FK → `users.user_id` |
| 친구 대상 ID | `friend_id` | BIGINT | N | 없음 | PK, FK → `users.user_id` |
| 등록일시 | `created_at` | TIMESTAMPT | N | `now()` |  |

### 각 필드 필요 이유

- `user_id` : 친구를 등록한 사용자 식별, 단방향 친구 관게에서의 시작점
- `friend_id` : 친구로 등록된 사용자 식별, 실체 친구 대상이 누구인지를 의미
- `created_at` : 친구 관계가 등록된 시점을 기록

### 키 설정 이유

- `user_id` : 친구를 등록한 사용자를 연결하기 위해 참조하는 외래키
- `friend_id` : 친구 대상 사용자가 실제 회원인지 보장하기 위해 참조하는 외래키
- `user_id + friend_id` : 동일한 사용자가 같은 친구를 중복 등록하지 않도록 하고, 본인이 본인을 친구로 등록할 수 없도록 하기 위해서 복합 기본키 사용
    - `PRIMARY KEY (user_id, friend_id)`
    - `CHECK (user_id <> freind_id)`

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (user_id, friend_id)` | 동일한 방향의 친구 관계 중복을 방지 |
| `FOREIGN KEY (user_id)` | 관계 등록자가 실제 회원인지 확인 |
| `FOREIGN KEY (friend_id)` | 친구 대상이 실제 회원인지 확인 |
| `CHECK (user_id <> friend_id)` | 자기 자신을 친구 추가 불가 |
| `NOT NULL (user_id, friend_id, created_at)` | 관계의 양쪽 사용자와 등록 시각을 필수 |

## 5. categories

- 상품 카테고리를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 카테고리 ID | `category_id` | BIGINT | N |  | PK |
| 카테고리명 | `name` | VARCHAR(100) | N | 없음 | UNIQUE |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |

### 각 필드가 필요 한 이유

- `category_id` : 상품과 사용자 비선호 카테고리 테이블에서 카테고리를 참조하기 위한 고유 식별자
- `name` : 상품 필터링과 비선호 카테고리 설정 화면에 표시할 카테고리 명칭
- `created_at` : 카테고리 생성 시점 (사용지점을 찾아야 할 것)
- `updated_at` : 카테고리명이 수정된 시점 (사용지점을 찾아야 할 것)

### 키 설정 이유

- `category_id` : 각 카테고리를 고유하게 식별하기 위한 기본키

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (category_id)` | 카테고리를 고유하게 식별 |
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
| 상품 ID | `product_id` | BIGINT | N | Auto Increment | PK |
| 카테고리 ID | `category_id` | BIGINT | N | 없음 | FK → `categories.category_id` |
| 상품명 | `name` | VARCHAR(255) | N | 없음 |  |
| 브랜드명 | `brand` | VARCHAR(255) | N | 없음 |  |
| 상품 설명 | `description` | TEXT | Y | NULL |  |
| 현재 가격 | `price` | NUMERIC(12,0) | N | 없음 |  |
| 상품 재고 | `quantity` | INTEGER | N | NULL |  |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |
| 삭제일시 | `deleted_at` | TIMESTAMP | Y | NULL |  |
| 상품 조회 수 | `views` | INTEGER | N | 0 |  |
| 상품 판매량 | `sales` | INTEGER | N | 0 |  |

### 각 필드가 필요한 이유

- `product_id`  : 상품을 시스템 내부에서 고유하게 식별
- `cateogory_id`  : 상품이 어떤 카테고리에 포함되는지 식별
- `name`  : 상품의 이름 (선물 목록, 선물 상세, 보낸 선물, 받은 선물 등의 화면 표시에 사용)
- `brand`  : 상품 브랜드의 이름 (선물 상세, 보낸 선물 상세, 받은 선물 상세 등의 화면 표시에 사용)
- `description`  : 상품의 상세 설명을 저장하여 상품 상세 화면에 표시
- `price`  : 상품의 현재 가격을 저장하고, 선물 완료 시 해당 시점 기준으로 가격을 저장
- `quantity`  : 상품의 현재 재고 수량
- `created_at`  : 상품 정보 등록 일시
- `updated_at`  : 상품 정보 수정 일시 (사용 출처 고려)
- `deleted_at`  : 상품 삭제 일시 (사용 출처 고려)
- `views`  : 상품 조회 수
    - 상품 목록에서 “인기순” 정렬 시, 조회수를 기준으로 상품 목록을 화면에 보여주기 위해 사용
    - 중복 요청으로 조회수가 조작되는 것을 방지하기 위해 같은 사용자는 같은 상품에 대해 1시간에 조회수를 1만 증가시킬 수 있음
- `sales`  : 상품 판매량
    - 상품 목록에서 “구매순” 정렬 시, 상품 판매량을 기준으로 상품 목록을 화면에 보여주기 위해 사용

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (product_id)` | 상품을 고유하게 식별 |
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
| 상품 이미지 ID | `product_image_id` | BIGINT | N | Auto Increment | PK |
| 상품 ID | `product_id` | BIGINT | N | 없음 | FK → `products.product_id` |
| S3 object key | `object_key` | VARCHAR(255) | N | 없음 |  |
| 표시 순서 | `sort_order` | INTEGER | Y | NULL |  |
| 최초 저장 시각 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |
| 삭제일시 | `deleted_at`  | TIMESTAMP | Y | NULL |  |

## 각 필드 필요 이유

- `product_image_id` : 이미지 한 건을 구분하기 위한 기본키
- `product_id` : 해당 이미지가 어느 상품에 속하는지 표현
- `object_key` : S3를 사용하여 이미지 저장 및 조회를 할 때 필요한 object key를 저장하는 필드
- `sort_order` : 한 상품에 여러 개의 이미지가 존재하는 경우, 화면 표시 순서를 저장하는 필드
- `created_at` : 상품 이미지 최초 저장 시각
- `updated_at` : 상품 이미지 수정 시각
- `deleted_at` : 상품 이미지 삭제 시각

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (image_id)` | 이미지를 고유하게 식별 |
| `FOREIGN KEY (product_id)` | 이미지가 연결된 상품을 보장 |
| `NOT NULL (product_id, object_key)` | 이미지 소유 상품과 스토리지 키 필수 |
| `UNIQUE (object_key)` | 동일한 S3 오브젝트를 중복 등록 불가 |
| `CHECK (sort_order >= 0)` | 이미지 순서가 음수 불가 |
| `UNIQUE (product_id, sort_order)` | 한 상품에서 같은 표시 순서를 중복 사용 불가 |

### 상품 테이블과 상품 이미지 테이블을 나눈 이유

- 한 상품마다 한 장이 아닌 여러 장의 이미지를 가지고 있을 수 있기 때문에, 관리를 용이하게 하기 위해서 상품 테이블과 상품 이미지 테이블을 따로 나누게 되었다.
- 상품 테이블에 상품 이미지 필드를 넣어 관리하는 경우, 해당 테이블 내에서 상품 ID 하나 당 여러 개의 이미지 저장이 어려움

## 8. user_preferences

- 사용자의 선물 취향 정보를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 ID | `user_id` | BIGINT | N | 없음 | PK, FK → `users.user_id` |
| 취향 텍스트 | `preference` | TEXT | Y | NULL |  |
| 수정일시 | `updated_at` | TIMESTAMP | Y | NULL |  |

### 각 필드가 필요한 이유

- `user_id` : 선물 취향을 입력한 사용자를 식별
- `preference` : 사용자가 자신의 선물 취향 자연어를 입력하면 저장하기 위해
- `updated_at`  : 선물 취향 텍스트 수정 일시

### 비선호 카테고리와 분리한 이유

- 자유 텍스트로 입력하는 사용자의 취향과 카테고리별로 선택하는 비선호의 데이터 구조가 다르기 때문

## 9. user_no_preferneces

- 사용자의 비선호 카테고리를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 사용자 ID | `user_id` | BIGINT | N | 없음 | PK, FK → `users.user_id` |
| 카테고리 ID | `category_id` | BIGINT | N | 없음 | PK, FK → `categories.category_id` |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |

### 각 필드가 필요한 이유

- `user_id` : 비선호 카테고리를 등록한 사용자를 식별
- `category_id` : 체크한 비선호 카테고리를 식별, 한 사용자가 여러 개의 비선호 카테고리 선택이 가능
- `created_at` : 비선호 카테고리를 등록한 일시
- `updated_at` : 비선호 카테고리 수정 일시

### 복합 pk 설정 이유

같은 사용자로부터 동일한 카테고리가 중복 저장되지 않도록 하기 위해서 사용자 ID와 카테고리 ID를 복합 pk로 설정하게 되었다.

## 10. gift_histories

- 상품 선물 주문과 처리 상태를 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 선물 ID | `gift_history_id` | BIGINT | N | Auto Increment | PK |
| 발신자 ID | `sender_id` | BIGINT | N | 없음 | FK → `users.user_id` |
| 수신자 ID | `recipient_id` | BIGINT | N | 없음 | FK → `users.user_id` |
| 상품 ID | `product_id` | BIGINT | N | 없음 | FK → `products.product_id` |
| 선물 수량 | `quantity` | INTEGER | N | `1` |  |
| 완료 당시 단가 | `product_price_snapshot` | NUMERIC(12,0) | N | 없음 |  |
| 완료 당시 상품명 | `product_name_snapshot` | VARCHAR(255) | N | 없음 |  |
| 선물 상태 | `status` | VARCHAR(20) | N | `'PROCESSING'` |  |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 완료일시 | `completed_at` | TIMESTAMP | Y | NULL |  |

### 각 필드가 필요한 이유

- `gift_history_id`: 선물 건을 고유하게 식별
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
- `created_at`: 선물 완료 요청이 생성된 시점을 기록
- `completed_at`: 선물 처리가 실제로 완료된 시점을 기록
    - 아직 완료되지 않은 경우 NULL

### 키 선정 이유

- product_id, sender_id, recipent_id 모두 한 선물 이력에서 발신자, 수신자, 선물 상품 식별을 위해 외래키를 참조하도록 하였다.

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (gift_history_id)` | 선물 이력 건을 고유하게 식별 |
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
| 리뷰 ID | `review_id` | BIGINT | N | Auto Increment | PK |
| 선물 이력 ID | `gift_history_id` | BIGINT | N | 없음 | FK → `gifts.gift_id`, UNIQUE |
| 작성자 ID | `reviewer_id` | BIGINT | N | 없음 | FK → `users.user_id` |
| 별점 | `rating` | SMALLINT | N | 없음 |  |
| 리뷰 텍스트 | `review_text` | VARCHAR(300) | N | 없음 |  |
| 생성일시 | `created_at` | TIMESTAMP | N | `now()` |  |
| 수정일시 | `updated_at` | TIMESTAMP | N | `now()` |  |
| 삭제일시 | `deleted_at` | TIMESTAMP | Y | NULL |  |
- `review_id` : 리뷰를 고유하게 식별하기 위한 id
- `gift_histories_id` : 어떤 선물에 대한 리뷰인지를 연결하기 위한 id
    - 리뷰 작성 권한(받은 사람만 작성 가능)과 “1개 선물 당 1개 리뷰” 검증에 필요
- `reviewer_id` : 리뷰 작성자를 식별
    - 받은 선물의 수신자 본인인지를 확인
    - 본인 리뷰만 조회할 수 있도록 권한 검증에 사용
- `rating` : 사용자가 입력한 리뷰 별점 저장
- `review_text` : 사용자가 작성한 상세 리뷰 저장
- `created_at` : 리뷰 생성 일시
- `updated_at` : 리뷰 수정 일시
- `deleted_at` : 리뷰 삭제 일시

### 키 설정 이유

- `gift_id UIQUE` : 선물 이력에 연결하기 위해 참조하는 외래키
    - 존재하지 않는 선물에 리뷰가 등록되는 것을 방지
    - 하나의 선물에는 리뷰를 하나만 작성할 수 있으므로, 유니크 제약 설정
- `reviewer_id` : 리뷰를 작성한 사람을 식별하기 위해 참조하는 외래키
    - 실제 가입된 사용자만 리뷰 작성자가 될 수 있도록 합니다.
    - 작성자 본인 리뷰 조회·수정·삭제 권한을 검증할 수 있습니다.

### 제약사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (review_id)` | 리뷰를 고유하게 식별 |
| `FOREIGN KEY (gift_history_id)` | 리뷰 대상 선물을 연결 |
| `FOREIGN KEY (reviewer_id)` | 리뷰 작성자를 연결 |
| `UNIQUE (gift_id)` | 하나의 선물당 리뷰 한 건만 허용 |
| `CHECK (rating BETWEEN 1 AND 5)` | 별점 범위 1~5로 제한 |
| `CHECK (rating = FLOOR(rating))` | 0.5 단위 별점을 방지 |
| `CHECK (review_text IS NULL OR CHAR_LENGTH(review_text) <= 300)` | 리뷰 최대 300자를 보장 |
| `NOT NULL (gift_history_id, reviewer_id, rating)` | 리뷰의 대상·작성자·별점을 필수 |

## 12. notifications

- 사용자에게 발송되는 알림을 관리하는 테이블

| 한국어 필드명 | 영문 필드명 | 데이터 타입 | Null 가능 여부 | 기본값 | 키 |
| --- | --- | --- | --- | --- | --- |
| 알림 ID | `notification_id` | BIGINT | N | `gen_random_uuid()` | PK |
| 발신자 ID | `sender_id` |  |  |  |  |
| 수신자 ID | `recipient_id` | BIGINT | N | 없음 | FK → `users.user_id`  |
| 선물 이력 ID | `gift_history_id` | BIGINT | Y | 없음 | FK → `gifts.gift_id` |
| 읽은 시각 | `read_at` | TIMESTAMP | Y | NULL |  |
| 생성 시각 | `created_at` | TIMESTAMP | N | `now()` |  |

### 각 필드가 필요한 이유

- `notification_id` : 알림을 식별하기 위한 id
- `sender_id` : 알림에서의 선물 보낸 사람을 식별
- `recipent_id` : 알림 수신인, 즉 선물을 보낸 사람을 식별
- `gift_history_id` : 알림에 기재되는 선물 내역을 식별
- `read_at` : 알림 수신자가 알림을 읽은 시각
- `created_at` : 알림 생성 시각

### 제약 사항

| 제약사항 | 설명 |
| --- | --- |
| `PRIMARY KEY (notification_id)` | 알림을 고유하게 식별 |
| `FOREIGN KEY (recipient_id)` | 알림을 받을 사용자를 연결 |
| `FOREIGN KEY (gift_id)` | 관련 선물 상세 이동을 위해 연결 |
| `CHECK (notification_type IN ('GIFT_RECEIVED'))` | 현재 v3 범위의 알림만 허용 |
| `CHECK (read_at IS NULL OR read_at >= created_at)` | 생성 전에 읽은 알림 존재 불가 |
| `NOT NULL (recipient_id, created_at)` | 알림 표시 필수값 보장 |

---

- **인덱스, 복합키, 유니크 정리**
    
    ## 1. 선물 내역
    
    보낸/받은 선물 목록이 가장 중요한 복합 인덱스 대상입니다. 커서 페이지네이션까지 고려해 `gift_id`를 마지막에 넣습니다.
    
    ```sql
    CREATE INDEX idx_gifts_sender_created
        ON gifts (sender_id, created_at DESC, gift_id DESC);
    
    CREATE INDEX idx_gifts_recipient_created
        ON gifts (recipient_id, created_at DESC, gift_id DESC);
    ```
    
    다음 쿼리에 사용됩니다.
    
    ```sql
    WHERE sender_id = ?
      AND (created_at, gift_id) < (?, ?)
    ORDER BY created_at DESC, gift_id DESC
    LIMIT 20;
    ```
    
    ## 2. 상품 탐색
    
    카테고리 필터와 인기순·구매순 정렬을 함께 지원하려면 정렬 기준별 인덱스가 필요합니다.
    
    ```sql
    CREATE INDEX idx_products_category_views
        ON products (
            category_id,
            status,
            deleted_at,
            views DESC,
            product_id DESC
        );
    
    CREATE INDEX idx_products_category_sales
        ON products (
            category_id,
            status,
            deleted_at,
            sales DESC,
            product_id DESC
        );
    ```
    
    카테고리를 선택하지 않은 전체 상품 목록도 자주 조회한다면 별도 인덱스가 필요합니다. 복합 인덱스의 첫 컬럼인 `category_id`를 건너뛸 수 없기 때문입니다.
    
    ```sql
    CREATE INDEX idx_products_active_views
        ON products (
            status,
            deleted_at,
            views DESC,
            product_id DESC
        );
    
    CREATE INDEX idx_products_active_sales
        ON products (
            status,
            deleted_at,
            sales DESC,
            product_id DESC
        );
    ```
    
    ~~현재 요구사항이 인기순·구매순뿐이라면 가격순 인덱스는 아직 만들지 않아도 됩니다.~~
    
    ~~상품명·브랜드 검색은 일반 B-tree 복합 인덱스보다 전문 검색 방식이 적합합니다.~~
    
    ```
    ~~CREATE FULLTEXT INDEX ft_products_name_brand
        ON products (name, brand);~~
    ```
    
    ~~한글 검색 품질은 MySQL 설정과 형태소 처리 방식에 따라 제한될 수 있으므로 실제 검색 방식이 확정된 뒤 적용하는 편이 좋습니다.~~
    
    ## 3. 알림
    
    ```sql
    CREATE INDEX idx_notifications_recipient_created
        ON notifications (
            recipient_id,
            created_at DESC,
            notification_id DESC
        );
    ```
    
    ## ~~4. 친구~~
    
    ~~친구 목록 조회 시, 친구 이름 순으로 조회를 빠르게 하기 위해 복합 인덱스 사용~~
    
    ```sql
    ~~CREATE INDEX idx_users_name
    ON users (name, user_id);~~
    ```
    
    ~~조회 쿼리:~~
    
    ```sql
    ~~SELECT
        u.user_id,
        u.name,
        u.birth_month,
        u.birth_day,
        u.is_name_public,
        u.is_birthday_public,
        f.created_at
    FROM friends f
    JOIN users u
        ON u.user_id = f.friend_user_id
    WHERE f.user_id = ?
    ORDER BY
        u.name ASC,
        u.user_id ASC;~~
    ```
    
    - 인덱스 사용안하는 이유
        
        현재 선잘알 같은 일반 사용자 친구 기능이라면 **“사용자당 친구 수가 수백 명 수준일 것으로 예상되므로 별도 이름 인덱스 없이 정렬하고, 수천~수만 건 단위로 증가할 경우 성능 측정 후 최적화한다”** 정도로 설계 근거를 잡으면 충분합니다.
        
    
    ## 7. 리뷰
    
    선물 하나당 리뷰 하나이므로 가장 중요한 것은 다음 UNIQUE 인덱스입니다.
    
    ```sql
    CREATE UNIQUE INDEX uk_reviews_gift
        ON reviews (gift_id);
    ```
    
    ## 8. 약관과 동의
    
    약관 코드는 버전과 함께 유일해야 합니다.
    
    ```sql
    CREATE UNIQUE INDEX uk_terms_code_version
        ON terms (term_code, version);
    ```
    
    사용자 동의는 복합 PK로 충분
    
    ```sql
    ALTER TABLE user_term_agreements
        ADD PRIMARY KEY (user_id, term_id);
    ```
    
    ~~특정 약관에 동의한 사용자들을 배치로 조회해야 한다면: (한 번 더 고민)~~
    
    ```sql
    ~~CREATE INDEX idx_agreements_term_agreed_user
        ON user_term_agreements (
            term_id,
            agreed,
            user_id
        );~~
    ```
    
    ~~AI 개선용 데이터 추출 작업이 없다면 이 역방향 인덱스는 나중에 추가해도 됩니다.~~
    
    ## ~~9. 로그인 세션~~
    
    ```sql
    ~~CREATE UNIQUE INDEX uk_sessions_refresh
        ON user_sessions (refresh_token);
    
    CREATE INDEX idx_sessions_user_active
        ON user_sessions (
            user_id,
            revoked_at,
            expires_at
        );~~
    ```
    
    ~~사용자 로그아웃, 전체 기기 로그아웃, 만료 세션 정리에 사용됩니다.~~
    
    ## 초기 적용 추천 세트
    
    현재 화면 구현에 우선 필요한 것은 아래 정도입니다.
    
    ```sql
    -- 사용자
    CREATE UNIQUE INDEX uk_users_email
        ON users (email);
    
    -- 친구
    ALTER TABLE friends
        ADD PRIMARY KEY (user_id, friend_user_id);
    
    -- 보낸/받은 선물
    CREATE INDEX idx_gifts_sender_created
        ON gifts (sender_id, created_at DESC, gift_id DESC);
    
    CREATE INDEX idx_gifts_recipient_created
        ON gifts (recipient_id, created_at DESC, gift_id DESC);
        
    CREATE INDEX idx_products_active_views
        ON products (
            status,
            deleted_at,
            views DESC,
            product_id DESC
        );
    
    CREATE INDEX idx_products_active_sales
        ON products (
            status,
            deleted_at,
            sales DESC,
            product_id DESC
        );
    
    -- 상품 정렬
    CREATE INDEX idx_products_category_views
        ON products (
            category_id, status, deleted_at,
            views DESC, product_id DESC
        );
    
    CREATE INDEX idx_products_category_sales
        ON products (
            category_id, status, deleted_at,
            sales DESC, product_id DESC
        );
        
    
    -- 알림
    CREATE INDEX idx_notifications_recipient_created
        ON notifications (
            recipient_id, created_at DESC, notification_id DESC
        );
        
    
    -- 리뷰
    CREATE UNIQUE INDEX uk_reviews_gift
        ON reviews (gift_id);
    
    -- 약관
    CREATE UNIQUE INDEX uk_terms_code_version
        ON terms (term_code, version);
    
    ALTER TABLE user_term_agreements
        ADD PRIMARY KEY (user_id, term_id);
    
    ```
    
    | 우선순위 | 테이블 | 인덱스 | 사용 목적 | 적용 조건 |
    | --- | --- | --- | --- | --- |
    | 필수 | `users` | `UNIQUE (email)` | 로그인, 이메일 중복 확인 | 항상 |
    | 필수 | `friends` | `PRIMARY KEY (user_id, friend_user_id)` | 친구 중복 등록 방지, 내 친구 목록 | 항상 |
    | ~~필수~~ | `~~friends~~` | `~~(friend_user_id, user_id)~~` | ~~나를 친구로 등록한 사용자 역조회~~ | ~~항상~~ |
    | 필수 | `gifts` | `(sender_id, created_at DESC, gift_id DESC)` | 보낸 선물 목록, 커서 페이지네이션 | 항상 |
    | 필수 | `gifts` | `(recipient_id, created_at DESC, gift_id DESC)` | 받은 선물 목록, 커서 페이지네이션 | 항상 |
    | 필수 | `products` | `(category_id, status, deleted_at, views DESC, product_id DESC)` | 카테고리 필터＋인기순 | 항상 |
    | 필수 | `products` | `(category_id, status, deleted_at, sales DESC, product_id DESC)` | 카테고리 필터＋구매순 | 항상 |
    | 필수 | `product_images` | `(product_id, deleted_at, sort_order, image_id)` | 상품 이미지 순서대로 조회 | 항상 |
    | 필수 | `notifications` | `(recipient_id, created_at DESC, notification_id DESC)` | 사용자 알림 목록 | 항상 |
    | 필수 | `notifications` | `(recipient_id, is_read)` | 안 읽은 알림 개수 | 항상 |
    | 필수 | `reviews` | `UNIQUE (gift_id)` | 선물당 리뷰 1개 제한 | 항상 |
    | 필수 | `terms` | `UNIQUE (term_code, version)` | 동일 약관 버전 중복 방지 | 항상 |
    | 필수 | `user_term_agreements` | `PRIMARY KEY (user_id, term_id)` | 사용자별 약관 동의 이력 | 항상 |
    | 필수 | `user_disliked_categories` | `PRIMARY KEY (user_id, category_id)` | 비선호 카테고리 중복 방지 | 테이블 추가 시 |
    | 권장 | `user_preferred_categories` | `PRIMARY KEY (user_id, category_id)` | 선호 카테고리 중복 방지 | 선호 설정 제공 시 |
    | 권장 | `products` | `(status, deleted_at, views DESC, product_id DESC)` | 전체 카테고리 인기순 | 전체 상품 조회 시 |
    | 권장 | `products` | `(status, deleted_at, sales DESC, product_id DESC)` | 전체 카테고리 구매순 | 전체 상품 조회 시 |
    | 권장 | `gifts` | `(product_id, status, completed_at)` | 상품 판매량 집계 | `sales` 집계 시 |
    | 권장 | `terms` | `(term_code, effective_at DESC, term_id DESC)` | 현재 적용 약관 조회 | 약관 시행일 관리 시 |
    | 권장 | `user_sessions` | `UNIQUE (refresh_token_hash)` | 리프레시 토큰 중복 방지 | 세션 테이블 추가 시 |
    | 권장 | `user_sessions` | `(user_id, revoked_at, expires_at)` | 로그아웃·활성 세션 조회 | 다중 기기 지원 시 |
    | 선택 | `gifts` | `(sender_id, status, created_at DESC, gift_id DESC)` | 상태별 보낸 선물 목록 | 상태 필터가 있을 때 |
    | 선택 | `gifts` | `(recipient_id, status, created_at DESC, gift_id DESC)` | 상태별 받은 선물 목록 | 상태 필터가 있을 때 |
    | 선택 | `notifications` | `(recipient_id, notification_type, created_at DESC, notification_id DESC)` | 유형별 알림 목록 | 알림 유형 필터 제공 시 |
    | 선택 | `users` | `(is_birthday_public, birth_month, birth_day, user_id)` | 공개 생일 대상 배치 조회 | 생일 알림 배치 구현 시 |
    | 선택 | `reviews` | `(reviewer_id, deleted_at, created_at DESC, review_id DESC)` | 사용자 작성 리뷰 목록 | 리뷰 목록 화면 추가 시 |
    | 선택 | `products` | `(category_id, status, deleted_at, price, product_id)` | 카테고리별 가격순 | 가격순 정렬 추가 시 |
- **기능정의서상 제약**
    
    ### 1. 문서에 명확하게 명시된 제약
    
    | 영역 | 필드/관계 | 제약 사항 | ERD 반영 |
    | --- | --- | --- | --- |
    | 사용자 | 이메일 | 최대 254자, 이메일 형식, 대소문자 구분 없이 중복 확인, 앞뒤 공백 제거 | `VARCHAR(254) NOT NULL`, 정규화 이메일에 `UNIQUE` |
    | 사용자 | 이름 | 1~30자, 한글·영문만 허용, 숫자·특수문자 불가, 중간 공백만 허용 | `VARCHAR(30) NOT NULL`, 형식 검사는 서버에서 처리 |
    | 사용자 | 비밀번호 | 8~64자, 영문·숫자·특수문자 각각 1자 이상, 한글·공백 불가 | 원문이 아닌 `password_hash VARCHAR(255)` 저장. 길이 규칙은 서버 검증 |
    | 리뷰 | 별점 | 1~5점, 필수 | `SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5)` |
    | 리뷰 | 리뷰 내용 | 선택 입력 | `review_text`는 `NULL` 허용 |
    | 리뷰 | 등록 횟수 | 동일 선물에 한 번만 등록, 등록 후 수정 불가 | `UNIQUE(gift_id)` |
    | 선물 취향 | 자유 입력 | 최대 500자, 공백만 저장 불가, 다른 사용자에게 공개하지 않음 | `VARCHAR(500)` 또는 `TEXT` + 길이 검사 |
    | 비선호 카테고리 | 선택 개수 | 사용자당 최대 5개 | 연결 테이블 사용, 최대 개수는 서비스 로직 또는 트리거로 검사 |
    | 친구 | 관계 방향 | 단방향 등록, 상대방 승인 없음 | `(user_id, friend_user_id)` 복합 PK |
    | 친구 | 자기 자신 등록 | 본인은 친구로 추가 불가 | `CHECK (user_id <> friend_user_id)` |
    | 친구 | 중복 등록 | 같은 친구를 중복 등록할 수 없음 | 복합 PK로 방지 |
    | 선물 | 수량 | 기본값 1, 최소 1, 재고 및 구매 제한 수량 초과 불가 | `quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity >= 1)` |
    | 선물 | 총금액 | `상품 단가 × 수량` | 저장하지 않고 계산하거나 `unit_price`, `quantity`로 검증 |
    | 선물 | 상품 정보 | 상품 가격이 바뀌거나 판매가 종료돼도 선물 당시 정보 표시 | 상품명·브랜드·단가 스냅샷 저장 |
    | 상품 | 가격 | 천 단위 표시, 선물 직전 최신 가격 재확인 | `NUMERIC(12,0)`, 음수 방지 |
    | 상품 | 재고 | 음수가 될 수 없고 선물 처리 시 동시성 검증 필요 | `CHECK (stock_quantity >= 0)`, 트랜잭션 잠금 |
    | 상품 정렬 | 인기순 | 최근 30일 상세 조회 수, 동일 사용자의 동일 상품은 하루 1회만 집계 | 별도 `product_view_events` 테이블 필요 |
    | 상품 정렬 | 구매순 | 누적 선물 완료 수 기준 | 완료 선물 집계 또는 별도 집계 테이블 |
    | 목록 | 페이지 크기 | 상품 최초 20개, 이후 20개 단위 조회 | API 제약이며 DB 컬럼 제약은 아님 |
    | 선물 목록 | 정렬 | 날짜·시간 최신순, 동일 초이면 Sequence 번호로 2차 정렬 | `created_at DESC, gift_id DESC` |
    | 약관 | 동의 | 필수/선택 구분, 약관 버전별 동의 기록 필요 | `(user_id, term_id 또는 term_code, term_version)` 유일성 |
    | 선택 약관 | 미동의 | 미동의도 기록하고 기본 서비스 이용 가능 | `agreed BOOLEAN NOT NULL`, `false` 기록 허용 |
    
    ### 2. 먼저 해결해야 하는 문서 모순
    
    리뷰 최대 길이가 서로 다르게 작성되어 있습니다.
    
    - 화면 문구: `최대 300자`
    - 기능정의서: `최대 1,000자`
    - 기존 제안 스키마: `VARCHAR(300)`
    
    따라서 ERD를 확정하기 전에 하나로 통일해야 합니다. 현재 화면과 기존 스키마에 맞추려면 `VARCHAR(300)`으로 정하고, 기능정의서의 1,000자를 300자로 수정하는 편이 가장 자연스럽습니다.
    
    생일도 버전 간 기준이 다릅니다.
    
    - v1~v3: 전체 생년월일, 현재 기준 120년 전부터 만 14세가 되는 날짜까지
    - 이후 논의한 v4: 연령 확인 목적이 아니며, 친구에게 생일을 알려주기 위한 용도
    
    현재 결정대로라면 과거의 만 14세 제한은 제거하는 편이 맞습니다. 연도를 정말 사용하지 않는다면 다음처럼 분리하는 것이 개인정보 최소수집 측면에서 적절합니다.
    
    ```sql
    birth_month SMALLINT NULL CHECK (birth_month BETWEEN 1 AND 12),
    birth_day   SMALLINT NULL CHECK (birth_day BETWEEN 1 AND 31),
    is_birthday_public BOOLEAN NOT NULL DEFAULT false
    ```
    
    단, `2월 30일` 같은 조합은 단순 `CHECK`보다 서버 검증이나 별도 함수 제약으로 확인해야 합니다.
    
    ### 3. 제목·명칭 길이에 대한 권장값
    
    상품명이나 브랜드명은 화면에서 “한 줄 초과 시 말줄임”만 명시되어 있고, 실제 최대 글자 수는 정의되어 있지 않습니다. 말줄임은 UI 규칙이지 DB 길이 제약이 아니므로 별도로 정해야 합니다.
    
    | 필드 | 권장 타입 | 근거 |
    | --- | --- | --- |
    | 상품명 | `VARCHAR(255)` | 외부 상품명과 긴 옵션명을 수용 |
    | 브랜드명 | `VARCHAR(100)` | 일반적인 브랜드명에 충분 |
    | 카테고리명 | `VARCHAR(100)` | 관리자 입력 확장 고려 |
    | 약관 제목 | `VARCHAR(200)` | 기존 스키마 유지 가능 |
    | 약관 코드 | `VARCHAR(50)` | 시스템 식별자 |
    | 이미지 Object Key | `VARCHAR(512)` | 경로·UUID·접두사 확장 고려 |
    | 알림 제목 | `VARCHAR(100)` | 알림 UI 제목용 |
    | 알림 내용 | `VARCHAR(500)` 또는 `TEXT` | 변수 치환 메시지 고려 |
    | 상품 설명 | `TEXT` | 길이 제한이 문서에 없음 |
    
    ### 4. 테이블 수준에서 필요한 주요 제약
    
    ```sql
    -- 사용자
    UNIQUE (normalized_email)
    
    -- 친구
    PRIMARY KEY (user_id, friend_user_id)
    CHECK (user_id <> friend_user_id)
    
    -- 리뷰
    UNIQUE (gift_id)
    CHECK (rating BETWEEN 1 AND 5)
    
    -- 사용자 비선호 카테고리
    PRIMARY KEY (user_id, category_id)
    
    -- 약관
    UNIQUE (term_code, version)
    
    -- 사용자 약관 동의
    UNIQUE (user_id, term_id, term_version)
    
    -- 상품 이미지 순서
    UNIQUE (product_id, sort_order)
    
    -- 선물
    CHECK (quantity >= 1)
    CHECK (product_price >= 0)
    
    -- 상품
    CHECK (price >= 0)
    CHECK (quantity >= 0)
    ```
    
    비선호 카테고리 “최대 5개”, 재고 차감, 같은 요청으로 선물이 두 번 생성되지 않는 문제는 단순 컬럼 제약만으로 해결하기 어렵습니다. 트랜잭션과 멱등성 키가 필요합니다.
    
    ```
    gift_requests
    - idempotency_key UNIQUE
    - sender_id
    - recipient_id
    - product_id
    - quantity
    - status
    ```
    
    또한 단체 선물은 없는 기능이라고 확정했으므로 `gift_room`, `participants`, `candidate_products`, `contributions` 같은 단체 선물용 테이블은 ERD에서 제외하면 됩니다.
    

## 복합 인덱스 선정

```sql
-- 사용자
CREATE UNIQUE INDEX uk_users_email
    ON users (email);

-- 친구
ALTER TABLE friends
    ADD PRIMARY KEY (user_id, friend_user_id);

-- 보낸/받은 선물
CREATE INDEX idx_gifts_sender_created
    ON gifts (sender_id, created_at DESC, gift_id DESC);

CREATE INDEX idx_gifts_recipient_created
    ON gifts (recipient_id, created_at DESC, gift_id DESC);
    
CREATE INDEX idx_products_active_views
    ON products (
        status,
        deleted_at,
        views DESC,
        product_id DESC
    );

CREATE INDEX idx_products_active_sales
    ON products (
        status,
        deleted_at,
        sales DESC,
        product_id DESC
    );

-- 상품 정렬
CREATE INDEX idx_products_category_views
    ON products (
        category_id, status, deleted_at,
        views DESC, product_id DESC
    );

CREATE INDEX idx_products_category_sales
    ON products (
        category_id, status, deleted_at,
        sales DESC, product_id DESC
    );
    

-- 알림
CREATE INDEX idx_notifications_recipient_created
    ON notifications (
        recipient_id, created_at DESC, notification_id DESC
    );
    

-- 리뷰
CREATE UNIQUE INDEX uk_reviews_gift
    ON reviews (gift_id);

-- 약관
CREATE UNIQUE INDEX uk_terms_code_version
    ON terms (term_code, version);

ALTER TABLE user_term_agreements
    ADD PRIMARY KEY (user_id, term_id);
```

## 2.1 테이블 간 관계

| 부모 테이블 | 자식 테이블 | FK | 관계 | 식별 여부 | 이렇게 설정한 이유 |
| --- | --- | --- | --- | --- | --- |
| `users` | `user_gift_preferences` | `user_id` | 1 : 0..1 | 식별 | 사용자별 취향 정보를 하나만 두고 `user_id` 자체가 자식 PK 역할을 하도록 설계했기 때문 |
| `users` | `terms_consents` | `user_id` | 1 : 0..N | 식별 | `user_id`가 `terms_consents`의 복합 PK 일부이기 때문 |
| `terms` | `terms_consents` | `term_id` | 1 : 0..N | 식별 | `term_id`가 `terms_consents`의 복합 PK 일부이기 때문 |
| `users` | `friends` | `user_id` | 1 : 0..N | 식별 | `user_id`가 `friends`의 복합 PK 일부이기 때문 |
| `users` | `friends` | `friend_id` | 1 : 0..N | 식별 | `friend_id`도 `friends`의 복합 PK 일부이기 때문 |
| `categories` | `products` | `category_id` | 1 : 0..N | 비식별 | `products`는 자체 PK인 `product_id`를 가지고 있고 `category_id`는 일반 FK이기 때문 |
| `products` | `product_images` | `product_id` | 1 : 0..N | 비식별 | `product_images`는 자체 PK인 `product_image_id`를 가지고 있어 `product_id`는 일반 FK이기 때문 |
| `users` | `gift_histories` | `sender_id` | 1 : 0..N | 비식별 | 선물이력은 자체 PK `gift_history_id`로 식별되고 `sender_id`는 일반 FK이기 때문 |
| `users` | `gift_histories` | `recipient_id` | 1 : 0..N | 비식별 | 선물이력은 자체 PK `gift_history_id`로 식별되고 `recipient_id`는 일반 FK이기 때문 |
| `products` | `gift_histories` | `product_id` | 1 : 0..N | 비식별 | `product_id`는 선물이력의 PK가 아니라 일반 FK이기 때문 |
| `gift_histories` | `reviews` | `gift_id` | 1 : 0..1 | 비식별 | `reviews`는 자체 PK `review_id`를 사용하며 `gift_id`는 `UNIQUE FK`일 뿐 PK는 아니기 때문 |
| `users` | `reviews` | `reviewer_id` | 1 : 0..N | 비식별 | `reviewer_id`는 리뷰의 PK가 아닌 일반 FK이기 때문 |
| `users` | `notifications` | `sender_id` | 1 : 0..N | 비식별 | 알림은 자체 PK `notification_id`로 식별되고 `sender_id`는 일반 FK이기 때문 |
| `users` | `notifications` | `recipient_id` | 1 : 0..N | 비식별 | 알림은 자체 PK `notification_id`로 식별되고 `recipient_id`는 일반 FK이기 때문 |
| `gift_histories` | `notifications` | `gift_id` | 1 : 0..N | 비식별 | `gift_id`는 알림의 PK가 아니라 일반 FK이기 때문 |

---

# 3. 확장

## users

- B2B 계약을 맺어 상품을 제공하는 회사에 상품 등록·수정 권한을 부여할 수 있어, `role`(또는 별도 `roles` 테이블)을 두어 관리자·입점사·일반회원을 구분해 관리할 수 있다.
- 서비스 이용 개선을 위해 회원 탈퇴 기능을 추가할 수 있고, `status`는 이미 있으니 `deleted_at` 필드를 추가해 탈퇴 시점을 남기는 방식으로 개선할 수 있다.
- 소셜 로그인을 지원하게 되면, `users` 테이블에 컬럼을 계속 추가하는 대신 `social_accounts` 테이블을 별도로 두어 한 사용자가 여러 로그인 수단을 연결하도록 확장할 수 있다.
- 여러 기기에서 동시 로그인을 지원하게 되면, 지금처럼 `refresh_token`을 사용자당 1개만 저장하는 구조 대신 `user_sessions` 테이블을 분리해 기기별 로그인 이력을 관리할 수 있다.
- 프로필 사진 등록 기능이 생기면, `product_images`와 같은 방식으로 `profile_image_key` 필드를 추가해 관리할 수 있다.

## friends

- 현재 친구 관계는 단방향으로 되어 있지만, 친구 요청에 대한 승인 절차가 추가되면 `status`(PENDING/ACCEPTED) 필드를 두어 승인 기반의 양방향 관계로 확장할 수 있다.
- 친구를 그룹으로 나눠 관리하는 기능이 추가되면, `friend_groups` 테이블을 별도로 두어 친구를 그룹 단위로 분류·관리할 수 있다.
- 특정 사용자와의 관계를 차단하는 기능이 추가되면, `friends` 테이블과 독립적으로 `blocked_users` 테이블을 두어 친구 여부와 무관하게 차단을 관리할 수 있다.
- 친구마다 다르게 부를 수 있는 별칭 기능이 추가되면, `friends` 테이블에 `nickname` 필드를 추가해 관리할 수 있다.

## terms / term_consents

- 약관 시행일을 기준으로 현재 유효한 약관만 조회해야 하는 요구사항이 생기면, `terms` 테이블에 `effective_at` 필드를 추가해 관리할 수 있다.

## categories

- 상품 카테고리를 대분류·중분류·소분류로 세분화해야 하면, `categories` 테이블에 자기 자신을 참조하는 `parent_category_id` 필드를 추가해 계층 구조로 관리할 수 있다.
- 관리자 화면에서 카테고리 노출 순서를 조정해야 하면, `display_order` 필드를 추가해 관리할 수 있다.

## products

- 할인·프로모션 판매를 지원하게 되면, `discount_price`, `discount_start_at`, `discount_end_at` 필드를 추가해 관리할 수 있다.
- 재고 소진이나 판매 중지 같은 상품 상태를 구분해야 하면, `status`(ON_SALE/SOLD_OUT/DISCONTINUED) 필드를 추가해 관리할 수 있다.
- 여러 입점 업체가 각자의 상품을 등록하는 마켓플레이스 형태로 확장되면, `seller_id` FK를 추가해 상품별 판매 주체를 구분할 수 있다.
- 상품별 최소·최대 구매 수량 제한 정책이 생기면, `min_order_quantity`, `max_order_quantity` 필드를 추가해 관리할 수 있다.
- 사이즈·색상 같은 옵션이 있는 상품을 취급하게 되면, `product_options` 테이블을 별도로 두어 하나의 상품이 여러 옵션을 갖도록 확장할 수 있다.
- 인기순 정렬 로직을 정교화(기간별·사용자별 중복 집계 방지 등)하게 되면, 현재 `views` 누적 값 대신 `product_view_events` 테이블을 별도로 두어 조회 이벤트를 개별 기록하고 집계할 수 있다.

## gift_histories

- 실제 PG사 결제가 연동되면, `payments` 테이블을 별도로 두어 `gift_histories`와 연결하고 결제 수단·거래번호·상태를 관리할 수 있다.
- 선물에 메시지(손편지)를 남기는 기능이 추가되면, `message` 필드를 추가해 관리할 수 있다.
- 동일 요청의 중복 처리를 방지해야 하면, `idempotency_key` 필드를 추가해 관리할 수 있다.
- 선물 취소·환불 기능이 추가되면, `status`에 CANCELLED/REFUNDED 값을 확장하고 `cancelled_at` 필드를 추가해 관리할 수 있다.
- 선물 포장지나 카드 디자인을 선택하는 기능이 추가되면, `wrap_template_id` FK를 추가해 관리할 수 있다.

## reviews

- 리뷰에 사진을 첨부하는 기능이 추가되면, `product_images`와 같은 방식으로 `review_images` 테이블을 별도로 두어 관리할 수 있다.
- 판매자나 운영자가 리뷰에 답글을 남기는 기능이 추가되면, `reply_content`, `replied_at` 필드를 추가해 관리할 수 있다.
- 부적절한 리뷰를 신고하는 기능이 추가되면, `review_reports` 테이블을 별도로 두어 관리할 수 있다.

## notifications

- 선물 수신 외에 이벤트, 공지 등 다양한 알림 유형이 추가되면, `notification_type` 필드를 추가해 유형별로 구분할 수 있다.
- 알림 화면에 제목·본문을 직접 노출해야 하면, `title`, `content` 필드를 추가해 관리할 수 있다.
- 사용자별로 알림 수신 여부(마케팅 알림 등)를 설정하는 기능이 추가되면, `notification_settings` 테이블을 별도로 두어 관리할 수 있다.
- 앱 푸시 알림을 지원하게 되면, `push_tokens` 테이블을 별도로 두어 기기별 토큰을 관리할 수 있다.

## user_preferences

- 자유 텍스트 취향 외에 AI가 취향을 태그 형태로 구조화해 저장하게 되면, `preference_tags` 테이블을 별도로 두어 다대다 관계로 관리할 수 있다.

## 전체 구조

- 운영자의 조치(상품 삭제, 계정 정지 등) 이력을 추적해야 하면, `audit_logs` 테이블을 별도로 두어 관리할 수 있다.