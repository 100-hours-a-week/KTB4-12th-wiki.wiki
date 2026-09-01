# 모델 API 설계

## 설계 목적

선잘알은 수신자의 취향을 반영한 상품 목록과 대화형 선물 추천을 제공한다. 모델 호출을 서비스 코드에 직접 섞으면 인증, 재시도, 대화 복구와 모델 교체가 어려워진다. 이를 막기 위해 FE, BE와 AI Backend의 책임을 분리하고 내부 모델 API의 입력, 출력과 실패 동작을 고정한다.

이 설계로 목록형 추천은 미리 분석한 취향 데이터를 사용해 빠르게 정렬하고, 대화형 추천은 진행 상태와 답변을 실시간으로 전달하면서 모달 재진입과 연결 장애에도 복구할 수 있다.

## 1. 구조

```text
FE -> BE -> AI Backend
```

- FE는 BE만 호출한다.
- BE는 로그인과 수신자·대화 접근 권한을 담당한다.
- AI Backend는 Conversation, Turn, Block, SSE 이벤트를 저장한다.
- 답변은 FE가 BE의 SSE 엔드포인트에 연결해 받는다. FE와 BE 모두 폴링하지 않는다.
- AI Backend는 사용자 취향 DB와 상품 DB를 직접 조회할 수 있다.

```mermaid
sequenceDiagram
    participant FE
    participant BE
    participant AI as AI Backend

    FE->>BE: Conversation 생성
    BE->>AI: 생성 시 sender_id와 recipient_id 전달
    AI-->>BE: Conversation
    BE-->>FE: Conversation

    FE->>BE: Turn 생성
    BE->>AI: Turn 생성
    AI-->>BE: 202 PROCESSING
    BE-->>FE: 202 PROCESSING

    FE->>BE: SSE 연결
    BE->>AI: SSE 연결
    AI-->>BE: progress, answer.delta, cards, terminal
    BE-->>FE: 그대로 중계
```

## 2. 데이터 단위

### Conversation

한 명의 수신자를 위한 한 번의 선물 탐색 세션이다.

- `conversation_id`: FE가 생성한 UUID v4
- `recipient_id`: 선물 수신자 ID
- 여러 Turn을 포함한다.
- Turn이 없으면 생성 후 24시간, Turn이 있으면 마지막 새 Turn 접수 후 24시간 보관한다.
- FE는 `{conversation_id, recipient_id}`만 `sessionStorage`에 보관한다. 모달을 다시 열면 Conversation 전체를 조회한다.

### Turn

사용자 질문 하나와 AI 응답 하나다.

- `turn_id`: FE가 생성한 UUID v4
- 상태: `PROCESSING`, `COMPLETED`, `CANCELLED`, `FAILED`
- 한 Conversation에서 동시에 하나의 Turn만 `PROCESSING`일 수 있다.
- 같은 `turn_id`의 재요청은 기존 Turn을 반환한다.

### Block

현재까지 생성된 답변과 최종 답변의 표시 단위다.

- `text`: 현재까지 누적된 텍스트
- `cards`: 상품 카드 1개에서 3개
- `blocks`의 순서는 고정된다. 새 Block은 뒤에만 추가하고, 처리 중인 마지막 TextBlock의 `text`만 델타로 늘어난다.
- CardsBlock과 이미 뒤에 다른 Block이 생긴 TextBlock은 수정하지 않는다.
- 카드 블록은 선택 사항이며 한 Turn에 최대 하나다.
- 카드는 분할하지 않고 한 번에 전달한다.
- 텍스트는 카드 앞뒤에 올 수 있다.

`progress_message`는 작업 중 상태를 위한 별도 필드다. Block에 포함하지 않는다. 첫 `answer.delta`가 도착하면 `null`이 되며 이후 다시 나타나지 않는다.

## 3. 엔드포인트

