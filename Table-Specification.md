# 1. ERD 다이어그램

<img width="auto" height="auto" alt="KTB12_FinalProject (1)" src="https://github.com/user-attachments/assets/a6eae1cb-8dfe-4557-9600-3deccd122a9a" />


---
# 2. 테이블 정의서 
## 1. users
- 사용자 계정 및 개인정보, 공개 설정을 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr color="yellow_bg">
<td>사용자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>이메일</td>
<td>`email`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td>UNIQUE</td>
</tr>
<tr>
<td>비밀번호</td>
<td>`password`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>이름</td>
<td>`name`</td>
<td>VARCHAR(100)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>생년월일</td>
<td>`birth`</td>
<td>DATE</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>사용자 상태</td>
<td>`status`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>‘ACTIVE’</td>
<td></td>
</tr>
<tr>
<td>생일 공개 여부</td>
<td>`is_birthday_public`</td>
<td>BOOLEAN</td>
<td>N</td>
<td>false</td>
<td></td>
</tr>
<tr>
<td>최초 로그인 여부</td>
<td>`is_first_login`</td>
<td>BOOLEAN</td>
<td>N</td>
<td>true</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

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
- `is_birthday_public` : 생일을 타 사용자에게 공개하는지에 대한 여부 판단
- `is_first_login` : 만약 회원가입 이후 최초 로그인이라면 약관 동의 페이지로 이동해야 한다.
- `created_at`  : row 생성 일시(사용자 회원 가입 일시)
- `updated_at`  : row 수정 일시(회원정보 수정 일시)
- `deleted_at`  : row 삭제 일시(사용자 탈퇴 일시) 
#### **`user_id`****를 ****`pk`****로 사용하는 이유**
- 기획상 회원가입 ID를 이메일로 사용하고, 이메일 수정 기능을 제공하지 않아 유저를 식별하는 고윳값으로 사용이 가능하다.
- 하지만, 이메일을 pk로 사용하게 될 경우 모든 fk의 크기가 커지는 문제점이 존재한다.
	- BIGINT로 사용하는 user_id에 비해 email은 보통 더 큰 바이트를 가진다.
	- JOIN, FK 인덱스, 정렬, 대량 데이터 조회 등의 작업에서 작은 크기의 fk가 유리하다.
	- 선물, 리뷰, 알림 등 많은 테이블에서 users 테이블의 pk를 사용하게 되므로 이 차이가 누적될 수 있음.
