# 모델 API 설계

> 문서 상태: 확정<br>
> 검증일: 2026-09-01

## 1. 설계 목적

선잘알의 채팅 추천은 수신자의 취향과 발신자의 예산·관계·상황을 함께 사용한다. 사용자는 질문을 이어갈 수 있어야 하고, 채팅 화면을 닫았다 다시 열거나 네트워크가 끊겨도 같은 대화를 복구할 수 있어야 한다.

BE가 모델 호출, 추천 검색과 대화 저장까지 맡으면 서비스 코드와 AI 구현이 강하게 결합된다. AI Backend가 Conversation, Turn과 이벤트를 저장하고 BE는 인증과 접근 제어만 담당하도록 경계를 나눈다.

이 문서는 BE가 호출하는 다음 AI 내부 기능을 정의한다.

1. 대화형 선물 추천
2. 수신자별 추천 프로파일 조회

## 2. 서비스 구조와 책임

```mermaid
flowchart LR
    FE[FE<br/>채팅 화면] -->|로그인 토큰<br/>공개 API| BE[BE<br/>인증과 접근 제어]
    BE -->|서비스 토큰<br/>내부 API| AI[AI Backend<br/>추천과 대화 상태]

    AI --> CHAT[(AI Chat DB)]
    AI --> PROFILE[(추천 프로파일 DB)]
    AI --> USER[(사용자 취향 DB)]
    AI --> PRODUCT[(상품 DB)]

    WORKER[취향 분석 Worker] --> USER
    WORKER --> PRODUCT
    WORKER --> PROFILE
```

| 구성 요소 | 책임 |
|---|---|
| FE | UUID 생성, 질문 입력, SSE 조립과 재연결, 화면 상태 관리 |
| BE | 로그인과 수신자 권한 확인, Conversation 소유권 관리, AI 요청 중계 |
| AI Backend | Conversation·Turn·이벤트 저장, 추천 검색, SSE 전송 |
| Worker | 취향과 리뷰 변경분을 분석해 추천 프로파일 갱신 |

FE는 AI Backend를 직접 호출하지 않는다. BE는 로그인 토큰에서 사용자를 확인하고 AI Backend에는 서비스 토큰을 보낸다. 로그인 토큰은 AI Backend에 전달하지 않는다.

BE는 채팅 본문을 저장하지 않는다. Conversation PUT이 성공하면 권한 확인에 필요한 `{conversation_id, sender_id, recipient_id}`만 저장한다. Turn, SSE와 취소 요청은 이 매핑으로 소유권을 확인한다.

## 3. PostgreSQL 저장과 검색 구조

초기 구현은 PostgreSQL 한 인스턴스에서 스키마와 계정을 분리한다. 원본 사용자·상품 테이블에 AI 컬럼을 직접 추가하지 않는다.

```mermaid
flowchart LR
    APP[(app<br/>사용자·상품 원본)]
    WORKER[AI Worker]
    CHAT[AI Backend]
    SEARCH[(ai_search<br/>상품 검색 인덱스)]
    PROFILE[(ai_profile<br/>수신자 추천 프로파일)]
    CHATDB[(ai_chat<br/>대화·Turn·이벤트)]

    APP -->|읽기 전용| WORKER
    APP -->|현재 값 확인| CHAT
    WORKER --> SEARCH
    WORKER --> PROFILE
    CHAT --> SEARCH
    CHAT --> PROFILE
    CHAT --> CHATDB
```

| 스키마 | 소유 데이터 | 쓰기 권한 |
|---|---|---|
| `app` | 사용자, 취향 원문, 리뷰, 상품과 현재 가격·판매 상태 | BE |
| `ai_search` | 상품 검색 문서와 임베딩 | AI Worker |
| `ai_profile` | 사용자별 추천 상품과 선호·비선호 태그 | AI Worker |
| `ai_chat` | Conversation, Turn, SSE 이벤트와 생성 작업 | AI Backend |

