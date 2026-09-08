# 풀스택 AI 기능 연동 명세 v1

> 작성자: Dylan
> 기준일: 2026-09-04  
> 범위: FE·Backend의 AI 채팅 연동과 Backend 상품 export

AI 채팅 연동과 상품 export는 이 문서를 기준으로 합니다. 로그인, 친구, 일반 상품 조회처럼 이미 있는 기능은 각 도메인 명세를 따릅니다. AI 내부 DB, Worker, embedding, pgvector 구현은 풀스택 범위에 포함하지 않습니다.

## 1. 먼저 보는 구현 범위

### 풀스택에서 제공하는 API

| 호출 주체 | Method | Backend endpoint | 용도 |
|---|---|---|---|
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversation_id}` | 채팅방 생성·복구 |
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}` | 질문 접수 |
| FE | `GET` | `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/events` | 답변 SSE |
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/cancellation` | 질문 취소 |
| AI | `GET` | `/internal/v1/ai/products/export` | 전체 상품 동기화 |

Backend는 위 API와 함께 AI의 `/v1/chat` API를 호출하는 연동 코드를 둡니다. 채팅 실행과 SSE 이벤트 생성은 AI가 담당합니다.

### 채팅 요청 흐름

```mermaid
sequenceDiagram
    title AI 채팅 요청과 SSE 흐름
    autonumber
    participant FE
    participant BE as Backend
    participant AI

    FE->>BE: 채팅방 생성·복구
    BE->>BE: 사용자 확인, binding 저장
    BE->>AI: 채팅방 생성·복구
    AI-->>BE: Conversation
    BE-->>FE: Conversation
    FE->>BE: 질문 접수
    BE->>AI: 질문 접수
    AI-->>BE: Turn
    BE-->>FE: Turn
    FE->>BE: SSE 연결
    BE->>AI: SSE 연결
    AI-->>BE: 저장된 답변 이벤트
    BE-->>FE: 그대로 전달
```

| 구분 | 기준 |
|---|---|
| FE 호출 대상 | Backend만 호출 |
| 사용자 확인 | Backend의 기존 로그인·접근 정책 사용 |
| FE → Backend 인증 | 로그인 Access Token |
| Backend → AI 인증 | 서비스 토큰. 로그인 토큰은 전달하지 않음 |
| AI → Backend 인증 | 상품 export용 서비스 토큰 |
| 채팅의 상품 데이터 | `product_id`, `reason` |
| 카드의 최신 정보 | 기존 Backend 상품 API에서 조회 |

## 2. 용어와 공통 모델

### 용어

| 용어 | 의미 |
|---|---|
| Conversation | 채팅방 전체 상태 |
| Turn | 사용자 질문 하나와 그 답변 상태 |
| Block | 답변을 이루는 텍스트 또는 상품 카드 묶음 |
| binding | Backend가 보관하는 사용자와 채팅방의 연결 정보 |
| cursor | FE가 마지막으로 반영한 SSE event ID |
| export | Backend 상품 목록을 AI에 한 번에 전달하는 응답 |

### ID와 입력

숫자 ID는 FE의 JavaScript에서도 안전하게 다룰 수 있도록 `1..9007199254740991` 범위만 사용합니다.

| 이름 | 타입 | 생성·출처 | 규칙 |
|---|---|---|---|
| `conversation_id` | UUID v4 | FE | 채팅방 생성과 재시도에 같은 값 사용 |
| `turn_id` | UUID v4 | FE | 질문 접수와 재시도에 같은 값 사용 |
| `sender_id` | 안전한 양의 정수 | Backend | 로그인 사용자 ID, AI 요청에만 포함 |
| `recipient_id` | 안전한 양의 정수 | FE 입력 | 선물을 받을 사용자 ID, Backend가 확인 |
| `product_id` | 안전한 양의 정수 | Backend | 상품 ID |
| `category_id` | 안전한 양의 정수 | Backend | 카테고리 ID |
| `message` | 문자열 | FE | trim 후 1~200자 |
| `after_event_id` | 0 이상 정수 | FE | 마지막으로 반영한 SSE event ID, 생략하면 `0` |

JSON 필드는 `snake_case`를 사용합니다. 정의하지 않은 요청 필드는 허용하지 않습니다.

### 성공 응답 모델

```ts
type Conversation = {
  conversation_id: string;
  turns: Turn[];
};

type Turn = {
  turn_id: string;
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";
  message: string;
  progress_message?: string;
  blocks: Block[];
  last_event_id: number;
  error?: { message: string };
};

type Block =
  | { type: "text"; text: string }
  | { type: "cards"; products: ProductReference[] };

