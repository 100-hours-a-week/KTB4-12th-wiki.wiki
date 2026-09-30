# 풀스택 AI 기능 연동 명세 v1

| 항목 | 내용 |
|---|---|
| 작성자 | Dylan |
| 계약 기준일 | 2026-09-09, camelCase |
| 문서 정리 | 2026-09-30, 현재 구현·테스트 환경·연동 준비 조건 반영 |
| 대상 | FE·Backend 구현 담당자 |
| 범위 | 채팅 API·SSE, 상품·카테고리 동기화, Backend DB 반영 요청, 선택적 취향 조회 |

AI 채팅 연동과 상품 export는 이 문서를 기준으로 합니다. 로그인, 친구, 일반 상품 조회처럼 이미 있는 기능은 각 도메인 명세를 따릅니다. AI 내부 실행·저장·검색 인덱스는 풀스택 범위에 포함하지 않습니다. 별도 Worker·DB Queue·pgvector 도입을 요구하는 문서가 아닙니다.

## 현재 연동 상태 · 2026-09-30

**AI 서버에 직접 연결하는 시험은 가능하지만, 제품 FE → Backend → AI 통합 완료를 뜻하지 않습니다.** 아래 Backend 공개 경로·binding·export는 구현 계약이며 배포된 API 목록이 아닙니다.

| 구분 | 확인된 범위와 남은 일 |
|---|---|
| AI 채팅 | 네 API, PostgreSQL 대화·이벤트 저장, SSE 복구·취소 구현. 실제 서비스 프록시 환경의 검증은 별도 |
| FE·Backend | 원격 `develop` FE `b8dc80a`, BE `d3f0f2c`에서 채팅 화면·채팅 컨트롤러·SSE 중계·상품 export 경로를 찾지 못함. 다른 작업 브랜치·운영 배포 상태까지 확인한 것은 아님 |
| 상품 데이터 | 파일 snapshot 기반 검색기와 export 갱신 도구 준비. 실제 Backend export·카테고리 인증 및 상품 ID 일치 확인 필요 |
| 수신자 취향 | AI 조회 어댑터 준비. 9월 29일 검증 기록상 HF의 실사용자 연결은 비활성. v2 기본 채팅의 필수 선행조건 아님 |

### 연결 테스트 환경