- 이메일은 개인정보이므로 관계 테이블에 반복 저장을 피하는 것이 좋다고 판단하였다.
- 이메일 비교 규칙을 모든 fk에서 반복하지 않아도 된다.
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (user_id)`</td>
<td>회원을 고유하게 식별</td>
</tr>
<tr>
<td>`UNIQUE (email)`</td>
<td>이메일의 중복 가입을 방지</td>
</tr>
<tr>
<td>`NOT NULL (email, password, name, birth_date)`</td>
<td>회원가입 필수값을 보장</td>
</tr>
<tr>
<td>`CHECK (status IN ('ACTIVE', 'DELETED'))`</td>
<td>허용된 회원 상태만 저장</td>
</tr>
<tr>
<td>`DEFAULT 'ACTIVE'`</td>
<td>신규 회원을 활성 상태로 생성</td>
</tr>
<tr>
<td>`DEFAULT false (is_birthday_public)`</td>
<td>별도 동의 전에는 친구 목록에 생일 비공개</td>
</tr>
<tr>
<td>`DEFAULT true (is_first_login)`</td>
<td>회원가입 후, 로그인 전까지 최초 로그인 true</td>
</tr>
</table>

## 2. terms
- 서비스 약관의 종류와 버전을 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr color="yellow_bg">
<td>약관 ID</td>
<td>`term_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>약관 코드</td>
<td>`term_code`</td>
<td>VARCHAR(50)</td>
<td>N</td>
<td>없음</td>
<td>복합 UNIQUE</td>
</tr>
<tr>
<td>약관 버전</td>
<td>`version`</td>
<td>VARCHAR(20)</td>
<td>N</td>
<td>없음</td>
<td>복합 UNIQUE</td>
</tr>
<tr>
<td>약관 제목</td>
<td>`title`</td>
<td>VARCHAR(200)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>약관 내용</td>
<td>`content`</td>
<td>TEXT</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>필수 여부</td>
<td>`is_required`</td>
<td>BOOLEAN</td>
<td>N</td>
<td>`true`</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드 필요 이유
- `term_id`: 다른 테이블에서 특정 약관을 참조하는 내부 식별자
- `term_code`: 서비스 이용약관, 개인정보 처리방침 등 약관 종류를 구분
- `version`: 동일한 약관의 개정 버전을 구분
- `title`: 사용자 화면에 표시할 약관 제목
- `content`: 사용자가 확인하고 동의해야 하는 약관 본문
- `is_required`: 회원가입 시 반드시 동의해야 하는 약관인지 구분
- `created_at`: row 생성 시점(약관 버전이 등록된 시점을 추적)
- `updated_at`: row 수정 시점(약관 버전이 수정된 시점을 추적)
- `deleted_at` : row가 삭제된 시점
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (term_id)`</td>
<td>약관을 고유하게 식별</td>
</tr>
<tr>
<td>`UNIQUE (term_code, version)`</td>
<td>동일 약관의 동일 버전 중복 등록을 방지</td>
</tr>
<tr>
<td>`NOT NULL (term_code, version, title, content)`</td>
<td>약관 식별과 표시를 위한 필수값</td>
</tr>
<tr>
<td>`DEFAULT true (is_required)`</td>
<td>필수 약관을 기본값으로 처리</td>
</tr>
</table>

## 3. term_consents
- 사용자의 약관 동의 정보와 동의 시점을 관리하는 테이블
	- 같은 사용자가 동일 버전의 같은 약관에 중복하여 동의할 수 없음.


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>약관 동의 ID</td>
<td>`consent_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>사용자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td></td>
<td>FK → `users.user_id`</td>
</tr>
<tr>
<td>약관 ID</td>
<td>`term_id`</td>
<td>BIGINT</td>
<td>N</td>
<td></td>
<td>FK → `terms.term_id`</td>
</tr>
<tr>
<td>동의 여부</td>
<td>`is_agreed`</td>
<td>BOOLEAN</td>
<td>N</td>
<td>`true`</td>
<td></td>
</tr>
<tr>
<td>동의일시</td>
<td>`agreed_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드 필요 이유
- `consent_id` : 약관 동의를 식별하기 위한 대리키이자 PK
- `user_id`: 약관에 동의한 사용자를 식별하며 `users.user_id`를 참조
- `term_id`: 사용자가 동의한 약관을 식별하며 `terms.term_id`를 참조
- `is_agreed`: 사용자의 약관 동의 여부를 저장
- `agreed_at`: 사용자가 약관에 동의한 시점을 기록
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점(약관 동의 여부 변경 시점)
- `deleted_at` : row 삭제 시점
### **키, 제약 설정 이유**
- `user_id + term_id`: 한 사용자가 동일 약관에 중복으로 동의 기록을 생성하지 않도록 UNIQUE 제약
- `user_id`: 회원 식별을 위해 `users.user_id`를 외래키로 참조
- `term_id`: 약관 식별을 위해 `terms.term_id`를 외래키로 참조
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (consent_id)`</td>
<td>약관 동의에 대한 고윳값 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (user_id)`</td>
<td>존재하는 회원의 동의만 저장</td>
</tr>
<tr>
<td>`FOREIGN KEY (term_id)`</td>
<td>존재하는 약관의 동의만 저장</td>
</tr>
<tr>
<td>`NOT NULL (user_id, term_id, agreed_at)`</td>
<td>동의 주체·약관·버전·시각을 필수로 저장</td>
</tr>
</table>

## 4. friends
- 사용자 간 친구 관계를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>관계 등록자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>PK, FK → `users.user_id`</td>
</tr>
<tr>
<td>친구 대상 ID</td>
<td>`friend_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>PK, FK → `users.user_id`</td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드 필요 이유
- `user_id` : 친구를 등록한 사용자 식별, 단방향 친구 관게에서의 시작점
- `friend_id` : 친구로 등록된 사용자 식별, 실체 친구 대상이 누구인지를 의미
- `created_at` : row 생성 시점(친구 관계가 등록된 시점을 기록)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 키 설정 이유
- `user_id` : 친구를 등록한 사용자를 연결하기 위해 참조하는 외래키
- `friend_id` : 친구 대상 사용자가 실제 회원인지 보장하기 위해 참조하는 외래키
- `user_id + friend_id` : 동일한 사용자가 같은 친구를 중복 등록하지 않도록 하고, 본인이 본인을 친구로 등록할 수 없도록 하기 위해서 복합 기본키 사용
	- `PRIMARY KEY (user_id, friend_id)`
	- `CHECK (user_id <> freind_id)`
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (user_id, friend_id)`</td>
<td>동일한 방향의 친구 관계 중복을 방지</td>
</tr>
<tr>
<td>`FOREIGN KEY (user_id)`</td>
<td>관계 등록자가 실제 회원인지 확인</td>
</tr>
<tr>
<td>`FOREIGN KEY (friend_id)`</td>
<td>친구 대상이 실제 회원인지 확인</td>
</tr>
<tr>
<td>`CHECK (user_id <> friend_id)`</td>
<td>자기 자신을 친구 추가 불가</td>
</tr>
<tr>
<td>`NOT NULL (user_id, friend_id, created_at)`</td>
<td>관계의 양쪽 사용자와 등록 시각을 필수</td>
</tr>
</table>

## 5. categories
- 상품 카테고리를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>카테고리 ID</td>
<td>`category_id`</td>
<td>BIGINT</td>
<td>N</td>
<td></td>
<td>PK</td>
</tr>
<tr>
<td>카테고리명</td>
<td>`name`</td>
<td>VARCHAR(100)</td>
<td>N</td>
<td>없음</td>
<td>UNIQUE</td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요 한 이유
- `category_id` : 상품과 사용자 비선호 카테고리 테이블에서 카테고리를 참조하기 위한 고유 식별자
- `name` : 상품 필터링과 비선호 카테고리 설정 화면에 표시할 카테고리 명칭
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 키 설정 이유
- `category_id` : 각 카테고리를 고유하게 식별하기 위한 기본키
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (category_id)`</td>
<td>카테고리를 고유하게 식별</td>
</tr>
<tr>
<td>`UNIQUE (name)`</td>
<td>같은 이름의 카테고리 중복 생성을 방지</td>
</tr>
<tr>
<td>`NOT NULL (name)`</td>
<td>카테고리명이 없는 데이터를 방지</td>
</tr>
<tr>
<td>`CHECK (CHAR_LENGTH(TRIM(name)) > 0)`</td>
<td>공백만으로 된 카테고리를 방지</td>
</tr>
</table>

