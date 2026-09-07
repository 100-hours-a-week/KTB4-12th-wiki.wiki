# AI 백엔드 채팅 API 명세서

> **문서 버전**: `v1.2.0`  
> **최종 수정일**: 2026-09-07  
> **담당자**: Dylan (AI Engineering)  
> **범위**: AI 백엔드(`FastAPI`) 대화 세션 관리, 질문 접수, 저장형 SSE 스트리밍, 작업 취소 API

---

## 1. 공통 규격

### 1.1 통신 및 인증
* **프로토콜**: HTTP/1.1 or HTTP/2
* **인증 방식**: 사내 서비스 토큰 인증 (Bearer Token)
* **인증 헤더**: `Authorization: Bearer <service_token>`
* **데이터 포맷**: `application/json` (요청/응답 바디), `text/event-stream` (SSE 스트림)
* **문자 인코딩**: `UTF-8`

### 1.2 공통 데이터 모델 (TypeScript Definition)

```typescript
/** 대화 세션 전체 모델 */
export interface Conversation {
  conversation_id: string; // UUID v4
  turns: Turn[];           // 해당 대화에 속한 전체 턴 목록 (시간순 오름차순)
}

/** 질문-답변 턴(Turn) 모델 */
export interface Turn {
  turn_id: string;                                                // UUID v4
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";  // 턴 진행 상태
  message: string;                                                // 사용자 질문 원문 (1~200자)
  progress_message?: string;                                      // 처리 중 안내 문구 (PROCESSING 시에만 노출)
  blocks: Block[];                                                // AI 답변 블록 배열
  last_event_id: number;                                          // 마지막 발행된 SSE 이벤트 번호
  error?: {                                                       // FAILED 상태일 때 필수
    message: string;
  };
}

/** 블록 유니온 타입 */
export type Block = TextBlock | CardsBlock;

/** 텍스트 답변 블록 */
export interface TextBlock {
  type: "text";
  text: string;
}

/** 상품 추천 카드 블록 */
export interface CardsBlock {
  type: "cards";
  products: ProductReference[]; // 최소 1개 ~ 최대 3개 (중복 product_id 불가)
}

/** 추천 상품 참조 규격 */
export interface ProductReference {
  product_id: number; // 메인 백엔드 상품 ID (1..9007199254740991)
  reason: string;     // AI 추천 사유 (1~200자)
}

/** 표준 에러 응답 규격 */
export interface ErrorResponse {
  error: {
    message: string;
  };
}
```

### 1.3 제약 조건 및 불변식
1. **식별자 형식**: `conversation_id`, `turn_id`는 36자리 소문자 UUID v4 규격을 따릅니다.
2. **멱등성(Idempotency)**: 모든 턴 생성 및 취소는 `PUT` 메서드를 사용하여 네트워크 재시도 시에도 중복 작업 생성이 발생하지 않습니다.
3. **카드 블록 제약**: 한 턴 내 `CardsBlock`은 최대 1개이며, 내부에 1~3개의 `product_id`를 가집니다. 동일 카드 블록 내 중복 `product_id`는 허용되지 않습니다.
4. **저장형 SSE 원자성**: 모든 SSE 이벤트는 AI 내부 DB(`ai_chat.turn_events`)에 커밋된 후 스트림으로 전송됩니다.
5. **동시 턴 제한**: 단일 대화(`conversation_id`) 내에서 이전 턴이 `PROCESSING` 상태인 동안에는 새로운 턴을 생성할 수 없습니다 (`409 Conflict`).

---

## 2. 엔드포인트 상세 명세

### 2.1 대화 세션 생성 및 복구 (Conversation)

대화 세션을 신규 생성하거나, 기존 세션의 상태 및 전체 턴 이력을 복구합니다.

* **Method**: `PUT`
* **Path**: `/v1/chat/conversations/{conversation_id}`
* **Headers**:
  * `Authorization: Bearer <service_token>`
  * `Content-Type: application/json`

#### Path Parameters
| 파라미터 | 타입 | 제약조건 | 설명 |
|:---|:---:|:---:|:---|
| `conversation_id` | `string` | UUID v4 | 대화 세션 고유 식별자 |

#### Request Body
```json
{
  "sender_id": 7,
  "recipient_id": 42
}
```
| 필드명 | 타입 | 제약조건 | 설명 |
|:---|:---:|:---:|:---|
| `sender_id` | `integer (int64)` | 필수, 양의 정수 | 발신자(로그인 사용자) 고유 ID |
| `recipient_id` | `integer (int64)` | 필수, 양의 정수 | 수신자(선물 대상자) 고유 ID |