type ProductReference = {
  product_id: number;
  reason: string;
};
```

`Turn.message`는 사용자가 보낸 질문 원문입니다. AI 답변은 `blocks`, 처리 중 안내 문구는 `progress_message`에 들어갑니다.

채팅 API의 성공 응답 본문은 `Conversation` 또는 `Turn` 객체입니다. 카드 block은 Turn 하나에 최대 1개이고, 상품은 1~3개입니다. 같은 카드 안에서는 `product_id`가 중복될 수 없습니다. `reason`은 trim 후 1~200자입니다.

| `status` | 의미 | 필드 규칙 |
|---|---|---|
| `PROCESSING` | 답변 생성 중 | `progress_message`와 중간 `blocks`가 있을 수 있음 |
| `COMPLETED` | 정상 종료 | 최종 `blocks` 반환. 카드 없이 완료될 수 있음 |
| `CANCELLED` | 사용자 취소 | 취소 전까지 만든 `blocks`가 남을 수 있음 |
| `FAILED` | 처리 실패 | `error.message` 필수, 중간 `blocks`가 남을 수 있음 |

종료 상태인 `COMPLETED`, `CANCELLED`, `FAILED`에는 `progress_message`를 포함하지 않습니다. `error`는 `FAILED`일 때만 포함합니다.

오류 응답은 아래 형식입니다.

```json
{"error":{"message":"요청을 처리할 수 없습니다."}}
```

## 3. Backend가 제공하는 채팅 API

네 API 모두 로그인 Access Token을 확인합니다. 채팅방 생성·복구 API는 binding을 만들거나 기존 값을 확인하고, 나머지 세 API는 로그인 사용자가 binding의 `sender_id`인지 확인합니다.

| HTTP | 공통 오류 |
|---:|---|
| `400` | Path·Query·Body 형식 오류 |
| `401` | 로그인 Access Token 검증 실패 |
| `403` | 로그인 사용자의 접근 권한 없음 |
| `404` | Conversation·Turn 없음 또는 만료 |
| `409` | ID·입력 충돌, 동시 Turn 또는 잘못된 cursor |
| `429` | 요청 제한. 같은 UUID로 재시도 가능 |
| `503` | AI 연결·인증·처리 실패. 같은 UUID로 재시도 가능 |

### 3.1 Backend 제공 · 채팅방 생성·복구

```http
PUT /api/v1/recommendations/conversations/{conversation_id}
Authorization: Bearer <login_access_token>
Content-Type: application/json

{"recipient_id":42}
```

| 위치 | 파라미터 | 필수 | 설명 |
|---|---|:---:|---|
| Path | `conversation_id` UUID | O | FE가 생성한 채팅방 ID |
| Body | `recipient_id` 안전한 양의 정수 | O | 선물을 받을 사용자 ID |

| HTTP | 응답 | 조건 |
|---:|---|---|
| `201` | `Conversation` | 새 채팅방 생성 |
| `200` | `Conversation` | 같은 ID·발신자·수신자의 재요청 또는 상태 복구 |
| `409` | 오류 | 같은 ID가 다른 발신자나 수신자와 충돌 |

Backend는 기존 정책으로 사용자를 확인한 뒤 Conversation binding을 저장하고 commit합니다. 그다음 AI의 Conversation PUT을 호출합니다. AI 호출이 실패해도 binding은 유지하므로 같은 `conversation_id`로 안전하게 재시도할 수 있습니다.

이 API가 만료된 Conversation에 대해 `404`를 반환하면 FE는 이전 UUID를 다시 쓰지 않고 새 `conversation_id`로 새 대화를 시작합니다.

### 3.2 Backend 제공 · 질문 접수

```http
PUT /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}
Authorization: Bearer <login_access_token>
Content-Type: application/json

{"message":"후배 졸업선물 8만원 이하로 추천해줘"}
```

| 위치 | 파라미터 | 필수 | 설명 |
|---|---|:---:|---|
| Path | `conversation_id` UUID | O | 채팅방 ID |
| Path | `turn_id` UUID | O | FE가 생성한 질문 ID |
| Body | `message` 문자열 | O | trim 후 1~200자 |

| HTTP | 응답 | 조건 |
|---:|---|---|
| `202` | `Turn` | 새 질문 또는 처리 중인 같은 요청 |
| `200` | `Turn` | 같은 요청이 이미 종료됨 |
| `409` | 오류 | 같은 `turn_id`의 질문이 다르거나 다른 Turn 처리 중 |

### 3.3 Backend 제공 · 답변 스트림

```http
GET /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/events?after_event_id=0
Authorization: Bearer <login_access_token>
Accept: text/event-stream
```

| 위치 | 파라미터 | 필수 | 설명 |
|---|---|:---:|---|
| Path | `conversation_id` UUID | O | 채팅방 ID |
| Path | `turn_id` UUID | O | 질문 ID |
| Query | `after_event_id` 정수 | X | 이 값보다 큰 저장 이벤트부터 재생. 생략하면 `0` |

브라우저 기본 `EventSource`는 Bearer header를 넣기 어렵습니다. FE는 `fetch`와 `ReadableStream`으로 연결합니다.

Backend는 AI에서 받은 SSE를 버퍼링하거나 변환하지 않고 전달합니다.

```http
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

