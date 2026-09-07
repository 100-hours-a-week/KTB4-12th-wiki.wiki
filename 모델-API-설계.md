# 📘 [선잘알(GiftAI)] AI 모델 API 설계서

> **문서 버전**: `v3.0.0 (Master Edition)`  
> **최종 수정일**: 2026-09-08<br/>
> **적용 아키텍처**:  
> • **AI PostgreSQL 전면 도입**: Redis를 배제하고 AI 전용 PostgreSQL(`ai_chat` 대화 상태/작업 큐, `ai_search` 상품 벡터 검색)로 단일화  
> • **CQRS 상품 정본/복제본 분리**: Backend는 상품 정본 관리 및 `GET /export` 제공, AI는 로컬 pgvector에서 검색  
> • **FE 주도 멱등성 보장**: `PUT` 메서드 및 FE 생성 UUID v4 기반 네트워크 재시도 안전성 확보  
> • **저장형 SSE (Stored SSE)**: `after_event_id` 커서 기반 무손실 재생 및 `Block` 기반 구조화 응답  

---

## 📋 목차 (Table of Contents)

1. [시스템 전체 아키텍처 및 역할 분장](#1-시스템-전체-아키텍처-및-역할-분장)
2. [공통 식별자 및 데이터 모델 규격](#2-공통-식별자-및-데이터-모델-규격)
3. [오류 응답 적용 범위](#3-오류-응답-적용-범위)
4. [엔드포인트 상세 명세 (7.1 ~ 7.10)](#4-엔드포인트-상세-명세-71--710)
   - [7.1 대화 생성·복구](#71-put-v1chatconversationsconversation_id-대화-생성복구)
   - [7.2 질문 접수](#72-put-v1chatconversationsconversation_idturnsturn_id-질문-접수)
   - [7.3 저장형 SSE](#73-get-v1chatconversationsconversation_idturnsturn_idevents-저장형-sse)
   - [7.4 질문 취소](#74-put-v1chatconversationsconversation_idturnsturn_idcancellation-질문-취소)
   - [7.5 채팅 오류와 복구](#75-채팅-오류와-복구)
   - [7.6 수신자 비동기 프로파일링 웹훅](#76-post-apiinternalv1aiprofileextract-and-pool-수신자-비동기-프로파일링-웹훅)
   - [7.7 상품 전체 export](#77-get-internalv1aiproductsexport-상품-전체-export)
   - [7.8 서빙 헬스체크](#78-get-apiinternalv1aihealth-서빙-헬스체크)
   - [7.9 로컬 pgvector 검색 모듈](#79-ai-로컬-pgvector-검색-엔진-모듈-내부-검색)
   - [7.10 30개 추천풀 콜백 저장](#710-post-apiinternalv1recipientsrecipient_idprofile-cache-30개-추천풀-콜백-저장)

---

# 1. 시스템 전체 아키텍처 및 역할 분장

```mermaid
flowchart TB
    subgraph ClientLayer["📱 클라이언트 계층 (Frontend)"]
        Client["웹 / 모바일 클라이언트<br/>(React / Flutter)"]
    end

    subgraph BELayer["🏢 메인 백엔드 계층 (Main BE — 정본 및 비즈니스)"]
        Gateway["API Gateway / Rate Limiter<br/>• 1분 3회 쿼터 제한"]
        ServingEngine["1차 추천 서빙 엔진<br/>• 사전 계산 풀 즉시 서빙"]
        ProductExport["상품 전체 Export API<br/>GET /internal/v1/ai/products/export"]
        BE_DB[("🗄️ Backend 메인 DB (PostgreSQL)<br/>• users, products, categories<br/>• recipient_profile_caches<br/>• ai_chat_conversation_bindings")]
    end

    subgraph AILayer["🤖 AI 계층 (AI Backend — RAG 및 자체 pgvector)"]
        AICtrl["AI Router (FastAPI)"]
        AIAgent["AI Agent (Tool Calling ReAct)"]
        Gatekeeper["Gatekeeper 가드레일<br/>(유해/잡담/개인정보 차단)"]
        LLM["Model-Agnostic LLM Engine<br/>(토큰 스트리밍)"]
        Embedding["Embedding Engine<br/>(Dense Vector · 차원 d)"]
        IndexWorker["⚙️ 상품 색인 Worker<br/>(Hash 비교 후 색인 교체)"]

        subgraph AIDB["AI 전용 데이터베이스"]
            AIChatDB[("대화 상태 DB (ai_chat)<br/>• conversations, turns<br/>• turn_events, turn_jobs")]
            AISearchDB[("검색용 pgvector DB (ai_search)<br/>• product_documents<br/>• product_embeddings (차원 d)")]
        end
    end

    Client -->|"HTTP / JWT"| Gateway
    Client -->|"SSE 구독"| Gateway
    Gateway --> ServingEngine
    ServingEngine --> BE_DB
    ProductExport --> BE_DB

    Gateway -->|"내부 서비스 토큰<br/>PUT /turns/{turn_id}"| AICtrl
    Gateway -->|"SSE 중계<br/>GET /events"| AICtrl
    Gateway -->|"취소 요청<br/>PUT /cancellation"| AICtrl

    AICtrl --> AIAgent
    AIAgent --> Gatekeeper
    AIAgent --> LLM
    AIAgent --> Embedding
    AIAgent --> AIChatDB
    AIAgent -->|"로컬 벡터 검색 (HTTP 왕복 없음)"| AISearchDB

    IndexWorker -->|"전체 목록 수신<br/>GET /products/export"| ProductExport
    IndexWorker --> Embedding
    IndexWorker --> AISearchDB

    AICtrl -->|"비동기 추천풀 콜백<br/>POST /profile-cache"| Gateway
```

---

# 2. 공통 식별자 및 데이터 모델 규격

### 2.1 주요 식별자와 입력

채팅·상품 export의 숫자 ID는 JavaScript에서도 안전한 양의 정수(`1..9007199254740991`)를 사용합니다. JSON 필드는 `snake_case`이며 정의하지 않은 요청 필드는 허용하지 않습니다.

| 필드 | 타입·제약 | 생성·검증 |
|---|---|---|
| `conversation_id`, `turn_id` | UUID v4 | FE 생성, 재시도 시 같은 값 사용 |
| `sender_id` | 안전한 양의 정수 | BE가 로그인 사용자에서 확인해 AI 요청에 추가 |
| `recipient_id` | 안전한 양의 정수 | FE 입력, BE가 기존 접근 정책으로 확인 |
| `product_id`, `category_id` | 안전한 양의 정수 | Backend 상품·카테고리 ID |
| `message` | trim 후 1~200자 | 사용자 질문 원문 |
| `reason` | trim 후 1~200자 | 상품 추천 이유 |

### 2.2 채팅 응답 모델

```typescript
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

type ProductReference = { product_id: number; reason: string };
```

- `message`는 사용자 질문, `blocks`는 AI 답변, `progress_message`는 처리 중 안내입니다.
- CardsBlock은 Turn당 최대 1개이며 상품은 1~3개, 같은 카드 안의 `product_id`는 중복될 수 없습니다. 카드 없이 완료될 수도 있습니다.
- `COMPLETED`, `CANCELLED`, `FAILED`에는 `progress_message`를 포함하지 않습니다. `error`는 `FAILED`일 때만 필수로 포함합니다.
- `turn.finished`와 Conversation 복구 응답은 같은 Turn 모델을 사용합니다.
- 상품 카드에는 `product_id`, `reason`만 저장·전송합니다. FE는 기존 Backend 상품 API에서 최신 상품명·가격·이미지·판매 상태를 조회하고, 조회 실패·판매 불가 상품은 카드에서 제외합니다.

---

# 3. 오류 응답 적용 범위

채팅 API(7.1~7.4)와 상품 export(7.7)는 기존 연동 계약의 아래 형식을 사용합니다. 채팅 상태 코드와 복구 규칙은 7.5에 정리합니다.

```json
{"error":{"message":"요청을 처리할 수 없습니다."}}
```

그 외 API의 기존 오류 응답 예시는 아래와 같습니다. 이번 채팅·export 복원으로 프로파일링·헬스체크·콜백의 오류 계약을 변경하지 않습니다.

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "상세 오류 원인 설명"
  }
}
```

---

# 4. 엔드포인트 상세 명세 (7.1 ~ 7.10)

### 7.1 `PUT /v1/chat/conversations/{conversation_id}` (대화 생성·복구)

아래 네 채팅 endpoint의 호출 주체는 **Backend → AI**입니다. 모든 요청에 `Authorization: Bearer <service_token>`을 사용하며 로그인 토큰은 AI에 전달하지 않습니다. FE는 Backend의 공개 API만 호출합니다.

| 기능 | FE → Backend 공개 경로 | Backend → AI 내부 경로 |
|---|---|---|
| 생성·복구 | `PUT /api/v1/recommendations/conversations/{conversation_id}` | `PUT /v1/chat/conversations/{conversation_id}` |
| 질문 접수 | `PUT /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}` | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` |
| 답변 스트림 | `GET /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/events` | `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` |
| 취소 | `PUT /api/v1/recommendations/conversations/{conversation_id}/turns/{turn_id}/cancellation` | `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` |

Backend는 공개 API에서 로그인과 Conversation 소유권을 확인합니다. 생성·복구 때 binding을 저장·commit한 뒤 AI를 호출하며, AI 호출이 실패해도 binding은 유지합니다. 이후 요청에서는 로그인 사용자가 binding의 발신자인지 확인하고, AI는 Turn의 Conversation 소속을 확인합니다.

FE 요청 Body는 `{"recipient_id":42}`이며, Backend가 확인한 발신자 ID를 추가해 AI에 전달합니다.

```json
{"sender_id":7,"recipient_id":42}
```

| HTTP | 조건·응답 |
|---|---|
| `201` | 새 Conversation 생성, `Conversation` 반환 |
| `200` | 같은 UUID·발신자·수신자의 재요청, 현재 전체 `Conversation` 반환 |
| `409` | 같은 UUID에 다른 사용자 조합이 저장됨 |

새 대화의 응답 예시이며, 복구 시에는 저장된 Turn 목록을 반환합니다.

```json
{"conversation_id":"9c90d08e-d057-4d13-91cb-613b7d396a23","turns":[]}
```

복구도 이 PUT을 사용하므로 별도 Conversation GET은 제공하지 않습니다. 만료로 `404`가 반환되면 FE는 새 UUID로 대화를 시작합니다.

---

### 7.2 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` (질문 접수)

Turn과 실행 Job을 한 트랜잭션으로 저장한 뒤 응답합니다. 같은 UUID의 재요청은 작업을 중복 생성하지 않습니다.

```json
{"message":"30대 직장 동료 집들이 선물 5만원대로 추천해줘"}
```

| HTTP | 조건·응답 |
|---|---|
| `202` | 신규 또는 아직 처리 중인 같은 요청, 현재 `Turn` 반환 |
| `200` | 같은 요청이 이미 완료·취소·실패함, 기존 `Turn` 반환 |
| `409` | 같은 ID에 다른 질문 또는 같은 대화의 다른 Turn이 처리 중 |

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "PROCESSING",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "progress_message": "선물을 찾고 있어요.",
  "blocks": [],
  "last_event_id": 0
}
```

---

### 7.3 `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (저장형 SSE)

Backend가 AI에 연결하고 저장된 이벤트를 FE에 버퍼링·변환 없이 중계합니다. FE는 로그인 Bearer header를 넣을 수 있는 `fetch`·`ReadableStream`을 사용합니다.

| Query | 타입·규칙 |
|---|---|
| `after_event_id` | 0 이상 정수, 기본값 `0`. 해당 ID보다 큰 이벤트부터 재생 |
| cursor 상한 | 현재 `last_event_id`까지 허용. 더 큰 값은 `409` |

```http
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

```text
id: 1
event: progress
data: {"message":"상품을 찾고 있어요..."}

id: 2
event: answer.delta
data: {"delta":"30대 동료에게 어울리는 집들이 선물을 골랐어요. "}

id: 3
event: cards
data: {"products":[{"product_id":1001,"reason":"예산과 집들이 상황에 잘 맞아요."}]}

id: 4
event: turn.finished
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"30대 직장 동료 집들이 선물 5만원대로 추천해줘","blocks":[{"type":"text","text":"30대 동료에게 어울리는 집들이 선물을 골랐어요. "},{"type":"cards","products":[{"product_id":1001,"reason":"예산과 집들이 상황에 잘 맞아요."}]}],"last_event_id":4}
```

| 규칙 | 처리 |
|---|---|
| 저장·전송 | 이벤트와 Turn 상태를 같은 트랜잭션으로 먼저 저장한 뒤 전송 |
| event ID | Turn마다 1부터 연속 증가. FE는 중복 ID 무시 |
| 이벤트 순서 | `progress`, `answer.delta`는 0회 이상, `cards`는 0~1회, 마지막 `turn.finished`는 1회 |
| 카드·종료 이후 | `cards` 뒤에는 delta를, `turn.finished` 뒤에는 어떤 이벤트도 추가하지 않음 |
| keep-alive | SSE comment만 사용, event ID를 소비하지 않음 |
| 연결 단절 | 생성 취소가 아님. AI는 작업을 계속하며 이벤트 저장 |
| Backend 역할 | AI 이벤트만 중계. 종료 이벤트를 임의로 만들지 않음 |

`progress`는 안내 문구 전체 교체, `answer.delta`는 마지막 text block에 이어 붙이기, `cards`는 상품 참조 추가, `turn.finished`는 최종 Turn 전체 교체 후 연결 종료로 처리합니다.

---

### 7.4 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` (질문 취소)

Request Body는 없습니다. 성공 응답은 `200 OK`와 현재 `Turn`입니다.

| 상황 | 처리 |
|---|---|
| `PROCESSING` | `CANCELLED` 전환 시도 |
| 이미 완료·실패·취소 | 기존 종료 상태와 Turn 반환 |
| 완료·실패와 취소가 경합 | 먼저 커밋된 종료 상태 유지 |
| 취소 전 저장한 답변 | 부분 blocks 유지 |
| 취소 후 도착한 모델 결과 | 저장하지 않음 |

취소가 먼저 확정된 경우의 예시입니다.

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "blocks": [{"type":"text","text":"30대 동료에게 어울리는 "}],
  "last_event_id": 3
}
```

---

### 7.5 채팅 오류와 복구

오류 Body는 3절의 `{"error":{"message":"..."}}` 형식을 사용합니다.

| AI HTTP·상황 | 의미·Backend 처리 |
|---|---|
| `400` | 입력 형식 오류, 그대로 전달 |
| `404` | Conversation·Turn 없음 또는 만료, 그대로 전달 |
| `409` | ID·입력 충돌, 다른 활성 Turn 또는 잘못된 cursor, 그대로 전달 |
| `429` | 요청 제한, 그대로 전달. 제한 해소 후 같은 UUID로 재시도 |
| AI `401`, `403` | 서비스 인증·권한 오류, 공개 API에서는 `503` |
| AI `5xx`, 연결 실패·timeout | 공개 API에서는 `503`. 같은 UUID로 재시도 |
| SSE 응답 시작 후 upstream 단절 | 연결 종료. Backend가 오류·종료 이벤트를 만들지 않음 |

FE의 로그인 실패·접근 권한 오류는 Backend가 각각 `401`·`403`으로 처리합니다.

1. 정상 연결 단절이면 마지막 반영 ID를 `after_event_id`로 보내 SSE에 재연결합니다.
2. event ID가 없거나 data를 해석할 수 없으면 Conversation PUT으로 전체 상태를 복구합니다.
3. 복구한 Turn이 종료 상태면 스트림을 끝내고, `PROCESSING`이면 복구한 `last_event_id`로 연결합니다.
4. 종료된 Turn은 같은 UUID 재요청으로 다시 실행하지 않습니다. 새 질문·재실행에는 새 Turn UUID를 사용합니다.

---

### 7.6 `POST /api/internal/v1/ai/profile/extract-and-pool` (수신자 비동기 프로파일링 웹훅)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **인증**: `Authorization: Bearer <serviceToken>`
* **엔드포인트 설명**: 수신자의 취향/리뷰가 변경될 때 즉각적으로(Push) 호출되며, AI는 분석 완료를 기다리지 않고 즉시 `202 Accepted`를 반환하고 백그라운드에서 분석을 진행합니다.

#### 📤 Request Body 예시
```json
{
  "recipient_id": 9871,
  "source_version": 3,
  "disliked_categories": [
    { "category_id": 12, "category_name": "캠핑용품" }
  ],
  "gift_preference": "실용적인 생활용품을 좋아하고 화려한 디자인보다 미니멀한 스타일을 선호합니다.",
  "reviews": [
    {
      "product_id": 1001,
      "product_name": "무선 충전기",
      "category_name": "전자기기",
      "rating": 5,
      "review_text": "매우 만족합니다."
    }
  ]
}
```

#### 📥 Response Body (`202 Accepted`)
```json
{
  "recipient_id": 9871,
  "source_version": 3,
  "profile_status": "PENDING",
  "message": "프로파일 분석이 시작되었습니다."
}
```

---

### 7.7 `GET /internal/v1/ai/products/export` (상품 전체 export)

* **API 제공**: `Backend`
* **호출 주체**: `AI 상품 색인 Worker`
* **인증**: `Authorization: Bearer <service_token>`
* **설명**: AI가 검색 색인을 갱신하고 싶을 때 Backend에서 전체 상품 목록을 받습니다. 호출 주기는 API 계약에 고정하지 않으며, 채팅 요청마다 호출하지 않습니다.
* **Request Body·Query**: 없음

#### Request

```http
GET /internal/v1/ai/products/export
Authorization: Bearer <service_token>
Accept: application/json
```

#### 성공 응답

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

예시는 필드 설명을 위해 상품 1건만 표시합니다. 실제 `products` 배열에는 삭제되지 않고 카테고리가 유효한 전체 상품이 `product_id` 오름차순으로 들어갑니다. 재고가 없는 상품도 `available: false`로 포함합니다.

| 응답 필드 | 타입 | 원본·계산 | 설명 |
|:---|:---|:---|:---|
| `generated_at` | UTC ISO 8601 | Backend 생성 시각 | 목록을 만든 시각 |
| `products` | array | 한 read-only transaction의 결과 | 동기화 대상 전체 상품 |
| `products[].product_id` | 안전한 양의 정수 | `products.id` | 상품 ID |
| `products[].name` | 문자열 | `products.name` | 상품명 |
| `products[].brand` | 문자열 | `products.brand` | 브랜드명 |
| `products[].description` | 문자열 또는 `null` | `products.description` | 상품 설명 |
| `products[].category_id` | 안전한 양의 정수 | `products.category_id` | 카테고리 ID |
| `products[].category_name` | 문자열 | `categories.name` | 카테고리명 |
| `products[].price` | 0 이상 정수 | `products.price` | 현재 가격 |
| `products[].available` | boolean | `products.quantity > 0` | 현재 판매·추천 가능 여부 |
| `products[].updated_at` | UTC ISO 8601 | 상품과 카테고리 `updated_at` 중 늦은 값 | 검색 내용이나 판매 가능 상태가 마지막으로 바뀐 시각 |

| HTTP | 의미 |
|:---:|:---|
| `200` | 전체 목록 반환. 상품이 없으면 `products: []` |
| `401` | 서비스 토큰 오류 |
| `403` | 서비스 접근 권한 없음 |
| `5xx` | Backend 또는 상품 DB 오류 |

Backend는 한 read-only transaction에서 같은 시점의 전체 목록을 반환합니다. `products.deleted_at` 또는 `categories.deleted_at`이 있는 행은 제외합니다. 호출 시점은 AI가 결정하며 Backend에 별도 scheduler를 요구하지 않습니다. embedding과 검색 색인 처리는 AI 내부 책임입니다.

---

### 7.8 `GET /api/internal/v1/ai/health` (서빙 헬스체크)

* **통신 방향**: `Main BE` / `K8s Probe` ➔ `AI Backend`
* **엔드포인트 설명**: AI 서버 자체의 프로세스와 의존하는 2개의 로컬 DB(`ai_chat`, `ai_search`) 상태를 병렬 점검합니다.

#### 📥 Response Body (`200 OK`)
```json
{
  "status": "healthy",
  "components": {
    "llm_engine": "ok",
    "embedding_engine": "ok",
    "ai_chat_db": "ok",
    "ai_search_db": "ok"
  }
}
```

---

### 7.9 AI 로컬 pgvector 검색 엔진 모듈 (내부 검색)

* **역할**: AI 에이전트 및 워커가 호출하는 **내부 로컬 쿼리 모듈**입니다. 네트워크 왕복(HTTP) 없이 자체 DB(`ai_search`)에서 즉각 유사도 검색을 수행합니다.

---

### 7.10 `POST /api/internal/v1/recipients/{recipient_id}/profile-cache` (30개 추천풀 콜백 저장)

* **통신 방향**: `AI Backend (Worker)` ➔ `Main Backend (Spring Boot)`
* **엔드포인트 설명**: 7.6의 백그라운드 처리가 끝난 후, 산출된 Top 30 추천 풀의 ID 목록을 백엔드 DB로 밀어넣어 캐싱합니다.

#### 📤 Request Body
```json
{
  "source_version": 3,
  "profile_status": "COMPLETED",
  "preferred_tags": ["실용적인", "생활용품", "미니멀"],
  "disliked_tags": ["캠핑용품"],
  "recommended_products": [
    {
      "product_id": 101,
      "category_id": 5,
      "product_name": "오로라 크리스탈 무드등 캔들워머",
      "similarity_score": 0.912
    }
  ],
  "profile_embedding": [0.0125, -0.0452, 0.0318, 0.0091, -0.0211, "...(1536 dims)"]
}
```

#### 📥 Response Body (`200 OK`)
```json
{
  "recipient_id": 9871,
  "source_version": 3,
  "profile_status": "COMPLETED",
  "message": "프로파일 캐시가 성공적으로 저장되었습니다."
}
```

---

### 채팅·export 계약 복원 코멘트 — 2026-09-07 / Dylan

9월 4일 풀스택에 전달한 채팅·상품 export 연동 계약과 Wiki 사이의 차이를 맞췄습니다. 채팅 카드는 `product_id`·`reason`만 반환하고 최신 상품 정보는 Backend에서 조회하도록 복원했습니다. Conversation PUT 복구, Turn 재시도, 취소 경합, 저장형 SSE와 오류 복구 규칙을 보충했으며, export는 `generated_at`과 전체 목록 반환 조건을 복원했습니다.

이번 수정 범위는 채팅·export 계약과 관련 공통 모델·오류 적용 범위입니다. 프로파일링(7.6), 헬스체크(7.8), 내부 검색(7.9), 추천풀 콜백(7.10)은 유지했습니다. 채팅·export의 경로·필드·상태 규칙을 바꿀 때는 FE·Backend 영향 범위를 확인하고 풀스택 연동 명세와 함께 갱신해 주세요. 이 코멘트는 계약 문서 복원 기록이며 구현 완료를 뜻하지 않습니다.

---

### 프로파일링·헬스체크·콜백 정리 코멘트 — 2026-09-08 / emet

위 코멘트 이후 **7.6·7.8·7.10과 §1 다이어그램·목차**를 정리했습니다. 위 코멘트의 "프로파일링(7.6), 헬스체크(7.8), 추천풀 콜백(7.10)은 유지했습니다"는 작성 시점 기준이며, 아래가 그 이후의 변경입니다.

**1. 오류·성공 응답에서 `timestamp` 제거 (§3, 7.6, 7.8, 7.10)**

발생 시각은 HTTP `Date` 응답 헤더가 이미 전달하므로 본문 중복입니다. 채팅 명세(7.1~7.5)가 `{"error":{"message"}}`를 쓰므로, 불필요한 필드를 덜어 문서 안 오류 봉투 모양을 최대한 맞췄습니다. `code`는 유지합니다 — 이 엔드포인트들의 호출자는 사람이 아니라 Backend 서버이고, 재시도해야 하는 `5xx`와 결과를 폐기해야 하는 `409`를 사람이 읽는 `message` 문자열로는 구분할 수 없기 때문입니다.

**2. 근거가 기록되지 않은 성능 수치 제거**

`Zero-AI 10ms 초고속 서빙`(§1 서빙 엔진), `로컬 벡터 검색 (0ms 지연)`(§1 간선), `0.05초 내에 202 반환`(7.6), 헤더의 `초고속 검색` — 네 곳 모두 출처가 문서에 없습니다. 특히 `0ms`는 성립할 수 없는 값입니다. 측정 전 수치가 문서에 남으면 나중에 SLA로 굳습니다.

> ⚠️ **확인 요청**: 이 중 **`Zero-AI 10ms`는 Main BE의 1차 추천 서빙 엔진** 설명이라 AI 파트 소유가 아닙니다. 실측값이나 목표치가 있으시면 근거와 함께 되살려 주세요. 근거가 없으면 그대로 두는 편이 좋겠습니다.

**3. 벡터 차원 `1536d` → `차원 d` (§1 두 곳)**

임베딩 모델이 아직 확정되지 않았는데 차원만 확정으로 표기돼 있었습니다. 모델이 정해지면 그때 숫자를 넣습니다.

**4. 색인 워커 표기 정리 (§1)**

`주기적 Polling & Hash 비교` → `Hash 비교 후 색인 교체`, 간선 라벨 `정기 동기화 폴링` → `전체 목록 수신`. **7.7 본문이 "호출 주기는 API 계약에 고정하지 않는다"고 하는데 다이어그램만 "정기 폴링"이라 서로 어긋나 있었습니다.** 7.7 본문은 손대지 않았습니다.

**5. 목차 표기 통일**

7.6~7.10이 URL부터 시작해 7.1~7.5(이름만)와 형식이 달랐습니다. 이름만 남기도록 맞췄습니다. **7.6 앵커에 `수신자-`가 빠져 있어 목차에서 눌러도 이동하지 않던 것을 함께 고쳤습니다.**

**손대지 않은 범위**: 채팅(7.1~7.5), §2 공통 식별자·데이터 모델, §3의 채팅 오류 블록, 7.7 상품 export, 7.9 검색 모듈. 위 코멘트가 복원한 계약은 그대로입니다.