# AI 백엔드 채팅 API 명세서

| 항목 | 내용 |
|---|---|
| 문서 버전 | `v1.4.0` — 채팅 질문 상한 1,000자 |
| 계약 기준일 | 2026-09-09, camelCase |
| 담당 | Dylan (AI Engineering) |
| 호출 방향 | Backend → AI. FE는 Backend 공개 API 호출 |
| 범위 | 대화 생성·복구, 질문 접수·상태 조회, 답변 이벤트 구독·재생, 답변 생성 취소 |

## 빠른 찾기

- [공통 규격](#1-공통-규격)
- [대화 생성·복구](#21-대화-생성복구)
- [질문 접수·상태 조회](#22-질문-접수상태-조회)
- [답변 이벤트 구독·재생](#23-답변-이벤트-구독재생)
- [답변 생성 취소](#24-답변-생성-취소)
- [HTTP 오류](#3-http-에러-코드-매핑-요약)

| 기능 | Method | Base Path 뒤 경로 | 성공 응답 |
|---|---|---|---|
| 대화 생성·복구 | `PUT` | `/{conversationId}` | `201` 또는 `200`, Conversation |
| 질문 접수·상태 조회 | `PUT` | `/{conversationId}/turns/{turnId}` | `202` 또는 `200`, Turn |
| 답변 이벤트 구독·재생 | `GET` | `/{conversationId}/turns/{turnId}/events` | `200`, 이벤트 스트림 |
| 답변 생성 취소 | `PUT` | `/{conversationId}/turns/{turnId}/cancellation` | `200`, Turn |

Base Path는 `/v1/chat/conversations`입니다. 표의 Conversation·Turn은 일반 HTTP 응답의 `data`에 담깁니다.

## 1. 공통 규격

### 1.1 통신 및 인증

| 항목 | 규칙 |
|---|---|
| 프로토콜·인코딩 | HTTP/1.1 또는 HTTP/2, UTF-8 |
| 인증 | `Authorization: Bearer <service_token>` |
| JSON 요청·응답 | `Content-Type: application/json` |
| SSE 요청·응답 | 요청 `Accept: text/event-stream`, 응답 `Content-Type: text/event-stream` |
| 숫자 ID | JavaScript에서 안전한 양의 정수 `1..9007199254740991` |

### 1.2 연동 표기와 응답 규칙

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
| Turn | `data.message` | string | 필수 | 사용자 질문. trim 후 1자 이상 1,000자 이하 |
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

<a id="12-공통-데이터-모델-typescript-definition"></a>

### 1.3 공통 데이터 모델 (TypeScript Definition)

<details>
<summary>TypeScript 공통 모델 펼치기</summary>

```typescript
export interface SuccessResponse<T> {
  message: string;
  data: T;
}

/** 대화 세션 전체 모델 */
export interface Conversation {
  conversationId: string; // UUID v4
  turns: Turn[]; // 해당 대화에 속한 전체 턴 목록 (시간순 오름차순)
}

/** 질문-답변 턴(Turn) 모델 */
export interface Turn {
  turnId: string; // UUID v4
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED"; // 턴 진행 상태
  message: string; // 사용자 질문 원문 (1자 이상 1,000자 이하)
  progressMessage?: string; // 처리 중 안내 문구 (PROCESSING 시에만 노출)
  blocks: Block[]; // AI 답변 블록 배열
  lastEventId: number; // 마지막 발행된 SSE 이벤트 번호
  error?: { // FAILED 상태일 때 필수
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
  products: ProductReference[]; // 최소 1개 ~ 최대 3개 (중복 productId 불가)
}

/** 추천 상품 참조 규격 */
export interface ProductReference {
  productId: number; // 메인 백엔드 상품 ID (1..9007199254740991)
  reason: string; // AI 추천 사유 (1자 이상 200자 이하)
}

/** 표준 에러 응답 규격 */
export interface ErrorResponse {
  message: string;
  error: {
    code: string;
    traceId: string;
  };
}
```

</details>

<a id="13-제약-조건-및-불변식"></a>

### 1.4 제약 조건 및 불변식

1. **식별자 형식**: `conversationId`, `turnId`는 36자리 소문자 UUID v4 규격을 따릅니다.
2. **멱등성(Idempotency)**: 모든 턴 생성 및 취소는 `PUT` 메서드를 사용하여 네트워크 재시도 시에도 중복 작업 생성이 발생하지 않습니다.
3. **카드 블록 제약**: 한 턴 내 `CardsBlock`은 최대 1개이며, 내부에 1개 이상 3개 이하의 `productId`를 가집니다. 동일 카드 블록 내 중복 `productId`는 허용되지 않습니다.
4. **저장형 SSE 원자성**: 모든 SSE 이벤트는 AI 내부 DB(`ai_chat.turn_events`)에 커밋된 후 스트림으로 전송됩니다.
5. **동시 턴 제한**: 단일 대화(`conversationId`) 내에서 이전 턴이 `PROCESSING` 상태인 동안에는 새로운 턴을 생성할 수 없습니다 (`409 Conflict`).

## 2. 엔드포인트 상세 명세

각 항목은 **요청 → 요청 필드 → 응답 → 처리 규칙** 순서입니다. 공통 인증·오류는 위 규격과 [HTTP 오류](#3-http-에러-코드-매핑-요약)를 함께 적용합니다. 필수는 요청에 반드시 포함, 선택은 생략 가능을 뜻합니다.

<a id="21-대화-세션-생성-및-복구-conversation"></a>

### 2.1 대화 생성·복구

대화 세션을 신규 생성하거나, 기존 세션의 상태 및 전체 턴 이력을 복구합니다.

#### 요청

```http
PUT /v1/chat/conversations/{conversationId}
Authorization: Bearer <service_token>
Content-Type: application/json
```

```json
{
  "senderUserId": 7,
  "recipientUserId": 42
}
```

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 대화 ID |
| Body | `senderUserId` | integer | 필수 | 로그인 사용자 ID. 공통 숫자 ID 범위 적용 |
| Body | `recipientUserId` | integer | 필수 | 수신자 사용자 ID. 공통 숫자 ID 범위 적용 |

#### 응답

| HTTP | 응답 모델 | 조건 |
|---|---|---|
| `201 Created` | `SuccessResponse<Conversation>` | 새 대화 생성 |
| `200 OK` | `SuccessResponse<Conversation>` | 같은 UUID·발신자·수신자의 재요청. 전체 Turn 복구 |
| `400 Bad Request` | `ErrorResponse` | UUID 형식 오류 또는 필수 필드 누락 |
| `409 Conflict` | `ErrorResponse` | 같은 UUID에 다른 사용자 조합 |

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

<details>
<summary>200 · 기존 대화 복구 예시</summary>

```json
{
  "message": "대화를 조회했습니다.",
  "data": {
    "conversationId": "9c90d08e-d057-4d13-91cb-613b7d396a23",
    "turns": [
      {
        "turnId": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
        "status": "COMPLETED",
        "message": "30대 동료 집들이 선물 5만원대로 추천해줘",
        "blocks": [
          {
            "type": "text",
            "text": "실용적인 테이블웨어와 무드등을 추천합니다."
          },
          {
            "type": "cards",
            "products": [
              {
                "productId": 1001,
                "reason": "예산 부합 및 실용성"
              }
            ]
          }
        ],
        "lastEventId": 4
      }
    ]
  }
}
```

</details>

#### 처리 규칙

같은 UUID·같은 사용자 조합으로 다시 호출하면 대화를 중복 생성하지 않고 전체 Turn을 반환합니다.

---

<a id="22-질문-접수-및-턴-생성-turn-submission"></a>

### 2.2 질문 접수·상태 조회

**질문 길이 개정 · 2026-09-09**: `message`는 앞뒤 공백 제거 후 **1자 이상 1,000자 이하**입니다. 추천 이유 `reason`은 기존 **1자 이상 200자 이하**, 최종 카드 상품 수는 최대 3개를 유지합니다. 길이는 Unicode code point 수로 판정합니다. FE에서는 trim한 문자열을 `Array.from(text).length`로 세어 JavaScript의 UTF-16 길이와 혼동하지 않습니다. 자동 자르기로 다른 질문을 만들지 않고 초과 입력은 400으로 거절합니다.

AI 문서·로컬 검증 서버에 반영한 개정이며 FE·Backend 배포 완료를 뜻하지 않습니다. FE 입력 검증과 Backend DTO 길이 제한도 함께 1,000자로 맞춰야 합니다. AI 운영 DB에서 질문을 VARCHAR(200)으로 만들었다면 컬럼 확장을 먼저 적용합니다. 경로·UUID 재사용·상태·SSE 형식은 유지합니다.

새 질문이면 턴 상태(`PROCESSING`)와 작업(`turn_jobs`)을 등록합니다. 같은 Turn UUID와 같은 질문으로 재요청하면 기존 Turn 상태를 반환합니다.

#### 요청

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}
Authorization: Bearer <service_token>
Content-Type: application/json
```

```json
{
  "message": "후배 졸업선물 8만원 이하로 추천해줘"
}
```

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 대화 ID |
| Path | `turnId` | string | 필수 | UUID v4, 질문 ID |
| Body | `message` | string | 필수 | trim 후 1자 이상 1,000자 이하 |

#### 응답

| HTTP | 응답 모델 | 조건 |
|---|---|---|
| `202 Accepted` | `SuccessResponse<Turn>` | 신규 또는 처리 중인 같은 질문 |
| `200 OK` | `SuccessResponse<Turn>` | 같은 질문이 완료·취소·실패로 종료됨 |
| `400 Bad Request` | `ErrorResponse` | 메시지·UUID 형식 또는 길이 오류 |
| `404 Not Found` | `ErrorResponse` | 대화 없음 |
| `409 Conflict` | `ErrorResponse` | 같은 UUID의 질문이 다르거나 다른 Turn 처리 중 |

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

#### 처리 규칙

`202`는 접수 완료입니다. 이후 답변은 SSE로 받고, 이미 종료된 같은 Turn의 재요청은 저장된 결과를 반환합니다.

HTTP `200`은 저장된 Turn 조회가 성공했다는 뜻입니다. 답변 생성 결과는 `data.status`로 판단합니다. `FAILED` Turn도 HTTP `200`으로 조회되며, 생성 실패 안내는 `data.error.message`에 있습니다. 종료된 Turn을 다시 생성하려면 새 Turn UUID를 사용합니다.

---

<a id="23-저장형-sse-이벤트-스트림-stored-sse-streaming"></a>

### 2.3 답변 이벤트 구독·재생

특정 턴의 진행 알림, 답변 텍스트, 상품 카드, 종료 스냅샷을 SSE로 받습니다. `afterEventId` 이후의 저장 이벤트부터 재생하고, 처리 중인 Turn이면 새 이벤트도 이어서 수신합니다.

#### 요청

```http
GET /v1/chat/conversations/{conversationId}/turns/{turnId}/events?afterEventId=0
Authorization: Bearer <service_token>
Accept: text/event-stream
```

요청 Body는 없습니다.

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 대화 ID |
| Path | `turnId` | string | 필수 | UUID v4, 질문 ID |
| Query | `afterEventId` | integer | 선택 | 기본값 `0`, 범위 `0..lastEventId`. 이 값보다 큰 ID부터 재생 |

#### 응답

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

#### 이벤트 형식

| 이벤트명 (`event`) | 데이터 페이로드 스키마 (`data`) | 설명 및 발행 규칙 |
|:---|:---|:---|
| `progress` | `{"message": string}` | 0회 이상 발행. 에이전트 단계 변경 시 안내 문구 전체 교체 |
| `answer.delta` | `{"delta": string}` | 0회 이상 발행. 생성 텍스트의 증분. 마지막 텍스트 블록에 실시간 누적 |
| `cards` | `{"products": ProductReference[]}` | 0회 또는 1회 발행. 답변 결론부의 추천 상품 배열 전달 |
| `turn.finished` | `Turn (Full Object)` | **Turn당 마지막에 1회 저장**. `COMPLETED`, `CANCELLED`, `FAILED` 중 최종 상태의 전체 Turn 전달 후 연결 종료. 재연결 시 저장 이벤트 재생 가능 |

#### 응답 예시

<details>
<summary>전체 SSE 프레임 예시 펼치기</summary>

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
data: {"products":[{"productId":1203,"reason":"깔끔한 마감과 실용성을 갖춘 카드지갑"}]}

id: 5
event: turn.finished
data: {"turnId":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[{"type":"text","text":"사회초년생 후배에게 어울리는 실용적인 가죽 잡화를 골랐습니다."},{"type":"cards","products":[{"productId":1203,"reason":"깔끔한 마감과 실용성을 갖춘 카드지갑"}]}],"lastEventId":5}
```

</details>

#### 처리 규칙

* `afterEventId`가 현재 턴의 `lastEventId`보다 크면 `409 Conflict`를 반환합니다.
* 이미 종료된 턴에 대해 `afterEventId=0`으로 요청 시, 저장된 1번 이벤트부터 마지막 이벤트까지 즉시 재생한 후 정상 종료합니다.
* 이미 종료된 턴에서 `afterEventId=lastEventId`이면 재생할 이벤트 없이 연결을 종료합니다. `turn.finished`를 새로 만들지 않습니다.
* Keep-alive 핑은 SSE 코멘트(`: keep-alive\n\n`)로 전송하며 이벤트 ID를 소비하지 않습니다.

#### 종료 상태 읽기

SSE 연결의 HTTP `200`이나 `turn.finished` 수신만으로 답변 생성 성공을 판단하지 않습니다. 최종 Turn 전체를 반영한 뒤 `status`를 확인합니다.

| `status` | 해석·표시 |
|---|---|
| `COMPLETED` | 답변 생성 완료. 카드가 없어도 정상 완료일 수 있음 |
| `CANCELLED` | 취소 확정. 취소 시점까지 저장된 부분 `blocks` 보존 |
| `FAILED` | 생성 실패. `error.message`로 실패 안내 |

<details>
<summary>검증 서버에서 확인한 실패·카드 없는 완료 예시</summary>

서로 다른 Turn의 종료 이벤트만 발췌했습니다. 앞선 이벤트는 생략했으며, `id`는 각 Turn에 실제 저장된 값입니다.

**생성 실패의 종료 이벤트**

```text
id: 2
event: turn.finished
data: {"turnId":"760c85a2-1116-4c30-b0e3-e394e018bd88","status":"FAILED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[],"lastEventId":2,"error":{"message":"답변을 만들지 못했습니다. 다시 시도해 주세요."}}
```

**같은 Turn UUID·질문으로 재요청한 HTTP `200` 응답**

```json
{
  "message": "질문 상태를 조회했습니다.",
  "data": {
    "turnId": "760c85a2-1116-4c30-b0e3-e394e018bd88",
    "status": "FAILED",
    "message": "후배 졸업선물 8만원 이하로 추천해줘",
    "blocks": [],
    "lastEventId": 2,
    "error": {
      "message": "답변을 만들지 못했습니다. 다시 시도해 주세요."
    }
  }
}
```

**카드 없는 정상 완료의 종료 이벤트**

```text
id: 6
event: turn.finished
data: {"turnId":"463a6c46-1f61-41ac-a55e-02d2e3e4bbf2","status":"COMPLETED","message":"후배 졸업선물 8만원 이하로 추천해줘","blocks":[{"type":"text","text":"조건에 맞는 상품을 찾지 못했어요. 예산이나 원하는 종류를 조금 더 알려주세요."}],"lastEventId":6}
```

두 경우 모두 종료 후 취소 요청은 기존 Turn을 HTTP `200`으로 반환하며, `afterEventId=lastEventId` 스트림은 추가 이벤트 없이 끝납니다. 로컬 검증 서버의 응답 예시이며 상대 팀의 구현·배포 상태를 뜻하지 않습니다.

</details>

---

<a id="24-질문-생성-취소-cancellation"></a>

### 2.4 답변 생성 취소

처리 중인 턴의 취소를 확정하고 이후 모델·도구 결과가 반영되지 않도록 합니다. 외부 추론·검색 호출의 실제 중단은 해당 Adapter가 지원하는 범위에서 요청합니다.

#### 요청

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}/cancellation
Authorization: Bearer <service_token>
```

요청 Body는 없습니다.

#### 요청 필드

| 위치 | 필드 | 타입 | 필수 | 제약·설명 |
|---|---|---|---|---|
| Path | `conversationId` | string | 필수 | UUID v4, 대화 ID |
| Path | `turnId` | string | 필수 | UUID v4, 질문 ID |

#### 응답

| HTTP | 응답 모델 | 조건 |
|---|---|---|
| `200 OK` | `SuccessResponse<Turn>` | 취소 완료 또는 이미 종료된 Turn |
| `404 Not Found` | `ErrorResponse` | 대화·Turn 없음 |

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

#### 처리 규칙

1. `PROCESSING` 상태인 턴의 취소는 Turn 행을 잠근 트랜잭션에서 확정합니다. `CANCELLED` 상태, 현재 부분 blocks, `turn.finished` 이벤트와 Job의 `DEAD` 상태를 함께 커밋합니다.
2. 취소 확정 시점까지 DB에 이미 저장된 부분 텍스트 블록(`blocks`)은 보존됩니다.
3. 취소 이후 모델이나 도구로부터 지연 도착한 결과는 DB에 저장되지 않고 폐기됩니다.
4. 완료·취소·실패 중 먼저 커밋된 종료 상태를 유지합니다. 이미 `COMPLETED`, `CANCELLED`, `FAILED`이면 기존 Turn을 반환합니다.
5. 취소 커밋은 이후 결과의 저장을 막지만 외부 모델 프로세스의 즉시 종료를 보장하지 않습니다. 실행 중단 요청과 별개로 Worker는 쓰기 전에 Turn 상태와 유효한 lease를 검사합니다.

취소 API의 HTTP `200`만으로 `CANCELLED`를 표시하지 않습니다. 응답의 `data.status`가 최종 상태이며, 먼저 완료·실패했다면 `COMPLETED`·`FAILED`일 수 있습니다.

---

## 3. HTTP 에러 코드 매핑 요약

HTTP 오류 본문은 모든 상태에서 같은 형식을 사용합니다. 아래 `code` 값은 입력 오류 예시입니다. 상태별 원인은 표에서 확인합니다.

```json
{
  "message": "요청을 처리할 수 없습니다.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "b213ceca-c231-4f10-bff5-cc67b4737213"
  }
}
```

| 응답 필드 | 타입 | 의미 |
|---|---|---|
| `message` | string | 오류 안내 |
| `error.code` | string | 프로그램에서 판별하는 오류 코드 |
| `error.traceId` | string | 해당 오류의 서버 로그 추적 ID |

| HTTP | 원인 |
|---|---|
| **`400 Bad Request`** | UUID 규격 위반, 필수 본문 필드 누락, 메시지 길이(1자 이상 1,000자 이하) 제약 위반 |
| **`401 Unauthorized`** | 서비스 토큰 누락 또는 유효하지 않은 토큰 |
| **`404 Not Found`** | 존재하지 않는 `conversationId` 또는 `turnId` |
| **`409 Conflict`** | 동일 UUID 내 사용자 불일치, 이전 턴 미종료 상태에서 새 턴 요청, 비정상 `afterEventId` 커서 |
| **`429 Too Many Requests`** | 시스템 처리 한도 초과 |
| **`500 Internal Server Error`** | AI 내부 로직 예외 또는 런타임 오류 |
| **`503 Service Unavailable`** | 모델 서빙 엔진 일시 장애 또는 DB 연결 불가 |

### 404와 이벤트 누락의 복구 순서

- Turn 접수·이벤트 구독·취소에서 404를 받았다는 이유만으로 대화를 새로 만들지 않습니다. 우선 **같은 conversationId·사용자 조합으로 Conversation PUT**을 호출합니다.
- 복구된 `turns`에 대상 Turn이 있으면 그 상태를 반영합니다. PROCESSING일 때만 `lastEventId` 이후를 구독하고, 종료 상태면 추가 생성하지 않습니다.
- 대화는 있지만 대상 Turn이 없고 기존 질문 접수를 복구하려는 경우, **원래 turnId·message**로 접수 PUT을 다시 보냅니다. 취소만 하려던 요청에서 새 질문을 자동 생성하지 않습니다.
- Conversation PUT 자체가 만료 등으로 404이면 기존 ID 재사용을 중단합니다. 새 질문을 보낼 때 새 conversationId를 생성합니다.
- SSE의 중복 ID는 무시하되 다음 ID가 연속되지 않으면 해당 payload를 적용하지 않고 Conversation PUT으로 복구합니다. 네트워크 chunk 하나가 SSE 프레임 하나라는 보장은 없으므로 UTF-8 디코딩과 프레임 경계 처리를 끝낸 뒤 ID를 검사합니다.
- 재연결은 간격을 늘려 시도하고 화면 이탈·사용자 취소 시 재연결 루프를 중단합니다. 연결 재시도 중에도 같은 Turn UUID를 유지합니다.