| 기능 | FE -> BE | BE -> AI Backend | 성공 |
|---|---|---|---|
| Conversation 생성 | `POST /api/v1/recommendations/conversations` | `POST /v1/chat/conversations` | `201` 또는 `200` |
| Conversation 조회 | `GET /api/v1/recommendations/conversations/{conversation_id}` | `GET /v1/chat/conversations/{conversation_id}` | `200` |
| Turn 생성 | `POST /api/v1/recommendations/conversations/{conversation_id}/turns` | `POST /v1/chat/conversations/{conversation_id}/turns` | `202` 또는 `200` |
| Turn 이벤트 구독 | `GET /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/events` | `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` | `200 text/event-stream` |
| Turn 취소 | `POST /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/cancel` | `POST /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancel` | `200` |
| 추천 프로파일 조회 | 사용하지 않음 | `GET /v1/recipients/{recipient_id}/recommendation-profile` | `200` 또는 `404` |

호스트와 기본 경로는 다음으로 고정한다.

| 구간 | Base URL | 예시 |
|---|---|---|
| FE -> BE | `https://api.example.com/api/v1` | `POST /api/v1/recommendations/conversations` |
| BE -> AI Backend | `https://gift-ai.internal/v1` | `POST /v1/chat/conversations` |

AI Backend는 내부 호스트와 서비스 토큰으로 접근 범위가 구분되므로 경로에 `/internal`을 반복하지 않는다. BE는 공개 `/api/v1/recommendations` 경로를 AI Backend의 `/v1/chat` 경로로 매핑한다. Turn 관련 body와 응답 형식은 동일하다. Conversation 생성 내부 요청에만 BE가 로그인 토큰에서 확인한 `sender_id`를 추가한다.

BE는 AI 주소를 코드에 직접 쓰지 않고 `AI_BASE_URL` 환경 변수로 받는다. 운영값은 `https://gift-ai.internal`, 로컬값은 예를 들어 `http://127.0.0.1:8780`으로 둔다.

## 4. 공통 규칙

### 인증

FE 요청:

```http
Authorization: Bearer <loginAccessToken>
```

FE는 발신자 ID를 보내지 않는다. BE가 로그인 토큰의 사용자 식별 클레임으로 `sender_id`를 결정한다.

BE는 로그인 토큰과 수신자 접근 권한을 확인한 뒤 AI Backend에 서비스 토큰을 보낸다.

```http
Authorization: Bearer <serviceToken>
```

- AI Backend는 서비스 토큰만 검증한다.
- 발신자 ID는 Conversation 생성 내부 body의 `sender_id`로 한 번 전달하고 AI DB에 저장한다.
- 모든 채팅 API 응답에는 `Cache-Control: no-store`를 사용한다. SSE 응답은 `no-store, no-transform`을 사용한다.

### 소유권과 노출 제한

BE는 Conversation 생성 성공 후 `{conversation_id, sender_id, recipient_id, expires_at}`만 소유권 매핑으로 저장한다. 대화 내용과 이벤트는 저장하지 않는다. 조회, Turn 생성, SSE 연결, 취소 요청마다 로그인 사용자와 이 매핑을 비교한다. 새 Turn이 `202 Accepted`로 접수되면 `expires_at`을 접수 시점에서 24시간 뒤로 갱신한다. 중복 요청에 대한 `200 OK`는 만료 시간을 연장하지 않는다.

AI Backend는 서비스 간 인증과 리소스 존재 여부만 확인한다. 공개 API에서 접근할 수 없거나 존재하지 않는 리소스는 모두 `404`로 응답해 다른 사용자의 리소스 존재 여부를 드러내지 않는다.

### 식별자와 중복 요청

- JSON 필드, path 변수와 query parameter는 소문자 snake_case를 사용한다.
- `error.code`는 대문자 snake_case를 사용한다.
- `conversation_id`와 `turn_id`는 UUID v4다.
- `sender_id`와 `recipient_id`는 비어 있지 않은 최대 80자의 내부 사용자 ID다.
- 두 값은 리소스 ID이자 재시도 중복 방지 키다.
- 같은 ID와 같은 내용이면 기존 결과를 반환한다.
- 같은 ID에 다른 내용이 오면 `409`를 반환한다.
- `created_at`, `expires_at`, `profiled_at`은 UTC RFC 3339 문자열로 전달한다.

## 5. 데이터 형식