### 3.4 Backend 제공 · 질문 취소

```http
PUT /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/cancellation
Authorization: Bearer <login_access_token>
```

| 항목 | 처리 |
|---|---|
| Body | 없음 |
| 성공 응답 | `200 OK` + 현재 `Turn` |
| `PROCESSING` Turn | `CANCELLED` 전환 시도 |
| 이미 종료된 Turn | 기존 상태 유지 |
| 완료·실패와 동시 처리 | 먼저 확정된 종료 상태 유지 |

## 4. Backend가 호출하는 AI API

아래 경로의 구현 주체는 AI입니다. 풀스택 범위에는 이 API를 호출하는 Backend 코드가 포함됩니다. 모든 요청은 `Authorization: Bearer <service_token>`을 사용합니다.

| Backend 공개 API | AI endpoint | Backend 처리 | AI 성공 응답 |
|---|---|---|---|
| Conversation PUT | `PUT /v1/chat/conversations/{conversation_id}` | 로그인 ID를 `sender_id`로 추가하고 `{sender_id, recipient_id}` 전달 | `201` 또는 `200` + `Conversation` |
| Turn PUT | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` | Conversation binding 확인 후 `{message}` 전달 | `202` 또는 `200` + `Turn` |
| Events GET | `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` | 생략된 cursor를 `0`으로 바꾸고 `after_event_id` 전달 | `200` SSE |
| Cancellation PUT | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` | Conversation binding 확인 후 Body 없이 호출 | `200` + `Turn` |

AI가 `turn_id`가 해당 Conversation에 속하는지 확인합니다. Backend는 Turn을 별도로 저장하지 않습니다.

| AI 응답·상황 | Backend 공개 API 처리 |
|---|---|
| `200`, `201`, `202` | 상태와 본문을 그대로 전달 |
| `400`, `404`, `409`, `429` | 같은 HTTP status와 오류 본문 전달 |
| AI `401`, `403` | 사용자 인증 오류로 보이지 않도록 `503` 반환 |
| AI `5xx`, 연결 실패, timeout | `503` 반환. 같은 UUID로 재시도 가능 |
| SSE `200` 응답 시작 뒤 upstream 단절 | 이벤트를 만들지 않고 연결 종료. FE가 재연결 |

Backend가 임의의 `turn.finished` 이벤트를 만들지는 않습니다. 종료 이벤트는 AI가 저장한 뒤 전송해야 재연결에서도 같은 상태를 복구할 수 있습니다.

## 5. SSE 이벤트와 FE 처리

| 역할 | 담당 |
|---|---|
| 이벤트 생성·저장 | AI |
| Conversation binding 확인·스트림 중계 | Backend |
| 스트림 연결·표시·재연결 | FE |

| event | data | FE 처리 |
|---|---|---|
| `progress` | `{message}` | 진행 문구 전체 교체 |
| `answer.delta` | `{delta}` | text block이 없으면 만들고, 있으면 마지막 text block에 이어 붙임 |
| `cards` | `{products:[{product_id,reason}]}` | 상품 카드 참조 추가 |
| `turn.finished` | 최종 `Turn` | Turn 전체 교체 후 스트림 종료 |

```text
id: 3
event: cards
data: {"products":[{"product_id":1203,"reason":"예산과 용도에 맞아요."}]}
```

| 상황·항목 | 처리 규칙 |
|---|---|
| event ID | Turn마다 1부터 연속 증가 |
| 정상 이벤트 순서 | `progress`와 `answer.delta`는 0회 이상, `cards`는 0~1회, 마지막 `turn.finished`는 1회 |
| `cards` 이후 | `answer.delta`를 더 보내지 않음 |
| `turn.finished` 이후 | 이벤트를 더 만들지 않음 |
| keep-alive comment | event ID를 소비하지 않음 |
| 중복 event ID | FE가 무시 |
| 정상 연결 단절 | 마지막으로 반영한 ID를 `after_event_id`로 보내 재연결 |
| 화면 종료·네트워크 단절 | Turn을 취소하지 않음. 명시적 취소가 없으면 AI가 계속 처리하고 이벤트 저장 |

