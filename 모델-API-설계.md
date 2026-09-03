# 🧠 [선잘알(GiftAI)] AI 모델 API 설계서

> **문서 버전**: `v2.4.0`  
> **작성일**: 2026-09-03  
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
4. [LangGraph 대화 상태 머신(StateGraph) 설계](#4-langgraph-대화-상태-머신-설계)
5. [장애 방어 및 Fallback 전략](#5-장애-방어-및-fallback-전략)
6. [인프라 및 기술 스택 구성](#6-인프라-및-기술-스택-구성)
7. [API 엔드포인트 종합 명세 (통신 주체 및 5대 필드 명세 완비)](#7-api-엔드포인트-종합-명세)
   - 7.0 [엔드포인트 통신 흐름 요약표](#70-엔드포인트-통신-흐름-요약표)
   - 7.1 [POST] `/v1/chat/conversations` (대화 세션 생성)
   - 7.2 [GET] `/v1/chat/conversations/{conversation_id}` (세션 스냅샷 조회)
   - 7.3 [POST] `/v1/chat/conversations/{conversation_id}/turns` (Turn 생성 및 추론 접수)
   - 7.4 [GET] `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (SSE 스트리밍)
   - 7.5 [POST] `/v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancel` (추론 중단/Abort)
   - 7.6 [POST] `/api/internal/v1/ai/profile/extract-and-pool` (비동기 프로파일링 웹훅)
   - 7.7 [POST] `/api/internal/v1/ai/embeddings` (1536차원 임베딩 변환)
   - 7.8 [GET] `/api/internal/v1/ai/health` (서빙 헬스체크)
   - 7.9 [POST] `/api/internal/v1/products/vector-search` (메인 BE pgvector 검색 위임)
   - 7.10 [POST] `/api/internal/v1/recipients/{recipient_id}/profile-cache` (30개 추천풀 콜백 저장)
8. [팀 공유 — 핵심 설계 선택 근거 (왜 이걸 썼나요?)](#8-팀-공유--핵심-설계-선택-근거-왜-이걸-썼나요)
   - Q1. 왜 LangGraph를 썼나요?
   - Q2. 왜 AI가 VectorDB를 직접 안 쓰고 BE를 거치나요?
   - Q3. 왜 pgvector를 쓰나요?
   - Q4. 왜 임베딩 모델을 양쪽이 맞춰야 하나요?
   - Q5. 왜 비선호 상품을 점수만 깎나요? (Soft Penalty)
   - Q6. 왜 상품 카드를 1~3개로 제한하나요?
   - Q7. 왜 취향 등록 시 비동기 Webhook으로 하나요?
   - Q8. 왜 벡터 검색 timeout이 3초인가요?
   - Q9. 왜 연타 방지를 FE + BE 두 곳에서 하나요?
   - Q10. 왜 대화 세션 TTL이 24시간인가요?

---

# 1. 시스템 개요 및 AI 모델의 역할

선잘알(GiftAI) 플랫폼에서 AI 백엔드는 **마이크로서비스(MAS) 아키텍처 원칙**에 따라 메인 백엔드(Main BE)의 OLTP 트랜잭션과 격리되어 **1) 비동기 프로파일링**과 **2) 실시간 대화형 챗봇 스트리밍**을 전담합니다.

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   Main Backend (Spring Boot)                                │
│  ┌─────────────────────────┐   ┌────────────────────────┐   ┌────────────────────────────┐  │
│  │ 1차 추천 서빙 (Zero-AI)  │   │  선물하기 경고 모달    │   │ EDA 이벤트 웹훅 발송       │  │
│  └─────────────────────────┘   └────────────────────────┘   └────────────────────────────┘  │
│               │                             │                              │ (HTTP Webhook) │
│               ▼                             ▼                              ▼                │
│  ┌───────────────────────────────────────────────────────────────────────────────────────┐  │
│  │                    Main RDBMS & VectorDB (PostgreSQL with pgvector)                   │  │
│  │  users, products, categories, product_images, user_preferences, user_no_preferneces,   │  │
│  │  gift_histories, reviews, product_embeddings (BE 전담 관리)                            │  │
│  └───────────────────────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────┬──────────────────────────────────────────────┘
                                               │ (Service Token / Internal API)
                                               ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                 AI Backend (FastAPI / Agent)                                │
│  ┌─────────────────────────┐   ┌────────────────────────┐   ┌────────────────────────────┐  │
│  │ AI Router (FastAPI)     │<─>│ Gatekeeper (가드레일)  │<─>│ LangGraph Stateful Agent   │  │
│  └─────────────────────────┘   └────────────────────────┘   └────────────────────────────┘  │
│               │                             │                              │                │
│               ▼                             ▼                              ▼                │
│  ┌─────────────────────────┐   ┌────────────────────────┐   ┌────────────────────────────┐  │
│  │ Model-Agnostic LLM      │   │ Dense Embedding Engine │   │ State Memory (Redis)       │  │
│  │ (토큰 스트리밍/사유생성)│   │ (1536d 벡터 변환)      │   │ (TTL 24h Checkpointer)     │  │
│  └─────────────────────────┘   └────────────────────────┘   └────────────────────────────┘  │
│                                             │                                               │
│                                             ▼ (POST /products/vector-search, Timeout: 3.0s) │
│                                ┌────────────────────────┐                                   │
│                                │ BE 내부 벡터 검색 API  │ ───(BE가 pgvector 검색 실행)      │
│                                └────────────────────────┘                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

# 2. 핵심 아키텍처 설계 원칙 (DR-001 ~ DR-014)

| 의사결정 ID | 설계 결정 항목 | 핵심 내용 및 채택 사유 |
|:---:|:---|:---|
| **DR-001** | **상태 관리 방식** | **Stateful**: LangGraph StateGraph + Redis Checkpointer(TTL 24h)로 멀티턴 대화 맥락 누적 |
| **DR-002** | **프레임워크** | **Model-Agnostic 추상화**: 특정 모델 종속 없이 환경변수로 교체 가능한 유연한 인터페이스 |
| **DR-003** | **VectorDB 접근** | **BE 경유 검색**: AI는 DB에 직접 접근하지 않고 `POST /products/vector-search` API를 호출하여 검색 위임 |
| **DR-004** | **모델 선정** | 팀원 벤치마크 평가 진행 중으로, 코드 및 명세에서 모델명을 환경변수로 격리 |
| **DR-005** | **비선호 상품 처리** | **Soft Penalty (-0.2점 감점)**: 목록에서 완전 배제하지 않고 순위만 낮추며, 선물하기 클릭 시 BE 경고 모달 노출 |
| **DR-006** | **동시성 제어** | **낙관적 락 (`source_version`)**: 비동기 프로파일링 중 취향 재수정 시 409 Conflict로 Stale Data 덮어쓰기 방어 |
| **DR-007** | **시간/버전 3대 필드** | `created_at`(3년 감사/정렬) + `expires_at`(Redis 24h TTL) + `source_version`(낙관적 락) 3종 동시 보존 |
| **DR-008** | **상품 벡터 저장소** | **BE PostgreSQL pgvector 전담**: AI 서버의 `product_embeddings` 테이블 및 DB 드라이버 의존성 제거 |
| **DR-009** | **추천 카드 개수** | **1~3개 (I-02 준수)**: 화면 와이어프레임 및 FE 렌더링 규격 완벽 일치 |
| **DR-010** | **프로필 벡터 위치** | **BE DB 저장 + AI Redis 세션 시작 시 1회 캐시**: SSOT는 BE에 두고 매 턴 네트워크 통신 비용 제거 |
| **DR-011** | **가중 결합 계산** | **AI 백엔드가 직접 계산**: `0.7*turn + 0.3*profile` 계산 후 단일 `query_vector`만 BE에 전송 |
| **DR-012** | **무효 상품 처리** | **BE 서빙 시 실시간 SQL JOIN 필터링**: `quantity > 0 AND deleted_at IS NULL`로 처리하여 AI 연산 오버헤드 방지 |
| **DR-013** | **EDA 이벤트 방식** | **HTTP Webhook + 전체 페이로드 전달**: 메시지 큐 인프라 구축 오버헤드 제거 및 AI의 BE 역조회 0회 |
| **DR-014** | **Rate Limit / 연타 방지** | **FE 버튼 비활성화 (연타 원천 차단) + BE Gateway Token Bucket (1분 3회 제한)** |
| **DR-015** | **임베딩 모델 일관성** | **애플리케이션 레벨 모델 통일**: Main BE(상품 등록)와 AI Backend(챗봇 검색) 양쪽이 반드시 동일한 모델(`EMBEDDING_MODEL` 환경변수)로 임베딩. pgvector는 자체 임베딩 기능 없음 — 저장·검색 전용 |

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

### 3.2 가중 결합 벡터 보간 공식 (Hybrid Vector Interpolation)
$$\vec{V}_{\text{hybrid}} = \alpha \cdot \vec{V}_{\text{turn}} + (1 - \alpha) \cdot \vec{V}_{\text{profile}} \quad (\alpha = 0.7)$$
* **Fallback 조건**: 수신자 프로필이 없거나(`NONE`), 프로파일링 진행 중(`PENDING`)인 경우 $\alpha = 1.0$ (순수 대화 태그 모드)로 자동 전환.

### 3.3 비선호 Soft Penalty (-0.2) & 실시간 경고 연동
1. **임베딩 쿼리 부정어 분리**: 긍정 선호 태그만 임베딩하여 벡터 반전을 방지.
2. **Soft Penalty (-0.2)**: 비선호 카테고리(`user_no_preferneces`) 상품에 대해 유사도 점수에서 `-0.2`점을 감점.
3. **선물하기 모달 연계**: 발신자가 비선호 상품의 [선물하기] 클릭 시 BE가 경고 모달(`"{수신자}님이 비선호하는 항목입니다. 그래도 이 선물을 보낼까요?"`)을 띄워 자율 선택 유도.

### 3.4 임베딩 모델 일관성 정책 (DR-015)

> **pgvector는 자체 임베딩 기능이 없습니다.** 벡터를 저장하고 코사인 유사도(`<=>` 연산자)를 계산하는 역할만 합니다. 임베딩은 반드시 외부에서 생성해야 하며, **생성에 사용한 모델이 다르면 유사도 계산값이 무의미**해집니다.

**유사도 계산 흐름:**
```
[상품 등록 시] Main BE
  상품명 + 설명 텍스트
    → OpenAI text-embedding-3-small (1536d)
    → product_embeddings 테이블에 저장

[챗봇 검색 시] AI Backend
  대화 태그 + 취향 프로필 텍스트
    → OpenAI text-embedding-3-small (1536d) ← 반드시 동일 모델
    → query_vector 생성
    → POST /api/internal/v1/products/vector-search 로 Main BE에 전달

[Main BE pgvector 실행]
  SELECT 1 - (pe.embedding <=> $query_vector::vector) AS similarity_score
  FROM products p JOIN product_embeddings pe ...
  WHERE quantity > 0 AND deleted_at IS NULL AND price BETWEEN $min AND $max
  ORDER BY similarity_score DESC LIMIT 30;
```

**환경변수 통일 규칙 (BE 팀 합의 필수):**

| 환경변수 | 값 | 적용 대상 |
|:---|:---|:---|
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Main BE, AI Backend 공통 |
| `EMBEDDING_DIMENSION` | `1536` | Main BE, AI Backend 공통 |

> ⚠️ **모델 교체 시**: Main BE + AI Backend 동시 배포 필수. `product_embeddings` 테이블 전체 재임베딩 배치 작업 수행 후 서비스 재개.


---

# 4. LangGraph 대화 상태 머신 설계

```
[발신자 질문 인입]
       │
       ▼
┌─────────────────────────────────┐
│ 1. Gatekeeper Node (가드레일)   │ ──(유해/잡담/PII 감지)──→ [안내 텍스트 출력 → turn.completed]
└─────────────────────────────────┘
       │ (정상 선물 추천 질의)
       ▼
┌─────────────────────────────────┐
│ 2. Slot-Inspection Node         │ ──(핵심 정보 결핍 & clar_cnt < 1)──→ [1회 역질문 → turn.completed]
└─────────────────────────────────┘
       │ (정보 충족 / clar_cnt ≥ 1)
       ▼
┌─────────────────────────────────┐
│ 3. Hybrid Search Node           │ ──(BE API 호출: 3.0s Timeout)──→ [결과 0개 시 Honest Fallback]
└─────────────────────────────────┘
       │ (후보 상품 1~3개 선정)
       ▼
┌─────────────────────────────────┐
│ 4. LLM Generation & Stream Node │ ──> [answer.delta 토큰 & cards 방출 → turn.completed]
└─────────────────────────────────┘
```

---

# 5. 장애 방어 및 Fallback 전략

1. **BE 벡터 검색 API 타임아웃 방어 (3.0초)**:
   - `httpx` 타임아웃 **3.0초** 설정. 초과 시 세션 시작 시 캐시한 **30개 사전 추천 풀(`recommended_product_ids`)에서 상위 상품을 꺼내와 서빙(Graceful Fallback)**.
2. **대화 도중 취향 수정 감지 (Stale Cache 방어)**:
   - 매 턴 시작 시 세션 메타데이터의 `source_version`을 비교(`if redis_version < be_version`). 버전 상향 시 1회 프로필 벡터 재로드.
3. **사용자 추론 중단(Abort) 및 상태 롤백**:
   - [생성 중지] 클릭 시 `POST /turns/{id}/cancel`로 LLM 코루틴 즉시 취소 및 State 원자적 롤백.

---

# 6. 인프라 및 기술 스택 구성

| 컴포넌트 | 기술 스택 | 주요 용도 및 설정 |
|:---|:---|:---|
| **AI 웹 프레임워크** | Python FastAPI | 비동기 엔드포인트 라우팅, W3C SSE 스트리밍 |
| **대화 상태 엔진** | LangGraph StateGraph | 세션별 상태 머신 노드 제어, Checkpointer 롤백 |
| **State Memory / 캐시**| Redis | 세션 상태 및 턴 이벤트 저장 (**마지막 턴 기준 TTL 24시간**) |
| **LLM 추론 엔진** | Model-Agnostic LLM | 환경변수(`LLM_MODEL_NAME`)로 교체 가능한 추상화 인터페이스 |
| **임베딩 변환 엔진** | Dense Embedding Engine | 1536차원 텍스트 벡터 변환 (`EMBEDDING_MODEL_NAME`) |
| **Vector DB** | PostgreSQL with pgvector | 메인 BE가 관리하는 상품 벡터 저장소 (AI는 API로 경유) |
| **HTTP 클라이언트** | httpx (Async) | BE 벡터 검색 API 호출 (Timeout: 3.0s) |

---

# 7. API 엔드포인트 종합 명세

---

### 7.0 엔드포인트 통신 흐름 요약표

| # | Endpoint URI | Method | <small>통신 방향 (주체)</small> | <small>기능 요약</small> | <small>성공</small> | <small>주요 실패</small> |
|:---:|:---|:---:|:---:|:---|:---:|:---|
| 7.1 | `/v1/chat/conversations` | `POST` | **Main BE ➔ AI Backend** | <small>1:1 대화 세션 생성 (멱등)</small> | `201`/`200` | `400`, `401`, `500` |
| 7.2 | `/v1/chat/conversations/{id}` | `GET` | **Main BE ➔ AI Backend** | <small>세션 히스토리 전체 조회</small> | `200` | `401`, `404`, `500` |
| 7.3 | `/v1/chat/.../turns` | `POST` | **Main BE ➔ AI Backend** | <small>질문 접수 (202 Accepted)</small> | `202` | `400`, `404`, `409`, `429` |
| 7.4 | `/v1/chat/.../events` | `GET` | **Client/BE ➔ AI Backend**| <small>W3C SSE 실시간 스트리밍</small> | `200 SSE` | `404`, `409`, `500` |
| 7.5 | `/v1/chat/.../cancel` | `POST` | **Main BE ➔ AI Backend** | <small>추론 강제 중단 (Abort)</small> | `200` | `404`, `409`, `500` |
| 7.6 | `/api/internal/.../extract-and-pool`| `POST` | **Main BE ➔ AI Backend** | <small>EDA 웹훅 비동기 프로파일링</small>| `200` | `400`, `409`, `500` |
| 7.7 | `/api/internal/.../embeddings` | `POST` | **Main BE ➔ AI Backend** | <small>1536차원 Dense Vector 변환</small>| `200` | `400`, `401`, `500` |
| 7.8 | `/api/internal/.../health` | `GET` | **Main BE ➔ AI Backend** | <small>서빙 컴포넌트 헬스체크</small> | `200` | `503` |
| 7.9 | `/api/internal/.../vector-search` | `POST` | **AI Backend ➔ Main BE** | <small>pgvector 검색 위임 (3.0s)</small> | `200` | `400`, `500`, `504` |
| 7.10| `/api/internal/.../profile-cache` | `POST` | **AI Backend ➔ Main BE** | <small>30개 추천 풀 콜백 저장</small> | `200` | `400`, `409`, `500` |

---

### 7.1 `POST /v1/chat/conversations` (대화 세션 생성)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 발신자가 선물 추천 채팅 모달에 처음 진입했을 때 발신자(`sender_id`)와 수신자(`recipient_id`) 간의 상담 세션을 초기화하고 Redis에 TTL 24시간 세션을 생성합니다. 동일 세션 ID로 재호출 시 기존 세션을 그대로 반환하는 멱등성(`200 OK`)을 보장합니다.

#### 📤 Request Body 예시
```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "sender_id": 17,
  "recipient_id": 42
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `conversation_id` | `String` | 세션 고유 식별자. 분산 환경에서 재시도 멱등키로 동작 | 표준 UUID v4 형식 문자열 | `"9c90d08e-d057-4d13-91cb-613b7d396a23"` |
| `sender_id` | `BIGINT (int)` | 발신자 사용자 ID (`users.user_id`). 타인 세션 접근 차단(IDOR 방어) | 1 이상의 양의 정수 | `17` |
| `recipient_id` | `BIGINT (int)` | 선물 수신자 ID (`users.user_id`). 취향 프로필 로드 기준 키 | 1 이상의 양의 정수 | `42` |

#### 📥 Response Body 예시 (`201 Created` / `200 OK`)
```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "sender_id": 17,
  "recipient_id": 42,
  "source_version": 1,
  "created_at": "2026-09-03T14:00:00.000Z",
  "expires_at": "2026-09-04T14:00:00.000Z",
  "turns": []
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `conversation_id` | `String` | 생성/확인된 세션 고유 식별자 | UUID v4 문자열 | `"9c90d08e-d057-4d13-91cb-613b7d396a23"` |
| `sender_id` | `BIGINT (int)` | 세션 소유 발신자 ID | 양의 정수 | `17` |
| `recipient_id` | `BIGINT (int)` | 선물 대상 수신자 ID | 양의 정수 | `42` |
| `source_version` | `Integer` | 수신자 프로필 버전 번호 (낙관적 락 동시성 검증 기준) | 1 이상의 정수 | `1` |
| `created_at` | `String` | 세션 최초 생성 일시. 기능정의서(`I-01-1`) 3년 감사 기준 | RFC 3339 타임스탬프 | `"2026-09-03T14:00:00.000Z"` |
| `expires_at` | `String` | 세션 만료 일시. 마지막 턴 접수 후 24시간 Redis TTL 만료 시각 | RFC 3339 타임스탬프 | `"2026-09-04T14:00:00.000Z"` |
| `turns` | `Array<Turn>` | 세션 내 턴 목록. 초기 생성 시 빈 배열 | `Turn` 객체 배열 | `[]` |

#### ⚠️ 실패 응답 (Error Responses)
| HTTP Status | 에러 코드 (`code`) | 발생 조건 및 안내 메시지 (`message`) |
|:---:|:---|:---|
| **`400 Bad Request`** | `INVALID_UUID_FORMAT` | UUID 형식이 아님 (`"conversation_id는 유효한 UUID v4 형식이어야 합니다."`) |
| **`401 Unauthorized`** | `UNAUTHORIZED_SERVICE` | 내부 인증 토큰 변조/누락 (`"내부 서비스 인증 토큰이 유효하지 않습니다."`) |
| **`500 Internal Error`** | `REDIS_CONNECTION_FAILED`| Redis 저장소 연결 두절 (`"일시적인 서버 장애입니다. 잠시 후 다시 시도해주세요."`) |

---

### 7.2 `GET /v1/chat/conversations/{conversation_id}` (세션 스냅샷 조회)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 사용자가 챗봇 모달을 닫았다가 다시 열었을 때(`I-02-1`) 또는 새로고침 시 Redis에서 이전 대화 이력(질문, 답변 텍스트, 상품 카드) 전체를 한 번에 조회하여 UI를 복원합니다.

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "conversation_id": "9c90d08e-d057-4d13-91cb-613b7d396a23",
  "sender_id": 17,
  "recipient_id": 42,
  "source_version": 1,
  "created_at": "2026-09-03T14:00:00.000Z",
  "expires_at": "2026-09-04T14:00:00.000Z",
  "turns": [
    {
      "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
      "status": "COMPLETED",
      "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
      "progress_message": null,
      "blocks": [
        {"type": "text", "text": "30대 동료분의 새로운 보금자리를 축하드려요! 감성 인테리어 조명을 골라보았습니다."},
        {"type": "cards", "products": [{"product_id": 1001, "name": "오로라 크리스탈 무드등 캔들워머", "price": 48000, "currency": "KRW", "image_url": "https://cdn.gift.com/1001.jpg", "detail_url": "https://gift.com/products/1001", "reason": "새로운 보금자리에 따뜻한 무드를 더해줘요"}]}
      ],
      "last_event_id": 5,
      "error": null,
      "created_at": "2026-09-03T14:00:01.000Z"
    }
  ]
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `turns[].turn_id` | `String` | 단일 턴 식별자 | UUID v4 문자열 | `"053c6b82-78e8-4b9c-9879-f1a7d193ef47"` |
| `turns[].status` | `String` | 턴 진행 상태 | `PROCESSING`, `COMPLETED`, `CANCELLED`, `FAILED` | `"COMPLETED"` |
| `turns[].message` | `String` | 발신자 질문 텍스트 원문 | 1자 ~ 2000자 문자열 | `"30대 직장 동료 집들이 선물 5만원대"` |
| `turns[].blocks` | `Array<Block>` | 렌더링 순서대로 누적된 텍스트 및 카드 블록 | `TextBlock` 및 `CardsBlock` 배열 | `[{"type":"text", ...}, {"type":"cards", ...}]` |
| `turns[].last_event_id`| `Integer` | 마지막 발행된 SSE 이벤트 ID | 0 이상의 정수 | `5` |

#### ⚠️ 실패 응답
| HTTP Status | 에러 코드 (`code`) | 발생 조건 |
|:---:|:---|:---|
| **`404 Not Found`** | `CONVERSATION_NOT_FOUND` | 세션 ID가 존재하지 않거나 24시간이 지나 만료됨 |

---

### 7.3 `POST /v1/chat/conversations/{conversation_id}/turns` (Turn 생성 및 추론 접수)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 발신자가 입력한 질문을 접수하여 상태를 `PROCESSING`으로 초기화하고 비동기 추론 큐에 등록합니다. 클라이언트가 즉시 SSE 엔드포인트를 연결할 수 있도록 `202 Accepted`를 즉시 응답합니다.

#### 📤 Request Body 예시
```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘"
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `turn_id` | `String` | 단일 턴 고유 식별자. SSE 구독 및 추론 취소 시 타겟 키 | UUID v4 문자열 | `"053c6b82-78e8-4b9c-9879-f1a7d193ef47"` |
| `message` | `String` | 발신자 자연어 질문 원문. 대화 태그 추출 및 임베딩 텍스트 소스 | 1자 이상 2000자 이하 (UI는 100자 가이드) | `"30대 직장 동료 집들이 선물 5만원대로 추천해줘"` |

#### 📥 Response Body 예시 (`202 Accepted`)
```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "PROCESSING",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "progress_message": "상품을 찾고 있어요...",
  "blocks": [],
  "last_event_id": 0,
  "error": null,
  "created_at": "2026-09-03T14:00:01.000Z"
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `turn_id` | `String` | 등록된 턴 식별자 | UUID v4 문자열 | `"053c6b82-78e8-4b9c-9879-f1a7d193ef47"` |
| `status` | `String` | 턴 진행 상태. FE는 이 동안 전송 버튼을 비활성화함 | 고정값: `"PROCESSING"` | `"PROCESSING"` |
| `progress_message`| `String` | **[I-01-3] 초기 진행 안내 문구** | `"상품을 찾고 있어요..."` | `"상품을 찾고 있어요..."` |

#### ⚠️ 실패 응답
| HTTP Status | 에러 코드 (`code`) | 발생 조건 |
|:---:|:---|:---|
| **`400 Bad Request`** | `INVALID_MESSAGE_LENGTH` | `message`가 공백이거나 2000자 초과 |
| **`404 Not Found`** | `CONVERSATION_NOT_FOUND` | 세션 ID 미존재 또는 만료 |
| **`409 Conflict`** | `TURN_ALREADY_PROCESSING`| 이전 턴이 아직 생성 중인데 새 질문 전송 (연타 방어) |
| **`429 Too Many Requests`**| `RATE_LIMIT_EXCEEDED` | 1분 3회 쿼터 초과 |

---

### 7.4 `GET /v1/chat/conversations/{conversation_id}/turns/{turn_id}/events` (SSE 스트리밍)

* **통신 방향**: `Client (Web/Mobile)` ➔ `Main BE (Gateway)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 7.3절에서 접수된 턴의 실시간 타이핑 텍스트(`answer.delta`), 추천 상품 카드(`cards`), 완료 신호(`turn.completed`)를 W3C SSE 표준 스트림으로 실시간 전송합니다.
* **무손실 재생(Replay)**: 쿼리 파라미터 `after_event_id=N` 전달 시 $N$번 초과의 누락 이벤트만 순서대로 즉시 재생하여 네트워크 단절을 자동 복구합니다.

#### 📋 Query Parameters
| 파라미터명 | 데이터 타입 | 필수 | 쓰임새 및 동작 방식 | 기본값 | 실제 예시 |
|:---|:---:|:---:|:---|:---:|:---|
| `after_event_id` | `Integer` | N | 이 번호 초과의 이벤트부터 수신 (무손실 재생용) | `0` | `2` |

#### 📥 SSE 스트림 출력 예시
```text
id: 1
event: progress
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","message":"상품을 찾고 있어요..."}

id: 2
event: answer.delta
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","delta":"30대 동료분의 새로운 보금자리를 축하드려요! "}

id: 3
event: cards
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","products":[{"product_id":1001,"name":"오로라 크리스탈 무드등 캔들워머","price":48000,"currency":"KRW","image_url":"https://cdn.gift.com/1001.jpg","detail_url":"https://gift.com/products/1001","reason":"새로운 보금자리에 따뜻한 무드를 더해줘요"}]}

id: 4
event: turn.completed
data: {"turn_id":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","blocks":[...],"last_event_id":4}
```

---

### 7.5 `POST /v1/chat/conversations/{conversation_id}/turns/{turn_id}/cancel` (추론 중단 / Abort)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 사용자가 [생성 중지] 버튼을 클릭했을 때, 비동기 GPU/LLM 코루틴을 강제 취소하고 State를 직전 체크포인트로 원자적 롤백합니다.

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "turn_id": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
  "status": "CANCELLED",
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
  "progress_message": null,
  "blocks": [],
  "last_event_id": 2,
  "error": null,
  "created_at": "2026-09-03T14:00:01.000Z"
}
```

---

### 7.6 `POST /api/internal/v1/ai/profile/extract-and-pool` (비동기 프로파일링 웹훅)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 수신자가 취향을 등록/수정하거나 리뷰를 남겼을 때 메인 BE가 AI로 호출하는 비동기 프로파일링 엔드포인트입니다. LLM이 선호/비선호 태그를 추출하고, BE 벡터 검색(7.9절)과 -0.2 Soft Penalty를 거쳐 **30개 사전 추천 풀**을 생성한 뒤 BE에 콜백 저장(7.10절)합니다.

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

#### 📥 Response Body 예시 (`200 OK`)

> **비동기 처리 흐름**: 이 엔드포인트는 `200 OK`를 즉시 반환합니다. 실제 프로파일링(LLM 태그 추출 → 벡터 검색 → 30개 풀 계산)은 백그라운드에서 진행됩니다.  
> - 처리 **시작 시**: `profile_status = "PENDING"` 상태로 BE에 즉시 저장  
> - 처리 **완료 시**: AI가 7.10 엔드포인트로 `profile_status = "READY"` + 30개 풀을 콜백 저장  
> - Main BE 1차 추천은 `READY` 상태일 때만 `recommended_product_ids` 사용

```json
{
  "recipient_id": 42,
  "source_version": 2,
  "profile_status": "READY",
  "preferred_tags": ["인테리어", "감성 조명", "무드등", "캔들"],
  "disliked_tags": ["향수", "식품류"],
  "recommended_product_ids": [1001, 1002, 1005, 1012, 1023, 1045, 1067, 1089, 1102, 1115, 1130, 1142, 1156, 1178, 1190, 1203, 1215, 1230, 1245, 1260, 1278, 1290, 1305, 1320, 1335, 1350, 1368, 1380, 1395, 1410]
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `profile_status` | `String` | 프로필 분석 상태 | `PENDING`, `READY`, `NONE` | `"READY"` |
| `preferred_tags` | `Array<str>` | LLM이 추출한 긍정 선호 스타일 태그 | 문자열 배열 | `["인테리어", "감성 조명", "무드등"]` |
| `disliked_tags` | `Array<str>` | LLM이 추출한 비선호 스타일 태그 | 문자열 배열 | `["향수", "식품류"]` |
| `recommended_product_ids`| `Array<int>` | **[Zero-AI 서빙] 사전 계산된 30개 추천 풀** | 최대 30개 상품 ID 배열 | `[1001, 1002, 1005, ...]` |

---

### 7.7 `POST /api/internal/v1/ai/embeddings` (1536차원 임베딩 변환)

* **통신 방향**: `Main Backend (Spring Boot)` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: 입력 텍스트 배열을 1536차원 부동소수점 Dense Vector로 변환하여 반환합니다.

  > **⚠️ DR-015 주의**: 상품 등록 시 Main BE는 OpenAI Embedding API를 **직접 호출**합니다(AI Backend 장애 격리). 이 엔드포인트는 상품 등록 흐름에서 사용되지 않으며, **관리자 재임베딩 요청 / 내부 테스트 / 운영 도구** 등의 보조 용도로만 사용합니다.

#### 📤 Request Body 예시
```json
{
  "texts": ["오로라 크리스탈 무드등 캔들워머 - 따뜻한 감성 인테리어 조명"],
  "model": "text-embedding-3-small"
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `texts` | `Array<str>` | 임베딩 변환할 텍스트 목록 | 1개 이상의 문자열 배열 | `["오로라 크리스탈 무드등 캔들워머..."]` |
| `model` | `String` | 사용할 임베딩 모델명. **반드시 `EMBEDDING_MODEL` 환경변수와 동일해야 함** (DR-015) | `"text-embedding-3-small"` 고정 권장 | `"text-embedding-3-small"` |

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "embeddings": [
    [0.0125, -0.0452, 0.0318, 0.0091, -0.0211, "...(1536 dims)"]
  ],
  "model": "text-embedding-3-small",
  "dimension": 1536
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `embeddings` | `Array<Array<float>>` | 입력 텍스트 순서대로 대응하는 벡터 배열 | 1536차원 실수 배열의 배열 | `[[0.0125, -0.0452, ...]]` |
| `model` | `String` | 실제로 사용된 임베딩 모델명 | 문자열 | `"text-embedding-3-small"` |
| `dimension` | `Integer` | 벡터 차원 수 | 고정값 `1536` | `1536` |



### 7.8 `GET /api/internal/v1/ai/health` (서빙 헬스체크)

* **통신 방향**: `Main Backend` / `Kubernetes Probe` ➔ `AI Backend (FastAPI)`
* **엔드포인트 설명**: AI 백엔드 및 외부 연동 컴포넌트(LLM, Redis, BE 벡터 검색)의 가동 상태를 점검합니다.

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "status": "healthy",
  "components": {
    "llm_api": "ok",
    "embedding_api": "ok",
    "redis_checkpointer": "ok",
    "be_vector_search_api": "ok"
  },
  "timestamp": "2026-09-03T14:00:00.000Z"
}
```

---

### 7.9 `POST /api/internal/v1/products/vector-search` (메인 BE pgvector 검색 위임 API)

* **통신 방향**: `AI Backend (FastAPI)` ➔ `Main Backend (Spring Boot)`
* **엔드포인트 설명**: AI가 보낸 `query_vector`를 메인 BE가 pgvector로 검색하고, `quantity > 0 AND deleted_at IS NULL` 및 가격 필터를 적용하여 상위 후보군을 반환합니다.
* **타임아웃**: **`3.0초`** (초과 시 AI는 30개 사전 추천 풀에서 자동 Fallback 서빙)

#### 📤 Request Body 예시 (AI $\rightarrow$ BE)
```json
{
  "query_vector": [0.0125, -0.0452, 0.0318, 0.0091, "...(1536 dims)"],
  "limit": 150,
  "min_price": 30000,
  "max_price": 70000,
  "exclude_category_ids": [3, 7]
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `query_vector` | `Array<float>` | AI가 계산한 1536차원 검색 쿼리 벡터 | 1536개 실수 배열 | `[0.0125, -0.0452, ...]` |
| `limit` | `Integer` | 반환 후보 수. **5배 오버페칭(150개)** — Soft Penalty(-0.2) 적용 후에도 최종 1~3개 선정에 충분한 후보군 확보용 | 1 ~ 300 정수 | `150` |
| `min_price` | `Integer` | 최소 예산 하한선 필터 | 0 이상의 정수 | `30000` |
| `max_price` | `Integer` | 최대 예산 상한선 필터 | 0 이상의 정수 | `70000` |
| `exclude_category_ids`| `Array<int>` | 제외 카테고리 ID 목록 | 카테고리 정수 배열 | `[3, 7]` |

#### 📥 Response Body 예시 (BE $\rightarrow$ AI, `200 OK`)
```json
{
  "products": [
    {
      "product_id": 1001,
      "name": "오로라 크리스탈 무드등 캔들워머",
      "price": 48000,
      "category_id": 5,
      "image_url": "https://cdn.gift.com/1001.jpg",
      "similarity_score": 0.892
    },
    {
      "product_id": 2005,
      "name": "핸드메이드 아로마 디퓨저 세트",
      "price": 35000,
      "category_id": 5,
      "image_url": "https://cdn.gift.com/2005.jpg",
      "similarity_score": 0.847
    }
  ],
  "total": 150
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `product_id` | `BIGINT (int)` | 상품 식별자 (`products.product_id`) | 양의 정수 | `1001` |
| `name` | `VARCHAR (str)`| 상품명 (`products.name`) | 최대 255자 문자열 | `"오로라 크리스탈 무드등 캔들워머"` |
| `price` | `NUMERIC (int)`| 현재 판매 가격 (`products.price`) | 0 이상의 정수 | `48000` |
| `category_id` | `BIGINT (int)` | 카테고리 ID (`products.category_id`) | 양의 정수 | `5` |
| `image_url` | `String \| null`| 대표 이미지 CDN URL | URL 문자열 | `"https://cdn.gift.com/1001.jpg"` |
| `similarity_score`| `Float` | **Cosine 유사도 스코어** | 0.0 ~ 1.0 실수 | `0.892` |

---

### 7.10 `POST /api/internal/v1/recipients/{recipient_id}/profile-cache` (30개 추천풀 콜백 저장)

* **통신 방향**: `AI Backend (FastAPI)` ➔ `Main Backend (Spring Boot)`
* **엔드포인트 설명**: AI가 계산한 30개 사전 추천 풀과 태그 정보를 메인 BE의 `recipient_profile_caches` 테이블에 저장합니다. 메인 BE는 `WHERE version = :source_version`으로 검증하여 버전이 맞지 않으면 `409 Conflict`로 Stale 결과를 안전하게 버립니다.

#### 📤 Request Body 예시 (AI $\rightarrow$ BE)
```json
{
  "source_version": 2,
  "profile_status": "READY",
  "preferred_tags": ["인테리어", "감성 조명", "무드등", "캔들"],
  "disliked_tags": ["향수", "식품류"],
  "recommended_product_ids": [1001, 1002, 1005, 1012, 1023, 1045, 1067, 1089, 1102, 1115, 1130, 1142, 1156, 1178, 1190, 1203, 1215, 1230, 1245, 1260, 1278, 1290, 1305, 1320, 1335, 1350, 1368, 1380, 1395, 1410],
  "profile_embedding": [0.0125, -0.0452, 0.0318, 0.0091, "...(1536 dims)"]
}
```

#### 📋 Request 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `source_version` | `Integer` | 분석 기준 취향 버전 (낙관적 락 검증용) | 1 이상의 정수 | `2` |
| `profile_status` | `String` | 프로필 분석 상태 | `READY` | `"READY"` |
| `recommended_product_ids`| `Array<int>` | **[Zero-AI 서빙] 10ms 초고속 1차 추천용 상품 풀** | 최대 30개 상품 ID 배열 | `[1001, 1002, 1005, ...]` |
| `profile_embedding` | `Array<float>`| 수신자 기본 취향 벡터 (챗봇 가중 결합 검색용) | 1536차원 실수 배열 | `[0.0125, -0.0452, ...]` |

#### 📥 Response Body 예시 (`200 OK`)
```json
{
  "recipient_id": 42,
  "source_version": 2,
  "profile_status": "READY",
  "saved_at": "2026-09-03T14:05:30.000Z"
}
```

#### 📋 Response 필드 상세 명세표
| 필드명 | 데이터 타입 | 쓰임새 및 동작 방식 | 값의 종류 및 제약 | 실제 예시 |
|:---|:---:|:---|:---|:---|
| `recipient_id` | `BIGINT (int)` | 저장 대상 수신자 ID | 양의 정수 | `42` |
| `source_version` | `Integer` | 저장된 프로필 버전 (BE 검증 후 일치한 버전) | 1 이상의 정수 | `2` |
| `profile_status` | `String` | 저장 완료된 프로필 상태 | 고정값: `"READY"` | `"READY"` |
| `saved_at` | `String` | 콜백 저장 완료 일시 | RFC 3339 타임스탬프 | `"2026-09-03T14:05:30.000Z"` |

#### ⚠️ 실패 응답
| HTTP Status | 에러 코드 (`code`) | 발생 조건 |
|:---:|:---|:---|
| **`400 Bad Request`** | `INVALID_PAYLOAD` | 필드 누락 또는 `recommended_product_ids` 30개 초과 |
| **`409 Conflict`** | `VERSION_CONFLICT` | BE의 현재 버전과 `source_version` 불일치 — Stale 결과 안전 폐기 |
| **`500 Internal Error`** | `DB_WRITE_FAILED` | BE DB 저장 실패 |

---

> **문서 끝** — 모든 엔드포인트(7.1 ~ 7.10) 명세 완비 (`v2.4.0`)

---

# 8. 팀 공유 — 핵심 설계 선택 근거 (왜 이걸 썼나요?)

> 🙋 **이 섹션은 팀원 여러분을 위한 설명입니다.**  
> 코드를 보다가 _"왜 이걸 썼지?"_ 라는 의문이 생기면 여기서 먼저 확인해주세요.  
> 각 선택지마다 고려했던 대안과 최종 결정 이유를 정리했습니다.

---

## Q1. 왜 LangGraph를 썼나요? CrewAI나 자체 구현은요?

**우리가 동시에 필요한 것:**
```
멀티턴 대화 상태 유지  +  실시간 SSE 스트리밍  +  [생성 중지] Abort 롤백
```

| 비교 항목 | 자체 구현 | CrewAI | AutoGen | **LangGraph ✅** |
|:---|:---:|:---:|:---:|:---:|
| 멀티턴 상태 관리 | 직접 설계 | ❌ 멀티에이전트 협업용 | ❌ 코드 생성용 | ✅ StateGraph 기본 제공 |
| Redis 체크포인터 | 직접 구현 | ❌ 없음 | ❌ 없음 | ✅ 공식 지원 |
| SSE 토큰 스트리밍 | 직접 구현 | ⚠️ 별도 작업 | ⚠️ 별도 작업 | ✅ `.astream()` 기본 제공 |
| Abort + 롤백 | 직접 구현 | ❌ 없음 | ❌ 없음 | ✅ 코루틴 취소 + 롤백 |
| 12주 내 현실성 | ❌ 수 주 추가 | 🟡 용도 불일치 | 🟡 용도 불일치 | ✅ 즉시 시작 가능 |

**핵심**: 우리 서비스 흐름 `가드레일 → 역질문 → 검색 → 생성`이 LangGraph의 `Node → Node → Node → END` 구조와 1:1 대응됩니다.  
CrewAI/AutoGen은 여러 에이전트가 서로 대화하는 구조라 우리와 맞지 않습니다.

> 💡 **나중에 바꾸고 싶다면?** FastAPI Router와 에이전트 로직 사이에 Agent Interface 추상 계층을 두면, LangGraph를 교체해도 BE/FE API 스펙(7.1~7.10)은 그대로입니다.

---

## Q2. 왜 AI가 VectorDB를 직접 안 쓰고 BE를 거치나요?

**만약 AI가 pgvector를 직접 쿼리한다면:**
```
AI 서버에 PostgreSQL 드라이버 + DB 커넥션 풀 + SQL 빌더가 필요
→ AI 서버가 DB 비밀번호와 접속 정보를 직접 보유
→ 품절/삭제 같은 비즈니스 필터 로직이 AI 서버에 중복 존재
→ DB 스키마 변경 시 BE + AI 양쪽 다 수정
```

**BE 경유 방식(현재):**
```
AI → POST /api/internal/v1/products/vector-search → Main BE → pgvector
```
- DB 접근 권한이 BE 한 곳에만 집중 (보안)
- `quantity > 0 AND deleted_at IS NULL` 필터 로직이 BE에만 존재 (단일 책임)
- AI는 `query_vector`만 보내면 됨

---

## Q3. 왜 pgvector를 쓰나요? Pinecone이나 Weaviate는요?

**pgvector의 핵심 강점:**
```sql
-- 벡터 유사도 검색과 비즈니스 필터를 SQL 한 방에 처리
SELECT product_id, 1 - (embedding <=> $query_vector) AS score
FROM products JOIN product_embeddings USING (product_id)
WHERE quantity > 0 AND deleted_at IS NULL AND price BETWEEN $min AND $max
ORDER BY score DESC LIMIT 30;
```

Pinecone/Weaviate 등 전용 벡터DB를 쓰면:
- 별도 서버 운영 필요 (추가 인프라 비용)
- 벡터 검색 후 가격/재고 필터를 다시 SQL로 조회해야 함 (2-step)
- 12주 일정에서 과도한 설정 오버헤드

> pgvector는 임베딩을 직접 하지 않습니다. 벡터 저장 + 유사도 계산만 합니다.

---

## Q4. 왜 임베딩 모델을 AI 서버에서만 안 하고, BE도 같은 모델을 써야 하나요?

pgvector는 **저장된 벡터와 검색 쿼리 벡터가 같은 모델로 만들어진 경우에만** 유사도 계산이 의미 있습니다.

```
상품 등록 시: "무드등 캔들워머" → 모델 A → [0.12, -0.33, ...] → pgvector 저장
챗봇 검색 시: "집들이 선물"    → 모델 B → [0.87,  0.22, ...] → pgvector 검색

모델 A ≠ 모델 B → 계산값이 쓰레기 → 완전 엉뚱한 상품 추천
```

**해결**: `EMBEDDING_MODEL=text-embedding-3-small` 환경변수를 Main BE와 AI Backend 양쪽에서 동일하게 사용합니다.  
모델을 바꾸면 `product_embeddings` 테이블 전체 재임베딩이 필요합니다.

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
  → AI가 비동기로 처리 완료 → BE에 콜백 (profile_status: READY)
```

Kafka/RabbitMQ 메시지 큐도 고려했지만 12주 일정에 인프라 구축 오버헤드가 너무 컸습니다.

---

## Q8. 왜 벡터 검색 timeout을 3초로 잡았나요?

1초는 너무 빡빡하고(네트워크 지연 + DB 인덱스 탐색 시간 고려),  
5초는 사용자가 "멈춘 건가?" 하고 느낄 수 있는 임계점입니다.  
3초 초과 시에는 세션 시작 시 캐시된 **30개 사전 추천 풀**에서 Fallback 서빙합니다.

---

## Q9. 왜 연타 방지를 FE + BE 두 곳에서 하나요?

| 계층 | 역할 | 이유 |
|:---|:---|:---|
| FE | 전송 버튼 즉시 비활성화 | 사용자 실수/빠른 더블클릭 원천 차단 |
| BE Gateway | 1분 3회 Token Bucket | FE를 우회한 API 직접 호출, 악의적 스크립트 방어 |

FE만 하면 API 직접 호출에 무방비, BE만 하면 이미 서버 자원이 소모된 후 차단됩니다.

---

## Q10. 왜 대화 세션 TTL이 24시간인가요?

화면 기획서 `I-01-1`에 "챗봇 대화 이력은 당일 내 유지"라고 명시되어 있습니다.  
Redis TTL은 **마지막 턴 접수 시점**마다 갱신되므로, 대화를 계속하는 한 세션이 만료되지 않습니다.  
24시간 완전 미사용 시에만 자동 만료됩니다.

---

> 📌 **더 깊은 결정 배경이 궁금하다면** → [`AI/의사결정기록.md`](../의사결정기록.md)에 DR-001~DR-015 전체 선택지·결정·이유가 상세히 기록되어 있습니다.