### 상품 테이블과 분리한 이유
- 카테고리명이 변경되는 경우 동일한 카테고리를 갖는 상품의 카테고리명을 하나하나 모두 수정해야 함.
- 상품의 카테고리를 사용자의 비선호 카테고리 선택에도 사용하기 위해서
## 6. products
- 판매 상품의 정보와 가격, 재고, 판매량을 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>상품 ID</td>
<td>`product_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>카테고리 ID</td>
<td>`category_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `categories.category_id`</td>
</tr>
<tr>
<td>상품명</td>
<td>`name`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>브랜드명</td>
<td>`brand`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>상품 설명</td>
<td>`description`</td>
<td>TEXT</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>현재 가격</td>
<td>`price`</td>
<td>NUMERIC(12,0)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>상품 재고</td>
<td>`quantity`</td>
<td>INTEGER</td>
<td>N</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>상품 조회 수</td>
<td>`views`</td>
<td>INTEGER</td>
<td>N</td>
<td>0</td>
<td></td>
</tr>
<tr>
<td>상품 판매량</td>
<td>`sales`</td>
<td>INTEGER</td>
<td>N</td>
<td>0</td>
<td></td>
</tr>
<tr>
<td>생성일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요한 이유
- `product_id`  : 상품을 시스템 내부에서 고유하게 식별
- `cateogory_id`  : 상품이 어떤 카테고리에 포함되는지 식별
- `name`  : 상품의 이름 (선물 목록, 선물 상세, 보낸 선물, 받은 선물 등의 화면 표시에 사용)
- `brand`  : 상품 브랜드의 이름 (선물 상세, 보낸 선물 상세, 받은 선물 상세 등의 화면 표시에 사용)
- `description`  : 상품의 상세 설명을 저장하여 상품 상세 화면에 표시
- `price`  : 상품의 현재 가격을 저장하고, 선물 완료 시 해당 시점 기준으로 가격을 저장
- `quantity`  : 상품의 현재 재고 수량
- `views`  : 상품 조회 수
	- 상품 목록에서 “인기순” 정렬 시, 조회수를 기준으로 상품 목록을 화면에 보여주기 위해 사용
	- 중복 요청으로 조회수가 조작되는 것을 방지하기 위해 같은 사용자는 같은 상품에 대해 1시간에 조회수를 1만 증가시킬 수 있음
- `sales`  : 상품 판매량
	- 상품 목록에서 “구매순” 정렬 시, 상품 판매량을 기준으로 상품 목록을 화면에 보여주기 위해 사용
- `created_at`  : row 생성 시점(상품 정보 등록 일시)
- `updated_at`  : row 수정 시점(상품 정보 수정 일시)
- `deleted_at`  : row 삭제 시점(상품 삭제 일시)
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (product_id)`</td>
<td>상품을 고유하게 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (category_id)`</td>
<td>존재하는 카테고리만 상품에 연결</td>
</tr>
<tr>
<td>`NOT NULL (category_id, name, brand, price)`</td>
<td>상품 필수정보를 보장</td>
</tr>
<tr>
<td>`CHECK (price >= 0)`</td>
<td>음수 가격을 방지</td>
</tr>
<tr>
<td>`CHECK (CHAR_LENGTH(TRIM(name)) > 0)`</td>
<td>빈 상품명을 방지</td>
</tr>
<tr>
<td>`DEFAULT 0 (views, sales)`</td>
<td>조회수와 판매량을 0에서 시작</td>
</tr>
<tr>
<td>`CHECK (views >= 0 AND sales >= 0)`</td>
<td>조회수·판매량 음수를 방지</td>
</tr>
</table>

## 7. product_images
- 상품 이미지를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>상품 이미지 ID</td>
<td>`product_image_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>상품 ID</td>
<td>`product_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `products.product_id`</td>
</tr>
<tr>
<td>S3 object key</td>
<td>`object_key`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>표시 순서</td>
<td>`sort_order`</td>
<td>INTEGER</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

