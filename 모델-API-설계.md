# 📘 [선잘알(GiftAI)] AI 모델 API 설계서

> **문서 버전**: `v3.0.0 (Master Edition)`  
> **최종 수정일**: 2026-09-04  
> **적용 아키텍처**:  
> • **AI PostgreSQL 전면 도입**: Redis를 배제하고 AI 전용 PostgreSQL(`ai_chat` 대화 상태/작업 큐, `ai_search` 상품 벡터 검색)로 단일화  
> • **CQRS 상품 정본/복제본 분리**: Backend는 상품 정본 관리 및 `GET /export` 제공, AI는 로컬 pgvector에서 초고속 검색  
> • **FE 주도 멱등성 보장**: `PUT` 메서드 및 FE 생성 UUID v4 기반 네트워크 재시도 안전성 확보  
> • **저장형 SSE (Stored SSE)**: `after_event_id` 커서 기반 무손실 재생 및 `Block` 기반 구조화 응답  

---

## 📋 목차 (Table of Contents)

1. [시스템 전체 아키텍처 및 역할 분장](#1-시스템-전체-아키텍처-및-역할-분장)
2. [공통 식별자 및 데이터 모델 규격](#2-공통-식별자-및-데이터-모델-규격)
3. [전사 표준 에러 응답 규약](#3-전사-표준-에러-응답-규약)
4. [엔드포인트 상세 명세 (7.1 ~ 7.10)](#4-엔드포인트-상세-명세-71--710)
   - [7.1 PUT /v1/chat/conversations/{conversation_id} (대화 세션 생성·복구)](#71-put-v1chatconversationsconversation_id-대화-세션-생성복구)
   - [7.2 GET /v1/chat/conversations/{conversation_id} (대화 세션 및 이력 조회)](#72-get-v1chatconversationsconversation_id-대화-세션-및-이력-조회)
   - [7.3 PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id} (턴 접수 및 추론 시작)](#73-put-v1chatconversationsconversation_idturnsturn_id-턴-접수-및-추론-시작)
   - [7.4 GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events (저장형 SSE 스트리밍)](#74-get-v1chatconversationsconversation_idturnsturn_idevents-저장형-sse-스트리밍)
   - [7.5 PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation (추론 중단)](#75-put-v1chatconversationsconversation_idturnsturn_idcancellation-추론-중단)
   - [7.6 POST /api/internal/v1/ai/profile/extract-and-pool (수신자 취향 분석 웹훅)](#76-post-apiinternalv1aiprofileextract-and-pool-비동기-프로파일링-웹훅)
   - [7.7 GET /internal/v1/ai/products/export (상품 전체 Export 동기화 API)](#77-get-internalv1aiproductsexport-상품-전체-export-동기화-api)
   - [7.8 GET /api/internal/v1/ai/health (서빙 헬스체크)](#78-get-apiinternalv1aihealth-서빙-헬스체크)
   - [7.9 AI 로컬 pgvector 검색 엔진 모듈 (내부 검색)](#79-ai-로컬-pgvector-검색-엔진-모듈-내부-검색)
   - [7.10 POST /api/internal/v1/recipients/{recipient_id}/profile-cache (30개 추천풀 콜백 저장)](#710-post-apiinternalv1recipientsrecipient_idprofile-cache-30개-추천풀-콜백-저장)

---

# 1. 시스템 전체 아키텍처 및 역할 분장

```mermaid
flowchart TB
    subgraph ClientLayer["📱 클라이언트 계층 (Frontend)"]
        Client["웹 / 모바일 클라이언트<br/>(React / Flutter)"]
    end

    subgraph BELayer["🏢 메인 백엔드 계층 (Main BE — 정본 및 비즈니스)"]
        Gateway["API Gateway / Rate Limiter<br/>• 1분 3회 쿼터 제한"]
        ServingEngine["1차 추천 서빙 엔진<br/>• Zero-AI 10ms 초고속 서빙"]
        ProductExport["상품 전체 Export API<br/>GET /internal/v1/ai/products/export"]
        BE_DB[("🗄️ Backend 메인 DB (PostgreSQL)<br/>• users, products, categories<br/>• recipient_profile_caches<br/>• ai_chat_conversation_bindings")]
    end

    subgraph AILayer["🤖 AI 계층 (AI Backend — RAG 및 자체 pgvector)"]
        AICtrl["AI Router (FastAPI)"]
        AIAgent["AI Agent (Tool Calling ReAct)"]
        Gatekeeper["Gatekeeper 가드레일<br/>(유해/잡담/개인정보 차단)"]
        LLM["Model-Agnostic LLM Engine<br/>(토큰 스트리밍)"]
        Embedding["Embedding Engine<br/>(1536d Dense Vector)"]
        IndexWorker["⚙️ 상품 색인 Worker<br/>(주기적 Polling & Hash 비교)"]

        subgraph AIDB["AI 전용 데이터베이스"]
            AIChatDB[("대화 상태 DB (ai_chat)<br/>• conversations, turns<br/>• turn_events, turn_jobs")]
            AISearchDB[("검색용 pgvector DB (ai_search)<br/>• product_documents<br/>• product_embeddings (1536d)")]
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
    AIAgent -->|"로컬 벡터 검색 (0ms 지연)"| AISearchDB

    IndexWorker -.->|"정기 동기화 폴링"| ProductExport
    IndexWorker --> Embedding
    IndexWorker --> AISearchDB

    AICtrl -->|"비동기 추천풀 콜백<br/>POST /profile-cache"| Gateway
```

---

# 2. 공통 식별자 및 데이터 모델 규격

### 2.1 주요 식별자
* `conversation_id`: `UUID v4` (FE 생성, 단일 채팅 세션의 멱등 식별 키)
* `turn_id`: `UUID v4` (FE 생성, 단일 질문·답변 턴의 멱등 식별 키)
* `sender_id`: `BIGINT` (발신자 ID, BE가 로그인 JWT에서 추출하여 AI 내부 요청에만 포함)
* `recipient_id`: `BIGINT` (수신자 ID, FE 입력 및 BE 검증)

### 2.2 구조화 응답 모델 (`Block` & `ProductCard`)
```typescript
type Block =
  | { type: "text"; text: string }
  | { type: "cards"; products: ProductCard[] };

type ProductCard = {
  product_id: number;
  name: string;
  price: number;
  image_url: string | null;
  reason: string;
};
```
* CardsBlock은 턴당 최대 1개이며, 상품은 1~3개로 제한됩니다.
* `ProductCard`는 추천 시점의 스냅샷 데이터이며, 클라이언트는 필요 시 BE 상품 상세 API로 실시간 상태를 조회할 수 있습니다.

---

# 3. 전사 표준 에러 응답 규약

모든 에러 응답은 3단 표준 스키마를 따릅니다.
```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "상세 오류 원인 설명",
    "timestamp": "2026-09-04T14:35:00.000Z"
  }
}
```

---

# 4. 엔드포인트 상세 명세 (7.1 ~ 7.10)

### 7.1 `PUT /v1/chat/conversations/{conversation_id}` (대화 세션 생성·복구)

* **통신 방향**: `Main Backend` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: FE가 생성한 UUID로 대화 세션을 생성하거나 멱등 복구합니다. AI는 `ai_chat.conversations` 테이블에 저장합니다.

#### 📤 Request Body
```json
{
  "sender_id": 7,
  "recipient_id": 42
}
```

#### 📥 Response Body (`201 Created` / `200 OK`)
```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "turns": []
}
```

---

### 7.2 `GET /v1/chat/conversations/{conversation_id}` (대화 세션 및 이력 조회)

* **통신 방향**: `Main Backend` ➔ `AI Backend`
* **엔드포인트 설명**: 세션의 질문 및 답변 이력 전체(`turns`)를 생성 순으로 조회합니다.

#### 📥 Response Body (`200 OK`)
```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "turns": [
    {
      "turn_id": "2394c852-f26c-43ee-a2aa-1d16cbfac3dc",
      "status": "COMPLETED",
      "message": "후배 졸업선물 8만원 이하로 추천해줘",
      "blocks": [
        { "type": "text", "text": "후배가 좋아할 만한 실용적인 선물을 골랐어요." },
        {
          "type": "cards",
          "products": [
            {
              "product_id": 101,
              "name": "오로라 크리스탈 무드등",
              "price": 48000,
              "image_url": "https://cdn.gift.com/101.jpg",
              "reason": "새로운 시작을 밝혀주는 따뜻한 감성 소품이에요."
            }
          ]
        }
      ],
      "last_event_id": 4
    }
  ]
}
```

---

### 7.3 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` (턴 접수 및 추론 시작)

* **통신 방향**: `Main Backend` ➔ `AI Backend`
* **엔드포인트 설명**: 새 질문을 접수하고, AI DB의 `turns` 및 `turn_jobs` 테이블에 원자적(트랜잭션)으로 작업을 등록한 뒤 즉시 `202 Accepted`를 반환합니다.

#### 📤 Request Body
```json
{
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘"
}
```

#### 📥 Response Body (`202 Accepted`)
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

### 7.4 `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (저장형 SSE 스트리밍)

* **통신 방향**: `Client (FE)` ➔ `Main BE (Gateway)` ➔ `AI Backend`
* **엔드포인트 설명**: W3C SSE 표준 스트림으로 진행 안내, 텍스트 delta, 상품 카드, 완료 신호를 방출합니다. `after_event_id` 커서를 지원하여 모바일 끊김 시 무손실 재생을 지원합니다.

#### 📋 Query Parameters
| 파라미터 | 타입 | 필수 | 설명 | 기본값 |
|:---|:---:|:---:|:---|:---|
| `after_event_id` | `int` | N | 이 번호 초과의 이벤트부터 수신 (재연결 복구용) | `0` |

#### 📥 SSE 스트림 출력 예시
```text
id: 1
event: progress
data: {"message":"선물을 찾고 있어요."}

id: 2
event: answer.delta
data: {"delta":"30대 동료분의 새로운 보금자리를 축하드려요! "}

id: 3
event: cards
data: {"products":[{"product_id":101,"name":"오로라 크리스탈 무드등","price":48000,"image_url":"https://cdn.gift.com/101.jpg","reason":"새로운 보금자리에 따뜻한 감성을 더해줘요"}]}

id: 4
event: turn.finished
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"30대 직장 동료 집들이 선물 5만원대로 추천해줘","blocks":[{"type":"text","text":"30대 동료분의 새로운 보금자리를 축하드려요! "},{"type":"cards","products":[{"product_id":101,"name":"오로라 크리스탈 무드등","price":48000,"image_url":"https://cdn.gift.com/101.jpg","reason":"새로운 보금자리에 따뜻한 감성을 더해줘요"}]}],"last_event_id":4}
```

---

### 7.5 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` (추론 중단)

* **통신 방향**: `Main Backend` ➔ `AI Backend`
* **엔드포인트 설명**: 사용자가 '생성 중지'를 클릭했을 때 비동기 Worker 작업을 중단하고 `CANCELLED` 상태로 확정합니다.

#### 📥 Response Body (`200 OK`)
```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "blocks": [],
  "last_event_id": 2
}
```

---



### 7.6 `POST /api/internal/v1/ai/profile/extract-and-pool` (수신자 비동기 프로파일링 웹훅)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **인증**: `Authorization: Bearer <serviceToken>`
* **엔드포인트 설명**: 수신자의 취향/리뷰가 변경될 때 즉각적으로(Push) 호출되며, AI는 0.05초 내에 `202 Accepted`를 반환하고 백그라운드에서 분석을 진행합니다.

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
  "message": "프로파일 분석이 시작되었습니다.",
  "timestamp": "2026-09-04T13:51:45.000Z"
}
```

---

### 7.7 `GET /internal/v1/ai/products/export` (상품 전체 Export 동기화 API)

* **통신 방향**: `AI Backend (IndexWorker)` ➔ `Main Backend (Spring Boot)`
* **엔드포인트 설명**: AI 서버가 주기적으로 호출하여 백엔드의 정본 상품 목록을 폴링(Polling)해 가져옵니다.

#### 📤 Request Headers
* `Authorization: Bearer <serviceToken>`

#### 📥 Response Body (`200 OK`)
```json
{
  "total_count": 10000,
  "exported_at": "2026-09-04T15:00:00.000Z",
  "products": [
    {
      "product_id": 101,
      "name": "오로라 크리스탈 무드등 캔들워머",
      "brand": "루미에르",
      "description": "따뜻한 감성의 침실 무드등 및 캔들 멜팅 워머",
      "category_id": 5,
      "category_name": "조명/인테리어",
      "price": 48000,
      "available": true,
      "updated_at": "2026-09-04T12:30:00.000Z"
    }
  ]
}
```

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
  },
  "timestamp": "2026-09-04T14:35:00.000Z"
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
  "message": "프로파일 캐시가 성공적으로 저장되었습니다.",
  "timestamp": "2026-09-04T14:30:00.000Z"
}
```
