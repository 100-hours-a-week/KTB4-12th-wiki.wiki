# 🔌 [선잘알(GiftAI)] 풀스택-AI 연동 API 명세서 (채팅 & 상품 Export)

> **문서 버전**: `v1.2.0 (Production Master)`  
> **최초 작성일**: 2026-09-04  
> **최종 수정일**: 2026-09-07  
> **작성자**: Dylan (AI Engineering)  
> **검토자 / 협업 대상**: 
> - **Fullstack Team**: Ava, Neo, Theo (FE & Main Backend)
> - **AI Team**: Dylan, Emet
> - **Cloud Team**: Peter

---

## 1. 개요 및 아키텍처 원칙 (Architecture Principles)

본 문서는 **프론트엔드(Client), 메인 백엔드(Spring Boot), 그리고 AI 백엔드(FastAPI)** 간의 실시간 AI 선물 추천 대화 및 상품 카탈로그 동기화를 위한 **엔터프라이즈 레벨의 공식 연동 명세서**입니다.

### 🏛️ 4대 핵심 연동 원칙

```mermaid
flowchart LR
    subgraph Client ["Frontend (Client)"]
        FE["웹 / 모바일 앱"]
    end

    subgraph Backend ["Main Backend (Spring Boot)"]
        GW["API Gateway<br/>• JWT 인증 & 인가<br/>• Rate Limit (1분 3회)"]
        BindingDB[("Binding DB<br/>• 대화 소유권 검증")]
        ProductDB[("상품 정본 DB<br/>• 최신 가격/재고")]
    end

    subgraph AI ["AI Backend (FastAPI)"]
        AIChat["AI Router & Worker<br/>• ReAct 에이전트<br/>• 저장형 SSE 스트리밍"]
        AISearch[("AI 로컬 pgvector<br/>• 0ms 벡터 검색")]
    end

    FE -->|"1. User JWT<br/>공개 API 호출"| GW
    GW -->|"소유권 확인"| BindingDB
    GW -->|"2. Service Token<br/>내부 API 중계"| AIChat
    AIChat -->|"로컬 질의"| AISearch
    AIChat -->|"3. Stored SSE 이벤트"| GW
    GW -->|"무버퍼 중계"| FE
    FE -->|"4. 최신 상품 메타데이터 조회"| ProductDB
    AIChat -.->|"5. 정기 Export 동기화"| ProductDB
```

1. **CQRS 기반의 상품 정본 / 검색 분리**:
   * 메인 백엔드는 상품의 정본(최신 가격, 실시간 재고, 판매 상태)만을 관리합니다.
   * AI는 고속 벡터 유사도 검색에만 집중하며, 채팅 추천 응답 시 **상품 ID(`product_id`)와 추천 사유(`reason`)만 반환**합니다. 최신 상품 정보 조립 및 렌더링 책임은 프론트엔드가 백엔드 상품 API를 호출하여 수행합니다.
2. **클라이언트 주도 멱등성 (FE-Driven Idempotency)**:
   * 모든 대화(`conversation_id`)와 질문(`turn_id`)의 식별자는 프론트엔드가 **UUID v4**로 직접 생성하여 전달합니다.
   * 네트워크 지연이나 재시도가 발생하더라도 동일한 UUID를 사용하므로 중복 결제, 중복 작업 생성이 원천 차단됩니다.
3. **커서 기반 저장형 SSE (Cursor-based Stored SSE)**:
   * AI 서버는 생성된 모든 SSE 이벤트를 `turn_events` DB에 원자적으로 저장한 후 클라이언트로 스트리밍합니다.
   * 네트워크가 단절되더라도 클라이언트는 마지막으로 수신한 `after_event_id`를 전달하여 **100% 무손실로 스트림을 복구**할 수 있습니다.
4. **보안 및 인증 경계의 엄격한 분리**:
   * 클라이언트는 오직 메인 백엔드의 공개 API만 호출하며, 사용자 로그인 토큰(`User Access Token`)은 AI 서버로 절대 직접 전달되지 않습니다.
   * 메인 백엔드와 AI 서버 간의 내부 통신은 사내 전용 **서비스 토큰(`Authorization: Bearer <service_token>`)**으로 상호 인증합니다.

---

## 2. 공통 식별자 및 데이터 모델 규격

### 2.1 주요 식별자 제약

모든 식별자는 프론트엔드 JavaScript/TypeScript의 부동소수점 한계(`Number.MAX_SAFE_INTEGER`)를 고려하여 설계되었습니다.