#### Responses
* **`201 Created`**: 신규 대화 세션 생성 성공
  ```json
  {
    "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
    "turns": []
  }
  ```
* **`200 OK`**: 기존 대화 세션 복구 성공 (동일 UUID 재요청 시 전체 턴 목록 반환)
  ```json
  {
    "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
    "turns": [
      {
        "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
        "status": "COMPLETED",
        "message": "30대 동료 집들이 선물 5만원대로 추천해줘",
        "blocks": [
          { "type": "text", "text": "실용적인 테이블웨어와 무드등을 추천합니다." },
          { "type": "cards", "products": [{ "product_id": 1001, "reason": "예산 부합 및 실용성" }] }
        ],
        "last_event_id": 4
      }
    ]
  }
  ```
* **`400 Bad Request`**: UUID 형식 오류 또는 본문 필드 누락
* **`409 Conflict`**: 이미 존재하는 `conversation_id`에 다른 `sender_id` 또는 `recipient_id`가 지정된 경우

---

### 2.2 질문 접수 및 턴 생성 (Turn Submission)

사용자 질의를 접수하고, 턴 상태(`PROCESSING`) 및 작업(`turn_jobs`)을 등록합니다.

* **Method**: `PUT`
* **Path**: `/v1/chat/conversations/{conversation_id}/turns/{turn_id}`
* **Headers**:
  * `Authorization: Bearer <service_token>`
  * `Content-Type: application/json`

#### Path Parameters
| 파라미터 | 타입 | 제약조건 | 설명 |
|:---|:---:|:---:|:---|
| `conversation_id` | `string` | UUID v4 | 상위 대화 세션 식별자 |
| `turn_id` | `string` | UUID v4 | 턴 고유 식별자 |

#### Request Body
```json
{
  "message": "후배 졸업선물 8만원 이하로 추천해줘"
}
```
| 필드명 | 타입 | 제약조건 | 설명 |
|:---|:---:|:---:|:---|
| `message` | `string` | 필수, trim 후 1~200자 | 사용자 질문 원문 |

#### Responses
* **`202 Accepted`**: 작업 접수 완료 및 비동기 처리 시작 (신규 또는 처리 중인 동일 요청)
  ```json
  {
    "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "PROCESSING",
    "message": "후배 졸업선물 8만원 이하로 추천해줘",
    "progress_message": "선물을 찾고 있어요...",
    "blocks": [],
    "last_event_id": 0
  }
  ```
* **`200 OK`**: 동일 `turn_id` 재요청이며, 작업이 이미 종료(`COMPLETED` / `CANCELLED` / `FAILED`)된 경우 기존 `Turn` 반환
* **`400 Bad Request`**: 메시지 길이 제약(1~200자) 위반 또는 유효하지 않은 형식
* **`404 Not Found`**: 대상 `conversation_id` 세션이 존재하지 않음
* **`409 Conflict`**:
  * 동일 `turn_id`에 다른 `message`가 전달된 경우
  * 해당 세션 내 다른 턴이 아직 `PROCESSING` 상태인 경우

---

### 2.3 저장형 SSE 이벤트 스트림 (Stored SSE Streaming)

특정 턴의 생성 과정(진행 알림, 텍스트 스트리밍 청크, 상품 카드, 종료 스냅샷)을 실시간으로 수신합니다.

* **Method**: `GET`
* **Path**: `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/events`
* **Headers**:
  * `Authorization: Bearer <service_token>`
  * `Accept: text/event-stream`

#### Query Parameters
| 파라미터 | 타입 | 필수 여부 | 기본값 | 설명 |
|:---|:---:|:---:|:---:|:---|
| `after_event_id` | `integer` | 선택 | `0` | 클라이언트가 수신한 마지막 이벤트 ID. 해당 값보다 큰 번호부터 순차 전송 |

#### Response Headers
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
Connection: keep-alive
X-Accel-Buffering: no
```

#### SSE 이벤트 페이로드 규격

| 이벤트명 (`event`) | 데이터 페이로드 스키마 (`data`) | 설명 및 발행 규칙 |
|:---|:---|:---|
| `progress` | `{"message": string}` | 0회 이상 발행. 에이전트 단계 변경 시 안내 문구 전체 교체 |
| `answer.delta` | `{"delta": string}` | 0회 이상 발행. 생성 텍스트의 증분. 마지막 텍스트 블록에 실시간 누적 |
| `cards` | `{"products": ProductReference[]}` | 0~1회 발행. 답변 결론부의 추천 상품 배열 전달 |
| `turn.finished` | `Turn (Full Object)` | **반드시 마지막에 1회 발행**. 최종 완료된 전체 Turn 모델 전달 후 연결 종료 |

#### 스트림 페이로드 예시
```text
id: 1
event: progress
data: {"message":"선물을 찾고 있어요..."}