```ts
type TurnStatus = "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";

type ProductCard = {
  product_id: string;
  name: string;
  price: number; // 0 이상 정수
  currency: "KRW";
  image_url: string | null;
  detail_url: string;
  reason: string;
};

type TextBlock = { type: "text"; text: string };
type CardsBlock = { type: "cards"; products: ProductCard[] };

type Turn = {
  turn_id: string;
  status: TurnStatus;
  message: string;
  progress_message: string | null;
  blocks: Array<TextBlock | CardsBlock>;
  last_event_id: number; // 0 이상 정수
  error: null | {
    code: "GENERATION_FAILED";
    message: string;
  };
  created_at: string;
};

type Conversation = {
  conversation_id: string;
  recipient_id: string;
  created_at: string;
  turns: Turn[];
  expires_at: string;
};
```

## 6. Conversation

### 생성

```http
POST /v1/chat/conversations
Authorization: Bearer <serviceToken>
Content-Type: application/json

{
  "conversation_id": "08f77ad6-ad89-4e83-a307-7f00872f6acd",
  "sender_id": "user-17",
  "recipient_id": "user-42"
}
```

`sender_id`는 로그인 토큰에서 얻으며 FE 값으로 받지 않는다. AI Backend는 내부 콘솔 조회와 감사에 사용할 수 있도록 Conversation 메타데이터에 저장하지만 공개 응답에는 포함하지 않는다.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Cache-Control: no-store

{
  "conversation_id": "08f77ad6-ad89-4e83-a307-7f00872f6acd",
  "recipient_id": "user-42",
  "created_at": "2026-09-01T01:00:00.000Z",
  "turns": [],
  "expires_at": "2026-09-02T01:00:00.000Z"
}
```

- 처음 생성하면 `201 Created`를 반환한다.
- 같은 ID를 같은 발신자와 수신자가 재요청하면 기존 Conversation과 함께 `200 OK`를 반환한다.
- 같은 발신자가 같은 ID에 다른 수신자를 보내면 `409 Conflict`를 반환한다.
- 같은 ID가 다른 발신자의 Conversation이면 존재를 숨기기 위해 `404 Not Found`를 반환한다.

### 조회

```http
GET /v1/chat/conversations/08f77ad6-ad89-4e83-a307-7f00872f6acd
Authorization: Bearer <serviceToken>
```

현재 `progress_message`, 지금까지 누적된 `blocks`, `last_event_id`를 포함한 전체 Conversation을 반환한다. `turns`와 `blocks`는 생성 순서로 정렬한다. 모달을 다시 열거나 SSE 연결을 복구할 때 이 응답으로 FE 상태를 교체한다.

## 7. Turn

### 생성

```http
POST /v1/chat/conversations/08f77ad6-ad89-4e83-a307-7f00872f6acd/turns
Authorization: Bearer <serviceToken>
Content-Type: application/json

{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "message": "후배 졸업선물 8만원 이하로 추천해줘"
}
```

`message`는 공백만으로 구성할 수 없으며 최대 2,000자다. 처음 접수한 Turn은 `202 Accepted`로 반환한다.

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "PROCESSING",
  "message": "후배 졸업선물 8만원 이하로 추천해줘",
  "progress_message": null,
  "blocks": [],
  "last_event_id": 0,
  "error": null,
  "created_at": "2026-09-01T01:00:01.000Z"
}
```

같은 `turn_id`와 같은 질문을 재요청하면 처리 상태와 관계없이 저장된 Turn과 함께 `200 OK`를 반환한다.
같은 `turn_id`가 다른 Conversation에 속하거나 다른 질문을 담으면 `409 Conflict`를 반환한다.

### 취소

```http
POST /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancel
Authorization: Bearer <serviceToken>
```

- 요청 본문은 없다.
- `200 OK`와 최종 Turn을 반환한다.
- 취소와 완료가 겹치면 먼저 저장된 최종 상태가 이긴다.
- Turn이 아직 `PROCESSING`이면 `CANCELLED`로 바꾸고 `turn.cancelled`를 저장한다.
- 이미 terminal 상태면 새 이벤트를 만들지 않고 기존 최종 Turn을 반환한다.

## 8. SSE

### 연결

```http
GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events?after_event_id=0
Authorization: Bearer <serviceToken>
Accept: text/event-stream
```