`after_event_id`는 `0`부터 현재 `last_event_id`까지만 허용합니다. 더 큰 값은 `409`입니다.

SSE event ID가 없거나 data를 해석할 수 없으면 다음 순서로 복구합니다.

1. Conversation 생성·복구 API로 전체 상태를 다시 받습니다.
2. 해당 Turn을 응답의 최신 값으로 교체합니다.
3. Turn이 종료 상태면 스트림을 끝냅니다.
4. Turn이 `PROCESSING`이면 복구한 `last_event_id`로 SSE에 다시 연결합니다.

### 상품 카드 표시

채팅 응답은 상품 원본 정보 대신 `product_id`와 `reason`만 줍니다. FE는 기존 Backend 상품 상세 또는 목록 API를 사용해 아래 값을 채웁니다. 새 AI 전용 상품 조회 API는 필요하지 않습니다.

| 카드에 필요한 값 | 기준 |
|---|---|
| 조회 입력 | 카드에서 받은 `product_id` 1~3개 |
| 상품 식별자 | `product_id` |
| 표시 정보 | 최신 상품명, 가격, 대표 이미지 |
| 판매 가능 여부 | 기존 상품 API의 현재 판매 상태 |
| 조회 실패·판매 불가 | 해당 카드에서 제외 |
| 추천 이유 | 채팅 응답의 `reason` 사용 |