id: 2
event: answer.delta
data: {"delta":"사회초년생 후배에게 어울리는 "}

id: 3
event: answer.delta
data: {"delta":"실용적인 가죽 잡화를 골랐습니다."}

id: 4
event: cards
data: {"products":[{"product_id":1203,"reason":"깔끔한 마감과 실용성을 갖춘 카드지갑"}]}

id: 5
event: turn.finished
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[{"type":"text","text":"사회초년생 후배에게 어울리는 실용적인 가죽 잡화를 골랐습니다."},{"type":"cards","products":[{"product_id":1203,"reason":"깔끔한 마감과 실용성을 갖춘 카드지갑"}]}],"last_event_id":5}
```

#### 재생(Replay) 및 커서 동작 규칙
* `after_event_id`가 현재 턴의 `last_event_id`보다 크면 `409 Conflict`를 반환합니다.
* 이미 종료된 턴에 대해 `after_event_id=0`으로 요청 시, 저장된 1번 이벤트부터 마지막 이벤트까지 즉시 재생한 후 정상 종료합니다.
* Keep-alive 핑은 SSE 코멘트(`: keep-alive\n\n`)로 전송하며 이벤트 ID를 소비하지 않습니다.

---

### 2.4 질문 생성 취소 (Cancellation)

진행 중인 AI 추론 및 검색 도구 작업을 중단하고 턴을 `CANCELLED` 상태로 전환합니다.

* **Method**: `PUT`
* **Path**: `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation`
* **Headers**:
  * `Authorization: Bearer <service_token>`

#### Path Parameters
| 파라미터 | 타입 | 제약조건 | 설명 |
|:---|:---:|:---:|:---|
| `conversation_id` | `string` | UUID v4 | 상위 대화 세션 식별자 |
| `turn_id` | `string` | UUID v4 | 취소할 턴 식별자 |

#### Request Body
* 없음 (`None`)

#### Responses
* **`200 OK`**: 취소 완료 또는 이미 종료된 턴의 상태 반환
  ```json
  {
    "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "CANCELLED",
    "message": "후배 졸업선물 8만원 이하로 추천해줘",
    "blocks": [
      { "type": "text", "text": "사회초년생 후배에게 어울리는 " }
    ],
    "last_event_id": 2
  }
  ```
* **`404 Not Found`**: 대상 세션 또는 턴이 존재하지 않음

#### 취소 처리 규칙
1. `PROCESSING` 상태인 턴에 취소 요청이 도착하면 워커의 Fencing Lease가 즉시 만료 처리되어 추론이 중단됩니다.
2. 취소 확정 시점까지 DB에 이미 저장된 부분 텍스트 블록(`blocks`)은 보존됩니다.
3. 취소 이후 모델이나 도구로부터 지연 도착한 결과는 DB에 저장되지 않고 폐기됩니다.
4. 이미 `COMPLETED` 또는 `FAILED`로 확정된 턴은 상태가 번복되지 않으며 기존 종료 상태를 반환합니다.

---

## 3. HTTP 에러 코드 매핑 요약

| 상태 코드 | 에러 조건 | 반환 Body 형식 |
|:---|:---|:---|
| **`400 Bad Request`** | UUID 규격 위반, 필수 본문 필드 누락, 메시지 길이(1~200자) 제약 위반 | `{"error":{"message":"..."}}` |
| **`401 Unauthorized`** | 서비스 토큰 누락 또는 유효하지 않은 토큰 | `{"error":{"message":"..."}}` |
| **`404 Not Found`** | 존재하지 않는 `conversation_id` 또는 `turn_id` | `{"error":{"message":"..."}}` |
| **`409 Conflict`** | 동일 UUID 내 사용자 불일치, 이전 턴 미종료 상태에서 새 턴 요청, 비정상 `after_event_id` 커서 | `{"error":{"message":"..."}}` |
| **`429 Too Many Requests`** | 시스템 처리 한도 초과 | `{"error":{"message":"..."}}` |
| **`500 Internal Server Error`** | AI 내부 로직 예외 또는 런타임 오류 | `{"error":{"message":"..."}}` |
| **`503 Service Unavailable`** | 모델 서빙 엔진 일시 장애 또는 DB 연결 불가 | `{"error":{"message":"..."}}` |