| 파라미터명 | 타입 | 생성 주체 | 유효성 검증 규칙 |
|:---|:---|:---:|:---|
| `conversation_id` | `UUID v4` | Frontend | 36자리 소문자 UUID. 대화방 생성 및 복구 재시도 시 동일 값 사용 |
| `turn_id` | `UUID v4` | Frontend | 36자리 소문자 UUID. 한 번의 질문 및 재시도 시 동일 값 사용 |
| `sender_id` | `Integer (int64)` | Backend | 로그인 사용자 고유 ID (`1..9007199254740991`). Backend가 JWT에서 추출 |
| `recipient_id` | `Integer (int64)` | Frontend | 선물을 받을 대상 사용자 ID. Backend가 유효성 검증 |
| `product_id` | `Integer (int64)` | Backend | 카카오 선물하기 연동 상품 고유 ID |
| `message` | `String` | Frontend | 사용자 입력 질의. Trim 처리 후 **1자 이상 200자 이하** |
| `after_event_id` | `Integer (int32)` | Frontend | 마지막 수신한 SSE 이벤트 번호 (기본값: `0`) |

### 2.2 TypeScript 공통 모델 명세

```typescript
/** 대화 세션 전체 모델 */
export interface Conversation {
  conversation_id: string; // UUID v4
  turns: Turn[];           // 해당 대화에 속한 전체 턴 목록 (시간순)
}

/** 질문-답변 턴(Turn) 모델 */
export interface Turn {
  turn_id: string;                                                // UUID v4
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";  // 턴 진행 상태
  message: string;                                                // 사용자 질문 원문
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

/** 상품 참조 식별자 및 추천 사유 */
export interface ProductReference {
  product_id: number; // 메인 백엔드 상품 정본 ID
  reason: string;     // AI가 작성한 맞춤 추천 사유 (1~200자)
}
```

### 2.3 공통 에러 응답 규격

모든 4xx, 5xx 오류 응답은 다음 표준 포맷을 따릅니다:

```json
{
  "error": {
    "message": "요청을 처리할 수 없습니다."
  }
}
```

---

## 3. 엔드포인트 종합 명세 (Endpoint Specifications)

### 3.1 [FE ➔ Main BE] 대화방 생성 및 복구 (Conversation)

새로운 대화 세션을 시작하거나, 브라우저 새로고침 시 기존 대화 상태를 복구합니다.

* **Method**: `PUT`
* **Path**: `/api/v1/recommendations/conversations/{conversation_id}`
* **Headers**:
  * `Authorization: Bearer <user_access_token>`
  * `Content-Type: application/json`

#### Request Body
```json
{
  "recipient_id": 42
}
```

#### Response Body
* **`201 Created`** (새 대화방 생성 성공):
  ```json
  {
    "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
    "turns": []
  }
  ```
* **`200 OK`** (동일 UUID 재요청 또는 새로고침 시 기존 대화 복구):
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
          { "type": "cards", "products": [{ "product_id": 1001, "reason": "감성적인 디자인과 예산에 부합" }] }
        ],
        "last_event_id": 4
      }
    ]
  }
  ```
* **`409 Conflict`**: 이미 존재하는 `conversation_id`에 다른 `sender_id` 또는 `recipient_id`가 매핑되어 있는 경우

---

### 3.2 [FE ➔ Main BE] 질문 접수 (Turn Submission)

사용자의 질의를 접수하고 비동기 AI 에이전트 작업을 큐에 등록합니다.

* **Method**: `PUT`
* **Path**: `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}`
* **Headers**:
  * `Authorization: Bearer <user_access_token>`
  * `Content-Type: application/json`

#### Request Body
```json
{
  "message": "후배 졸업선물 8만원 이하로 추천해줘"
}
```

#### Response Body
* **`202 Accepted`** (작업 접수 성공 및 처리 중):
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
* **`200 OK`** (동일 `turn_id` 재요청 시 이미 완료된 결과 반환): 기존 `Turn` 반환
* **`409 Conflict`**: 동일한 `turn_id`에 다른 질문 내용이 전달되었거나, 해당 대화방에 아직 처리 중인 턴이 존재하는 경우

---

### 3.3 [FE ➔ Main BE] 저장형 SSE 스트리밍 (Stream Events)

AI의 응답 진행 과정, 생성된 텍스트 청크, 상품 추천 카드를 실시간으로 수신합니다.

* **Method**: `GET`
* **Path**: `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/events`
* **Query Parameters**:
  * `after_event_id` (선택, 기본값: `0`): 클라이언트가 마지막으로 수신한 이벤트 ID
* **Headers**:
  * `Authorization: Bearer <user_access_token>`
  * `Accept: text/event-stream`

#### SSE 응답 헤더 규격 (Backend ➔ FE)
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
Connection: keep-alive
X-Accel-Buffering: no
```