FE는 공개 BE 엔드포인트에 로그인 Bearer 헤더를 보내야 하므로 `EventSource` 대신 `fetch`와 `ReadableStream`을 사용한다. BE는 내부 엔드포인트에 서비스 Bearer 헤더를 붙여 스트리밍 HTTP 클라이언트로 연결한다.

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

이 엔드포인트는 완료 여부를 반복 조회하는 API가 아니다. Turn 생성의 `202 Accepted`를 받은 뒤 한 번 연결해 진행 상황과 답변을 순서대로 받는 장기 연결이다. AI Backend는 저장된 이벤트 중 `id > after_event_id`인 이벤트를 먼저 재생하고 새 이벤트를 이어서 전송한다. terminal 이벤트를 전송하면 연결을 닫는다.

- `after_event_id` 기본값은 `0`이다.
- `0`이면 처음부터 수신한다.
- 재연결할 때 FE가 마지막으로 반영한 이벤트 ID를 넣는다.
- 현재 `last_event_id`보다 큰 값을 보내면 `409`다. Conversation을 다시 조회한 뒤 연결해야 한다.

### 이벤트

| event | data | 의미 |
|---|---|---|
| `progress` | `turn_id`, `message` | 작업 중 안내 문장 전체 |
| `answer.delta` | `turn_id`, `delta` | 텍스트 조각 |
| `cards` | `turn_id`, `products` | 카드 1개에서 3개를 한 번에 전달 |
| `turn.completed` | 최종 `Turn` | 정상 완료 |
| `turn.cancelled` | 최종 `Turn` | 사용자 취소 |
| `turn.failed` | 최종 `Turn` | 처리 실패 |

정상 완료 순서:

```text
카드 있음: progress* -> answer.delta+ -> cards -> answer.delta* -> turn.completed
카드 없음: progress* -> answer.delta+ -> turn.completed
```

- `progress` 문구는 고정 코드 없이 AI Backend가 만든 표시용 문장이다.
- 첫 `answer.delta`부터 진행 문구를 숨긴다.
- `cards`는 없어도 된다.
- `cards`가 답변의 마지막 이벤트일 필요는 없다.
- `answer.delta` 수신 시 마지막 Block이 TextBlock이면 이어 붙이고, Block이 없거나 마지막 Block이 CardsBlock이면 새 TextBlock을 뒤에 추가한다.
- `cards` 수신 시 CardsBlock을 배열 뒤에 한 번 추가한다. 따라서 카드 뒤의 첫 `answer.delta`는 새 TextBlock을 만든다.
- 취소나 생성 실패는 처리 중 어느 시점에도 발생할 수 있다.
- `turn.cancelled`와 `turn.failed`의 최종 Turn에는 실패 전까지 저장된 Block이 남을 수 있다.
- terminal 이벤트는 `turn.completed`, `turn.cancelled`, `turn.failed` 중 하나만 저장한다.

예시:

```text
id: 1
event: progress
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","message":"조건에 맞는 상품을 찾고 있어요."}

id: 2
event: answer.delta
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","delta":"후배가 좋아할 만한 선물을 골랐어요."}

id: 3
event: cards
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","products":[{"product_id":"product-101","name":"데일리 텀블러","price":72000,"currency":"KRW","image_url":"https://cdn.example.com/products/101.jpg","detail_url":"https://example.com/products/101","reason":"새로운 일상에서 매일 쓸 수 있어요."}]}

id: 4
event: turn.completed
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","progress_message":null,"blocks":[{"type":"text","text":"후배가 좋아할 만한 선물을 골랐어요."},{"type":"cards","products":[{"product_id":"product-101","name":"데일리 텀블러","price":72000,"currency":"KRW","image_url":"https://cdn.example.com/products/101.jpg","detail_url":"https://example.com/products/101","reason":"새로운 일상에서 매일 쓸 수 있어요."}]}],"last_event_id":4,"error":null,"created_at":"2026-09-01T01:00:01.000Z"}
```

### 저장과 복구