AI 계정은 `app`을 읽기만 하고 `ai_search`, `ai_profile`, `ai_chat`에만 쓴다. Worker 부하가 서비스 DB에 영향을 주는 것이 측정되면 읽기 복제본이나 별도 PostgreSQL로 분리한다. 이 변경은 API 형식에 영향을 주지 않는다.

### 3.1 상품 검색 인덱스

PostgreSQL에 [`pgvector`](https://github.com/pgvector/pgvector)와 [`pg_trgm`](https://www.postgresql.org/docs/current/pgtrgm.html) 확장을 사용한다.

`ai_search.product_document`:

| 필드 | 타입 | 키 | 설명 |
|---|---|---|---|
| `product_id` | 상품 DB ID와 동일 | PK | 원본 상품 식별자 |
| `searchable_text` | `TEXT` |  | 상품명·브랜드·카테고리·설명을 정해진 순서로 조합한 텍스트 |
| `embedding` | `VECTOR(n)` |  | 선택한 임베딩 모델의 상품 벡터 |
| `embedding_model` | `VARCHAR(100)` |  | 모델 식별자 |
| `embedding_version` | `VARCHAR(50)` |  | 모델과 전처리 규격 버전 |
| `content_hash` | `CHAR(64)` |  | `searchable_text`의 SHA-256 |
| `category_id` | 상품 DB ID와 동일 | INDEX | 검색 필터용 스냅샷 |
| `price_krw` | `INTEGER` | INDEX | 검색 필터용 가격 스냅샷 |
| `sale_status` | `VARCHAR(20)` | INDEX | 검색 필터용 판매 상태 스냅샷 |
| `indexed_at` | `TIMESTAMPTZ` |  | 마지막 인덱싱 시각 |

- `content_hash`가 달라진 상품만 다시 임베딩한다.
- 가격이나 판매 상태가 바뀌어도 임베딩 입력이 같으면 벡터는 다시 만들지 않는다.
- 임베딩 모델이나 전처리가 바뀌면 새 버전을 전부 생성한 뒤 활성 버전을 전환한다. 서로 다른 버전을 한 검색에 섞지 않는다.
- 상품 수가 적은 초기에는 정확 검색으로 시작한다. 지연 시간과 Recall을 측정해 필요할 때 HNSW 인덱스를 추가한다.
- 상품명과 브랜드 문자열 검색은 `pg_trgm`, 상품 설명의 의미 검색은 `pgvector`가 담당한다.

검색 순서는 다음과 같다.

```text
판매 상태·카테고리·가격 SQL 필터
→ 벡터 유사도 검색
→ 상품명·브랜드 문자열 검색
→ 검색 결과 결합과 개인화 재정렬
→ 중복·유사 상품 정리
→ 상품 DB에서 현재 가격과 판매 상태 재확인
```

검색 인덱스의 가격과 판매 상태는 후보 탐색용 스냅샷이다. 사용자에게 보여 주는 값은 상품 DB를 기준으로 한다.

### 3.2 수신자 추천 프로파일

Worker가 만드는 추천 상품과 태그는 한 사용자의 완료된 분석 결과 묶음으로 저장한다. 상품마다 행을 만드는 `recipient_candidate` 테이블은 사용하지 않는다.

`ai_profile.recipient_recommendation_profile`:

| 필드 | 타입 | 키 | 설명 |
|---|---|---|---|
| `recipient_id` | 사용자 DB ID와 동일 | PK | 분석 대상 사용자 |
| `source_version` | `BIGINT` |  | 분석에 사용한 사용자 원본 버전 |
| `candidate_product_ids` | `JSONB` |  | 추천순 상품 ID 배열, 0~30개 |
| `preferred_tags` | `JSONB` |  | 선호 태그 배열 |
| `disliked_tags` | `JSONB` |  | 비선호 태그 배열 |
| `compiled_at` | `TIMESTAMPTZ` |  | 분석 완료 시각 |

- 배열 순서가 추천 순위이므로 `rank`와 `candidate_count`를 따로 저장하지 않는다.
- Worker는 분석을 모두 마친 뒤 한 행을 원자적으로 upsert한다.
- 저장된 값보다 큰 `source_version`만 갱신해 늦게 끝난 과거 작업이 최신 결과를 덮지 못하게 한다.
- 분석 실패 시 기존 완료 프로파일을 유지한다. 저장된 행이 없으면 API에서 `NOT_READY`로 처리한다.
- `compiled_at`은 운영 확인용이며 추천 프로파일 API 응답에는 포함하지 않는다.

`source_version`은 사용자 취향 원본의 변경 버전이고 `embedding_version`은 상품 임베딩 규격 버전이다. 둘을 같은 값으로 사용하지 않는다.

### 3.3 채팅 저장

| 테이블 | PK | 용도 |
|---|---|---|
| `ai_chat.conversations` | `conversation_id` | 발신자·수신자와 대화 만료 상태 |
| `ai_chat.turns` | `turn_id` | 질문, 진행 문구, 누적 Block과 최종 상태 |
| `ai_chat.turn_events` | `(turn_id, event_id)` | SSE 재생을 위한 이벤트 순서와 payload |
| `ai_chat.turn_jobs` | `turn_id` | DB 기반 생성 작업 큐와 Worker lease |

Turn과 `turn_jobs`는 같은 트랜잭션에서 생성한다. Worker는 실행 가능한 작업을 `FOR UPDATE SKIP LOCKED`로 점유한다. 이벤트 저장과 Turn 스냅샷 갱신도 같은 트랜잭션에서 처리한 뒤 SSE로 보낸다.

풀스택 BE DB에는 `conversation_id`, `sender_id`, `recipient_id`, `expires_at`만 가진 소유권 매핑을 저장한다. BE DB와 AI DB 사이에는 물리적인 FK를 만들지 않는다.

### 3.4 구현 기술

- PostgreSQL, `pgvector`, `pg_trgm`
- Python Worker: Psycopg 3, SQLAlchemy 2, Alembic, [`pgvector-python`](https://github.com/pgvector/pgvector-python)
- 초기 구현에서는 Qdrant, OpenSearch, Redis, Celery를 추가하지 않는다.
- 별도 벡터 DB는 PostgreSQL의 검색 지연, 동시 처리량이나 독립 확장 문제가 실제 측정으로 확인될 때 검토한다.

## 4. 채팅 설계 원칙

| 결정 | 이유 |
|---|---|
| AI Backend가 대화 정본을 저장한다 | 모달 재진입과 네트워크 재연결 때 같은 상태를 복구한다. |
| Conversation과 Turn ID는 FE가 UUID v4로 만든다 | 응답을 받지 못해도 같은 URL로 안전하게 재시도한다. |
| 생성·복구와 취소에 멱등 PUT을 사용한다 | 별도 Idempotency-Key 없이 URL 자체가 논리 요청을 식별한다. |
| 답변은 SSE로 보낸다 | 진행 문구와 텍스트를 순서대로 전달하며 폴링을 피한다. |
| 카드는 1~3개를 한 이벤트로 보낸다 | 카드 UI를 완성된 묶음으로 한 번에 표시한다. |
| 종료 이벤트는 하나만 사용한다 | 완료·정지·실패마다 다른 이벤트 처리기를 두지 않는다. |
| 최종 이벤트는 Turn 전체를 보낸다 | 부분 조립 상태를 서버 정본으로 확정한다. |

## 5. 내부 엔드포인트

Base URL은 환경 변수 `AI_BASE_URL`로 관리한다.

| Method | URL | 용도 | 성공 응답 |
|---|---|---|---|
| `PUT` | `/v1/chat/conversations/{conversation_id}` | Conversation 생성 또는 복구 | 새 대화 `201`, 기존 대화 `200` |
| `PUT` | `/v1/chat/conversations/{conversation_id}/turns/{turn_id}` | Turn 접수 또는 재시도 | 처리 중 `202`, 종료됨 `200` |
| `GET` | `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` | SSE 구독과 재연결 | `200 text/event-stream` |
| `PUT` | `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` | 생성 정지 | `200` |
| `GET` | `/v1/recipients/{recipient_id}/recommendation-profile` | 사전 분석 결과 조회 | `200` |

Conversation과 Turn의 ID는 body가 아니라 URL에 둔다. 같은 URL과 같은 body는 현재 저장 상태를 반환하고 새 작업을 만들지 않는다. 같은 URL에 다른 생성 입력을 보내면 `409 Conflict`다.

## 6. 공통 규칙

### 6.1 서비스 인증

```http
Authorization: Bearer <serviceToken>
```

- 서비스 토큰은 BE와 AI Backend 사이에서만 사용한다.
- 토큰 원문을 DB나 로그에 저장하지 않는다.
- 내부 API `401`은 서비스 설정 오류다. BE는 공개 API에서 `503`으로 처리한다.

### 6.2 명명과 응답

- JSON 필드와 query parameter: `snake_case`
- 상태: `UPPER_SNAKE_CASE`
- SSE 이벤트: 소문자와 점
- Conversation과 Turn ID: UUID v4
- 사용자와 상품 ID: 원본 DB 타입을 그대로 사용
- 일반 응답: `Cache-Control: no-store`
- SSE: `Cache-Control: no-store, no-transform`

오류 body는 한 형식만 사용한다.

```json
{
  "error": {
    "message": "요청을 처리할 수 없습니다."
  }
}
```

내부 오류 코드와 실행 정보는 운영 로그에 남기고 공개 body에는 넣지 않는다.

## 7. 데이터 형식

```ts
type TurnStatus = "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";

type ProductCard = {
  product_id: string;
  name: string;
  price: number;                 // 원화 정수
  image_url: string | null;
  reason: string;
};

type TextBlock = {
  type: "text";
  text: string;
};

type CardsBlock = {
  type: "cards";
  products: ProductCard[];       // 1~3개
};

type Turn = {
  turn_id: string;
  status: TurnStatus;
  message: string;
  progress_message?: string;     // 값이 있을 때만 포함
  blocks: Array<TextBlock | CardsBlock>;
  last_event_id: number;
  error?: { message: string };   // FAILED일 때만 포함
};

type Conversation = {
  conversation_id: string;
  turns: Turn[];
};
```

- `blocks`가 화면 출력 순서다.
- CardsBlock은 Turn마다 최대 하나다.
- 카드가 없거나 카드 뒤에 텍스트가 오는 답변도 정상이다.
- 상품 상세 화면은 `product_id`로 연다.
- 발신자·수신자, 생성·만료 시각과 모델 실행 정보는 서버 내부에 저장한다.

## 8. Conversation 생성·복구

```http
PUT /v1/chat/conversations/9c90d08e-d057-4d13-91cb-613b7d396a23
Authorization: Bearer <serviceToken>
Content-Type: application/json

{
  "sender_id": 17,
  "recipient_id": 42
}
```

| 결과 | Status |
|---|---|
| 새 Conversation 생성 | `201 Created` |
| 같은 ID·발신자·수신자로 현재 상태 반환 | `200 OK` |
| 같은 ID에 다른 수신자 | `409 Conflict` |
| 다른 발신자의 ID, 만료 또는 없음 | `404 Not Found` |

```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "turns": []
}
```

기존 Conversation을 반환하는 재시도와 모달 재진입은 보관 시간을 연장하지 않는다. 응답은 같은 DB 시점에서 읽은 일관된 전체 스냅샷이어야 한다.

BE가 AI 응답을 받기 전에 중단되더라도 같은 PUT을 다시 보내면 현재 Conversation을 받을 수 있다. 성공 후 BE는 소유권 매핑을 upsert한다.

## 9. Turn 접수·재시도

```http
PUT /v1/chat/conversations/9c90d08e-d057-4d13-91cb-613b7d396a23/turns/053c6b82-78e8-4b9c-9879-f1a7d193ef47
Authorization: Bearer <serviceToken>
Content-Type: application/json

{
  "message": "후배 졸업선물 8만원 이하로 추천해줘"
}
```

`message`는 공백만 사용할 수 없으며 최대 2,000자다.

| 결과 | Status |
|---|---|
| 새 Turn 접수 | `202 Accepted` |
| 같은 ID와 질문이며 처리 중 | `202 Accepted` |
| 같은 ID와 질문이며 종료됨 | `200 OK` |
| 같은 ID에 다른 질문 또는 다른 Turn 처리 중 | `409 Conflict` |

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "PROCESSING",
  "message": "후배 졸업선물 8만원 이하로 추천해줘",
  "blocks": [],
  "last_event_id": 0
}
```

Turn과 `ai_chat.turn_jobs` 행은 같은 트랜잭션에서 저장한다. Conversation마다 `PROCESSING` Turn은 하나만 허용한다. 새 Turn을 접수할 때만 Conversation 보관 시간을 갱신한다.

재시도 응답에는 이미 생성된 `progress_message`나 `blocks`가 들어 있을 수 있다. BE는 응답을 축약하지 않고 FE에 전달한다.

## 10. SSE 이벤트

### 10.1 연결

```http
GET /v1/chat/conversations/9c90d08e-d057-4d13-91cb-613b7d396a23/turns/053c6b82-78e8-4b9c-9879-f1a7d193ef47/events?after_event_id=0
Authorization: Bearer <serviceToken>
Accept: text/event-stream
```

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

`after_event_id`는 마지막으로 적용한 이벤트 ID이며 처음 연결은 `0`이다. AI Backend는 그보다 큰 저장 이벤트를 먼저 재생하고 새 이벤트를 이어서 보낸다.

### 10.2 이벤트 종류

| event | data | 의미 |
|---|---|---|
| `progress` | `message` | 현재 진행 문구 전체 |
| `answer.delta` | `delta` | 답변 텍스트 조각 |
| `cards` | `products` | 상품 카드 1~3개 |
| `turn.finished` | 최종 Turn | 완료·정지·실패 정본 |

Turn별 URL에서 오므로 중간 이벤트에 `turn_id`를 반복하지 않는다.

```text
id: 1
event: progress
data: {"message":"선물을 찾고 있어요."}

id: 2
event: answer.delta
data: {"delta":"후배가 좋아할 만한 선물을 골랐어요."}

id: 3
event: cards
data: {"products":[{"product_id":"product-101","name":"데일리 텀블러","price":72000,"image_url":null,"reason":"매일 사용하기 좋아요."}]}

id: 4
event: turn.finished
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[{"type":"text","text":"후배가 좋아할 만한 선물을 골랐어요."},{"type":"cards","products":[{"product_id":"product-101","name":"데일리 텀블러","price":72000,"image_url":null,"reason":"매일 사용하기 좋아요."}]}],"last_event_id":4}