## 각 필드 필요 이유
- `product_image_id` : 이미지 한 건을 구분하기 위한 기본키
- `product_id` : 해당 이미지가 어느 상품에 속하는지 표현
- `object_key` : S3를 사용하여 이미지 저장 및 조회를 할 때 필요한 object key를 저장하는 필드
- `sort_order` : 한 상품에 여러 개의 이미지가 존재하는 경우, 화면 표시 순서를 저장하는 필드
- `created_at` : 상품 이미지 최초 저장 시각
- `updated_at` : 상품 이미지 수정 시각
- `deleted_at` : 상품 이미지 삭제 시각
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (product_image_id)`</td>
<td>이미지를 고유하게 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (product_id)`</td>
<td>이미지가 연결된 상품을 보장</td>
</tr>
<tr>
<td>`NOT NULL (product_id, object_key)`</td>
<td>이미지 소유 상품과 스토리지 키 필수</td>
</tr>
<tr>
<td>`UNIQUE (object_key)`</td>
<td>동일한 S3 오브젝트를 중복 등록 불가</td>
</tr>
<tr>
<td>`CHECK (sort_order >= 0)`</td>
<td>이미지 순서가 음수 불가</td>
</tr>
<tr>
<td>`UNIQUE (product_id, sort_order)`</td>
<td>한 상품에서 같은 표시 순서를 중복 사용 불가</td>
</tr>
</table>

### 상품 테이블과 상품 이미지 테이블을 나눈 이유
- 한 상품마다 한 장이 아닌 여러 장의 이미지를 가지고 있을 수 있기 때문에, 관리를 용이하게 하기 위해서 상품 테이블과 상품 이미지 테이블을 따로 나누게 되었다.
- 상품 테이블에 상품 이미지 필드를 넣어 관리하는 경우, 해당 테이블 내에서 상품 ID 하나 당 여러 개의 이미지 저장이 어려움
## 8. user_preferences
- 사용자의 선물 취향 정보를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>사용자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>PK, FK → `users.user_id`</td>
</tr>
<tr>
<td>취향 텍스트</td>
<td>`preference`</td>
<td>TEXT</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요한 이유
- `user_id` : 선물 취향을 입력한 사용자를 식별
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


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>사용자 비선호 카테고리 ID</td>
<td>`dislike_id` </td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>사용자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `users.user_id`</td>
</tr>
<tr>
<td>카테고리 ID</td>
<td>`category_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `categories.category_id`</td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요한 이유
- `dislike_id` : 사용가자 선택한 비선호 카테고리 
- `user_id` : 비선호 카테고리를 등록한 사용자를 식별
- `category_id` : 체크한 비선호 카테고리를 식별, 한 사용자가 여러 개의 비선호 카테고리 선택이 가능
- `created_at`: row 생성 시점
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 대리키를 기본키로 설정한 이유
`dislike_id`는 사용자와 카테고리 간 비선호 관계를 독립적으로 식별하기 위한 대리키이다. `(user_id, category_id)` 복합키 대신 단일 pk를 사용하게 된 이유는 ORM의 엔티티 매핑, 관계 수정 및 참조를 단순화하기 위해 결정하였다.
추가로 동일한 사용자가 동일 카테고리를 중복 등록하는 문제를 방지하기 위해 `(user_id, category_id)`에 유니크 제약을 걸었다.
## 10. gift_histories
- 상품 선물 주문과 처리 상태를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>선물 ID</td>
<td>`gift_history_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>발신자 ID</td>
<td>`sender_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `users.user_id`</td>
</tr>
<tr>
<td>수신자 ID</td>
<td>`recipient_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `users.user_id`</td>
</tr>
<tr>
<td>상품 ID</td>
<td>`product_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `products.product_id`</td>
</tr>
<tr>
<td>선물 수량</td>
<td>`quantity`</td>
<td>INTEGER</td>
<td>N</td>
<td>`1`</td>
<td></td>
</tr>
<tr>
<td>완료 당시 단가</td>
<td>`product_price_snapshot`</td>
<td>NUMERIC(12,0)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>완료 당시 상품명</td>
<td>`product_name_snapshot`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>선물 상태</td>
<td>`status`</td>
<td>VARCHAR(20)</td>
<td>N</td>
<td>`'PROCESSING'`</td>
<td></td>
</tr>
<tr>
<td>완료일시</td>
<td>`completed_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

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
- `completed_at`: 선물 처리가 실제로 완료된 시점을 기록
	- 아직 완료되지 않은 경우 NULL