- AI Backend는 이벤트를 먼저 저장하고 전송한다.
- 이벤트 ID는 Turn마다 1부터 증가한다.
- `Turn.last_event_id`는 해당 Turn에 마지막으로 저장된 이벤트 ID다. terminal 이벤트의 `id`와 그 data의 `last_event_id`는 같다.
- FE는 처리한 가장 큰 ID를 기억하고 중복 ID를 무시한다.
- 연결이 끊기거나 ID가 건너뛰면 FE는 Conversation을 조회해 화면 상태를 교체한다.
- `after_event_id=<last_event_id>`로 다시 연결해 이후 이벤트를 받는다.
- 재연결은 지수 백오프를 사용하며 반복 실패 시 재연결 버튼을 표시한다.
- 스트림 청크 하나가 SSE 이벤트 하나라고 가정하지 않는다. 빈 줄을 만날 때까지 버퍼링한다.
- `: keep-alive`처럼 콜론으로 시작하는 SSE 주석은 연결 유지용이며 FE 상태에 반영하지 않는다.

### BE 중계

- 응답 버퍼링과 압축을 끈다. AI가 이벤트를 보내면 일정량이 모일 때까지 기다리지 않고 FE가 바로 받아야 한다.
- AI Backend가 보낸 SSE 이벤트와 주석을 파싱하거나 변환하지 않고 받은 바이트를 즉시 FE에 flush한다.
- 일반 API보다 긴 스트림 제한 시간을 적용한다.
- FE 연결이 끊기면 AI Backend와의 SSE 구독 연결도 닫는다. 이때 답변 생성 작업은 계속되며, 생성 취소는 취소 API를 호출한 경우에만 수행한다.
- AI 연결이 terminal 없이 끊기면 FE 연결도 종료한다. FE는 Conversation을 조회해 저장 상태로 화면을 교체한 뒤 `after_event_id`로 다시 연결한다.
- 스트림이 시작되기 전의 인증과 입력 오류는 HTTP 상태로 응답한다. 스트림이 시작된 뒤에는 HTTP 상태를 변경할 수 없으므로 생성 실패를 `turn.failed` 이벤트로 전달한다.

## 9. 채팅 API 오류

```json
{
  "error": {
    "message": "요청을 처리할 수 없습니다."
  }
}
```

| 상태 | 의미 | 처리 |
|---|---|---|
| `400` | 형식 또는 입력값 오류 | 입력 확인 안내 |
| `401` | 공개 API 로그인 실패 | 재로그인 |
| `404` | 없거나 접근할 수 없는 리소스 | 세션 종료 후 새 Conversation 생성 |
| `409` | ID 충돌 또는 다른 Turn 처리 중 | 현재 Conversation 재조회 |
| `429` | 요청 과다 | `Retry-After` 이후 재시도 |
| `500` | 내부 오류 | 오류 안내와 재시도 제공 |
| `503` | 일시적 장애 | `Retry-After` 이후 재시도 |

AI 내부 API의 `401`은 서비스 인증 문제다. BE는 이를 공개 API의 `503`으로 처리한다. 그대로 `401`을 전달해 사용자를 로그아웃시키지 않는다.

## 10. 처리와 데이터 원칙

- AI Backend는 Turn을 접수한 뒤 내구성 있는 작업 큐에 넣는다.
- 접수한 Turn은 서버 재시작이나 워커 오류가 있어도 최종 상태 하나로 끝나야 한다.
- 추천 카드의 이름, 가격, 이미지, 상세 URL은 상품 DB에서 조회한 값을 사용한다.
- 모델은 `product_id`와 추천 이유를 결정한다.
- 사용자 입력과 AI 텍스트는 안전하게 렌더링한다. 원문을 `innerHTML`에 넣지 않는다.
- 채팅 모달만 닫으면 FE는 SSE 연결을 닫지만 AI의 답변 생성은 계속된다. 다시 열 때 Conversation을 조회하고 `PROCESSING` Turn이면 SSE를 재연결한다.
- 로그아웃하면 FE는 열린 SSE와 진행 중인 요청을 닫고 로컬 Conversation 식별자를 지운다. 이후 요청은 BE가 새 로그인 토큰 없이는 거부한다.
- AI Backend는 내부 조회를 위해 `sender_id`, `recipient_id`, Conversation, Turn, 이벤트 순서와 시각을 저장한다. 로그인 토큰과 서비스 토큰은 저장하지 않는다.
- 현재 24시간 보관 정책에서는 내부 콘솔도 보관 중인 대화만 조회할 수 있다. 장기 감사가 필요하면 채팅 원문 보관 기간을 늘리지 말고 별도 감사 로그의 항목과 보관 기간을 정한다.