```

정상 순서는 다음과 같다.

```text
카드 있음: progress* → answer.delta+ → cards → answer.delta* → turn.finished
카드 없음: progress* → answer.delta+ → turn.finished
```

완료·정지·실패는 모두 `turn.finished`로 끝나며 `data.status`로 구분한다. 취소와 실패는 처리 중 어느 시점에도 발생할 수 있다. 최종 이벤트 이후에는 새 이벤트를 저장하지 않는다.

### 10.3 진행 문구와 복구

- 진행 문구는 델타가 아니라 완성된 한 문장이다.
- 첫 `answer.delta`가 저장되면 `progress_message`를 제거한다.
- 이벤트 ID는 Turn마다 1부터 1씩 증가한다.
- 이벤트와 누적 Turn 상태를 같은 트랜잭션에 저장한 뒤 전송한다.
- `turn.finished`의 id와 최종 Turn의 `last_event_id`는 같다.
- 수신한 ID가 예상보다 크면 뒤 이벤트를 적용하지 않고 Conversation PUT으로 복구한다.
- 현재 이벤트보다 큰 `after_event_id`는 `409`다.

## 11. 생성 정지

```http
PUT /v1/chat/conversations/9c90d08e-d057-4d13-91cb-613b7d396a23/turns/053c6b82-78e8-4b9c-9879-f1a7d193ef47/cancellation
Authorization: Bearer <serviceToken>
```

Body는 없다. `PROCESSING`일 때만 `CANCELLED`로 원자 전환하고 같은 트랜잭션에 `turn.finished`를 저장한다. 이미 종료된 Turn이면 상태를 바꾸지 않고 현재 Turn을 `200 OK`로 반환한다.

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "후배 졸업선물 8만원 이하로 추천해줘",
  "blocks": [
    {"type": "text", "text": "후배가 "}
  ],
  "last_event_id": 4
}
```