카드 조회에 사용할 실제 경로와 필드명은 [팀 상품·카테고리 API 명세](https://app.notion.com/p/products-1-3ce4c7f9a7498058880fe9860a040b75?pvs=21)에 기록합니다. 이 문서에서는 기존 상품 API에 필요한 값만 정하고 새 경로를 추가하지 않습니다.

## 6. 상품 전체 동기화

```mermaid
sequenceDiagram
    title 상품 전체 export 흐름
    autonumber
    participant AI
    participant BE as Backend
    participant DB as 상품 DB

    AI->>BE: 전체 상품 요청
    BE->>DB: 현재 상품 조회
    DB-->>BE: 상품 목록
    BE-->>AI: products 배열
```

### 6.1 Backend 제공 · 상품 전체 export

AI가 상품 데이터를 갱신하고 싶을 때 호출합니다. Backend에 별도 호출 주기나 scheduler는 두지 않습니다.

```http
GET /internal/v1/ai/products/export
Authorization: Bearer <service_token>
Accept: application/json
```

Body와 Query는 없습니다. `products`에는 삭제되지 않고 카테고리가 유효한 전체 상품을 `product_id` 오름차순으로 담습니다. 재고가 없는 상품도 `available: false`로 포함합니다.

```json
{
  "generated_at": "2026-09-04T09:00:00Z",
  "products": [
    {
      "product_id": 1203,
      "name": "데일리 텀블러",
      "brand": "브랜드명",
      "description": "가볍게 들고 다니기 좋은 텀블러",
      "category_id": 12,
      "category_name": "리빙",
      "price": 79000,
      "available": true,
      "updated_at": "2026-09-04T08:30:00Z"
    }
  ]
}
```

JSON 예시는 원소 1개만 표시합니다. 실제 응답에는 조건에 맞는 전체 상품이 들어갑니다.

| 응답 필드 | 타입 | 원본·계산 | 설명 |
|---|---|---|---|
| `generated_at` | UTC ISO 8601 | Backend 생성 시각 | 목록을 만든 시각 |
| `products` | array | 한 read-only transaction의 결과 | 동기화 대상 전체 상품 |
| `products[].product_id` | 안전한 양의 정수 | `products.id` | 상품 ID |
| `products[].name` | 문자열 | `products.name` | 상품명 |
| `products[].brand` | 문자열 | `products.brand` | 브랜드명 |
| `products[].description` | 문자열 또는 `null` | `products.description` | 상품 설명 |
| `products[].category_id` | 안전한 양의 정수 | `products.category_id` | 카테고리 ID |
| `products[].category_name` | 문자열 | `categories.name` | 카테고리명 |
| `products[].price` | 0 이상 정수 | `products.price` | 현재 가격 |
| `products[].available` | boolean | Backend의 판매 가능 판정 | 현재 판매·추천 가능 여부. 별도 상태 정책이 없는 현재 ERD에서는 `quantity > 0` |
| `products[].updated_at` | UTC ISO 8601 | 상품과 카테고리 `updated_at` 중 늦은 값 | 이름·브랜드·설명·카테고리·가격·재고가 마지막으로 바뀐 시각 |

| 처리 | 기준 |
|---|---|
| 조회 일관성 | read-only transaction 하나에서 같은 시점의 데이터 조회 |
| 제외 대상 | `products.deleted_at` 또는 `categories.deleted_at`이 있는 행 |
| 재고 0 | 목록에는 포함하고 `available: false` 반환 |
| 정렬 | `product_id` 오름차순 |
| 호출 시점 | AI가 결정 |

| HTTP | 의미 |
|---:|---|
| `200` | 전체 목록 반환. 상품이 없으면 `products: []` |
| `401` | 서비스 토큰 오류 |
| `403` | 서비스 접근 권한 없음 |
| `5xx` | Backend 또는 DB 오류 |

상품 vector 검색은 export 이후 AI 내부에서 수행합니다. Backend 범위는 전체 상품을 일관되게 반환하는 곳까지입니다.

## 7. Backend DB 반영

### 7.1 새로 추가하는 테이블

Backend에는 채팅 내용을 저장하지 않습니다. 로그인 사용자와 Conversation의 관계를 확인하기 위한 binding 테이블 하나만 추가합니다.

| 테이블 | `ai_chat_conversation_bindings` |
|---|---|
| 용도 | 공개 채팅 API의 사용자 소유 관계 확인 |

| 컬럼 | 타입 | Null·기본값 | 키·규칙 |
|---|---|---|---|
| `conversation_id` | `UUID` | `NOT NULL` | PK, FE 생성 |
| `sender_id` | `BIGINT` | `NOT NULL` | FK → `users.id`, `ON DELETE RESTRICT` |
| `recipient_id` | `BIGINT` | `NOT NULL` | FK → `users.id`, `ON DELETE RESTRICT` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` | 생성 시각 |

사용자는 기존 ERD처럼 soft delete합니다. binding에서 `users`로 이어지는 FK는 cascade delete하지 않습니다. 현재 조회는 `conversation_id` PK만 사용하므로 `sender_id`, `recipient_id` 인덱스는 추가하지 않습니다.

| 채팅방 PUT 단계 | Backend 처리 |
|---:|---|
| 1 | 로그인 사용자와 `recipient_id`를 기존 정책으로 확인 |
| 2 | binding을 저장하거나 같은 값인지 확인 |
| 3 | binding transaction commit |
| 4 | AI의 Conversation PUT 호출 |

| 예외 | 처리 |
|---|---|
| AI 호출 실패 | binding 유지, 같은 `conversation_id`로 재시도 |
| 기존 UUID의 사용자 정보가 다름 | 기존 행을 바꾸지 않고 `409` |

Turn, SSE event, Worker job, LLM 출력은 Backend DB에 저장하지 않습니다.

### 7.2 기존 상품 테이블

AI 연동 때문에 상품 컬럼이나 테이블을 추가하지는 않습니다. export에는 아래 기존 필드를 사용합니다.

| 테이블 | 사용하는 기존 필드 |
|---|---|
| `products` | `id`, `name`, `brand`, `description`, `category_id`, `price`, `quantity`, `updated_at`, `deleted_at` |
| `categories` | `id`, `name`, `updated_at`, `deleted_at` |

| ERD에서 확인할 내용 | 기준 |
|---|---|
| `quantity` | 기존 `NOT NULL` 필드 사용. 재고가 음수가 되지 않도록 기존 상품 저장 규칙으로 보장 |
| `products.updated_at` | 이름, 브랜드, 설명, 가격, 재고, `category_id`가 바뀔 때 갱신 |
| `categories.updated_at` | 카테고리명이 바뀔 때 갱신 |

embedding, pgvector index와 채팅 실행 데이터는 AI가 관리하며 Backend DB에는 추가하지 않습니다.

## 8. 구현 확인표

| 구분 | 확인 내용 |
|---|---|
| FE | UUID 생성·재사용, SSE 누적·복구, 취소, 상품 카드 최신 정보 조회 |
| Backend 공개 API | 채팅 API 4개, 로그인과 Conversation binding 확인 |
| Backend AI 연동 | 서비스 토큰, AI API 4개 호출, 오류 매핑, SSE 무버퍼 중계 |
| Backend 상품 | 전체 export API 1개, 삭제 행 제외, 재고 0 상품은 `available: false` |
| Backend DB | binding 테이블 1개 추가, 기존 상품 컬럼 갱신 규칙 확인 |
| AI | `/v1/chat` API와 저장형 SSE 제공. 풀스택 서버의 구현 대상은 아님 |