- `created_at`: row 생성 시점(선물 완료 요청이 생성된 시점)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 키 선정 이유
- product_id, sender_id, recipent_id 모두 한 선물 이력에서 발신자, 수신자, 선물 상품 식별을 위해 외래키를 참조하도록 하였다.
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (gift_history_id)`</td>
<td>선물 이력 건을 고유하게 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (sender_id)`</td>
<td>발신자를 실제 회원과 연결</td>
</tr>
<tr>
<td>`FOREIGN KEY (recipient_id)`</td>
<td>수신자를 실제 회원과 연결</td>
</tr>
<tr>
<td>`FOREIGN KEY (product_id)`</td>
<td>실제 상품만 선물 가능</td>
</tr>
<tr>
<td>`CHECK (sender_id <> recipient_id)`</td>
<td>자기 자신에게 선물 불가</td>
</tr>
<tr>
<td>`CHECK (quantity BETWEEN 1 AND 999)`</td>
<td>상품 재고 수량 범위를 보장</td>
</tr>
<tr>
<td>`CHECK (product_price_snapshot >= 0)`</td>
<td>스냅샷 가격 음수 방지</td>
</tr>
<tr>
<td>`CHECK (status IN ('PROCESSING', 'COMPLETED', 'FAILED'))`</td>
<td>선물 상태를 제한</td>
</tr>
<tr>
<td>`NOT NULL (sender_id, recipient_id, product_id, quantity, product_price_snapshot, product_name_snapshot)`</td>
<td>완료 이력에 필요한 값 보장</td>
</tr>
</table>