Worker의 progress, delta, cards와 완료 처리도 Turn이 `PROCESSING`일 때만 저장한다. 취소가 먼저 저장되면 이후 출력을 폐기하고, 완료가 먼저 저장되면 취소 요청은 `COMPLETED` Turn을 반환한다.

## 12. BE SSE 프록시

- 응답 버퍼링과 압축을 끈다.
- AI Backend SSE 바이트를 파싱하거나 변환하지 않고 즉시 전달한다.
- FE 연결이 끊기면 AI Backend 연결도 닫는다. 생성 작업은 계속된다.
- AI 연결이 `turn.finished` 없이 끊기면 FE 연결을 종료한다. FE는 Conversation PUT 후 재연결한다.
- 스트림 시작 전 오류는 HTTP 상태로 전달한다.
- 스트림 시작 후 생성 실패는 `status=FAILED`인 `turn.finished`로 전달한다.
- 프록시 읽기 제한 시간은 AI Backend의 생성 제한 시간보다 길게 설정한다.

## 13. 보관과 중단 복구

- Turn이 없는 Conversation은 생성 후 24시간 보관한다.
- 새 Turn이 접수되면 그 시점부터 24시간으로 갱신한다.
- 재시도와 모달 재진입은 보관 시간을 연장하지 않는다.
- 만료 ID는 tombstone으로 남겨 늦은 재시도가 새 대화로 부활하지 않게 한다.
- 생성 제한 시간을 넘기거나 Worker가 중단된 Turn은 `FAILED`와 `turn.finished`로 마감한다.
- 서버 재시작 때 남아 있는 고아 `PROCESSING` Turn도 같은 규칙으로 복구한다.