## 11. 사전 추천 프로파일

비동기 Worker는 사용자 취향, 비선호 카테고리, 리뷰, 별점을 분석해 다음을 AI DB에 저장한다.

- 추천 상품 ID: 0개에서 최대 30개
- 선호 태그
- 비선호 태그
- 분석한 `source_version`

AI 챗봇은 이 정보를 우선 확인하고 필요할 때 상품 DB를 추가 검색한다. 이 내부 동작을 Turn 생성 요청에 노출하지 않는다.

목록형 추천이 필요할 때만 BE가 다음 내부 API를 호출한다.

```http
GET /v1/recipients/{recipient_id}/recommendation-profile
Authorization: Bearer <serviceToken>
```

```json
{
  "recipient_id": "user-42",
  "status": "READY",
  "source_version": 17,
  "product_ids": ["product-101", "product-205"],
  "preferred_tags": ["실용적인", "가죽"],
  "disliked_tags": ["단 향", "향수"],
  "profiled_at": "2026-09-01T00:50:00Z"
}
```

`status`는 `READY` 또는 `NOT_READY`다. `READY`이면 `source_version`과 `profiled_at`이 존재한다. `product_ids`가 빈 배열이어도 `READY`일 수 있다. 개수는 배열 길이로 판단하며 별도 `count` 필드는 두지 않는다.

아직 분석한 적이 없으면 다음과 같이 반환한다.

```json
{
  "recipient_id": "user-42",
  "status": "NOT_READY",
  "source_version": null,
  "product_ids": [],
  "preferred_tags": [],
  "disliked_tags": [],
  "profiled_at": null
}
```

`NOT_READY`이면 `source_version`과 `profiled_at`은 `null`이고 세 배열은 비어 있다.

BE가 수신자 접근 권한을 먼저 확인한다. AI DB에 수신자가 없으면 내부 API는 `404`다.

### 변경 감지와 Worker 처리

사용자 취향, 비선호 카테고리, 리뷰 또는 별점이 변경되면 BE는 원본 저장과 같은 트랜잭션에서 사용자별 `source_version`을 1 증가시키고 Outbox 이벤트를 기록한다. 이벤트에는 취향과 리뷰 원문을 넣지 않는다.

```json
{
  "event_id": "95fa1708-8bb5-49ad-8b5d-477036de73d0",
  "event_type": "PROFILE_SOURCE_CHANGED",
  "recipient_id": "user-42",
  "source_version": 17,
  "occurred_at": "2026-08-31T04:00:00.000Z"
}
```

- `event_id`는 중복 처리 방지용 UUID다.
- Outbox 조회용 내부 컬럼은 `event_sequence`, `processed_at`으로 둔다.
- Worker는 기본 5분마다 미처리 이벤트를 `event_sequence` 순서로 읽는다. 주기는 운영 설정으로 변경할 수 있다.
- 같은 사용자의 이벤트가 여러 개면 가장 큰 `source_version`만 분석한다.
- 사용자 DB의 취향, 비선호 카테고리, 리뷰와 별점을 같은 읽기 스냅샷으로 가져온다.
- 추천 상품은 30개를 목표로 하되 적합한 상품만 저장하며 결과는 0개에서 30개다.
- 결과를 저장한 뒤 분석 버전 이하의 이벤트를 처리 완료로 표시한다.
- 분석 또는 저장에 실패하면 이벤트를 삭제하지 않고 다음 실행에서 재시도한다.
- 과거 버전의 늦은 결과가 최신 결과를 덮어쓰지 못하도록 `source_version` 조건부 갱신을 사용한다.

## 12. 운영 상태 확인

이 엔드포인트는 FE나 BE의 채팅 로직에서 호출하지 않는다. 배포 환경의 상태 확인용이다.

| 엔드포인트 | 성공 응답 | 실패 |
|---|---|---|
| `GET /health/live` | `200 {"status":"UP"}` | 프로세스 응답 불가 |
| `GET /health/ready` | `200 {"status":"READY"}` | AI DB 등 필수 의존성을 쓸 수 없으면 `503` |