| 환경 | API origin | 용도 |
|---|---|---|
| 실제 모델 | `https://wjo-ai-chat-demo.hf.space` | 실제 검색·모델 응답과 추천 품질 확인. [연결 안내·클라이언트](https://wjo-ai-chat-demo.hf.space/guide) |
| 고정 응답 Mock | `https://wjo-ai-chat-mock.hf.space` | 모델 호출 없이 API·SSE·오류·취소 반복 시험. [시나리오·클라이언트](https://wjo-ai-chat-mock.hf.space/guide) |

두 환경의 기본 네 API와 `{message}` 요청·SSE 계약은 같습니다. 웹·문서는 팀 접속 인증, API는 서비스 Bearer 토큰이 필요하며 토큰은 Backend에만 보관합니다. 각 `/guide/backend-client.py`에서 인증 후 독립 Python 클라이언트를 받을 수 있습니다. `/demo/*`는 AI 팀용 화면 경로로 제품 Backend 연동 대상이 아닙니다.

Mock 질문은 `/mock cards`, `/mock text`, `/mock no_match`, `/mock slow`, `/mock failed`입니다. `/healthz`의 `mode: mock`을 먼저 확인합니다. Mock은 별도 테스트 DB를 사용하며 가상 상품 ID를 반환하므로 실제 상품 상세 조회·추천 품질의 검증 자료로 쓰지 않습니다. 실제 모델 서버도 검색 snapshot의 상품 ID와 현재 Backend DB가 일치하는지 대조해야 합니다.

HF에서는 간헐적 HTML `502/503`이 관측됐습니다. 게이트웨이 오류가 항상 공통 JSON 형식이라고 가정하지 않고, 응답 유실 시 원래 UUID·질문으로 복구합니다. 현재 시험 환경을 운영 가용성·부하 검증 완료로 안내하지 않습니다.

## 빠른 찾기

- [먼저 보는 구현 범위](#1-먼저-보는-구현-범위)
- [용어와 공통 모델](#2-용어와-공통-모델)
- [Backend가 제공하는 채팅 API](#3-backend가-제공하는-채팅-api)
- [Backend가 호출하는 AI API](#4-backend가-호출하는-ai-api)
- [SSE 이벤트와 FE 처리](#5-sse-이벤트와-fe-처리)
- [상품 전체 동기화](#6-상품-전체-동기화)
- [Backend DB 반영](#7-backend-db-반영)
- [구현 확인표](#8-구현-확인표)
- [선택적 수신자 취향 연결](#9-선택적-수신자-취향-연결)

## 1. 먼저 보는 구현 범위

### 풀스택에서 제공하는 API

| 호출 주체 | Method | Backend endpoint | 용도 |
|---|---|---|---|
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversationId}` | 대화 생성·복구 |
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversationId}/turns/{turnId}` | 질문 접수·상태 조회 |
| FE | `GET` | `/api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/events` | 답변 이벤트 구독·재생 |
| FE | `PUT` | `/api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/cancellation` | 답변 생성 취소 |
| AI | `GET` | `/internal/v1/ai/products/export` | 전체 상품 동기화 |

검색기에는 위 export와 함께 카테고리 계층 자료가 필요합니다(§6.2). 서비스 인증 경로는 Backend와 확인해야 합니다. 선택적 수신자 프로필 조회는 §9에서 별도로 다룹니다. 경로의 `/api` 접두사가 프록시에서 제거되는지 확인하고, 외부 URL과 Backend 컨트롤러 경로를 구분합니다.

Backend는 위 API와 함께 AI의 `/v1/chat` API를 호출하는 연동 코드를 둡니다. 채팅 실행과 SSE 이벤트 생성은 AI가 담당합니다.

### 채팅 요청 흐름

```mermaid
sequenceDiagram
    title AI 채팅 요청과 SSE 흐름
    autonumber
    participant FE
    participant BE as Backend
    participant AI

    FE->>BE: 대화 생성·복구
    BE->>BE: 사용자 확인, binding 저장
    BE->>AI: 대화 생성·복구
    AI-->>BE: {message, data: Conversation}
    BE-->>FE: {message, data: Conversation}
    FE->>BE: 질문 접수
    BE->>AI: 질문 접수
    AI-->>BE: {message, data: Turn}
    BE-->>FE: {message, data: Turn}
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
| AI → Backend 인증 | 상품·카테고리 동기화와 선택적 프로필 조회의 서비스 인증. 카테고리 조회의 허용 경로·토큰 검증 방식은 합의 필요 |
| 채팅의 상품 데이터 | `productId`, `reason` |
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
| `conversationId` | UUID v4 | FE | 채팅방 생성과 재시도에 같은 값 사용 |
| `turnId` | UUID v4 | FE | 질문 접수와 재시도에 같은 값 사용 |
| `senderUserId` | 안전한 양의 정수 | Backend | 로그인 사용자 ID, AI 요청에만 포함 |
| `recipientUserId` | 안전한 양의 정수 | FE 입력 | 선물을 받을 사용자 ID, Backend가 확인 |
| `productId` | 안전한 양의 정수 | Backend | 상품 ID |
| `categoryId` | 안전한 양의 정수 | Backend | 카테고리 ID |
| `message` | 문자열 | FE | trim 후 1자 이상 200자 이하 |
| `afterEventId` | 0 이상 정수 | FE | 마지막으로 반영한 SSE event ID, 생략하면 `0` |

JSON 필드는 `camelCase`를 사용합니다. 정의하지 않은 요청 필드는 허용하지 않습니다.

#### 입력 처리

| 항목 | 규칙 |
|---|---|
| 길이 | `message`: trim 후 1자 이상 200자 이하. `reason`: 1자 이상 200자 이하. 카드 상품은 최대 3개 |
| 계산 기준 | Unicode code point 수. FE는 trim한 문자열에 `Array.from(text).length` 적용 |
| 초과 입력 | 자동으로 자르지 않고 HTTP `400` 반환 |

### 연동 표기와 응답 규칙

| 구분 | 형식·읽는 위치 |
|---|---|
| 일반 HTTP 성공 | `{message, data}`. Conversation·Turn은 `response.data`, 복구한 Turn은 `response.data.turns[]` |
| HTTP 오류 | `{message, error: {code, traceId}}` |
| SSE | 이벤트별 `data`를 그대로 전송. HTTP 성공 응답 형식으로 감싸지 않음 |
| `turn.finished` | 최종 Turn 자체. 같은 시점의 HTTP 복구 응답 안 Turn과 동일 |
| Turn 생성 실패 | Turn 내부의 `error: {message}`. HTTP 오류 응답과 구분 |
| 두 `message` 필드 | 성공 응답 최상위 `message`는 처리 안내, `data.message`는 사용자 질문 |

FE ↔ Backend ↔ AI의 JSON과 Query는 **camelCase**입니다. Python 변수와 DB 컬럼은 snake_case를 유지하고 직렬화 경계에서 매핑합니다. `senderUserId`와 `recipientUserId`는 각각 로그인 사용자와 수신자의 `users.id`이며, 친구 관계의 `friendId`가 아닙니다.

Backend는 AI의 성공 응답을 다시 감싸지 않고 한 번만 전달합니다. SSE의 이벤트 이름·`id`·순서는 그대로 유지합니다.

<details>
<summary>2026-09-08 camelCase 전환 시 확인할 사항</summary>

이 개정은 이전 snake_case 클라이언트와 호환되지 않습니다. 구 필드와 신 필드를 동시에 보내거나 구 Query를 무시해 `0`으로 처리하지 않습니다. FE·Backend·AI의 요청 작성, 응답 파싱, 저장된 SSE JSON을 함께 전환해야 합니다. DB 컬럼 변경이나 상대 팀 구현·배포 완료를 뜻하지 않습니다.

</details>

### 공통 응답 필드

아래 Turn·Block 경로는 일반 HTTP Turn 응답을 기준으로 합니다. Conversation 복구 응답에서는 `data.` 대신 `data.turns[].`를, SSE `turn.finished`에서는 `data.` 접두사 없이 읽습니다. `선택` 필드는 없을 수 있으며, `조건부` 필드는 지정된 상태 규칙을 따릅니다.

| 모델 | 응답 필드 | 타입 | 포함 | 의미·제약 |
|---|---|---|---|---|
| Conversation | `data.conversationId` | string | 필수 | UUID v4 |
| Conversation | `data.turns` | Turn[] | 필수 | 대화의 Turn 목록. 새 대화는 `[]` |
| Turn | `data.turnId` | string | 필수 | UUID v4 |
| Turn | `data.status` | string | 필수 | `PROCESSING`, `COMPLETED`, `CANCELLED`, `FAILED` |
| Turn | `data.message` | string | 필수 | 사용자 질문. trim 후 1자 이상 200자 이하 |
| Turn | `data.progressMessage` | string | 선택 | 처리 중 안내. 종료 상태에서는 미포함 |
| Turn | `data.blocks` | Block[] | 필수 | AI 답변. 카드 없이 완료 가능 |
| Turn | `data.lastEventId` | integer | 필수 | 마지막 저장 이벤트 ID, 0 이상 |
| Turn | `data.error.message` | string | 조건부 | `FAILED`이면 필수. 그 외 상태에서 `error` 미포함 |
| TextBlock | `data.blocks[].type` | string | 필수 | `"text"` |
| TextBlock | `data.blocks[].text` | string | 필수 | 생성한 답변 텍스트 |
| CardsBlock | `data.blocks[].type` | string | 필수 | `"cards"`. Turn당 카드 블록 최대 1개 |
| CardsBlock | `data.blocks[].products` | ProductReference[] | 필수 | 상품 1개 이상 3개 이하 |
| ProductReference | `data.blocks[].products[].productId` | integer | 필수 | 안전한 양의 정수 ID, 카드 내 중복 불가 |
| ProductReference | `data.blocks[].products[].reason` | string | 필수 | 추천 이유. trim 후 1자 이상 200자 이하 |

### 성공 응답 모델

<details>
<summary>TypeScript 공통 모델 펼치기</summary>

```ts
type SuccessResponse<T> = { message: string; data: T };

type Conversation = {
  conversationId: string;
  turns: Turn[];
};

type Turn = {
  turnId: string;
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";
  message: string;
  progressMessage?: string;
  blocks: Block[];
  lastEventId: number;
  error?: { message: string };
};

type Block =
  | { type: "text"; text: string }
  | { type: "cards"; products: ProductReference[] };

type ProductReference = {
  productId: number;
  reason: string;
};
```

</details>

`Turn.message`는 사용자가 보낸 질문 원문입니다. AI 답변은 `blocks`, 처리 중 안내 문구는 `progressMessage`에 들어갑니다.

채팅 API의 일반 HTTP 성공 응답 본문은 `SuccessResponse<Conversation>` 또는 `SuccessResponse<Turn>`입니다. SSE는 이벤트별 data 형식을 사용하며, `turn.finished`의 data는 응답 봉투 없이 최종 `Turn`을 담습니다.

카드 block의 제약은 다음과 같습니다.

- Turn 하나에 카드 block은 최대 1개입니다.
- 카드 하나의 상품 수는 1개 이상 3개 이하입니다.
- 같은 카드 안에서는 `productId`가 중복될 수 없습니다.
- `reason`은 앞뒤 공백을 제거한 후 1자 이상 200자 이하입니다.

| `status` | 의미 | 필드 규칙 |
|---|---|---|
| `PROCESSING` | 답변 생성 중 | `progressMessage`와 중간 `blocks`가 있을 수 있음 |
| `COMPLETED` | 정상 종료 | 최종 `blocks` 반환. 카드 없이 완료될 수 있음 |
| `CANCELLED` | 사용자 취소 | 취소 전까지 만든 `blocks`가 남을 수 있음 |
| `FAILED` | 처리 실패 | `error.message` 필수, 중간 `blocks`가 남을 수 있음 |

종료 상태인 `COMPLETED`, `CANCELLED`, `FAILED`에는 `progressMessage`를 포함하지 않습니다. `error`는 `FAILED`일 때만 포함합니다.

HTTP 오류 응답은 아래 형식입니다. `message`는 안내, `error.code`는 기계 판별용 코드, `error.traceId`는 오류를 기록한 서버의 로그 추적 ID입니다. Backend가 AI 오류를 `503`으로 매핑할 때는 해당 상태에 맞는 코드·안내로 새 오류 봉투를 만들고 서버 로그에 upstream 오류와의 관계를 기록합니다.

```json
{
  "message": "요청을 처리할 수 없습니다.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "b213ceca-c231-4f10-bff5-cc67b4737213"
  }
}
```

## 3. Backend가 제공하는 채팅 API

네 API 모두 로그인 Access Token을 확인합니다. 대화 생성·복구 API는 binding을 만들거나 기존 값을 확인하고, 나머지 세 API는 로그인 사용자가 binding DB의 `sender_id`인지 확인합니다.

| HTTP | 공통 오류 |
|---:|---|
| `400` | Path·Query·Body 형식 오류 |
| `401` | 로그인 Access Token 검증 실패 |
| `403` | 로그인 사용자의 접근 권한 없음 |
| `404` | Conversation·Turn 없음 또는 만료 |
| `409` | ID·입력 충돌, 동시 Turn 또는 잘못된 cursor |
| `413` | 요청 본문 크기 제한 초과. 질문 길이 초과의 `400`과 구분 |
| `429` | 요청 제한. 같은 UUID로 재시도 가능 |
| `503` | AI 연결·인증·처리 실패. 같은 UUID로 재시도 가능 |

<a id="31-backend-제공--채팅방-생성복구"></a>

### 3.1 Backend 제공 · 대화 생성·복구

#### 요청

```http
PUT /api/v1/recommendations/conversations/{conversationId}
Authorization: Bearer <login_access_token>
Content-Type: application/json

{"recipientUserId":42}
```

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, FE가 생성한 채팅방 ID |
| Body | `recipientUserId` | integer | 필수 | 안전한 양의 정수, 선물을 받을 사용자 ID |

#### 응답

| HTTP | 응답 모델 | 조건 |
|---:|---|---|
| `201` | `SuccessResponse<Conversation>` | 새 채팅방 생성 |
| `200` | `SuccessResponse<Conversation>` | 같은 ID·발신자·수신자의 재요청 또는 상태 복구 |
| `409` | 오류 | 같은 ID가 다른 발신자나 수신자와 충돌 |

**201 · 새 대화**

```json
{
  "message": "대화를 조회했습니다.",
  "data": {
    "conversationId": "9c90d08e-d057-4d13-91cb-613b7d396a23",
    "turns": []
  }
}
```

Backend는 기존 정책으로 사용자를 확인한 뒤 Conversation binding을 저장하고 commit합니다. 그다음 AI의 Conversation PUT을 호출합니다. AI 호출이 실패해도 binding은 유지하므로 같은 `conversationId`로 안전하게 재시도할 수 있습니다.

이 API가 만료된 Conversation에 대해 `404`를 반환하면 FE는 이전 UUID를 다시 쓰지 않고 새 `conversationId`로 새 대화를 시작합니다.

<a id="32-backend-제공--질문-접수"></a>

### 3.2 Backend 제공 · 질문 접수·상태 조회

#### 요청

```http
PUT /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}
Authorization: Bearer <login_access_token>
Content-Type: application/json

{"message":"후배 졸업선물 8만원 이하로 추천해줘"}
```

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 채팅방 ID |
| Path | `turnId` | string | 필수 | UUID v4, FE가 생성한 질문 ID |
| Body | `message` | string | 필수 | trim 후 1자 이상 200자 이하 |

#### 응답

| HTTP | 응답 모델 | 조건 |
|---:|---|---|
| `202` | `SuccessResponse<Turn>` | 새 질문 또는 처리 중인 같은 요청 |
| `200` | `SuccessResponse<Turn>` | 같은 요청이 이미 종료됨 |
| `409` | 오류 | 같은 `turnId`의 질문이 다르거나 다른 Turn 처리 중 |

**202 · 질문 접수**

```json
{
  "message": "질문 상태를 조회했습니다.",
  "data": {
    "turnId": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "PROCESSING",
    "message": "후배 졸업선물 8만원 이하로 추천해줘",
    "progressMessage": "선물을 찾고 있어요...",
    "blocks": [],
    "lastEventId": 0
  }
}
```

<a id="33-backend-제공--답변-스트림"></a>

### 3.3 Backend 제공 · 답변 이벤트 구독·재생

#### 요청

```http
GET /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/events?afterEventId=0
Authorization: Bearer <login_access_token>
Accept: text/event-stream
```

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 채팅방 ID |
| Path | `turnId` | string | 필수 | UUID v4, 질문 ID |
| Query | `afterEventId` | integer | 선택 | 이 값보다 큰 저장 이벤트부터 재생. 생략하면 `0` |

#### 응답·처리 규칙

브라우저 기본 `EventSource`는 Bearer header를 넣기 어렵습니다. FE는 `fetch`와 `ReadableStream`으로 연결합니다.

Backend는 AI에서 받은 SSE를 버퍼링하거나 변환하지 않고 전달합니다.

Backend HTTP 클라이언트와 외부 프록시 모두 스트리밍을 유지합니다. 프록시 버퍼링·응답 압축을 끄고, `X-Accel-Buffering: no`가 실제 경로에 적용되는지 확인합니다. 현재 AI heartbeat는 10초이므로 읽기 유휴 제한은 30초 이상으로 설정하고, 요청 전체 제한은 AI 생성 상한 180초에 연결 여유를 더해 설정합니다. heartbeat 수신은 답변 완료를 뜻하지 않습니다.

```http
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

<a id="34-backend-제공--질문-취소"></a>

### 3.4 Backend 제공 · 답변 생성 취소

#### 요청

```http
PUT /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/cancellation
Authorization: Bearer <login_access_token>
```

#### 응답·처리 규칙

| 항목 | 처리 |
|---|---|
| Body | 없음 |
| 성공 응답 | `200 OK` + `SuccessResponse<Turn>` |
| `PROCESSING` Turn | `CANCELLED` 전환 시도 |
| 이미 종료된 Turn | 기존 상태 유지 |
| 완료·실패와 동시 처리 | 먼저 확정된 종료 상태 유지 |

**200 · 취소가 먼저 확정된 경우**

```json
{
  "message": "질문 상태를 조회했습니다.",
  "data": {
    "turnId": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "CANCELLED",
    "message": "후배 졸업선물 8만원 이하로 추천해줘",
    "blocks": [
      {
        "type": "text",
        "text": "사회초년생 후배에게 어울리는 "
      }
    ],
    "lastEventId": 2
  }
}
```

## 4. Backend가 호출하는 AI API

아래 경로의 구현 주체는 AI입니다. 풀스택 범위에는 이 API를 호출하는 Backend 코드가 포함됩니다. 모든 요청은 `Authorization: Bearer <service_token>`을 사용합니다.

| Backend 공개 API | AI endpoint | Backend 처리 | AI 성공 응답 |
|---|---|---|---|
| 대화 생성·복구 | `PUT /v1/chat/conversations/{conversationId}` | 로그인 ID를 `senderUserId`로 추가하고 `{senderUserId, recipientUserId}` 전달 | `201` 또는 `200` + `SuccessResponse<Conversation>` |
| 질문 접수·상태 조회 | `PUT /v1/chat/conversations/{conversationId}/turns/{turnId}` | Conversation binding 확인 후 `{message}` 전달 | `202` 또는 `200` + `SuccessResponse<Turn>` |
| 답변 이벤트 구독·재생 | `GET /v1/chat/conversations/{conversationId}/turns/{turnId}/events` | 생략된 cursor를 `0`으로 바꾸고 `afterEventId` 전달 | `200` SSE |
| 답변 생성 취소 | `PUT /v1/chat/conversations/{conversationId}/turns/{turnId}/cancellation` | Conversation binding 확인 후 Body 없이 호출 | `200` + `SuccessResponse<Turn>` |

AI가 `turnId`가 해당 Conversation에 속하는지 확인합니다. Backend는 Turn을 별도로 저장하지 않습니다.

| AI 응답·상황 | Backend 공개 API 처리 |
|---|---|
| `200`, `201`, `202` | 상태와 본문을 그대로 전달 |
| `400`, `404`, `409`, `413`, `429` | 같은 HTTP status와 오류 본문 전달 |
| AI `401`, `403` | 사용자 인증 오류로 보이지 않도록 `503` 반환 |
| AI `5xx`, 연결 실패, timeout | `503` 반환. 같은 UUID로 재시도 가능 |
| SSE `200` 응답 시작 뒤 upstream 단절 | 이벤트를 만들지 않고 연결 종료. FE가 재연결 |

Backend가 임의의 `turn.finished` 이벤트를 만들지는 않습니다. 종료 이벤트는 AI가 저장한 뒤 전송해야 재연결에서도 같은 상태를 복구할 수 있습니다.

AI가 `429/503`과 함께 `Retry-After`를 보내면 Backend도 전달하고 FE는 해당 대기 시간을 따릅니다. 헤더가 없으면 간격을 늘려 재시도합니다. 처리 결과를 모르는 재시도에는 같은 UUID·같은 질문을 사용하며, `413`은 본문을 수정하지 않은 자동 재시도 대상이 아닙니다. SSE 시작 뒤 단절은 HTTP 오류로 바꾸거나 성공으로 확정하지 않고 §5의 복구 절차를 따릅니다.

### 실제 모델 서버의 선택적 모델 지정

제품 기본 계약은 기존 `{message}`를 유지합니다. 실제 모델 AI API는 선택 필드 `model`(OpenRouter `provider/model` ID)을 지원하며 생략하면 AI 서버 기본 모델을 사용합니다. 모델 선택을 제품 FE·Backend 공개 API에 노출하는 것은 별도 합의 사항이며, 이 문서의 FE 질문 요청에 자동으로 추가하지 않습니다.

Backend가 별도 시험에서 `model`을 지정했다면 같은 Turn UUID 재전송 시 **지정 여부와 값을 유지**합니다. 같은 UUID에 다른 모델을 보내면 `409`입니다. Mock 서버에는 `model`을 보내지 않습니다(`400`). 최신 모델 선택 예제는 [실행 안내](https://wjo-ai-chat-demo.hf.space/guide)를 따릅니다.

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
| `cards` | `{products:[{productId,reason}]}` | 상품 카드 참조 추가 |
| `turn.finished` | 최종 `Turn` | Turn 전체 교체 후 스트림 종료. `status`로 완료·취소·실패 구분 |

```text
id: 3
event: cards
data: {"products":[{"productId":1203,"reason":"예산과 용도에 맞아요."}]}
```

| 상황·항목 | 처리 규칙 |
|---|---|
| event ID | Turn마다 1부터 연속 증가 |
| 정상 이벤트 순서 | `progress`와 `answer.delta`는 0회 이상, `cards`는 최대 1회, 마지막 `turn.finished`는 1회 |
| `cards` 이후 | `answer.delta`를 더 보내지 않음 |
| `turn.finished` 이후 | 이벤트를 더 만들지 않음 |
| keep-alive comment | event ID를 소비하지 않음 |
| 중복 event ID | FE가 무시 |
| 정상 연결 단절 | 마지막으로 반영한 ID를 `afterEventId`로 보내 재연결 |
| 화면 종료·네트워크 단절 | Turn을 취소하지 않음. 명시적 취소가 없으면 AI가 계속 처리하고 이벤트 저장 |

`afterEventId`는 `0`부터 현재 `lastEventId`까지만 허용합니다. 더 큰 값은 `409`입니다.

SSE event ID가 없거나 다음 ID가 불연속이거나 data를 해석할 수 없으면 다음 순서로 복구합니다.

1. Conversation 생성·복구 API로 전체 상태를 다시 받습니다.
2. 해당 Turn을 `response.data.turns[]`의 최신 값으로 교체합니다.
3. Turn이 종료 상태면 스트림을 끝냅니다.
4. Turn이 `PROCESSING`이면 복구한 `lastEventId`로 SSE에 다시 연결합니다.

### 종료 상태와 재시도 판단

HTTP 성공과 답변 생성 성공은 별도로 판단합니다. 종료된 Turn의 조회·동일 요청 재시도·취소는 HTTP `200`이어도 `data.status`가 `FAILED`일 수 있습니다. SSE도 `turn.finished` 안의 `status`로 결과를 읽습니다.

| 최종 `status` | FE 처리 |
|---|---|
| `COMPLETED` | 최종 `blocks` 반영. 카드가 없어도 정상 완료일 수 있음 |
| `CANCELLED` | 취소 확정 표시와 저장된 부분 `blocks` 보존 |
| `FAILED` | Turn의 `error.message`로 실패 안내. HTTP 오류의 `error.code`와 구분 |

취소 요청의 HTTP `200`만으로 화면을 `CANCELLED`로 바꾸지 않습니다. 먼저 완료·실패가 확정됐다면 반환된 `COMPLETED`·`FAILED`를 유지합니다.

| 상황 | 다음 요청·처리 |
|---|---|
| 질문 PUT 응답을 받지 못함 | 같은 Conversation·Turn UUID와 같은 질문으로 PUT 재시도. `202`이면 처리 중, `200`이면 저장된 종료 결과 반영 |
| 정상 SSE 연결 단절 | 마지막으로 반영한 ID를 `afterEventId`로 보내 재연결 |
| 이벤트 ID 누락·data 해석 실패 | 위 복구 절차에 따라 Conversation PUT → `data.turns[]` 교체 → `PROCESSING`일 때만 복구한 `lastEventId`로 재연결 |
| 종료된 Turn에서 `afterEventId=lastEventId` | 추가 이벤트 없이 스트림 종료. 새 `turn.finished`를 기다리지 않음 |
| 종료된 답변을 다시 생성하고 싶음 | 새 Turn UUID로 질문 PUT. 같은 UUID 재요청은 저장 결과 조회 |

실패·카드 없는 완료의 HTTP/SSE 예시는 [AI 백엔드 채팅 API 명세서](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/AI-백엔드-채팅-API-명세서#종료-상태-읽기)에서 확인합니다.

### 상품 카드 표시

채팅은 `{productId, reason}`만 반환합니다. FE는 카드에 포함된 각 상품에 대해 기존 `GET /products/{productId}`를 호출하고 `response.data.product`를 읽습니다. 실제 서비스의 공통 URL prefix는 Backend 라우팅 설정을 따릅니다.

| 카드에 필요한 값 | 기존 상품 상세의 camelCase 필드 |
|---|---|
| 상품 식별자 | `data.product.productId` |
| 상품명·브랜드 | `data.product.productName`, `data.product.brandName` |
| 현재 가격 | `data.product.unitPrice` |
| 이미지 | `data.product.images[].imageUrl`, 표시 순서는 `displayOrder` |
| 재고 | `data.product.stockQuantity` |
| 추천 이유 | 채팅 응답의 `reason` |

상품 상세는 품절이어도 `200`이므로 HTTP 성공 여부와 별도로 `stockQuantity === 0`인 카드는 제외합니다. 조회 실패한 카드도 제외합니다. 선물 직전의 가격·재고 검증은 기존 선물 도메인을 따릅니다.

현재 목록 응답의 `price`·`thumbnailUrl`과 상세 응답의 `unitPrice`·`images`는 서로 다른 모델입니다. 상세의 `salesStatus`, `isGiftable`, `available`이나 상품 ID 일괄 조회 Query를 가정하지 않습니다. export의 `available`은 AI 동기화용 별도 계약입니다.

이 매핑은 [팀 상품·카테고리 API 명세](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품·카테고리-API)를 읽고 우리 연동 문서에 반영한 것입니다. 상대 팀 문서는 수정하지 않습니다. 친구 선택 시 `data.friends[].userId`를 `recipientUserId`로 전달하고, `friendId`는 전달하지 않습니다.

### 404와 이벤트 누락의 복구 순서

| 발생 상황 | 처리 순서 |
|---|---|
| Turn 접수·이벤트 구독·취소에서 404 | 새 대화를 만들기 전에 같은 conversationId·사용자 조합으로 Conversation PUT |
| 복구된 대화에 대상 Turn이 있음 | 현재 상태 반영. PROCESSING이면 lastEventId 이후 구독, 종료 상태면 추가 생성 없음 |
| 대화는 있고 대상 Turn은 없음 | 기존 질문 접수 복구일 때만 원래 turnId·message로 PUT 재요청. 취소 요청에서 질문 자동 생성 금지 |
| Conversation PUT 자체가 만료 등으로 404 | 기존 ID 재사용 중단. 새 질문을 보낼 때 새 conversationId 생성 |
| SSE 중복 ID | 무시 |
| 다음 SSE ID가 불연속 | 해당 payload를 적용하지 않고 Conversation PUT으로 복구 |
| 재연결 | 간격을 늘려 재시도, 같은 Turn UUID 유지. 화면 이탈·사용자 취소 시 루프 중단 |

> **SSE 파싱**: 네트워크 chunk와 SSE 프레임은 일치하지 않을 수 있습니다. UTF-8 디코딩과 프레임 경계 처리를 마친 뒤 ID를 검사합니다.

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
    BE-->>AI: {message, data: {generatedAt, products}}
```

### 6.1 Backend 제공 · 상품 전체 export

AI가 상품 데이터를 갱신하고 싶을 때 호출합니다. Backend에 별도 호출 주기나 scheduler는 두지 않습니다.

#### 요청

```http
GET /internal/v1/ai/products/export
Authorization: Bearer <service_token>
Accept: application/json
```

Body와 Query는 없습니다. `data.products`에는 삭제되지 않고 카테고리가 유효한 전체 상품을 `productId` 오름차순으로 담습니다. 재고가 없는 상품도 `available: false`로 포함합니다.

#### 성공 응답 · 200 OK

```json
{
  "message": "상품 목록을 조회했습니다.",
  "data": {
    "generatedAt": "2026-09-04T09:00:00Z",
    "products": [
      {
        "productId": 1203,
        "name": "데일리 텀블러",
        "brand": "브랜드명",
        "description": "가볍게 들고 다니기 좋은 텀블러",
        "categoryId": 12,
        "categoryName": "리빙",
        "price": 79000,
        "available": true,
        "updatedAt": "2026-09-04T08:30:00Z"
      }
    ]
  }
}
```

JSON 예시는 원소 1개만 표시합니다. 실제 응답에는 조건에 맞는 전체 상품이 들어갑니다.

#### 응답 필드

export의 아래 필드는 키를 모두 포함합니다. `description`은 값이 없으면 `null`이며 키를 생략하지 않습니다. `brand`는 현행 문자열 계약을 따르고, 원본 값이 없는 상품의 처리 정책은 Backend 확인 대상입니다.

| 응답 필드 | 타입 | 원본·계산 | 설명 |
|---|---|---|---|
| `data.generatedAt` | UTC ISO 8601 | Backend 생성 시각 | 목록을 만든 시각 |
| `data.products` | array | 동일 스냅샷의 일관 읽기 결과 | 동기화 대상 전체 상품 |
| `data.products[].productId` | 안전한 양의 정수 | `products.id` | 상품 ID |
| `data.products[].name` | 문자열 | `products.name` | 상품명 |
| `data.products[].brand` | 문자열 | `products.brand` | 브랜드명 |
| `data.products[].description` | 문자열 또는 `null` | `products.description` | 상품 설명 |
| `data.products[].categoryId` | 안전한 양의 정수 | `products.category_id` | 카테고리 ID |
| `data.products[].categoryName` | 문자열 | `categories.name` | 카테고리명 |
| `data.products[].price` | 0 이상 정수 | `products.price` | 현재 가격 |
| `data.products[].available` | boolean | Backend의 판매 가능 판정 | 현재 판매·추천 가능 여부. 별도 상태 정책이 없는 현재 ERD에서는 `quantity > 0` |
| `data.products[].updatedAt` | UTC ISO 8601 | 상품과 카테고리 DB 컬럼 `updated_at` 중 늦은 값 | 이름·브랜드·설명·카테고리·가격·재고가 마지막으로 바뀐 시각 |

| 처리 | 기준 |
|---|---|
| 조회 일관성 | 단일 일관 읽기 또는 동일 스냅샷을 유지하는 트랜잭션; read-only만으로는 불충분 |
| 제외 대상 | `products.deleted_at` 또는 `categories.deleted_at`이 있는 행 |
| 재고 0 | 목록에는 포함하고 `available: false` 반환 |
| 정렬 | `productId` 오름차순 |
| 호출 시점 | AI가 결정 |

| HTTP | 의미 |
|---:|---|
| `200` | 전체 목록 반환. 상품이 없으면 `data.products: []` |
| `401` | 서비스 토큰 오류 |
| `403` | 서비스 접근 권한 없음 |
| `5xx` | Backend 또는 DB 오류 |

상품 vector 검색은 export 이후 AI 내부에서 수행합니다. Backend 범위는 전체 상품을 일관되게 반환하는 곳까지입니다.

### 6.2 카테고리 계층과 실제 갱신 절차

현재 검색 갱신 도구는 **상품 export와 카테고리 계층을 함께 입력**받습니다. 카테고리는 BE `develop`의 `GET /products/categories` 응답인 `{message, data: {categories: [{categoryId, name, children: [{categoryId, name}]}]}}`를 기준으로 합니다. 각 상품의 `categoryId`·`categoryName`은 하위 카테고리와 일치해야 하며, 두 자료가 불일치하면 갱신을 거부합니다. 평면 목록·페이지네이션 응답을 가정하지 않습니다.

**인증은 공동 확인이 필요합니다.** 현재 도구는 두 URL에 동일한 `BACKEND_SERVICE_TOKEN`을 보내지만, BE 카테고리 API는 사용자 JWT 인증을 사용합니다. export용 서비스 토큰만으로 접근된다고 가정하지 않습니다. 기존 API에 서비스 인증을 추가할지, 동일 응답의 내부 경로를 제공할지 Backend와 결정한 뒤 URL을 설정합니다. 새 내부 경로를 이 문서에서 임의로 확정하지 않습니다.

| 갱신 항목 | 현재 구현 |
|---|---|
| 호출 시점 | AI 측에서 동기화 명령 실행. 채팅 메시지마다 Backend 전체 상품을 조회하지 않음. 자동 스케줄러 없음 |
| 적용 | 기본은 검증·변경량 확인. `--apply` 시 임베딩·인덱스 검증 후 활성 snapshot 교체, 실패 시 기존 자료 유지 |
| 연결 | export·categories는 동일 origin. 리다이렉트 금지, HTTPS 기본. 신뢰하는 사설망 HTTP는 명시적 설정 필요 |
| 상품 카드 | export에 이미지가 없으므로 생성하지 않음. 제품 화면은 §5의 Backend 상품 상세로 보완 |

실행 명령·배포 설정은 [상품 검색기 실행 안내](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품-검색기-실행-안내)를 따릅니다. export와 카테고리의 실제 접속·인증·ID 대조를 통과하기 전에는 실데이터 동기화 완료로 보지 않습니다.

## 7. Backend DB 반영

JSON 이름과 DB 컬럼은 아래처럼 매핑합니다. camelCase 개정 때문에 DB 컬럼을 바꾸지 않습니다. 이 절은 AI 측의 반영 요청이며 Backend ERD·실제 테이블에 반영되었다는 확인이 아닙니다. 표의 UUID·시간 타입은 논리 타입으로 보고, Backend DBMS의 실제 저장 타입은 Backend가 결정합니다.

| 연동 JSON | binding DB 컬럼 |
|---|---|
| `conversationId` | `conversation_id` |
| `senderUserId` | `sender_id` |
| `recipientUserId` | `recipient_id` |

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
| 1 | 로그인 사용자와 요청의 `recipientUserId`를 기존 정책으로 확인 |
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
| Backend AI 연동 | 서비스 토큰, AI API 4개 호출, `413`·`Retry-After` 처리, SSE 무버퍼·무압축 중계와 timeout |
| Backend 상품 | 전체 export와 카테고리 계층 조회의 서비스 인증 확인, 삭제 행 제외, 재고 0 상품은 `available: false`, 실제 상품 ID 대조 |
| Backend DB | binding 테이블 1개 추가, 기존 상품 컬럼 갱신 규칙 확인 |
| AI | `/v1/chat` API와 저장형 SSE 제공. 풀스택 서버의 구현 대상은 아님 |

연결 검증은 Mock에서 텍스트·카드·카드 없는 완료·부분 실패·취소를 확인한 뒤, 실제 서비스 경로에서 권한 검사·응답 유실 후 같은 UUID 재시도·SSE 단절 복구·상품 상세 결합을 확인합니다. Mock 카드 표시 시험에 필요한 상품 자료는 테스트 fixture로 분리합니다. 취향 조회는 활성화할 경우에만 아래 항목을 추가합니다.

## 9. 선택적 수신자 취향 연결

v2 기본 채팅은 사용자가 대화에서 알려준 조건으로 동작할 수 있습니다. 실사용자 취향 연결을 필수 선행조건으로 만들지 않으며, 리뷰 기반 개인화 등 후속 범위와 구분합니다.

| 항목 | 현재 구현·계약 |
|---|---|
| 방향·경로 | AI → Backend, `GET /api/internal/v1/recipients/{recipientUserId}/profile` ([모델 API §7.8](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/모델-API-설계#78-수신자-프로필-캐시-조회)) |
| 호출 시점 | 설정이 활성화된 실제 사용자 대화에서 **각 새 답변 생성 초기에 조회**. 현재 구현은 LLM이 필요할 때마다 도구를 호출하는 방식이 아님 |
| 사용자 식별 | Conversation에 바인딩된 수신자의 `users.id`를 AI 서버가 주입. 모델이나 사용자 메시지가 임의 ID를 선택하지 않음 |
| 설정 | `BACKEND_PROFILE_URL`(Backend origin)과 `BACKEND_PROFILE_TOKEN`을 함께 설정. 프록시의 `/api` 처리 확인 필요 |
| 응답·실패 | `COMPLETED` 프로필만 활용. 미설정·미완료·조회 실패·ID 불일치는 프로필 없이 대화 조건으로 진행 |
| 확인 범위 | AI 어댑터·가상 취향 시험과 실제 사용자 DB 연결은 별개. Backend API·서비스 인증 준비 후 활성화하고 실제 연결 확인 |

프로필 부재·분석 미완료는 계약상 HTTP `200`과 `profileStatus`로 표현합니다. 오류가 발생해도 현재 AI 구현은 채팅 전체를 중단하지 않습니다. 과거 문서의 도구 호출 시점 설명과 구분하며, 조회 주기를 바꾸려면 별도로 합의합니다. 기존 대화 복구·SSE 재생만으로 새 답변이나 프로필 조회를 다시 시작하지 않습니다.