## 14. 추천 프로파일 API

취향 분석 Worker는 사용자 취향, 비선호 카테고리, 리뷰와 별점을 분석해 AI DB에 다음 값을 저장한다.

- 추천 상품 ID 0~30개
- 선호·비선호 태그
- 분석에 사용한 `source_version`

AI 챗봇은 최신 완료 프로파일을 내부에서 먼저 확인한다. 목록형 추천에서 BE가 같은 결과를 써야 할 때만 API를 호출한다.

```http
GET /v1/recipients/42/recommendation-profile
Authorization: Bearer <serviceToken>
```

분석이 완료된 경우:

```json
{
  "status": "READY",
  "source_version": 17,
  "product_ids": ["product-101", "product-205", "product-311"],
  "preferred_tags": ["가죽", "실용성", "오피스용품"],
  "disliked_tags": ["단 향", "향수", "바디케어"]
}
```

적합한 상품이 없어도 분석이 끝났으면 `READY`와 빈 배열을 반환한다. 아직 분석하지 않았다면 `NOT_READY`다.

```json
{
  "status": "NOT_READY",
  "product_ids": [],
  "preferred_tags": [],
  "disliked_tags": []
}
```

상품 개수는 `product_ids.length`로 확인한다. 같은 AI Backend 내부에서 프로파일을 사용할 때는 HTTP 대신 Service와 Repository 경계를 사용한다.