#### SSE 이벤트 페이로드 스트림 예시
```text
id: 1
event: progress
data: {"message":"선물을 찾고 있어요..."}

id: 2
event: answer.delta
data: {"delta":"사회초년생 후배의 새로운 출발을 응원하는 "}

id: 3
event: answer.delta
data: {"delta":"실용적인 선물을 골라보았습니다."}

id: 4
event: cards
data: {"products":[{"product_id":1203,"reason":"깔끔한 디자인의 고급 가죽 카드지갑"}]}

id: 5
event: turn.finished
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[{"type":"text","text":"사회초년생 후배의 새로운 출발을 응원하는 실용적인 선물을 골라보았습니다."},{"type":"cards","products":[{"product_id":1203,"reason":"깔끔한 디자인의 고급 가죽 카드지갑"}]}],"last_event_id":5}
```

---

### 3.4 [FE ➔ Main BE] 질문 취소 (Cancellation)

사용자가 '생성 중단' 버튼을 눌렀을 때 비동기 AI 추론을 중단합니다.

* **Method**: `PUT`
* **Path**: `/api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/cancellation`
* **Headers**:
  * `Authorization: Bearer <user_access_token>`

#### Response Body (`200 OK`)
```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "후배 졸업선물 8만원 이하로 추천해줘",
  "blocks": [
    { "type": "text", "text": "사회초년생 후배의 " }
  ],
  "last_event_id": 2
}
```

---

### 3.5 [Main BE ➔ AI Backend] 내부 통신 API (Internal Relay)

메인 백엔드가 클라이언트의 요청을 검증(소유권 및 JWT)한 후 AI 서버로 위임하는 내부 엔드포인트입니다.

| 메인 백엔드 공개 API | 내부 AI 서버 엔드포인트 | 내부 요청 페이로드 추가 규칙 |
|:---|:---|:---|
| `PUT .../conversations/{conversation_id}` | `PUT /v1/chat/conversations/{conversation_id}` | Backend가 검증한 발신자 ID를 추가: `{"sender_id": 7, "recipient_id": 42}` |
| `PUT .../turns/{turn_id}` | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` | 원문 메시지 그대로 전달: `{"message": "..."}` |
| `GET .../events` | `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` | `after_event_id` 쿼리 파라미터 그대로 중계 |
| `PUT .../cancellation` | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` | Body 없이 호출 |

* **인증**: 모든 내부 통신 헤더에 `Authorization: Bearer <service_token>`을 필수로 포함합니다.

---

### 3.6 [AI Backend ➔ Main BE] 상품 카탈로그 전체 Export API

AI 서버의 `M4 Index Worker`가 정기적으로 백엔드 상품 정본 데이터를 폴링하여 자체 로컬 벡터 검색 DB(`ai_search`)를 갱신할 때 사용합니다.

* **호출 주체**: `AI Backend (Index Worker)`
* **제공 주체**: `Main Backend (Spring Boot)`
* **Method**: `GET`
* **Path**: `/internal/v1/ai/products/export`
* **Headers**:
  * `Authorization: Bearer <service_token>`
  * `Accept: application/json`

#### Response Body (`200 OK`)
```json
{
  "generated_at": "2026-09-07T09:00:00Z",
  "products": [
    {
      "product_id": 1203,
      "name": "고급 사피아노 가죽 카드지갑",
      "brand": "매트블랙",
      "description": "스크래치에 강한 최고급 천연 소가죽 카드지갑",
      "category_id": 14,
      "category_name": "패션잡화",
      "price": 68000,
      "available": true,
      "updated_at": "2026-09-07T08:30:00Z"
    },
    {
      "product_id": 1204,
      "name": "프리미엄 룸 스프레이 100ml",
      "brand": "헤르바",
      "description": "편백나무 피톤치드 탈취제",
      "category_id": 12,
      "category_name": "리빙/인테리어",
      "price": 32000,
      "available": false,
      "updated_at": "2026-09-06T15:10:00Z"
    }
  ]
}
```

#### Export 계약 규칙
1. **시점 일관성 (Snapshot Consistency)**: 백엔드는 단일 Read-only 트랜잭션에서 조회하여 일관된 스냅샷을 생성합니다.
2. **삭제 및 재고 처리**: 소프트 딜리트(`deleted_at IS NOT NULL`)된 행은 제외하며, 재고가 0인 상품은 목록에 포함하되 `available: false`로 반환합니다.
3. **정렬**: `product_id` 오름차순으로 정렬하여 반환합니다.

---

