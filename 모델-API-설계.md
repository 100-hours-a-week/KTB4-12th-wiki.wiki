# 🧠 [선잘알(GiftAI)] AI 모델 API 설계서

> **문서 버전**: `v2.7.0`
> **작성일**: 2026-09-04
> **작성자 역할**: AI Project Leader (PL) & Product Manager (PM)  
> **적용 표준**: 
> 1. 풀스택 DB 정의서(`Table.md`) 영문 필드명/데이터 타입 **0순위 SSOT** 100% 준수
> 2. 화면 기능정의서(`I-01`, `I-02` 와이어프레임) 기획/UX 규칙 100% 충족
> 3. 아키텍처 확정 의사결정(`DR-001 ~ DR-015`) 100% 반영
> 4. 모든 엔드포인트별 **통신 방향(Request/Response 주체)** 및 **필드명/타입/쓰임새/값의종류/실제예시 5대 명세** 완비

---

## 📋 목차 (Table of Contents)
1. [시스템 개요 및 AI 모델의 역할](#1-시스템-개요-및-ai-모델의-역할)
2. [핵심 아키텍처 설계 원칙 (DR-001 ~ DR-015)](#2-핵심-아키텍처-설계-원칙-dr-001--dr-015)
3. [AI 모델 및 파이프라인 알고리즘 설계](#3-ai-모델-및-파이프라인-알고리즘-설계)
4. [AI 에이전트 대화 상태 워크플로우 및 Tool 설계](#4-ai-에이전트-대화-상태-워크플로우-및-tool-설계)
5. [장애 방어 및 Fallback 전략](#5-장애-방어-및-fallback-전략)
6. [인프라 및 기술 스택 구성](#6-인프라-및-기술-스택-구성)
7. [API 엔드포인트 종합 명세 (통신 주체 및 5대 필드 명세 완비)](#7-api-엔드포인트-종합-명세)
   - 7.0 [엔드포인트 통신 흐름 요약표](#70-엔드포인트-통신-흐름-요약표)
   - 7.1 [PUT] `/v1/chat/conversations/{conversation_id}` (대화 생성·복구)
   - 7.2 [PUT] `/v1/chat/conversations/{conversation_id}/turns/{turn_id}` (Turn 접수)
   - 7.3 [GET] `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (SSE 스트리밍)
   - 7.4 [PUT] `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` (Turn 취소)
   - 7.5 채팅 오류와 복구
   - 7.6 [POST] `/api/internal/v1/ai/profile/extract-and-pool` (비동기 프로파일링 웹훅)
   - 7.7 [GET] `/internal/v1/ai/products/export` (상품 전체 export)
   - 7.8 [GET] `/api/internal/v1/ai/health` (서빙 헬스체크)
   - 7.9 [POST] `/api/internal/v1/recipients/{recipient_id}/profile-cache` (30개 추천풀 콜백 저장)
8. [팀 공유 — 핵심 설계 선택 근거 (왜 이걸 썼나요?)](#8-팀-공유--핵심-설계-선택-근거-왜-이걸-썼나요)
   - Q1. 왜 AI 에이전트(Tool Calling) 방식을 썼나요?
   - Q2. 왜 Backend 상품 DB를 직접 읽지 않고 export를 받나요?
   - Q3. 왜 pgvector를 쓰나요?
   - Q4. 왜 상품과 질의에 같은 임베딩 모델을 써야 하나요?
   - Q5. 왜 비선호 상품을 점수만 깎나요? (Soft Penalty)
   - Q6. 왜 상품 카드를 1~3개로 제한하나요?
   - Q7. 왜 취향 등록 시 비동기 Webhook으로 하나요?
   - Q8. 왜 상품 export를 채팅마다 호출하지 않나요?
   - Q9. 왜 연타 방지를 FE + BE 두 곳에서 하나요?
   - Q10. 채팅 만료 기간은 어떻게 관리하나요?

---

# 1. 시스템 개요 및 AI 모델의 역할

선잘알(GiftAI) 플랫폼에서 AI 백엔드는 **마이크로서비스(MAS) 아키텍처 원칙**에 따라 메인 백엔드(Main BE)의 OLTP 트랜잭션과 격리되어 **1) 비동기 프로파일링**과 **2) 실시간 대화형 AI 에이전트 스트리밍**을 전담합니다.

```mermaid
flowchart TB
    subgraph ClientLayer["클라이언트 계층 (FE)"]
        Client["웹 / 모바일 클라이언트"]
    end

    subgraph BELayer["메인 백엔드 계층 (Main BE) — DB 전체 관리"]
        Gateway["API Gateway / Rate Limiter<br/>1분 3회 쿼터 제한"]
        ServingEngine["1차 추천 서빙 엔진<br/>Zero-AI 10ms"]
        ProductExport["상품 전체 export API<br/>GET /internal/v1/ai/products/export"]
        BE_DB[("Backend 상품 DB<br/>users, products, categories,<br/>recipient_profile_caches")]
    end

    subgraph AILayer["AI 계층"]
        AICtrl["AI Router<br/>FastAPI"]
        AIAgent["AI Agent<br/>Tool Calling ReAct"]
        Gatekeeper["Gatekeeper 가드레일<br/>유해 / 잡담 / PII 차단"]
        LLM["Model-Agnostic LLM Engine<br/>사유 생성 및 스트리밍"]
        Embedding["Embedding Engine<br/>AI 선택 모델"]
        AIChatDB[("AI PostgreSQL<br/>conversations, turns,<br/>turn_events, turn_jobs")]
        IndexWorker["상품 색인 Worker"]
        AISearchDB[("AI PostgreSQL + pgvector<br/>product_documents, embeddings")]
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
    AIAgent --> AISearchDB

    IndexWorker -->|"필요할 때 전체 상품 요청"| ProductExport
    IndexWorker --> Embedding
    IndexWorker --> AISearchDB

    AICtrl -->|"비동기 콜백<br/>POST /profile-cache"| Gateway
```

---

# 2. 핵심 아키텍처 설계 원칙 (DR-001 ~ DR-015)

| 의사결정 ID | 설계 결정 항목 | 핵심 내용 및 채택 사유 |
|:---:|:---|:---|
| **DR-001** | **상태 관리 방식** | **Stateful**: AI PostgreSQL에 Conversation, Turn, 저장형 SSE 이벤트와 작업 상태를 보관 |
| **DR-002** | **프레임워크** | **Model-Agnostic 추상화**: 특정 모델 종속 없이 환경변수로 교체 가능한 유연한 인터페이스 |
| **DR-003** | **상품 데이터 접근** | AI는 Backend 상품 DB에 직접 접속하지 않고 전체 export API로 상품을 받아 자체 검색 DB를 갱신 |
| **DR-004** | **모델 선정** | 팀원 벤치마크 평가 진행 중으로, 코드 및 명세에서 모델명을 환경변수로 격리 |
| **DR-005** | **비선호 상품 처리** | **Soft Penalty (-0.2점 감점)**: 목록에서 완전 배제하지 않고 순위만 낮추며, 선물하기 클릭 시 BE 경고 모달 노출 |
| **DR-006** | **동시성 제어** | **낙관적 락 (`source_version`)**: 비동기 프로파일링 중 취향 재수정 시 409 Conflict로 Stale Data 덮어쓰기 방어 |
| **DR-007** | **채팅 보존** | 채팅 만료 기간은 AI 운영 설정으로 관리하며 공개 API 응답에 고정 TTL을 노출하지 않음 |
| **DR-008** | **상품 벡터 저장소** | AI PostgreSQL의 `ai_search.product_documents`와 pgvector에서 검색용 복제본과 embedding 관리 |
| **DR-009** | **추천 카드 개수** | **1~3개 (I-02 준수)**: 화면 와이어프레임 및 FE 렌더링 규격 완벽 일치 |
| **DR-010** | **프로필 벡터 위치** | **BE DB 저장 + AI Redis 세션 시작 시 1회 캐시**: SSOT는 BE에 두고 매 턴 네트워크 통신 비용 제거 |
| **DR-011** | **가중 결합 계산** | AI가 대화와 프로필 정보를 검색 질의로 조합하고 자체 검색 서비스에 전달 |
| **DR-012** | **무효 상품 처리** | AI 검색에서 `available = true`를 필터링하고, FE 카드 표시 때 기존 Backend 상품 API로 현재 상태를 다시 확인 |
| **DR-013** | **EDA 이벤트 방식** | **HTTP Webhook + 전체 페이로드 전달**: 메시지 큐 인프라 구축 오버헤드 제거 및 AI의 BE 역조회 0회 |
| **DR-014** | **Rate Limit / 연타 방지** | **FE 버튼 비활성화 (연타 원천 차단) + BE Gateway Token Bucket (1분 3회 제한)** |
| **DR-015** | **임베딩 모델 일관성** | 상품과 검색 질의 embedding을 AI에서 같은 모델·차원·전처리 방식으로 생성. pgvector는 저장과 유사도 검색만 담당 |

---

# 3. AI 모델 및 파이프라인 알고리즘 설계

### 3.1 동적 대화 태그 누적 갱신 알고리즘
매 턴마다 발신자의 질문을 LLM이 분석하여 슬롯(관계, 상황, 연령대, 예산, 제외조건 등)을 파싱하고 누적합니다:
```
[Turn 1] "30대 동료 집들이 선물 5만원대"
  └─ 대화태그: {관계: 동료, 상황: 집들이, 연령: 30대, 예산: 50000}
[Turn 2] "조명 말고 실용적인 걸로 추천해줘"
  └─ 대화태그: {관계: 동료, 상황: 집들이, 연령: 30대, 예산: 50000, 제외: [조명], 스타일: 실용적}
```

### 3.2 검색 질의 구성

현재 질문과 Conversation에 저장된 예산·상황·선호·제외 조건을 검색 입력으로 구성합니다. 프로필 정보가 준비되어 있으면 참고하고, 없으면 현재 대화만 사용합니다. AI는 이 입력으로 질의 embedding을 한 번 만들고, 가격·카테고리·판매 가능 여부는 SQL filter로 처리합니다.

### 3.3 비선호 Soft Penalty (-0.2) & 실시간 경고 연동
1. **임베딩 쿼리 부정어 분리**: 긍정 선호 태그만 임베딩하여 벡터 반전을 방지.
2. **Soft Penalty (-0.2)**: 비선호 카테고리(`user_no_preferneces`) 상품에 대해 유사도 점수에서 `-0.2`점을 감점.
3. **선물하기 모달 연계**: 발신자가 비선호 상품의 [선물하기] 클릭 시 BE가 경고 모달(`"{수신자}님이 비선호하는 항목입니다. 그래도 이 선물을 보낼까요?"`)을 띄워 자율 선택 유도.

### 3.4 AI 검색의 임베딩 일관성 정책 (DR-015)

pgvector는 embedding을 생성하지 않고 벡터 저장과 유사도 계산만 담당합니다. 상품과 검색 질의는 반드시 같은 모델·차원·전처리 방식으로 embedding해야 합니다.

```text
AI 상품 색인 Worker
  → Backend 전체 상품 export 수신
  → name + brand + category_name + description으로 검색 문자열 생성
  → AI embedding 모델로 상품 embedding 생성
  → AI PostgreSQL ai_search.product_documents에 저장

AI 채팅 Worker
  → 사용자 질의를 같은 embedding 모델로 변환
  → available, 가격, 카테고리 조건 필터
  → AI pgvector 유사도 검색
  → 상위 상품의 product_id로 추천 이유 생성
```

| 항목 | 규칙 |
|:---|:---|
| 상품·질의 모델 | 같은 `embedding_model` 사용 |
| 벡터 차원 | 선택한 모델의 차원 `d`와 `VECTOR(d)` 일치 |
| 상품 전처리 | 필드 순서와 정규화 방식을 고정 |
| 변경 감지 | 검색 문자열과 필터 필드의 `content_hash`가 바뀐 상품만 다시 embedding |
| 모델 교체 | 새 generation으로 전체 재색인한 뒤 교체 |

Backend는 상품 원본을 제공하며 embedding을 생성하거나 pgvector 검색을 실행하지 않습니다.

---

# 4. AI 에이전트 대화 상태 워크플로우 및 Tool 설계

AI 백엔드는 **Tool Calling 기반의 AI 에이전트(Agentic RAG)** 아키텍처를 채택하여, 사용자의 멀티턴 질문 맥락에 따라 필요한 도구(Tool)를 자율적으로 호출하고 실시간으로 응답을 스트리밍합니다.

### 4.1 에이전트 워크플로우 흐름도

```
[발신자 질문 인입]
       │
       ▼
┌─────────────────────────────────┐
│ 1. Gatekeeper 가드레일          │ ──(유해/잡담/PII 감지)──→ [안내 텍스트 출력 → turn.finished]
└─────────────────────────────────┘
       │ (정상 선물 추천 질의)
       ▼
┌─────────────────────────────────┐
│ 2. AI Agent 추론 & Tool 실행    │ ──(정보 결핍 시)──→ [Tool: ask_clarification → turn.finished]
│    (ReAct 루프: 최대 1~2회)     │ ──(검색 필요 시)──→ [Tool: search_products (AI 내부 검색)]
└─────────────────────────────────┘
       │ (후보 상품 1~3개 선정 완료)
       ▼
┌─────────────────────────────────┐
│ 3. LLM 스트리밍 및 카드 방출    │ ──> [answer.delta 토큰 & cards 방출 → turn.finished]
└─────────────────────────────────┘
```

---

### 4.2 에이전트 표준 Tool 3종 정의

| 도구명 (Tool) | 입력 파라미터 | 호출 대상 및 동작 방식 | 반환값 |
|:---|:---|:---|:---|
| **`get_recipient_profile`** | `recipient_id: int` | **Redis 세션 캐시 조회**<br>수신자의 선호/비선호 태그 및 1536d 취향 벡터를 가져옴 | `{"preferred_tags": [...], "profile_vector": [...]}` |
| **`search_products`** | `query: str`<br>`min_price?: int`<br>`max_price?: int`<br>`category_ids?: list`<br>`excluded_product_ids?: list`<br>`limit: 1~3` | **AI 내부 `ProductSearchService` 호출**<br>AI PostgreSQL·pgvector에서 조건과 의미 검색 수행 | `[{"product_id": 1001, "score": 0.89, "source_text": "..."}]` |
| **`ask_clarification`** | `missing_slot: str` | **1회 역질문 생성**<br>관계/상황/예산 중 핵심 정보가 결핍되었을 때 사용자에게 1회 질문 | `{"question": "예산은 어느 정도로 생각하고 계신가요?"}` |

---

### 4.3 에이전트 구현 4대 핵심 주의사항 (PL/PM 통제 가이드)

> ⚠️ **팀원 구현 시 필수 준수 사항**: AI 에이전트 개발 시 아래 4대 프로덕션 안정성 규칙을 반드시 준수해야 합니다.

1. 🚨 **무한 루프 및 레이턴시(응답 지연) 방지**:
   - 에이전트가 도구를 반복 호출하여 응답 시간(TTFT)이 늘어나는 것을 방지하기 위해, **턴당 Tool 호출 횟수를 최대 1~2회(`max_iterations = 2`)로 엄격히 제한**합니다.
   - 선물 추천 질문 인입 시 `search_products` 툴을 1회 호출한 후 즉시 추천 사유 생성으로 넘어가도록 제어합니다.
2. 🚨 **SSE 진행 상태(`progress`) 연계 필수**:
   - 에이전트가 Tool을 실행하는 동안 사용자 화면이 멈춰 보이는 현상을 방지하기 위해, **Tool 호출 즉시 `event: progress` (`"상품을 찾고 있어요..."`)를 먼저 방출**한 후, 토큰 생성이 시작될 때 `event: answer.delta`를 스트리밍합니다.
3. 🚨 **검색 경계 유지**:
   - LLM이 임의 SQL을 만들지는 않습니다. `search_products` Tool은 제한된 입력을 `ProductSearchService`에 전달하고, AI Repository가 정해진 필터와 pgvector 검색만 실행합니다.
4. 🚨 **상품 카드 출력 규격 통제 (1~3개)**:
   - cards block을 만들 때 Pydantic Structured Output 스키마로 **1~3개의 `{product_id, reason}`**만 허용합니다. 추천 상품이 없으면 cards block 없이 답변을 완료할 수 있습니다.

---

# 5. 장애 방어 및 Fallback 전략

1. **상품 색인 갱신 실패 방어**:
   - Backend export 호출이나 embedding 생성이 실패하면 기존 AI 검색 색인을 유지하고 나중에 다시 시도합니다. 실패한 응답으로 기존 색인을 비우지 않습니다.
2. **대화 도중 취향 수정 감지 (Stale Cache 방어)**:
   - 매 턴 시작 시 세션 메타데이터의 `source_version`을 비교(`if redis_version < be_version`). 버전 상향 시 1회 프로필 벡터 재로드.
3. **사용자 추론 중단과 종료 상태 확정**:
   - [생성 중지] 클릭 시 `PUT /turns/{turn_id}/cancellation`을 호출합니다. 완료·취소·실패 중 먼저 저장된 종료 상태를 유지하고, 이미 전송된 답변 조각은 되돌리지 않습니다.

---

# 6. 인프라 및 기술 스택 구성

| 컴포넌트 | 기술 스택 | 주요 용도 및 설정 |
|:---|:---|:---|
| **AI 웹 프레임워크** | Python FastAPI | 비동기 엔드포인트 라우팅, W3C SSE 스트리밍 |
| **대화 상태 엔진** | Tool Calling AI Agent | 세션별 에이전트 ReAct 루프 및 툴 호출 제어 |
| **채팅 상태 저장소** | PostgreSQL | Conversation, Turn, 저장형 SSE 이벤트와 Worker job 보관 |
| **LLM 추론 엔진** | Model-Agnostic LLM | 환경변수(`LLM_MODEL_NAME`)로 교체 가능한 추상화 인터페이스 |
| **임베딩 변환 엔진** | Dense Embedding Engine | AI에서 상품과 검색 질의를 같은 모델·차원으로 변환 |
| **상품 검색 DB** | AI PostgreSQL with pgvector | 상품 검색용 복제본, filter 필드와 embedding 저장 |
| **HTTP 클라이언트** | httpx (Async) | Backend 상품 전체 export API 호출 |

---

# 7. API 엔드포인트 종합 명세

---

### 7.0 엔드포인트 통신 흐름 요약표

아래 `/v1/chat` 경로는 AI가 제공하고 Backend가 호출합니다. FE는 AI를 직접 호출하지 않고 Backend의 `/api/v1/recommendations` 채팅 API만 사용합니다. Backend는 로그인과 Conversation binding을 확인한 뒤 AI 요청을 전달합니다.

| # | Endpoint URI | Method | <small>통신 방향 (주체)</small> | <small>기능 요약</small> | <small>성공</small> | <small>주요 실패</small> |
|:---:|:---|:---:|:---:|:---|:---:|:---|
| 7.1 | `/v1/chat/conversations/{conversation_id}` | `PUT` | **Backend ➔ AI** | <small>Conversation 생성·복구</small> | `201`/`200` | `400`, `401`, `409`, `5xx` |
| 7.2 | `/v1/chat/.../turns/{turn_id}` | `PUT` | **Backend ➔ AI** | <small>질문 접수</small> | `202`/`200` | `400`, `401`, `404`, `409`, `429`, `5xx` |
| 7.3 | `/v1/chat/.../events` | `GET` | **Backend ➔ AI** | <small>저장형 SSE 스트리밍</small> | `200 SSE` | `400`, `401`, `404`, `409`, `5xx` |
| 7.4 | `/v1/chat/.../cancellation` | `PUT` | **Backend ➔ AI** | <small>Turn 취소</small> | `200` | `400`, `401`, `404`, `5xx` |
| 7.6 | `/api/internal/.../extract-and-pool`| `POST` | **Main BE ➔ AI Backend** | <small>EDA 웹훅 비동기 프로파일링</small>| `200` | `400`, `409`, `500` |
| 7.7 | `/internal/v1/ai/products/export` | `GET` | **AI ➔ Backend** | <small>검색용 전체 상품 export</small> | `200` | `401`, `403`, `5xx` |
| 7.8 | `/api/internal/.../health` | `GET` | **Main BE ➔ AI Backend** | <small>서빙 컴포넌트 헬스체크</small> | `200` | `503` |
| 7.9 | `/api/internal/.../profile-cache` | `POST` | **AI Backend ➔ Main BE** | <small>30개 추천 풀 콜백 저장</small> | `200` | `400`, `409`, `500` |

---

### 7.1 `PUT /v1/chat/conversations/{conversation_id}` (대화 생성·복구)

* **통신 방향**: `Backend` ➔ `AI`
* **인증**: `Authorization: Bearer <service_token>`
* **설명**: FE가 만든 Conversation UUID로 대화를 생성합니다. 같은 UUID와 같은 사용자 조합으로 다시 요청하면 현재 Conversation 전체를 반환하므로 생성과 화면 복구에 같은 API를 사용합니다. FE는 AI를 직접 호출하지 않습니다.

#### Request

```http
PUT /v1/chat/conversations/{conversation_id}
Authorization: Bearer <service_token>
Content-Type: application/json

{"sender_id":17,"recipient_id":42}
```

| 위치 | 필드 | 타입·제약 | 설명 |
|:---|:---|:---|:---|
| Path | `conversation_id` | UUID v4 | FE가 생성한 Conversation ID |
| Body | `sender_id` | 1 이상의 안전한 정수 | Backend가 로그인 정보에서 확인한 발신자 ID |
| Body | `recipient_id` | 1 이상의 안전한 정수 | Backend가 확인한 선물 수신자 ID |

#### 성공 응답

```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "turns": []
}
```

| HTTP | 조건 |
|:---:|:---|
| `201` | 새 Conversation 생성 |
| `200` | 같은 UUID·`sender_id`·`recipient_id`의 재요청 또는 상태 복구 |
| `409` | 같은 UUID에 다른 사용자 조합이 이미 저장됨 |

만료된 Conversation은 같은 UUID로 다시 만들지 않습니다. `404`가 반환되면 FE는 새 UUID로 새 대화를 시작합니다.

---

### 7.2 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}` (Turn 접수)

* **통신 방향**: `Backend` ➔ `AI`
* **인증**: `Authorization: Bearer <service_token>`
* **설명**: 질문을 저장하고 비동기 생성 작업을 접수합니다. `turn_id`는 FE가 먼저 생성하므로 응답을 잃어도 같은 ID로 안전하게 재시도할 수 있습니다.

#### Request

```http
PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}
Authorization: Bearer <service_token>
Content-Type: application/json

{"message":"30대 직장 동료 집들이 선물 5만원대로 추천해줘"}
```

| 위치 | 필드 | 타입·제약 | 설명 |
|:---|:---|:---|:---|
| Path | `conversation_id` | UUID v4 | Conversation ID |
| Path | `turn_id` | UUID v4 | FE가 생성한 Turn ID |
| Body | `message` | trim 후 1~200자 | 사용자 질문 원문 |

#### 성공 응답

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "PROCESSING",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "progress_message": "상품을 찾고 있어요...",
  "blocks": [],
  "last_event_id": 0
}
```

| HTTP | 조건 |
|:---:|:---|
| `202` | 새 질문 또는 처리 중인 같은 요청 |
| `200` | 같은 요청이 이미 `COMPLETED`, `CANCELLED`, `FAILED` 중 하나로 종료됨 |
| `409` | 같은 `turn_id`의 질문이 다르거나 다른 Turn이 처리 중임 |

`message`는 사용자 질문이고, AI 답변은 `blocks`에 저장합니다.

---

### 7.3 `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (저장형 SSE)

* **통신 방향**: `Backend` ➔ `AI`
* **인증**: `Authorization: Bearer <service_token>`
* **설명**: AI DB에 저장된 답변 이벤트를 event ID 순서대로 전송합니다. Backend가 같은 SSE를 FE에 중계합니다.

#### Request

```http
GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events?after_event_id=0
Authorization: Bearer <service_token>
Accept: text/event-stream
```

| 위치 | 필드 | 필수 | 타입·제약 | 설명 |
|:---|:---|:---:|:---|:---|
| Path | `conversation_id` | O | UUID v4 | Conversation ID |
| Path | `turn_id` | O | UUID v4 | Turn ID |
| Query | `after_event_id` | X | 0 이상 정수 | 이 값보다 큰 저장 이벤트부터 재생. 생략하면 `0` |

`after_event_id`는 `0`부터 현재 `last_event_id`까지만 허용합니다. 더 큰 값은 `409`입니다.

#### Response headers

```http
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

#### SSE 예시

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

| event | data | 처리 |
|:---|:---|:---|
| `progress` | `{"message": string}` | 진행 문구 전체 교체 |
| `answer.delta` | `{"delta": string}` | 마지막 text block에 이어 붙임 |
| `cards` | `{"products":[{"product_id":number,"reason":string}]}` | 상품 카드 참조 추가 |
| `turn.finished` | 최종 `Turn` | Turn 전체 교체 후 스트림 종료 |

`progress`와 `answer.delta`는 0회 이상, `cards`는 0~1회, `turn.finished`는 마지막에 1회 저장합니다. `cards` 뒤에는 `answer.delta`를 추가하지 않습니다.

AI는 이벤트와 현재 Turn 상태를 같은 DB transaction에 먼저 저장한 뒤 SSE로 전송합니다. 연결이 끊겨도 저장된 이벤트를 다시 보낼 수 있어야 합니다. Backend는 종료 이벤트를 새로 만들지 않고 AI가 보낸 이벤트만 중계합니다.

---

### 7.4 `PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation` (Turn 취소)

* **통신 방향**: `Backend` ➔ `AI`
* **인증**: `Authorization: Bearer <service_token>`
* **Request Body**: 없음

```http
PUT /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancellation
Authorization: Bearer <service_token>
```

#### 성공 응답

```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "blocks": [
    {"type":"text","text":"30대 동료에게 어울리는 "}
  ],
  "last_event_id": 3
}
```

| 상황 | 처리 |
|:---|:---|
| `PROCESSING` | `CANCELLED` 전환 시도 |
| 이미 종료됨 | 기존 종료 상태와 Turn을 그대로 반환 |
| 완료·실패와 동시에 처리됨 | 먼저 DB에 저장된 종료 상태 유지 |

취소 전에 저장한 답변 조각은 남습니다. 늦게 도착한 LLM 결과는 저장하지 않습니다.

---

### 7.5 채팅 공통 응답·오류·복구

#### 응답 모델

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
  | { type: "cards"; products: { product_id: number; reason: string }[] };
```

`turn.finished`의 Turn과 Conversation 복구 응답의 Turn은 같은 구조를 사용합니다. 상품 카드에는 `product_id`와 `reason`만 넣습니다. 상품명, 가격과 이미지는 FE가 기존 Backend 상품 API에서 조회합니다.

#### 오류 응답

```json
{"error":{"message":"요청을 처리할 수 없습니다."}}
```

| HTTP | 의미 |
|:---:|:---|
| `400` | Path·Query·Body 형식 오류 |
| `401` | 서비스 토큰 검증 실패 |
| `404` | Conversation·Turn 없음 또는 만료 |
| `409` | ID·입력 충돌, 동시 Turn 또는 잘못된 cursor |
| `429` | 요청 제한. 같은 UUID로 재시도 가능 |
| `5xx` | AI 오류. 같은 UUID로 재시도 가능 |

#### 연결 복구

1. 연결이 끊기면 마지막으로 반영한 ID를 `after_event_id`로 보내 같은 SSE API에 다시 연결합니다.
2. event ID가 없거나 data를 해석할 수 없으면 Conversation PUT으로 전체 상태를 다시 받습니다.
3. 복구한 Turn이 종료 상태면 스트림을 끝냅니다.
4. `PROCESSING`이면 복구한 `last_event_id`로 SSE에 다시 연결합니다.
5. 화면 종료나 네트워크 단절만으로 Turn을 취소하지 않습니다.

---

### 7.6 `POST /api/internal/v1/ai/profile/extract-and-pool` (비동기 프로파일링 웹훅)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 수신자가 취향을 등록/수정하거나 리뷰를 남겼을 때 메인 BE가 AI로 호출하는 비동기 프로파일링 엔드포인트입니다. LLM이 선호/비선호 태그를 추출하고 AI 내부 상품 검색과 -0.2 Soft Penalty를 거쳐 **30개 사전 추천 풀**을 생성한 뒤 BE에 콜백 저장(7.9절)합니다.

#### 📤 Request Body 예시
```json
{
  "recipient_id": 42,
  "source_version": 2,
  "preference": "따뜻한 느낌의 무드등이나 캔들 좋아해요. 인테리어 소품에 관심 많아요.",
  "disliked_category_ids": [3, 7],
  "reviews": [
    {
      "product_id": 501,
      "rating": 5,
      "review_text": "분위기가 너무 좋아요! 조명이 예쁘게 퍼져서 만족합니다."
    }
  ]
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `recipient_id` | `BIGINT (int)` | 수신자 사용자 ID (`users.user_id`) | 양의 정수 | `42` |
| `source_version` | `Integer` | 취향 등록 시점의 버전 번호 (낙관적 락 키) | 1 이상의 정수 | `2` |
| `preference` | `TEXT (str)` | 수신자 자연어 취향 원문 (`user_preferences.preference`) | 최대 500자 문자열 | `"따뜻한 느낌의 무드등이나 캔들 좋아해요."` |
| `disliked_category_ids`| `Array<int>` | 비선호 카테고리 ID 목록 (`user_no_preferneces`). -0.2 감점 대상 | 최대 5개 정수 배열 | `[3, 7]` |
| `reviews[].rating` | `SMALLINT (int)`| 후기 별점 만족도 | 1~5 정수 (0.5 불가) | `5` |
| `reviews[].review_text`| `VARCHAR (str)` | 후기 텍스트 내용 (`reviews.review_text`) | 최대 300자 문자열 | `"분위기가 너무 좋아요!"` |

#### 📥 Response Body 예시 (`200 OK` 또는 `202 Accepted`)

> **비동기 처리 흐름**: 이 엔드포인트는 작업 접수 확인을 즉시 반환합니다. 실제 프로파일링(LLM 태그 추출 → AI 내부 상품 검색 → 30개 풀 계산)은 백그라운드에서 비동기로 진행됩니다.
> - 처리 **시작 시 (등록 직후)**: `profile_status = "PENDING"` 상태로 BE에 즉시 저장 및 7.6 즉시 응답
> - 처리 **완료 시**: AI가 7.9 콜백 엔드포인트로 `profile_status = "COMPLETED"` + 30개 추천 풀을 BE에 전달
> - Main BE 1차 추천은 `COMPLETED` 상태일 때만 `recommended_product_ids` 풀 사용 (미완료/실패 시 베스트셀러 Fallback)

```json
{
  "recipient_id": 42,
  "source_version": 2,
  "profile_status": "PENDING",
  "message": "프로파일링 분석 작업이 접수되었습니다."
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류(상태 타입) 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `recipient_id` | `BIGINT (int)` | 수신자 사용자 ID (`users.user_id`) | 양의 정수 | `42` |
| `source_version` | `Integer` | 분석 요청된 취향 버전 번호 | 1 이상의 정수 | `2` |
| `profile_status` | `String` | **프로필 분석 접수 상태 (상태 타입)** | 고정값: `"PENDING"`<br>(AI 백그라운드 큐에 분석 작업이 정상 등록되어 대기/처리 중임을 의미) | `"PENDING"` |
| `message` | `String` | 작업 접수 안내 메시지 | 문자열 | `"프로파일링 분석 작업이 접수되었습니다."` |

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

AI는 새 상품이나 내용이 바뀐 상품만 embedding하고 자체 PostgreSQL·pgvector 색인을 갱신합니다. 새 export 목록에 없는 기존 상품 ID는 색인에서 제거합니다. export나 embedding이 실패하면 기존 색인을 유지합니다.

---

### 7.8 `GET /api/internal/v1/ai/health` (서빙 헬스체크)

* **통신 방향**: `Main Backend` / `Kubernetes Probe` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: AI와 외부 LLM, 채팅 DB, 상품 검색 색인의 가동 상태를 점검합니다.

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "status": "healthy",
  "components": {
    "llm_api": "ok",
    "embedding_model": "ok",
    "chat_database": "ok",
    "product_index": "ok"
  },
  "timestamp": "2026-09-03T14:00:00.000Z"
}
```

---

### 7.9 `POST /api/internal/v1/recipients/{recipient_id}/profile-cache` (30개 추천풀 콜백 저장)

* **통신 방향**: `AI Backend (FastAPI)` ➔ `Main Backend (Spring Boot)`
* **엔드포인트 설명**: AI가 계산한 30개 사전 추천 풀과 태그 정보를 메인 BE의 `recipient_profile_caches` 테이블에 저장합니다. 메인 BE는 `WHERE version = :source_version`으로 검증하여 버전이 맞지 않으면 `409 Conflict`로 Stale 결과를 안전하게 버립니다.

#### 📤 Request Body 예시 (AI $\rightarrow$ BE)
```json
{
  "source_version": 2,
  "profile_status": "COMPLETED",
  "preferred_tags": ["인테리어", "감성 조명", "무드등", "캔들"],
  "disliked_tags": ["향수", "식품류"],
  "recommended_product_ids": [1001, 1002, 1005, 1012, 1023, 1045, 1067, 1089, 1102, 1115, 1130, 1142, 1156, 1178, 1190, 1203, 1215, 1230, 1245, 1260, 1278, 1290, 1305, 1320, 1335, 1350, 1368, 1380, 1395, 1410],
  "profile_embedding": [0.0125, -0.0452, 0.0318, 0.0091, "...(1536 dims)"]
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류(상태 타입) 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `source_version` | `Integer` | 분석 기준 취향 버전 (낙관적 락 검증용) | 1 이상의 정수 | `2` |
| `profile_status` | `String` | **프로필 분석 완료 상태 (상태 타입)** | 고정값: `"COMPLETED"`<br>(AI 프로파일링 및 30개 풀 선별이 완료되어 서빙 가능 상태임을 확정) | `"COMPLETED"` |
| `recommended_product_ids`| `Array<int>` | **[Zero-AI 서빙] 10ms 초고속 1차 추천용 상품 풀** | 최대 30개 상품 ID 배열 | `[1001, 1002, 1005, ...]` |
| `profile_embedding` | `Array<float>`| 수신자 기본 취향 벡터 (챗봇 가중 결합 검색용) | 1536차원 실수 배열 | `[0.0125, -0.0452, ...]` |

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "recipient_id": 42,
  "source_version": 2,
  "profile_status": "COMPLETED",
  "saved_at": "2026-09-03T14:05:30.000Z"
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류(상태 타입) 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `recipient_id` | `BIGINT (int)` | 저장 대상 수신자 ID | 양의 정수 | `42` |
| `source_version` | `Integer` | 저장된 프로필 버전 (BE 검증 후 일치한 버전) | 1 이상의 정수 | `2` |
| `profile_status` | `String` | **저장 완료된 프로필 상태 (상태 타입)** | 고정값: `"COMPLETED"` | `"COMPLETED"` |
| `saved_at` | `String` | 콜백 저장 완료 일시 | RFC 3339 타임스탬프 | `"2026-09-03T14:05:30.000Z"` |

#### ⚠️ 실패 응답
| HTTP Status | 에러 코드 (`code`) | 발생 조건 |
|:---:|:---|:---|
| **`400 Bad Request`** | `INVALID_PAYLOAD` | 필드 누락 또는 `recommended_product_ids` 30개 초과 |
| **`409 Conflict`** | `VERSION_CONFLICT` | BE의 현재 버전과 `source_version` 불일치 — Stale 결과 안전 폐기 |
| **`500 Internal Error`** | `DB_WRITE_FAILED` | BE DB 저장 실패 |

---

> **문서 끝** — API 명세 v2.7.0

---

# 8. 팀 공유 — 핵심 설계 선택 근거 (왜 이걸 썼나요?)

> 🙋 **이 섹션은 팀원 여러분을 위한 설명입니다.**  
> 코드를 보다가 _"왜 이걸 썼지?"_ 라는 의문이 생기면 여기서 먼저 확인해주세요.  
> 각 선택지마다 고려했던 대안과 최종 결정 이유를 정리했습니다.

---

## Q1. 왜 AI 에이전트(Tool Calling) 방식을 썼나요?

**우리가 필요로 하는 대화형 서비스:**
```
사용자의 다양한 질문 의도 파악  +  필요한 도구(검색/취향조회/역질문) 자율 호출  +  실시간 SSE 스트리밍
```

| 비교 항목 | 고정형 파이프라인 (Hardcoded) | 단순 LLM 프롬프트 | **Tool Calling AI Agent ✅** |
|:---|:---:|:---:|:---:|
| 질문 유연성 | ❌ 정해진 순서만 실행 | 🟡 환각(Hallucination) 위험 | ✅ 상황에 맞게 알맞은 툴 자율 선택 |
| 기능 확장성 | ❌ 파이프라인 전체 재설계 | ❌ Tool 연동 불가 | ✅ 새 함수(Tool) 추가만으로 즉시 확장 |
| DB/검색 제어 | 🟡 수동 분기 처리 | ❌ 실시간 검색 불가 | ✅ `search_products` 툴이 AI 내부 검색 서비스만 호출 |
| 멀티턴 상태 연계| 🟡 상태 관리 복잡 | ❌ 맥락 망각 | ✅ PostgreSQL의 Conversation 상태와 완료 Turn을 바탕으로 맥락 누적 |

**핵심**: 단순히 고정된 순서로 검색만 하는 것이 아니라, "취향 정보가 뭐였지?", "5만원 이하로 다시 찾아줘" 같은 다양한 맥락의 질문에 에이전트가 `get_recipient_profile`, `search_products` 등 필요한 도구를 선택하여 유연하게 대응합니다.  
동시에 프로덕션 안정성을 위해 **턴당 Tool 호출 횟수를 최대 1~2회로 엄격히 제한**하여 빠른 응답 속도를 유지합니다.

---

## Q2. 왜 Backend 상품 DB를 직접 읽지 않고 export를 받나요?

Backend 상품 DB는 Backend만 직접 접근하는 원본 저장소입니다. AI는 DB 계정이나 테이블 구조에 의존하지 않고, 검색 색인을 갱신하고 싶을 때 다음 API를 호출합니다.

```text
AI 상품 색인 Worker
  → GET /internal/v1/ai/products/export
  → Backend가 현재 전체 상품 반환
  → AI가 자체 PostgreSQL·pgvector 색인 갱신
```

이 구조에서는 Backend가 상품의 원본과 판매 가능 상태를 관리하고, AI가 embedding 모델과 검색 방식을 독립적으로 운영할 수 있습니다. 채팅 카드에는 `product_id`와 추천 이유만 넣고, 화면에 표시할 최신 상품명·가격·이미지는 기존 Backend 상품 API에서 다시 조회합니다.

---

## Q3. 왜 pgvector를 쓰나요? Pinecone이나 Weaviate는요?

AI가 이미 사용하는 PostgreSQL에서 검색용 상품 복제본, 조건 필드와 embedding을 함께 관리할 수 있기 때문입니다. 현재 규모에서는 별도 VectorDB 서비스를 추가하지 않고도 의미 검색과 가격·카테고리·판매 가능 조건을 한 쿼리에서 처리할 수 있습니다.

```sql
SELECT product_id,
       1 - (embedding <=> $query_embedding) AS score
FROM ai_search.product_documents
WHERE available = true
  AND price BETWEEN $min_price AND $max_price
ORDER BY embedding <=> $query_embedding
LIMIT 3;
```

pgvector는 embedding을 생성하지 않습니다. AI의 embedding 모델이 상품과 질의 벡터를 만들고, pgvector는 저장과 유사도 계산을 담당합니다.

---

## Q4. 왜 상품과 질의에 같은 임베딩 모델을 써야 하나요?

서로 다른 모델이나 전처리 방식으로 만든 벡터는 같은 공간에 있지 않으므로 유사도 점수를 비교할 수 없습니다.

```text
상품: AI embedding 모델 A → 상품 벡터
질의: AI embedding 모델 A → 질의 벡터
                         → pgvector 유사도 검색
```

AI는 상품과 질의에 같은 `embedding_model`, 차원, 입력 정규화 방식을 사용합니다. 모델이나 차원이 바뀌면 기존 벡터를 재사용하지 않고 새 generation으로 전체 재색인한 뒤 교체합니다. Backend는 embedding을 생성하지 않습니다.

---

## Q5. 왜 비선호 상품을 아예 빼지 않고 점수만 깎나요? (Soft Penalty)

**하드 배제(완전 제거) 방식의 문제:**
```
수신자가 "식품 싫어요"라고 했는데
발신자는 "그래도 케이크는 괜찮을 것 같아"라고 판단할 수 있음
→ 선택권이 발신자에게 있어야 함
```

**Soft Penalty (-0.2점 감점) 방식:**
- 비선호 상품은 순위만 낮아지고 완전히 사라지지 않음
- 발신자가 [선물하기] 클릭 시 BE가 경고 모달 표시
- 발신자가 [계속 진행] 또는 [다른 선물 선택] 자율 결정

---

## Q6. 왜 상품 카드를 1~3개로 제한하나요?

화면 기획서 `I-02` 와이어프레임의 카드 렌더링 규격이 최대 3개입니다.  
5개 이상 나열하면 오히려 선택이 어려워지는 역설(Decision Fatigue)이 발생합니다.  
LLM에게 "최소한으로 골라서 이유를 충분히 설명하라"는 방향이 UX상 더 효과적입니다.

---

## Q7. 왜 취향 등록 시 AI를 바로 안 부르고 HTTP Webhook 비동기로 하나요?

**만약 동기 방식이라면:**
```
수신자가 취향 저장 클릭
  → Main BE → AI 프로파일링 (LLM 태그 추출 + 벡터 검색 + 30개 계산)
  → 완료까지 3~10초 대기
  → 그제야 BE가 200 OK 응답
→ 사용자가 그 동안 로딩 스피너만 봄 (매우 나쁜 UX)
```

**HTTP Webhook 비동기 방식(현재):**
```
수신자가 취향 저장 클릭
  → Main BE → 0.05초 이내 즉시 200 OK 응답 (profile_status: PENDING)
  → BE가 백그라운드로 AI에 Webhook 발송
  → AI가 비동기로 처리 완료 → BE에 콜백 (profile_status: COMPLETED)
```

Kafka/RabbitMQ 메시지 큐도 고려했지만 12주 일정에 인프라 구축 오버헤드가 너무 컸습니다.

---

## Q8. 왜 상품 export를 채팅마다 호출하지 않나요?

전체 export는 AI 검색 색인을 갱신하기 위한 API이며 개별 채팅 요청의 일부가 아닙니다. 채팅마다 전체 목록을 받으면 같은 데이터를 반복 전송하고 embedding·색인 작업도 불필요하게 늘어납니다.

AI는 검색 데이터를 갱신할 필요가 있을 때 export API를 호출하고, 평소 채팅은 이미 준비된 AI 검색 DB를 사용합니다. 구체적인 호출 주기는 API 계약에 고정하지 않습니다. export나 embedding 생성이 실패하면 기존 색인을 유지하고 나중에 다시 시도합니다.

---

## Q9. 왜 연타 방지를 FE + BE 두 곳에서 하나요?

| 계층 | 역할 | 이유 |
|:---|:---|:---|
| FE | 전송 버튼 즉시 비활성화 | 사용자 실수/빠른 더블클릭 원천 차단 |
| BE Gateway | 1분 3회 Token Bucket | FE를 우회한 API 직접 호출, 악의적 스크립트 방어 |

FE만 하면 API 직접 호출에 무방비, BE만 하면 이미 서버 자원이 소모된 후 차단됩니다.

---

## Q10. 채팅 만료 기간은 어떻게 관리하나요?

Conversation 만료 기간은 AI의 운영 설정으로 관리합니다. 새 Turn을 접수할 때 만료 시각을 갱신하지만, 구체적인 기간은 API 계약에 고정하지 않습니다. 만료된 Conversation은 이전 UUID로 다시 만들지 않고 새 UUID로 새 대화를 시작합니다.

---

> 📌 **더 깊은 결정 배경이 궁금하다면** → [`AI/의사결정기록.md`](./의사결정기록.md)에 DR-001~DR-015 전체 선택지·결정·이유가 상세히 기록되어 있습니다.