## 11. reviews
- 선물 상품에 대한 리뷰를 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>리뷰 ID</td>
<td>`review_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>선물 이력 ID</td>
<td>`gift_history_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `gift_histories.gift_history_id`, UNIQUE</td>
</tr>
<tr>
<td>작성자 ID</td>
<td>`reviewer_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `users.user_id`</td>
</tr>
<tr>
<td>별점</td>
<td>`rating`</td>
<td>SMALLINT</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>리뷰 텍스트</td>
<td>`review_text`</td>
<td>VARCHAR(300)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

- `review_id` : 리뷰를 고유하게 식별하기 위한 id
- `gift_histories_id` : 어떤 선물에 대한 리뷰인지를 연결하기 위한 id
	- 리뷰 작성 권한(받은 사람만 작성 가능)과 “1개 선물 당 1개 리뷰” 검증에 필요
- `reviewer_id` : 리뷰 작성자를 식별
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
	- <span color="red">하나의 선물에는 리뷰를 하나만 작성할 수 있으므로, 유니크 제약 설정</span>
- `reviewer_id` : 리뷰를 작성한 사람을 식별하기 위해 참조하는 외래키
	- 실제 가입된 사용자만 리뷰 작성 가능
	- 작성자 본인 리뷰 조회·수정·삭제 권한 검증 가능
### 제약사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (review_id)`</td>
<td>리뷰를 고유하게 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (gift_history_id)`</td>
<td>리뷰 대상 선물을 연결</td>
</tr>
<tr>
<td>`FOREIGN KEY (reviewer_id)`</td>
<td>리뷰 작성자를 연결</td>
</tr>
<tr>
<td>`UNIQUE (gift_history_id)`</td>
<td>하나의 선물당 리뷰 한 건만 허용</td>
</tr>
<tr>
<td>`CHECK (rating BETWEEN 1 AND 5)`</td>
<td>별점 범위 1\~5로 제한</td>
</tr>
<tr>
<td>`CHECK (rating = FLOOR(rating))`</td>
<td>0.5 단위 별점을 방지</td>
</tr>
<tr>
<td>`CHECK (review_text IS NULL OR CHAR_LENGTH(review_text) <= 300)`</td>
<td>리뷰 최대 300자를 보장</td>
</tr>
<tr>
<td>`NOT NULL (gift_history_id, reviewer_id, rating)`</td>
<td>리뷰의 대상·작성자·별점을 필수</td>
</tr>
</table>

## 12. notifications
- 사용자에게 발송되는 알림을 관리하는 테이블


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>알림 ID</td>
<td>`notification_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto Increment</td>
<td>PK</td>
</tr>
<tr>
<td>발신자 ID</td>
<td>`sender_id`</td>
<td>BIGINT</td>
<td>N</td>
<td></td>
<td>Fk → `users.user_id`</td>
</tr>
<tr>
<td>수신자 ID</td>
<td>`recipient_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>없음</td>
<td>FK → `users.user_id` </td>
</tr>
<tr>
<td>선물 이력 ID</td>
<td>`gift_history_id`</td>
<td>BIGINT</td>
<td>Y</td>
<td>없음</td>
<td>FK → `gifts.gift_history_id`</td>
</tr>
<tr>
<td>읽은 시각</td>
<td>`read_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요한 이유
- `notification_id` : 알림을 식별하기 위한 id
- `sender_id` : 알림에서의 선물 보낸 사람을 식별
- `recipent_id` : 알림 수신인, 즉 선물을 보낸 사람을 식별
- `gift_history_id` : 알림에 기재되는 선물 내역을 식별
- `read_at` : 알림 수신자가 알림을 읽은 시각
- `created_at`: row 생성 시점(알림 생성 시각)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 제약 사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (notification_id)`</td>
<td>알림을 고유하게 식별</td>
</tr>
<tr>
<td>`FOREIGN KEY (recipient_id)`</td>
<td>알림을 받을 사용자를 연결</td>
</tr>
<tr>
<td>`FOREIGN KEY (gift_history_id)`</td>
<td>관련 선물 상세 이동을 위해 연결</td>
</tr>
<tr>
<td>`CHECK (read_at IS NULL OR read_at >= created_at)`</td>
<td>생성 전에 읽은 알림 존재 불가</td>
</tr>
<tr>
<td>`NOT NULL (recipient_id, created_at)`</td>
<td>알림 표시 필수값 보장</td>
</tr>
</table>

---
## 13. user_sessions


<table>
<tr>
<td>한국어 필드명</td>
<td>영문 필드명</td>
<td>데이터 타입</td>
<td>Null 가능 여부</td>
<td>기본값</td>
<td>키</td>
</tr>
<tr>
<td>세션 ID</td>
<td>`session_id`</td>
<td>BIGINT</td>
<td>N</td>
<td>Auto increment</td>
<td>PK</td>
</tr>
<tr>
<td>사용자 ID</td>
<td>`user_id`</td>
<td>BIGINT</td>
<td>N</td>
<td></td>
<td>FK → `user.user_id`</td>
</tr>
<tr>
<td>디바이스 ID</td>
<td>`device_id`</td>
<td>VARCHAR(255)</td>
<td>N</td>
<td>없음</td>
<td></td>
</tr>
<tr>
<td>리프레시 토큰</td>
<td>`refresh_token`</td>
<td>CHAR(64)</td>
<td>N</td>
<td>없음</td>
<td>UNIQUE</td>
</tr>
<tr>
<td>토큰 폐기 일시</td>
<td>`revoked_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
<tr>
<td>생성 일시</td>
<td>`created_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>수정 일시</td>
<td>`updated_at`</td>
<td>TIMESTAMP</td>
<td>N</td>
<td>`now()`</td>
<td></td>
</tr>
<tr>
<td>삭제 일시</td>
<td>`deleted_at`</td>
<td>TIMESTAMP</td>
<td>Y</td>
<td>NULL</td>
<td></td>
</tr>
</table>

### 각 필드가 필요한 이유
- `session_id` : 레코드를 식별하기 위한 ID
- `user_id` : 발급 받은 유저를 식별하기 위한 ID
- `device_id` : 접속한 기기를 식별하기 위한 UUID
- `refresh_token` : 사용자 로그인 후 JWT 인증을 위해 생성되는 refresh_token을 단방향 해시하여 저장
- `revoked_at` : 리프레시 토큰이 폐기된 시점
- `created_at`: row 생성 시점(리프레시 토큰 생성 시각)
- `updated_at`: row 수정 시점
- `deleted_at` : row 삭제 시점
### 제약사항


<table>
<tr>
<td>제약사항</td>
<td>설명</td>
</tr>
<tr>
<td>`PRIMARY KEY (session_id)`</td>
<td>레코드를 식별하기 위한 ID</td>
</tr>
<tr>
<td>`FOREIGN KEY (user_id)`</td>
<td>발급 받은 유저를 식별하기 위한 ID</td>
</tr>
<tr>
<td>`UNIQUE (refresh_token)`</td>
<td>동일한 리프레시 토큰의 중복 저장 방지</td>
</tr>
<tr>
<td>`CHECK (expires_at > created_at)`</td>
<td>생성 전에 만료되는 오류 방지</td>
</tr>
<tr>
<td>`CHECK (revoked_at IS NULL OR revoked_at >= created_at)`</td>
<td>생성 전에 폐기되는 오류 방지</td>
</tr>
</table>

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
    ADD PRIMARY KEY (user_id, friend_id);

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
        recipient_id, created_at DESC, notification_id DESC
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


<table>
<tr>
<td>부모 테이블</td>
<td>자식 테이블</td>
<td>FK</td>
<td>관계</td>
<td>식별 여부</td>
<td>이렇게 설정한 이유</td>
</tr>
<tr>
<td>`users`</td>
<td>`user_gift_preferences`</td>
<td>`user_id`</td>
<td>1 : 0..1</td>
<td>식별</td>
<td>사용자별 취향 정보를 하나만 두고 `user_id` 자체가 자식 PK 역할을 하도록 설계했기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`terms_consents`</td>
<td>`user_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>사용자 한 명이 서로 다른 여러 약관에 동의할 수 있으며, `terms_consents` 의 pk는 대리키를 사용했기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`friends`</td>
<td>`user_id`</td>
<td>1 : 0..N</td>
<td>식별</td>
<td>`user_id`가 `friends`의 복합 PK 일부이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`friends`</td>
<td>`friend_id`</td>
<td>1 : 0..N</td>
<td>식별</td>
<td>`friend_id`도 `friends`의 복합 PK 일부이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`gift_histories`</td>
<td>`sender_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>선물이력은 자체 PK `gift_history_id`로 식별되고 `sender_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`gift_histories`</td>
<td>`recipient_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>선물이력은 자체 PK `gift_history_id`로 식별되고 `recipient_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`reviews`</td>
<td>`reviewer_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>`reviewer_id`는 리뷰의 PK가 아닌 일반 FK이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`notifications`</td>
<td>`sender_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>알림은 자체 PK `notification_id`로 식별되고 `sender_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`notifications`</td>
<td>`recipient_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>알림은 자체 PK `notification_id`로 식별되고 `recipient_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`user_dislike_categories`</td>
<td>`user_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>한 사용자는 비선호 카테고리를 0개 이상 선택할 수 있고, `user_dislike_categories` 는 대리키로 자체 pk 값을 갖기 때문</td>
</tr>
<tr>
<td>`users`</td>
<td>`user_session`</td>
<td>`user_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>한 사용자는 세션을 0개 이상 선택할 수 있고, `user_session` 은 대리키로 자체 pk 값을 갖기 때문</td>
</tr>
<tr>
<td>`terms`</td>
<td>`terms_consents`</td>
<td>`term_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>약관 하나 당 여러 약관 동의가 존재할 수 있으며, `terms_consents` 의 pk는 대리키를 사용했기 때문</td>
</tr>
<tr>
<td>`categories`</td>
<td>`products`</td>
<td>`category_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>`products`는 자체 PK인 `product_id`를 가지고 있고 `category_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`categories`</td>
<td>`user_dislike_categories`</td>
<td>`category_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>하나의 카테고리는 여러 사용자의 비선호 목록에 포함될 수 있으며, `user_dislike_categories` 는 대리키로 자체 pk 값을 갖기 때문</td>
</tr>
<tr>
<td>`products`</td>
<td>`product_images`</td>
<td>`product_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>`product_images`는 자체 PK인 `product_image_id`를 가지고 있어 `product_id`는 일반 FK이기 때문</td>
</tr>
<tr>
<td>`products`</td>
<td>`gift_histories`</td>
<td>`product_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>`product_id`는 선물이력의 PK가 아니라 일반 FK이기 때문</td>
</tr>
<tr>
<td>`gift_histories`</td>
<td>`reviews`</td>
<td>`gift_history_id`</td>
<td>1 : 0..1</td>
<td>비식별</td>
<td>`reviews`는 자체 PK `review_id`를 사용하며 `gift_history_id`는 `UNIQUE FK`일 뿐 PK는 아니기 때문</td>
</tr>
<tr>
<td>`gift_histories`</td>
<td>`notifications`</td>
<td>`gift_history_id`</td>
<td>1 : 0..N</td>
<td>비식별</td>
<td>`gift_history_id`는 알림의 PK가 아니라 일반 FK이기 때문</td>
</tr>
</table>

<br>
---
# 3. 확장
## (1) 기획 측면
### users
- B2B 계약을 맺어 상품을 제공하는 회사에 상품 등록·수정 권한을 부여할 수 있어, `role`(또는 별도 `roles` 테이블)을 두어 관리자·입점사·일반회원을 구분해 관리할 수 있다.
- 소셜 로그인을 지원하게 되면, `users` 테이블에 컬럼을 계속 추가하는 대신 `social_accounts` 테이블을 별도로 두어 한 사용자가 여러 로그인 수단을 연결하도록 확장할 수 있다.
- 프로필 사진 등록 기능이 생기면, `product_images`와 같은 방식으로 `profile_image_key` 필드를 추가해 관리할 수 있다.
### friends
- 현재 친구 관계는 단방향으로 되어 있지만, 친구 요청에 대한 승인 절차가 추가되면 `status`(PENDING/ACCEPTED) 필드를 두어 승인 기반의 양방향 관계로 확장할 수 있다.
- 친구를 그룹으로 나눠 관리하는 기능이 추가되면, `friend_groups` 테이블을 별도로 두어 친구를 그룹 단위로 분류·관리할 수 있다.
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
### user_preferences
- 자유 텍스트 취향 외에 AI가 취향을 태그 형태로 구조화해 저장하게 되면, `preference_tags` 테이블을 별도로 두어 다대다 관계로 관리할 수 있다.
### 전체 구조
- 운영자의 조치(상품 삭제, 계정 정지 등) 이력을 추적해야 하면, `audit_logs` 테이블을 별도로 두어 관리할 수 있다.
## (2) 데이터 증가 측면
### 1. `views`/`sales` 같은 카운터 컬럼 — 동시성 병목(hot row)
```sql
`views`	INTEGER	NOT NULL	DEFAULT 0,`sales`	INTEGER	NOT NULL	DEFAULT 0
```
지금 구조는 상품 하나가 조회/구매될 때마다 `상품` 테이블의 같은 로우를 `UPDATE`하는 형태입니다. 트래픽이 적을 땐 문제없지만, 인기 상품 하나에 동시 요청이 몰리면 **같은 로우에 락이 집중되면서(hot row) 그 상품만 업데이트가 느려지는 문제**가 생깁니다. 대량 트래픽을 가정하면:
- 조회수는 `product_view_events`(앞서 제안한 테이블)에 이벤트로 쌓고 배치로 집계해서 `views`에 반영하는 방식으로 분리
- 실시간성이 꼭 필요하면 Redis 같은 캐시에서 카운터를 올리고 주기적으로 DB에 동기화하는 방식도 고려 가능
### 2. `선물기록`, `알림` 처럼 끝없이 쌓이는 테이블 — 파티셔닝/아카이빙
앞서 얘기했던 부분을 이 DDL에 맞춰 구체화하면, `선물기록.created_at`, `알림.created_at` 기준으로 데이터가 무한정 쌓입니다. 대량이 되면:
- `created_at` 기준 월별/분기별 RANGE 파티셔닝 후보 (단, 이러려면 `리뷰.gift_history_id UNIQUE`처럼 파티션 키가 빠진 UNIQUE 제약을 미리 손봐둬야 함 — 지난 대화에서 짚은 부분)
- 오래된 알림(예: 1년 이상 지난 `알림`)은 별도 아카이브 테이블이나 콜드 스토리지로 옮기고, 서비스에서 자주 쓰는 건 최근 데이터만 유지하는 정책 고려
### 3. `상품.quantity`(재고) 차감 — 트랜잭션 락 경합
```sql
`quantity`	INTEGER	NOT NULL,
```
선물 완료 시 이 컬럼을 차감하는 트랜잭션이 있을 텐데, 인기 상품에 동시 구매 요청이 몰리면 역시 같은 로우에 락이 집중됩니다. 대량 트래픽에서는:
- 낙관적 락(`version` 컬럼 추가 후 `UPDATE ... WHERE quantity >= ? AND version = ?`)으로 재시도 기반 처리
- 또는 재고를 별도 테이블/캐시로 분리해서 재고 관리만 전담시키는 구조도 고려할 수 있음
### 4. Auto Increment PK — 분산 환경에서의 한계
```sql
`gift_history_id`	BIGINT	NOT NULL	DEFAULT Auto Incerement,
```
지금은 단일 DB 기준 `AUTO_INCREMENT`라 문제없지만, 나중에 DB를 여러 대로 나누는(샤딩) 시점이 오면 각 샤드마다 독립적으로 증가하는 `AUTO_INCREMENT`는 ID 충돌이 납니다. 지금 당장 할 일은 아니고, "이 정도 규모까지 크면 Snowflake 같은 분산 ID 생성 방식으로 전환할 수 있다" 정도를 인지하고 있으면 충분합니다.
### 5. 소프트 삭제(`deleted_at`) 테이블의 누적 문제
`상품`, `상품사진`, `리뷰`에 있는 `deleted_at`은 삭제해도 로우가 안 사라지고 계속 쌓입니다. 대량이 되면:
- 실제 삭제된 데이터가 테이블 크기의 상당 부분을 차지하게 되어, 인덱스 크기·백업 시간·쿼리 성능에 영향
- 주기적으로 완전히 오래된(예: 삭제 후 N년 경과) 로우는 별도 아카이브로 옮기고 원본에서 physical delete 하는 정책이 필요해질 수 있음
### 6. `친구` 테이블 — N:N 관계의 조회 비용
대량 사용자가 각자 수천 명씩 친구를 등록하는 상황이 되면 `친구` 테이블 자체 로우 수가 사용자 수의 제곱에 가깝게 커질 수 있습니다. 이 경우 `(user_id, friend_id)` 복합 PK로도 특정 사용자의 친구 목록 조회는 여전히 빠르지만, 전체 테이블 스캔이 필요한 통계성 쿼리(예: "가장 인기 많은 친구 대상 랭킹")는 느려질 수 있어 별도 집계 테이블이 필요해질 수 있습니다.
### 7. 무거운 컬럼의 수직 분할
```sql
`description`	TEXT	NULL	DEFAULT NULL,
```
상품 목록 화면은 보통 `name`, `price`, 이미지 정도만 필요한데 `상품` 테이블에 큰 `TEXT` 컬럼(`description`)이 같이 있으면, 목록 조회 시에도 이 큰 컬럼까지 디스크에서 읽어와야 해서 I/O가 늘어납니다. 대량 데이터에서는 `description`을 `상품상세` 같은 별도 테이블로 분리해서, 목록 조회는 가벼운 테이블만 스캔하도록 하는 방식(수직 분할)을 고려할 수 있습니다.
### 8. 읽기 부하 분산
`상품` 목록, `알림` 목록처럼 조회가 압도적으로 많고 쓰기가 상대적으로 적은 테이블은, 대량 트래픽 시 읽기 전용 replica로 조회를 분산하는 구조가 일반적입니다. 이건 스키마 자체를 바꾸는 건 아니지만, 커서 페이지네이션(이미 인덱스 설계에 반영됨)이 잘 되어 있어야 replica 부하 분산도 효과적입니다.
### 9. 상품 검색
지난 논의에서 `FULLTEXT INDEX ON products(name, brand)`를 언급했는데, 대량 상품 데이터에서 한글 검색 품질과 성능을 동시에 만족시키려면 결국 MySQL FULLTEXT보다 Elasticsearch 같은 별도 검색 엔진으로 분리하는 경우가 많습니다. 지금 규모에선 필요 없지만 "검색이 무거워지면 분리할 수 있는 지점"으로 알아두면 좋습니다.