## 15. 오류와 BE 처리

| Status | 내부 API 의미 | BE 처리 |
|---|---|---|
| `400` | 형식 또는 입력 오류 | 공개 요청 입력 오류로 변환 |
| `401` | 서비스 토큰 오류 | 공개 API `503`, 운영 알림 |
| `404` | 없음·소유권 불일치·만료 | Conversation PUT 복구 또는 수신자 재확인 |
| `409` | ID 입력 충돌·활성 Turn·잘못된 이벤트 위치 | Conversation PUT으로 정본 복구 |
| `429` | 요청 과다 | `Retry-After` 뒤 같은 ID와 body로 재시도 |
| `500`, `503` | AI 내부 또는 의존 서비스 장애 | 같은 ID 재시도 제공 |

SSE 연결이 시작된 뒤에는 HTTP 상태를 바꿀 수 없다. 생성 오류는 `turn.finished`로 끝낸다.

## 16. 실제 호출 흐름

```mermaid
sequenceDiagram
    participant FE
    participant BE
    participant AI as AI Backend

    FE->>BE: PUT Conversation
    BE->>BE: 로그인·수신자 권한 확인
    BE->>AI: PUT /v1/chat/conversations/{id}
    AI-->>BE: 201 또는 200 Conversation
    BE->>BE: 소유권 매핑 upsert
    BE-->>FE: Conversation

    FE->>BE: PUT Turn
    BE->>BE: Conversation 소유권 확인
    BE->>AI: PUT /conversations/{id}/turns/{turn_id}
    AI-->>BE: 202 PROCESSING
    BE-->>FE: 202 PROCESSING

    FE->>BE: GET events?after_event_id=0
    BE->>AI: GET events?after_event_id=0
    AI-->>BE: progress
    BE-->>FE: progress
    AI-->>BE: answer.delta
    BE-->>FE: answer.delta
    AI-->>BE: cards
    BE-->>FE: cards
    AI-->>BE: turn.finished
    BE-->>FE: turn.finished
```