## 4. 저장형 SSE 이벤트 처리 및 복구 알고리즘 (FE 가이드)

### 4.1 이벤트 처리 매트릭스

| 이벤트명 (`event`) | 페이로드 스키마 (`data`) | 프론트엔드 UI 상태 반영 규칙 |
|:---|:---|:---|
| `progress` | `{"message": string}` | 하단 안내 문구를 전달받은 문장으로 즉시 교체 |
| `answer.delta` | `{"delta": string}` | 마지막 텍스트 블록의 끝에 글자를 실시간 추가 (스트리밍 타이핑 효과) |
| `cards` | `{"products": ProductReference[]}` | 추천 상품 카드 뷰 컴포넌트를 UI에 추가 렌더링 |
| `turn.finished` | `Turn (Full Object)` | 현재 Turn을 최종 객체로 완전 교체하고 SSE 연결 정상 종료 |

### 4.2 네트워크 단절 시 자동 복구 순서도

```mermaid
flowchart TD
    Disconnect["네트워크 단절 감지 (SSE Error / Closed)"] --> CheckLastID{"마지막 반영된<br/>event_id 존재 여부"}
    
    CheckLastID -->|"있음 (정상 수신 중 단절)"| ReconnectSSE["GET /events?after_event_id={last_event_id}<br/>재연결 시도"]
    ReconnectSSE -->|"성공"| StreamResume["끊긴 이후 이벤트부터 연속 수신"]
    
    CheckLastID -->|"없음 또는 파싱 에러 발생"| FetchConv["PUT /conversations/{conversation_id}<br/>대화 상태 전체 복구 호출"]
    FetchConv --> CheckTurnStatus{"해당 Turn 상태 확인"}
    
    CheckTurnStatus -->|"COMPLETED / CANCELLED"| RenderFinal["최종 상태 렌더링 후 스트림 종료"]
    CheckTurnStatus -->|"PROCESSING"| ConnectRecovered["복구된 last_event_id로 SSE 재연결"]
```

---

## 5. 백엔드 데이터베이스 스키마 요구사항

메인 백엔드는 AI의 대화 내역이나 SSE 이벤트를 저장하지 않습니다. 오직 사용자 인증과 소유권 확인을 위한 **바인딩(Binding) 테이블 1개**만 유지합니다.

```sql
-- 대화방 소유권 검증용 바인딩 테이블 DDL
CREATE TABLE ai_chat_conversation_bindings (
    conversation_id UUID PRIMARY KEY,
    sender_id       BIGINT NOT NULL,
    recipient_id    BIGINT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_binding_sender FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT fk_binding_recipient FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE RESTRICT
);

-- 인덱스: conversation_id PK를 통해 O(1) 단일 조회 수행
```

---

## 6. 팀별 구현 체크리스트 (Implementation Checklist)

### Frontend Team (Ava, Neo, Theo)
- [ ] 대화 및 질문 시작 시 `crypto.randomUUID()`를 사용하여 `conversation_id`, `turn_id` 생성 및 상태 보존
- [ ] SSE 구독 시 표준 `EventSource` 대신 `fetch` + `ReadableStream`을 사용하여 `Authorization: Bearer` 헤더 전송
- [ ] `after_event_id`를 관리하고 네트워크 순단 시 자동 재연결 핸들러 구현
- [ ] 카드 블록 수신 시 `product_id`를 기반으로 백엔드 상품 상세 API를 호출하여 최신 가격/재고 렌더링

### Main Backend Team (Ava, Neo, Theo)
- [ ] `ai_chat_conversation_bindings` 테이블 생성 및 마이그레이션
- [ ] 공개 API 엔드포인트 4종(`PUT /conversations`, `PUT /turns`, `GET /events`, `PUT /cancellation`) 구현
- [ ] 사용자 소유권 검증 후 AI 서버 서비스 토큰 발급 및 내부 API 중계
- [ ] Nginx / Spring WebFlux의 SSE 중계 시 버퍼링 비활성화 (`X-Accel-Buffering: no`)
- [ ] `GET /internal/v1/ai/products/export` API 구현 (Read-only 트랜잭션, `available` 계산)

### AI Team (Dylan, Emet)
- [ ] FastAPI 기반 `/v1/chat` 엔드포인트 구현 및 서비스 토큰 검증 미들웨어 탑재
- [ ] `turn_events` DB 테이블 기반의 저장형 SSE 스트리밍 로직 구현
- [ ] 비동기 ReAct 에이전트 및 로컬 pgvector 하이브리드 검색 결합
- [ ] 상품 Export 배치 워커(`M4 Index Worker`) 구현 및 Blue/Green 무중단 인덱싱 연동