## 17. 스모크 검증

FastAPI와 SQLite 기반 스모크 서버에서 실제 LLM 대신 고정 응답으로 계약을 검증했다. 2026-09-01에 실행 노트북 전체가 통과했다.

| 검증 항목 | 결과 |
|---|---|
| Conversation PUT | 최초 `201`, 같은 입력 `200`, 다른 수신자 `409`, 다른 발신자 `404` |
| Turn PUT | 최초와 처리 중 재시도 `202`, 종료 후 재시도 `200` |
| 기본 SSE | progress 2회, answer.delta 3회, cards, answer.delta 2회, turn.finished |
| 카드 | 상품 3개를 한 이벤트로 전달하고 카드 뒤 텍스트 허용 |
| 모달 재진입 | Conversation PUT 한 번으로 전체 Turn 복구 |
| SSE 재연결 | `after_event_id` 이후 저장 이벤트부터 재수신 |
| 생성 정지 | 부분 텍스트를 보존하고 `turn.finished`의 `CANCELLED`로 종료 |
| 카드 없는 답변 | TextBlock만 포함한 `COMPLETED` |
| 생성 실패 | `turn.finished`의 `FAILED`와 오류 문구 반환 |
| 오류 | `400`, `401`, `404`, `409`와 활성 Turn 충돌 확인 |

남은 구현 범위는 실제 LLM·상품 검색 연결, 운영 큐, 요청 제한, 지표와 알림이다.
