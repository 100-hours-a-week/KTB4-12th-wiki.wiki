# 1단계: 모델 API 설계

| 항목 | 내용 |
|---|---|
| 문서 버전 | `v3.2.7` — `v3.2.6` 기준. **7.7·7.8에서 태그 필드 제거(태그는 AI가 보관)** · 7.6 `reviewText` Nullable Y. 상세는 맨 아래 AI 파트 변경 코멘트 |
| 계약 기준일 | 2026-09-10, camelCase |
| 문서 역할 | AI ↔ Backend 연동 계약. 상대편이 호출하거나 상대편이 지켜야 할 것만 담습니다 |

무엇을 왜 바꿨는지는 문서 맨 아래 **AI 파트 변경 코멘트**에 정리했습니다.

---

## 빠른 찾기

1. [시스템 전체 아키텍처 및 역할 분장](#1-시스템-전체-아키텍처-및-역할-분장)
2. [공통 식별자 및 데이터 모델 규격](#2-공통-식별자-및-데이터-모델-규격)
3. [오류 응답 적용 범위](#3-오류-응답-적용-범위)
4. [엔드포인트 상세 명세 (7.1 ~ 7.9)](#4-엔드포인트-상세-명세-71--79)
   - [7.1 대화 생성·복구](#71-대화-생성복구)
   - [7.2 질문 접수·상태 조회](#72-질문-접수상태-조회)
   - [7.3 답변 이벤트 구독·재생](#73-답변-이벤트-구독재생)
   - [7.4 답변 생성 취소](#74-답변-생성-취소)
   - [7.5 채팅 오류와 복구](#75-채팅-오류와-복구)
   - [7.6 수신자 비동기 프로파일링 웹훅](#76-수신자-비동기-프로파일링-웹훅)
   - [7.7 30개 추천풀 콜백 저장](#77-30개-추천풀-콜백-저장)
   - [7.8 수신자 프로필 캐시 조회](#78-수신자-프로필-캐시-조회)
   - [7.9 상품 전체 export](#79-상품-전체-export)

---


## 1. 시스템 전체 아키텍처 및 역할 분장

선잘알에서는 사용자가 예산과 상황을 말하면 AI가 실제 상품을 찾아 추천하고, FE가 상품 카드를 보여줍니다. 이때 사용자·수신자 접근 권한과 현재 상품 정보는 Backend가 책임지고, AI는 대화와 추천 결과를 책임집니다. 이 경계를 API로 고정하면 FE·Backend는 모델의 종류나 검색 구현을 알지 않아도 같은 방식으로 질문하고 답변을 받을 수 있습니다.

답변 생성 중 연결이 끊겨도 사용자가 이어서 볼 수 있도록 **질문 접수와 이벤트 구독을 나누고**, 같은 UUID의 재요청과 `afterEventId` 이후 이벤트 재생을 정의합니다. 이 문서는 호출자가 지켜야 할 계약을 다루며, AI 내부의 모듈·저장·실행 구조는 [3단계 서비스 아키텍처 모듈화](서비스-아키텍처-모듈화)에서 설명합니다.

### 1.1 채팅·상품 API 연동

![FE·Backend·AI의 API 요청, HTTP·SSE 응답, 현재 상품 조회와 상품 export](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/ai-api-v3.2.6/integration.png)

그림은 각 서비스의 호출·응답 관계를 보여줍니다. 파랑 실선은 API 요청, 회색 파선은 응답·이벤트 전달입니다. 상품 export는 채팅 요청마다 실행하지 않는 별도 수동 작업입니다. [도표 원본 SVG](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/ai-api-v3.2.6/integration.svg)

| 주체 | API 경계에서 맡는 일 | 서비스에서 필요한 이유 |
|---|---|---|
| FE | 대화·Turn UUID 생성, 질문·구독·취소 요청, 추천 `productId`로 Backend 상품 조회 | 네트워크 재시도 시 같은 질문을 식별하고, 현재 상품 정보를 카드로 표시 |
| Backend | 로그인·수신자 접근 권한 확인, 사용자 ID 주입, 서비스 토큰으로 AI 호출, HTTP·SSE 중계 | 사용자 인증을 한곳에서 처리하고 AI에 로그인 토큰을 전달하지 않음 |
| AI | 질문 접수·상태·이벤트 재생 제공, 추천 `productId`·`reason` 반환 | 모델·검색 구현이 바뀌어도 화면과 Backend가 사용하는 응답 계약 유지 |
| Backend 상품 API | 상품 정본과 전체 export 제공 | AI 검색 자료와 화면에 표시하는 현재 상품 정보의 역할 구분 |

채팅 API의 직접 호출자는 Backend입니다. FE는 Backend 공개 API를 사용하며, 전체 경로 대응표는 [§7.1](#71-대화-생성복구), 상품 export 계약은 [§7.9](#79-상품-전체-export)를 따릅니다. HTTP 성공은 `{message, data}`, 오류는 `{message, error}`이며 SSE는 이벤트별 data를 그대로 전달합니다.

### 1.2 선택적 Profile 확장

현재 풀스택 구현 대상은 **채팅과 상품 export**입니다. 프로파일링 계열(§7.6–§7.8)은 BE팀에 개발을 요청한 확장이며, 프로필이 없어도 채팅은 동작합니다.

| 연동 | 호출 방향 | 주고받는 내용 |
|---|---|---|
| §7.6 분석 접수 | Backend → AI | 취향·비선호·리뷰와 `sourceVersion`을 보내고 `202` 접수 응답 수신 |
| §7.7 결과 콜백 | AI → Backend | 추천 상품 ID 목록(≤30) 전달. 입력의 `sourceVersion` 유지. **선호·비선호 태그는 AI가 보관하며 보내지 않음** |
| §7.8 프로필 조회 | AI → Backend | 저장된 상태·버전·추천 상품 ID 조회. 태그는 AI 내부 테이블에서 읽으므로 **AI가 이 조회를 필요로 하지 않음** (Backend/FE 용도로 유지 여부 확인) |

각 연동의 입력·출력·오류·재시도는 아래 상세 명세를 따릅니다. 분석의 실행·자원 관리와 콜백 재전송은 [3단계 구현 상세](서비스-아키텍처-구현-상세#10-선택적-프로파일링)에서 다룹니다.

---


## 2. 공통 식별자 및 데이터 모델 규격

### 2.1 주요 식별자와 입력

채팅·상품 export의 숫자 ID는 JavaScript에서도 안전한 양의 정수(`1..9007199254740991`)를 사용합니다. JSON 필드는 `camelCase`이며 정의하지 않은 요청 필드는 허용하지 않습니다.

| 필드 | 타입·제약 | 생성·검증 |
|---|---|---|
| `conversationId`, `turnId` | UUID v4 | FE 생성, 재시도 시 같은 값 사용 |
| `senderUserId` | 안전한 양의 정수 | BE가 로그인 사용자에서 확인해 AI 요청에 추가 |
| `recipientUserId` | 안전한 양의 정수 | FE 입력, BE가 기존 접근 정책으로 확인 |
| `productId`, `categoryId` | 안전한 양의 정수 | Backend 상품·카테고리 ID |
| `sourceVersion` | 0 이상 정수 | 수신자의 선물 취향·비선호 카테고리·리뷰가 **등록·수정될 때마다** Backend가 1씩 증가. API 호출 횟수와 무관하며, 등록 데이터가 없는 신규 수신자는 `0` (§2.3 `NONE`과 대응) |
| `message` | trim 후 1자 이상 200자 이하 | 사용자 질문 원문 |
| `reason` | trim 후 1자 이상 200자 이하 | 상품 추천 이유 |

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


### 채팅·상품 export HTTP 봉투 스키마

| 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `message` | string | 필수 | N | 처리 안내. 요청 Body의 질문 `message`와 구분 |
| `data` | object | 성공 시 필수 | N | 해당 endpoint의 출력 모델. 실패 응답에는 미포함 |
| `error` | object | HTTP 실패 시 필수 | N | 성공 응답에는 미포함 |
| `error.code` | string | HTTP 실패 시 필수 | N | 오류 분류 코드. 채팅은 7.5, export는 7.9의 적용 범위 참고 |
| `error.traceId` | string | HTTP 실패 시 필수 | N | 로그 추적 식별자. 예시 UUID가 특정 형식을 강제하지 않음 |

SSE data와 Turn 내부 `error`에는 이 봉투를 적용하지 않습니다.

### 2.2 채팅 응답 모델

#### 출력 스키마

| 응답 위치 | 아래 필드표 읽는 방법 |
|---|---|
| 일반 HTTP Turn 응답 | `data.` 경로 그대로 사용 |
| Conversation 복구 | Turn·Block의 `data.`를 `data.turns[].`로 변경 |
| SSE `turn.finished` | Turn·Block의 `data.` 접두사 없이 사용 |

> **포함 규칙**: 선택 필드는 생략 가능하며 조건부 필드는 상태 규칙을 따릅니다. Nullable N인 필드는 있을 때 null을 보내지 않습니다. 빈 `blocks`·`turns`는 `[]`입니다.

| 모델 | 응답 필드 | 타입 | 포함 | Nullable | 의미·제약 |
|---|---|---|---|---|---|
| Conversation | `data.conversationId` | string | 필수 | N | UUID v4 |
| Conversation | `data.turns` | Turn[] | 필수 | N | 대화의 Turn 목록. 새 대화는 `[]` |
| Turn | `data.turnId` | string | 필수 | N | UUID v4 |
| Turn | `data.status` | string | 필수 | N | `PROCESSING`, `COMPLETED`, `CANCELLED`, `FAILED` |
| Turn | `data.message` | string | 필수 | N | 사용자 질문. trim 후 1자 이상 200자 이하 |
| Turn | `data.progressMessage` | string | 선택 | N | 처리 중 안내. 종료 상태에서는 미포함 |
| Turn | `data.blocks` | Block[] | 필수 | N | AI 답변. 카드 없이 완료 가능 |
| Turn | `data.lastEventId` | integer | 필수 | N | 마지막 저장 이벤트 ID, 0 이상 |
| Turn | `data.error` | object | 조건부 | N | FAILED일 때 필수, 다른 상태에서는 미포함 |
| Turn | `data.error.message` | string | 조건부 | N | `FAILED`이면 필수. 그 외 상태에서 `error` 미포함 |
| TextBlock | `data.blocks[].type` | string | 필수 | N | `"text"` |
| TextBlock | `data.blocks[].text` | string | 필수 | N | 생성한 답변 텍스트 |
| CardsBlock | `data.blocks[].type` | string | 필수 | N | `"cards"`. Turn당 카드 블록 최대 1개 |
| CardsBlock | `data.blocks[].products` | ProductReference[] | 필수 | N | 상품 1개 이상 3개 이하 |
| ProductReference | `data.blocks[].products[].productId` | integer | 필수 | N | 안전한 양의 정수 ID, 카드 내 중복 불가 |
| ProductReference | `data.blocks[].products[].reason` | string | 필수 | N | 추천 이유. trim 후 1자 이상 200자 이하 |


#### 상태별 포함 규칙

| Turn.status | progressMessage | error | blocks |
|---|---|---|---|
| PROCESSING | 선택 | 미포함 | 빈 배열 또는 저장된 답변 |
| COMPLETED | 미포함 | 미포함 | 카드 없이도 정상 완료 가능 |
| CANCELLED | 미포함 | 미포함 | 취소 전 저장한 부분 답변 보존 |
| FAILED | 미포함 | `{message: string}` 필수 | 실패 시점에 저장된 답변 |




<details>
<summary>TypeScript 공통 모델 펼치기</summary>

```typescript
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

type ProductReference = { productId: number; reason: string };
```

</details>

> **상품 카드 표시**: AI는 `productId`·`reason`만 저장·전송합니다. FE는 기존 Backend 상품 API에서 최신 상품명·가격·이미지·판매 상태를 조회하고, 조회 실패·판매 불가 상품은 제외합니다.

---


### 2.3 프로파일 상태 모델 — `profileStatus`

`profileStatus`는 7.6 응답·7.7 요청/응답·7.8 응답에 등장하고, Backend의 `recipient_profile_caches`에 저장됩니다. **§2.2의 `Turn.status`와는 완전히 다른 필드이므로 혼동하지 마세요.**

| 값 | 세팅 주체·시점 |
|---|---|
| `NONE` | **Backend**. 분석할 리뷰·태그가 하나도 없는 콜드스타트 수신자의 기본값 (이때 `sourceVersion`은 `0`) |
| `PENDING` | **AI**가 7.6 응답(`202`)으로 전달, Backend가 저장 |
| `COMPLETED` | **AI**가 7.7 콜백으로 전달, Backend가 저장 |
| `FAILED` | **Backend가 자체 판단**. `PENDING`이면서 **처리 대기 중인 수정이 없는 상태**(디바운스 시각이 비어 있음)로 일정 시간(제안: 10분, 조정 가능) 이상 지속되면 Backend가 세팅 |

> **디바운스 대기 중을 `FAILED`로 판정하지 않는 이유**: 7.6은 마지막 변경 후 1시간이 지나야 호출되므로, 분석이 취소·유실된 뒤 다음 호출까지 `PENDING`이 한 시간 넘게 유지될 수 있습니다. 이때는 실패가 아니라 **다음 분석을 기다리는 정상 상태**이므로, 처리 대기 중인 수정이 남아 있으면 타임아웃을 적용하지 않습니다. 적용하면 정상 대기 구간이 "분석 실패"로 표시됩니다.
>
> **`FAILED`를 AI가 보내지 않는 이유**: AI 내부 설계상 프로파일링 분석이 실패하면 최대 4회 재시도 후 **7.7을 호출하지 않고 조용히 종료**합니다. 실패 모드가 네 가지(LLM 실패·프로세스 중단·요청 미도달·콜백 실패)라 전용 상태값 하나로는 어느 경우인지 구분되지 않기 때문입니다. 이후 수신자가 취향을 다시 바꾸면 7.6의 디바운스 흐름을 타고 자연히 `PENDING`으로 돌아갑니다.

---


## 3. 오류 응답 적용 범위

일반 HTTP 오류는 모든 연동 API에 동일한 봉투를 사용합니다. HTTP 상태·재시도 규칙은 각 endpoint를 따릅니다. SSE 연결이 시작되기 전의 오류에도 이 형식을 사용합니다. 이미 시작된 스트림과 Turn의 생성 실패 상태는 2절의 SSE 규칙을 따릅니다.

```json
{
  "message": "요청을 처리할 수 없습니다.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "b213ceca-c231-4f10-bff5-cc67b4737213"
  }
}
```

---


## 4. 엔드포인트 상세 명세 (7.1 ~ 7.9)

| 번호 | 항목 | 호출 방향·실행 위치 | 응답·형식 |
|---|---|---|---|
| 7.1 | 대화 생성·복구 | Backend → AI | `201/200`, Conversation |
| 7.2 | 질문 접수·상태 조회 | Backend → AI | `202/200`, Turn |
| 7.3 | 답변 이벤트 구독·재생 | Backend → AI (응답은 FE로 중계) | `200`, SSE 이벤트 |
| 7.4 | 답변 생성 취소 | Backend → AI | `200`, Turn |
| 7.5 | 채팅 오류·복구 규칙 | 공통 규칙, 별도 endpoint 아님 | HTTP 오류·SSE 복구 |
| 7.6 | 프로파일링 접수 | Backend → AI | `202`, 접수 상태 |
| 7.7 | 추천풀 콜백 저장 | AI → Backend | `200`, 저장 결과 |
| 7.8 | 수신자 프로필 조회 | AI → Backend (Agent 도구) | `200`, 저장된 프로필 |
| 7.9 | 상품 전체 export | AI → Backend | `200`, 전체 상품 목록 |

일반 HTTP 성공 응답은 `{message, data}`이며 표의 모델은 `data` 안 값입니다. SSE는 별도 이벤트 형식입니다.

---


### 7.1 대화 생성·복구

```http
PUT /v1/chat/conversations/{conversationId}
```

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <service_token>`; Backend → AI 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Path | `conversationId` | string | 필수 | N | UUID v4; 재시도 시 동일 값 |
| Body | `senderUserId` | integer | 필수 | N | 안전한 양의 정수; Backend가 로그인 사용자에서 주입 |
| Body | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 수신자의 users.id |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Query | 없음 |
| FE 요청 | Body는 `{"recipientUserId":42}`. 로그인 Bearer 토큰 사용 |
| Backend 구성 | 확인한 senderUserId와 서비스 토큰을 추가해 AI 호출 |

> **참조**: [공통 응답 모델](#22-채팅-응답-모델) · [오류·복구 규칙](#75-채팅-오류와-복구)

#### 요청 예시

```json
{
  "senderUserId": 7,
  "recipientUserId": 42
}
```

#### 응답 규칙

| HTTP | 조건·응답 |
|---|---|
| `201` | 새 Conversation 생성, `SuccessResponse<Conversation>` 반환 |
| `200` | 같은 UUID·발신자·수신자의 재요청, 현재 전체 `SuccessResponse<Conversation>` 반환 |
| `409` | 같은 UUID에 다른 사용자 조합이 저장됨 |

> **복구 응답**: 동일 모델로 저장된 Turn 목록을 반환합니다.

#### 응답 예시 · 201 Created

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

| 항목 | 규칙 |
|---|---|
| 인증·소유권 | Backend가 로그인과 Conversation 소유권 확인 |
| 생성·복구 | binding 저장·commit 후 AI 호출. AI 호출 실패에도 binding 유지 |
| 이후 요청 | Backend는 로그인 사용자와 binding의 발신자 일치 확인. AI는 Turn의 Conversation 소속 확인 |
| Method | 동일 리소스의 생성·복구·재요청이므로 PUT 사용 |

<details>
<summary>공개·내부 경로 비교</summary>

채팅 endpoint의 호출 주체는 **Backend → AI**입니다. 모든 요청에 `Authorization: Bearer <service_token>`을 사용하며 로그인 토큰은 AI에 전달하지 않습니다. FE는 Backend의 공개 API만 호출합니다.

| 기능 | FE → Backend 공개 경로 | Backend → AI 내부 경로 |
|---|---|---|
| 생성·복구 | `PUT /api/v1/recommendations/conversations/{conversationId}` | `PUT /v1/chat/conversations/{conversationId}` |
| 질문 접수 | `PUT /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}` | `PUT /v1/chat/conversations/{conversationId}/turns/{turnId}` |
| 답변 스트림 | `GET /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/events` | `GET /v1/chat/conversations/{conversationId}/turns/{turnId}/events` |
| 취소 | `PUT /api/v1/recommendations/conversations/{conversationId}/turns/{turnId}/cancellation` | `PUT /v1/chat/conversations/{conversationId}/turns/{turnId}/cancellation` |

</details>

> **복구 경로**: 별도 Conversation GET은 없습니다. Conversation PUT 자체가 만료로 404이면 새 UUID를 사용하고, 다른 endpoint의 404는 [7.5 복구 규칙](#75-채팅-오류와-복구)을 따릅니다.

---

<a id="72-put-v1chatconversationsconversationidturnsturnid-질문-접수"></a>

<a id="72-질문-접수"></a>

### 7.2 질문 접수·상태 조회

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}
```

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <service_token>`; Backend → AI 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Path | `conversationId` | string | 필수 | N | UUID v4 |
| Path | `turnId` | string | 필수 | N | UUID v4; 같은 질문 재시도 시 동일 값 |
| Body | `message` | string | 필수 | N | trim 후 1부터 200자; 기본값 없음 |

> **Query**: 없음. `202`는 접수 완료이며 답변 생성 완료가 아닙니다.

> **참조**: [공통 응답 모델](#22-채팅-응답-모델) · [오류·복구 규칙](#75-채팅-오류와-복구)

#### 입력 처리

| 항목 | 규칙 |
|---|---|
| 길이 | `message`: trim 후 1자 이상 200자 이하. `reason`: 1자 이상 200자 이하. 카드 상품은 최대 3개 |
| 계산 기준 | Unicode code point 수. FE는 trim한 문자열에 `Array.from(text).length` 적용 |
| 초과 입력 | 자동으로 자르지 않고 HTTP `400` 반환 |

#### 요청 예시

```json
{
  "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘"
}
```

#### 응답 규칙

| HTTP | 조건·응답 |
|---|---|
| `202` | 신규 또는 아직 처리 중인 같은 요청, `SuccessResponse<Turn>` 반환 |
| `200` | 같은 요청이 이미 완료·취소·실패함, `SuccessResponse<Turn>` 반환 |
| `409` | 같은 ID에 다른 질문 또는 같은 대화의 다른 Turn이 처리 중 |

#### 응답 예시 · 202 Accepted

```json
{
  "message": "질문 상태를 조회했습니다.",
  "data": {
    "turnId": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "PROCESSING",
    "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
    "progressMessage": "선물을 찾고 있어요.",
    "blocks": [],
    "lastEventId": 0
  }
}
```

#### 처리 규칙

| 항목 | 규칙 |
|---|---|
| 접수 | Turn과 실행 Job을 같은 트랜잭션으로 저장한 뒤 응답 |
| 멱등성 | UUID로 작업 중복 생성을 막는 PUT. 동일 UUID의 재요청은 기존 작업 사용 |

---

<a id="73-get-v1chatconversationsconversationidturnsturnidevents-저장형-sse"></a>

<a id="73-저장형-sse"></a>

### 7.3 답변 이벤트 구독·재생

```http
GET /v1/chat/conversations/{conversationId}/turns/{turnId}/events
```

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <service_token>`; Backend → AI 서비스 인증 |
| Header | `Accept` | string | 권장 | N | `text/event-stream`; 응답 형식은 endpoint로 고정 |
| Path | `conversationId` | string | 필수 | N | UUID v4 |
| Path | `turnId` | string | 필수 | N | UUID v4; 해당 Conversation 소속 |
| Query | `afterEventId` | integer | 선택 | N | 생략 시 0; 0부터 현재 lastEventId까지, 초과 시 409 |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Body | 없음 |
| Method | 저장된 이벤트 조회이므로 GET |
| Query 표현 | 정수를 URL 문자열로 전송. 생략과 `null` 문자열은 다름 |

> **참조**: [공통 응답 모델](#22-채팅-응답-모델) · [오류·복구 규칙](#75-채팅-오류와-복구)

> **연결 방식**: FE는 로그인 Bearer header를 넣는 `fetch`·`ReadableStream`을 사용합니다. Backend는 AI의 저장 이벤트를 버퍼링·변환 없이 중계합니다.

#### 응답 헤더

```http
Content-Type: text/event-stream
Cache-Control: no-store, no-transform
X-Accel-Buffering: no
```

#### SSE 출력 스키마 · 200 OK

SSE 프레임의 `id`·`event`는 문자열 필드이고 `data`는 아래 JSON을 직렬화한 문자열입니다. 모든 이벤트 data 필드는 필수이며 `null`을 허용하지 않습니다.

| 프레임 필드 | 형식 | 규칙 |
|---|---|---|
| `id` | 양의 정수의 문자열 표현 | Turn마다 1부터 연속 증가; 재생 시 원래 ID 유지 |
| `event` | string | 아래 4개 이름 중 하나 |
| `data` | JSON 문자열 | 이벤트별 스키마 적용; `{message, data}` 봉투 없음 |

| event | data 필드 | 타입·제약 | 반영 방법 |
|---|---|---|---|
| `progress` | `message` | string | 처리 안내 전체 교체 |
| `answer.delta` | `delta` | string | 마지막 text block에 누적 |
| `cards` | `products` | ProductReference[]; 1부터 3개, productId 중복 불가 | 카드 참조 추가 |
| `turn.finished` | Turn 전체 | §2.2 모델; status는 COMPLETED·CANCELLED·FAILED 중 하나 | 최종 상태 전체 교체 후 종료 |

`cards.products[]`의 `productId`·`reason`은 §2.2를 따릅니다. `turn.finished`의 조건부 `error`는 FAILED일 때만 포함합니다. SSE comment는 이벤트가 아니므로 위 필드와 ID가 없습니다.

<details>
<summary>전체 SSE 프레임 예시 펼치기</summary>

```text
id: 1
event: progress
data: {"message":"상품을 찾고 있어요..."}

id: 2
event: answer.delta
data: {"delta":"30대 동료에게 어울리는 집들이 선물을 골랐어요. "}

id: 3
event: cards
data: {"products":[{"productId":1001,"reason":"예산과 집들이 상황에 잘 맞아요."}]}

id: 4
event: turn.finished
data: {"turnId":"053c6b82-78e8-4b9c-9879-f1a7d193ef47","status":"COMPLETED","message":"30대 직장 동료 집들이 선물 5만원대로 추천해줘","blocks":[{"type":"text","text":"30대 동료에게 어울리는 집들이 선물을 골랐어요. "},{"type":"cards","products":[{"productId":1001,"reason":"예산과 집들이 상황에 잘 맞아요."}]}],"lastEventId":4}
```

</details>

| 규칙 | 처리 |
|---|---|
| 저장·전송 | 이벤트와 Turn 상태를 같은 트랜잭션으로 먼저 저장한 뒤 전송 |
| event ID | Turn마다 1부터 연속 증가. FE는 중복 ID 무시 |
| 이벤트 순서 | `progress`, `answer.delta`는 0회 이상, `cards`는 0회 또는 1회, 마지막 `turn.finished`는 1회 |
| 카드·종료 이후 | `cards` 뒤에는 delta를, `turn.finished` 뒤에는 어떤 이벤트도 추가하지 않음 |
| keep-alive | SSE comment만 사용, event ID를 소비하지 않음 |
| 연결 단절 | 생성 취소가 아님. AI는 작업을 계속하며 이벤트 저장 |
| Backend 역할 | AI 이벤트만 중계. 종료 이벤트를 임의로 만들지 않음 |

> **종료 판단**: HTTP 200은 연결 성공입니다. 생성 결과는 최종 Turn의 `status`를 확인합니다. 종료된 Turn에서 `afterEventId=lastEventId`이면 추가 이벤트 없이 연결을 닫고 `turn.finished`를 새로 만들지 않습니다.

---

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

<a id="74-put-v1chatconversationsconversationidturnsturnidcancellation-질문-취소"></a>

<a id="74-질문-취소"></a>

### 7.4 답변 생성 취소

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}/cancellation
```

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <service_token>`; Backend → AI 서비스 인증 |
| Path | `conversationId` | string | 필수 | N | UUID v4 |
| Path | `turnId` | string | 필수 | N | UUID v4; 해당 Conversation 소속 |

> **요청 구성**: Query·Body 없음. 반복 요청에도 종료 상태를 유지하는 취소 리소스이므로 PUT을 사용합니다.

> **참조**: [공통 응답 모델](#22-채팅-응답-모델) · [오류·복구 규칙](#75-채팅-오류와-복구)

#### 응답·처리 규칙

`200 OK` · `SuccessResponse<Turn>`

| 상황 | 처리 |
|---|---|
| `PROCESSING` | `CANCELLED` 전환 시도 |
| 이미 완료·실패·취소 | 기존 종료 상태와 Turn 반환 |
| 완료·실패와 취소가 경합 | 먼저 커밋된 종료 상태 유지 |
| 취소 전 저장한 답변 | 부분 blocks 유지 |
| 취소 후 도착한 모델 결과 | 저장하지 않음 |

#### 응답 예시 · 200 OK (취소 확정)

```json
{
  "message": "질문 상태를 조회했습니다.",
  "data": {
    "turnId": "053c6b82-78e8-4b9c-9879-f1a7d193ef47",
    "status": "CANCELLED",
    "message": "30대 직장 동료 집들이 선물 5만원대로 추천해줘",
    "blocks": [
      {
        "type": "text",
        "text": "30대 동료에게 어울리는 "
      }
    ],
    "lastEventId": 3
  }
}
```

---

### 7.5 채팅 오류와 복구

#### 오류 코드와 호출자 처리

> **적용 범위**: 아래 code는 AI 로컬 검증 서버의 매핑입니다. 공개 Backend·export의 동일 코드 사용이나 배포 완료를 뜻하지 않습니다. HTTP 오류 본문은 공통 봉투를 따릅니다.

| AI HTTP | 검증 서버 code | 적용 조건 | 호출자 처리 |
|---|---|---|---|
| 400 | `INVALID_REQUEST` | UUID·필수값·타입·길이 등 입력 오류 | 입력 수정 후 요청 |
| 404 | `NOT_FOUND` | Conversation·Turn 없음 또는 만료 | 아래 순서로 같은 Conversation부터 복구 |
| 409 | `CONFLICT` | 사용자 조합·질문 충돌, 다른 활성 Turn, cursor 초과 | 아래 조건별 복구 적용 |
| 429 | `TOO_MANY_REQUESTS` | 요청 제한 | 제한 해소 후 동일 UUID로 재시도 |
| 401 / 403 | `UNAUTHORIZED` / `FORBIDDEN` | AI 서비스 인증·권한 오류 | Backend에서 공개 응답 503으로 매핑 |
| 500 / 503 | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | 서버·서비스 오류 | 공개 응답 503, 동일 UUID로 재시도 |

| 409 발생 위치·조건 | 복구 동작 |
|---|---|
| 대화 생성: UUID에 다른 사용자 조합 | 기존 UUID에 다른 사용자를 덮어쓰지 않음; 새 대화 UUID 사용 |
| 질문 접수: 같은 turnId에 다른 질문 | 새 질문에는 새 turnId 사용 |
| 질문 접수: 다른 Turn 처리 중 | Conversation PUT으로 상태 복구 후 기존 Turn 종료 확인 |
| 이벤트 조회: cursor가 lastEventId 초과 | Conversation PUT으로 복구한 lastEventId 사용 |

> **409 분기**: `CONFLICT`만으로 두 접수 충돌을 구별할 수 없으면 대화를 복구해 상태를 확인합니다. `message` 문자열로 분기하지 않습니다. 세부 code·공개 응답 매핑은 FE·Backend와 확정해야 합니다.

**입력 오류 예시 · 400**

```json
{"message":"요청 형식이나 값이 올바르지 않습니다.","error":{"code":"INVALID_REQUEST","traceId":"b213ceca-c231-4f10-bff5-cc67b4737213"}}
```

#### 상태 판단과 중계

| 항목 | 규칙 |
|---|---|
| HTTP 200 + FAILED | HTTP 오류가 아님. `data.status`·`data.error.message`로 판단 |
| AI 5xx·연결 실패·timeout | 공개 API에서는 503 |
| SSE 시작 후 upstream 단절 | 연결만 종료. Backend가 오류·종료 이벤트를 만들지 않음 |
| FE 로그인·권한 오류 | Backend가 각각 401·403 처리 |
| 정상 연결 단절 | 마지막 반영 ID를 afterEventId로 전송 |
| ID 누락·불연속·data 해석 실패 | 아래 전체 상태 복구 적용 |
| 종료 Turn 재실행 | 사용자 의도에 따른 새 실행에는 새 Turn UUID 사용 |

#### 404와 이벤트 누락의 복구 순서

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

---

<a id="76-post-apiinternalv1aiprofileextract-and-pool-수신자-비동기-프로파일링-웹훅"></a>

### 7.6 수신자 비동기 프로파일링 웹훅

```http
POST /api/internal/v1/ai/profile/extract-and-pool
```

| 제공 | 호출 | 인증 |
|---|---|---|
| AI | Backend | 서비스 Bearer 토큰 |

Backend는 수신자의 취향·리뷰 변경을 **즉시 호출하지 않고 모아둡니다.** 해당 수신자의 **마지막 변경 시각으로부터 1시간**이 지나면 그 시점까지의 최신 상태로 이 웹훅을 호출합니다. 그 사이 추가 변경이 있으면 대기 시간이 그 변경 시각 기준으로 다시 연장되며, **구간 시작(최초 미반영 변경) 시각으로부터 6시간**이 지나면 추가 변경 여부와 무관하게 강제로 한 번 호출합니다(디바운스 + 최대 대기 상한). AI는 분석 완료를 기다리지 않고 즉시 `202 Accepted`를 반환하고 백그라운드에서 분석을 진행합니다.

여러 번의 수정이 한 호출로 합쳐지면, 그 사이 올라간 중간 `sourceVersion`은 AI에 전달되지 않고 **호출 시점의 최신 값 하나만** 실립니다.

> **`reviews` 필드 규칙**: 작성일 **최신순으로 최대 10개**만 포함합니다. 페이로드 크기와 LLM 컨텍스트 과부하를 막기 위한 상한이며, 최근 리뷰일수록 현재 취향을 더 잘 반영한다고 보기 때문입니다. 각 항목은 `productId`·`rating`·`reviewText`만 담습니다 — 상품명·카테고리명은 AI가 이미 로컬 상품 카탈로그(7.9로 받아둔 사본)를 갖고 있어 `productId`로 조인해 알아낼 수 있으므로 중복으로 보내지 않습니다.

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <serviceToken>`; Backend → AI 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Body | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 분석 대상 수신자 |
| Body | `sourceVersion` | integer | 필수 | N | 0 이상 정수; 호출 시점의 최신 값. 등록 데이터가 없으면 `0` |
| Body | `dislikedCategories` | array | 필수 | N | 없으면 `[]`; 필드 생략 불가 |
| Body | `dislikedCategories[].categoryId` | integer | 필수 | N | 안전한 양의 정수; 감점 대상 판정 키 |
| Body | `dislikedCategories[].categoryName` | string | 필수 | N | LLM이 의미를 이해하는 용도 |
| Body | `giftPreference` | string | 필수 | Y | 사용자가 입력한 취향 자유 텍스트; 없으면 `null` |
| Body | `reviews` | array | 필수 | N | **최대 10개**, 작성일 최신순; 없으면 `[]` |
| Body | `reviews[].productId` | integer | 필수 | N | 안전한 양의 정수; 상품 ID |
| Body | `reviews[].rating` | integer | 필수 | N | `1` 이상 `5` 이하 정수 |
| Body | `reviews[].reviewText` | string | 필수 | **Y** | 리뷰 본문. 글이 없으면 `null` (별점 필수·글 선택) |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Path 변수 | 없음 — 고정 경로 |
| Query | 없음 |
| 호출 시점 | Backend의 디바운스 판정 결과. 위 1시간·6시간 규칙을 따르며 AI가 주기를 정하지 않음 |
| Nullable 열 | `giftPreference`만 `null` 허용. 나머지는 값이 없어도 `[]`·`0`으로 채워 보냄 |

> **참조**: [프로파일 상태 모델](#23-프로파일-상태-모델--profilestatus) · [오류 응답 적용 범위](#3-오류-응답-적용-범위)

#### 요청 예시

```json
{
  "recipientUserId": 9871,
  "sourceVersion": 3,
  "dislikedCategories": [
    {
      "categoryId": 12,
      "categoryName": "캠핑용품"
    }
  ],
  "giftPreference": "실용적인 생활용품을 좋아하고 화려한 디자인보다 미니멀한 스타일을 선호합니다.",
  "reviews": [
    {
      "productId": 1001,
      "rating": 5,
      "reviewText": "매우 만족합니다."
    }
  ]
}
```

#### 응답 스키마 · 202 Accepted

> **모델**: `SuccessResponse<ProfileAccepted>`. 최상위 `message`·`data`는 공통 HTTP 봉투를 따릅니다. 아래 키는 모두 포함하며 `null`을 보내지 않습니다.

| 응답 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `data.recipientUserId` | 안전한 양의 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.sourceVersion` | 0 이상 정수 | 필수 | N | 요청의 값을 그대로 반환. AI는 이 값을 바꾸지 않습니다 |
| `data.profileStatus` | 문자열 | 필수 | N | 이 응답에서는 **항상 `"PENDING"`** (§2.3) |

#### 응답 예시 · 202 Accepted

```json
{
  "message": "프로파일 분석이 시작되었습니다.",
  "data": {
    "recipientUserId": 9871,
    "sourceVersion": 3,
    "profileStatus": "PENDING"
  }
}
```

#### 오류·재시도

| HTTP | `error.code` | 조건 | Backend 처리 |
|:---:|:---|:---|:---|
| `202` | — | 접수 완료 | 분석은 백그라운드에서 진행. 완료는 7.7 콜백으로 통지 |
| `400` | `INVALID_REQUEST` | 필수 필드 누락·타입 오류·`reviews` 10개 초과·`rating` 범위 밖 | 재시도하지 않음. 요청 구성 수정 |
| `401` / `403` | `UNAUTHORIZED` / `FORBIDDEN` | 서비스 토큰 오류 · 접근 권한 없음 | 재시도하지 않음. 토큰 설정 확인 |
| `500` / `503` | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | AI 서버 오류 | 다음 디바운스 주기에 재시도. `profileStatus`는 갱신하지 않음 |

> AI가 반환하는 code는 **7.5 채팅과 같은 체계**입니다. Backend는 code가 아니라 HTTP 상태로 분기해도 됩니다.

`profileStatus`의 전체 값 정의와 세팅 주체는 §2.3을 따릅니다. **분석이 실패해도 AI는 이 엔드포인트나 7.7로 `FAILED`를 보내지 않습니다** — Backend가 `PENDING` 지속 시간으로 판정합니다(§2.3).

#### 🔒 분석 진행 중 갱신 잠금 (Backend 책임)

이 웹훅을 호출한 뒤 7.7 콜백이 돌아오기 전(`profileStatus = PENDING`)에도 사용자는 같은 수신자의 취향·리뷰를 계속 수정할 수 있습니다. **잠금 없이 처리하면 그 수정이 유실됩니다.**

| 시각 | 벌어지는 일 |
|---|---|
| T1 | Backend가 `sourceVersion = 5`로 이 웹훅 호출 |
| T2 | 분석 중 사용자가 취향 수정 → `sourceVersion = 6`, 디바운스 시각 재기록 |
| T3 | T1 호출이 성공해 Backend가 디바운스 시각을 무조건 초기화 |

T3의 초기화가 T2의 기록을 덮어써서 그 수정이 대기 목록에서 사라집니다. 뒤늦게 도착하는 7.7 콜백 자체는 정상 저장되지만(§7.7 검증·저장 규칙), **그 결과는 T2의 수정을 반영하지 않은 것**입니다. 재호출 근거가 사라지면 **T2의 수정은 영영 분석되지 않습니다.**

Backend는 다음을 지켜야 합니다.

1. `PENDING` 구간에 들어오는 해당 수신자의 취향·비선호·리뷰 갱신은 **해당 행을 `SELECT ... FOR UPDATE`로 잠근 뒤** 처리합니다. 사용자의 수정을 막는 것이 아니라 순서를 직렬화하는 목적입니다.
2. 호출 성공 후 디바운스 시각을 초기화할 때는 **무조건 `NULL`로 밀지 않고, "호출 직전에 읽었던 값과 현재 값이 같을 때만" 초기화**하는 조건부 갱신을 사용합니다.
3. 이렇게 하면 진행 중이던 분석 결과는 7.7에 **정상 저장되어 낭비되지 않고**, 살아남은 디바운스 시각 덕분에 **다음 주기에 새 `sourceVersion`으로 이 웹훅이 다시 호출**되어 최신 수정까지 반영됩니다.

---


### 7.7 30개 추천풀 콜백 저장

```http
POST /api/internal/v1/recipients/{recipientUserId}/profile
```

| 제공 | 호출 | 인증 |
|---|---|---|
| Backend | AI Profile 모듈 | 서비스 Bearer 토큰 |

7.6의 백그라운드 처리가 끝난 후, 산출된 Top 30 추천 풀의 ID 목록을 Backend DB로 밀어넣어 캐싱합니다.

**필드 규칙**: `profileEmbedding`은 두지 않고, 추천 상품은 `recommendedProductIds`(정수 ID 배열)로만 전달하며, 요청 본문에 `recipientUserId`를 포함합니다.

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <serviceToken>`; AI → Backend 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Path | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 저장 대상 수신자 |
| Body | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; **Path의 `{recipientUserId}`와 반드시 일치** |
| Body | `sourceVersion` | integer | 필수 | N | 0 이상 정수; 7.6 요청으로 받은 값을 그대로 실어 보냄 |
| Body | `profileStatus` | string | 필수 | N | 이 콜백에서는 **항상 `"COMPLETED"`** (§2.3) |
| Body | `recommendedProductIds` | integer[] | 필수 | N | **최대 30개**. **배열 순서가 곧 추천 순위**이며 유사도 점수는 보내지 않음. 선호·비선호 태그는 **보내지 않음** — AI `ai_profile.recipient_profiles`에 보관 (DR-035) |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Query | 없음 |
| Method | 7.8과 같은 경로이며 메서드로 구분. 같은 결과를 다시 밀어도 상태가 같으므로 재시도 안전 |
| 발신 주체 | Profile 모듈이 저장된 결과를 Backend adapter로 전달 |

> **참조**: [프로파일 상태 모델](#23-프로파일-상태-모델--profilestatus) · [오류 응답 적용 범위](#3-오류-응답-적용-범위)

#### 요청 예시

```json
{
  "recipientUserId": 9871,
  "sourceVersion": 3,
  "profileStatus": "COMPLETED",
  "recommendedProductIds": [101, 205, 318]
}
```

#### 응답 스키마 · 200 OK

> **모델**: `SuccessResponse<ProfileSaved>`. 최상위 `message`·`data`는 공통 HTTP 봉투를 따릅니다.

| 응답 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `data.recipientUserId` | 안전한 양의 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.sourceVersion` | 0 이상 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.profileStatus` | 문자열 | 필수 | N | 항상 `"COMPLETED"` |

#### 응답 예시 · 200 OK

```json
{
  "message": "수신자 프로필이 성공적으로 저장되었습니다.",
  "data": {
    "recipientUserId": 9871,
    "sourceVersion": 3,
    "profileStatus": "COMPLETED"
  }
}
```

#### 검증·저장 규칙

| 항목 | 규칙 |
|---|---|
| ID 일치 | 본문의 `recipientUserId`가 Path의 `{recipientUserId}`와 다르면 `400`, `code: "RECIPIENT_ID_MISMATCH"` |
| 저장 판정 | Backend가 **이미 저장된 것보다 새로운 분석인지** 확인한 뒤 저장 |
| 거부 조건 | **낡은 결과가 최신 결과를 덮어쓰는 경우(순서 역전)에만** `409`, `code: "STALE_SOURCE_VERSION"`. 예: `v6` 저장 후 `v5`가 뒤늦게 도착 |
| 분석 중 수정 | 사용자가 분석 도중 취향을 고쳤다는 것만으로는 거부하지 않음. 그 결과도 저장된 것보다는 새로우므로 저장하며, 바뀐 취향은 다음 7.6 호출에서 다시 분석 |
| 판정 구현 | 판정에 쓰는 컬럼과 비교 방식은 **Backend 구현 사항** |
| AI 동작 | `409`를 받으면 재시도하지 않고 결과를 폐기 |

#### 오류·재시도

| HTTP | `error.code` | 조건 | AI 처리 |
|:---:|:---|:---|:---|
| `200` | — | 저장 완료 | 종료 |
| `400` | `RECIPIENT_ID_MISMATCH` | Body와 Path의 `recipientUserId` 불일치 | 재시도하지 않음. AI 쪽 버그로 간주해 로그·메트릭 기록 |
| `400` | `INVALID_REQUEST` | 그 외 필수 필드 누락·타입 오류·`recommendedProductIds` 30개 초과 | 재시도하지 않음. 로그·메트릭 기록 |
| `409` | `STALE_SOURCE_VERSION` | 순서 역전 — 이미 더 최신 결과가 저장돼 있음 | 재시도하지 않고 결과 폐기 |
| `401` / `403` | `UNAUTHORIZED` / `FORBIDDEN` | 서비스 토큰 오류 · 접근 권한 없음 | 재시도하지 않음. 토큰 설정 확인 |
| `500` / `503` | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | Backend 오류 | 최대 3회 재시도 후 로그·메트릭만 남기고 종료 |

> **code 문자열은 AI팀 제안값입니다.** 7.7·7.8은 Backend가 반환하므로 확정은 BE팀 몫입니다. **AI는 code가 아니라 HTTP 상태로만 분기**하므로 Backend가 자체 체계로 바꿔도 연동은 깨지지 않습니다 — 단 `400`과 `409`는 위 표의 조건대로 구분해 주세요.

이 콜백의 `profileStatus`는 항상 `"COMPLETED"`입니다. 7.6 응답의 `PENDING`과 짝을 이뤄 프로파일링 생애주기를 표현하며, 전체 값 정의는 §2.3을 따릅니다.

---

### 7.8 수신자 프로필 캐시 조회

```http
GET /api/internal/v1/recipients/{recipientUserId}/profile
```

| 제공 | 호출 | 인증 |
|---|---|---|
| Backend | AI Agent (도구 호출) | 서비스 Bearer 토큰 |

7.7로 저장해둔 수신자 프로필을 AI가 읽어갑니다. **7.7과 같은 경로에 메서드만 다른 형태**이며, AI Agent가 대화 도중 필요한 시점에 도구(Tool)로 호출합니다.

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <serviceToken>`; AI → Backend 서비스 인증 |
| Header | `Accept` | string | 권장 | N | `application/json`; 응답 형식은 endpoint로 고정 |
| Path | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 조회할 수신자 |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Query | 없음 |
| Body | 없음 — GET 요청 본문 없음 |
| Method | 상태를 바꾸지 않는 조회이므로 GET. 경로는 7.7과 동일 |
| 호출 주체 | AI Agent의 도구 호출. 대화 1턴에 여러 번 호출될 수 있음 |

> **보안 규칙 (AI 내부)**: `recipientUserId`는 **LLM이 생성하는 도구 인자로 노출하지 않습니다.** 대화 세션에 바인딩된 값을 서버 측에서 주입하며, 모델이 임의의 ID를 지어내 타인의 프로필을 조회하는 것을 원천 차단합니다.

> **참조**: [프로파일 상태 모델](#23-프로파일-상태-모델--profilestatus) · [오류 응답 적용 범위](#3-오류-응답-적용-범위)

#### 응답 스키마 · 200 OK

> **모델**: `SuccessResponse<RecipientProfile>`. `data`는 7.7 요청 본문과 **같은 스키마**입니다. 아래 키는 상태와 무관하게 **항상 포함**하며, 값이 없을 때는 빈 배열로 채워 보냅니다(필드 생략·`null` 아님).

| 응답 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `data.recipientUserId` | 안전한 양의 정수 | 필수 | N | 조회한 수신자 ID |
| `data.sourceVersion` | 0 이상 정수 | 필수 | N | **저장된 프로필이 만들어진 버전**입니다. 현재 취향 데이터의 버전이 아닙니다 |
| `data.profileStatus` | 문자열 | 필수 | N | `NONE`/`PENDING`/`COMPLETED`/`FAILED` (§2.3) |
| `data.recommendedProductIds` | 정수 배열, 최대 30개 | 필수 | N | `COMPLETED`가 아니면 빈 배열 |

#### 응답 예시 · 200 OK

```json
{
  "message": "수신자 프로필을 조회했습니다.",
  "data": {
    "recipientUserId": 9871,
    "sourceVersion": 3,
    "profileStatus": "COMPLETED",
    "recommendedProductIds": [101, 205, 318]
  }
}
```

#### 상태별 반환 규칙

> **`404`를 반환하지 마세요.** 캐시가 없거나 분석 전이어도 **항상 `200`**으로 응답하고 `profileStatus`로 상태를 구분합니다. `404`는 AI 쪽에서 도구 호출 실패로 처리되어 대화 흐름이 끊깁니다.

| 상황 | 응답 |
|---|---|
| 분석 완료 | `profileStatus: "COMPLETED"` + 상품 ID 채움 |
| 분석 중 | `profileStatus: "PENDING"`, 상품 ID는 빈 배열 |
| 아직 분석된 적 없음 | `profileStatus: "NONE"`, `sourceVersion: 0`, 빈 배열 |
| 분석 실패 (§2.3 타임아웃 판정) | `profileStatus: "FAILED"`, 빈 배열 |
| 해당 행 자체가 없음 | 위 "아직 분석된 적 없음"과 같은 형태로 정규화해 반환 |

#### 오류·재시도

| HTTP | `error.code` | 조건 | AI 처리 |
|:---:|:---|:---|:---|
| `200` | — | **항상 이 값입니다.** 캐시 유무·분석 상태는 `profileStatus`로 구분 | 상태별 반환 규칙 적용 |
| `400` | `INVALID_REQUEST` | Path의 `recipientUserId`가 안전한 양의 정수가 아님 | 도구 호출 실패로 처리. 프로필 없이 답변 진행 |
| `401` / `403` | `UNAUTHORIZED` / `FORBIDDEN` | 서비스 토큰 오류 · 접근 권한 없음 | 도구 호출 실패로 처리. 프로필 없이 답변 진행 |
| `500` / `503` | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | Backend 오류 | 재시도 없이 프로필 없이 답변 진행 (대화를 끊지 않음) |

> code 문자열은 7.7과 같은 **AI팀 제안값**이며 확정은 BE팀 몫입니다. AI는 HTTP 상태로만 분기합니다.

AI는 `COMPLETED`가 아니면 프로필 없이 평소대로 검색만으로 답변을 진행합니다.

---


<a id="77-get-internalv1aiproductsexport-상품-전체-export"></a>

### 7.9 상품 전체 export

```http
GET /internal/v1/ai/products/export
```

| 제공 | 호출 | 인증 |
|---|---|---|
| Backend | AI Catalog CLI (개발자 수동 실행) | 서비스 Bearer 토큰 |

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 값·규칙 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <service_token>` |
| Header | `Accept` | string | 권장 | N | `application/json`; 응답 형식은 endpoint로 고정 |
| Path 변수 | 없음 | — | — | — | 고정 경로 |
| Query | 없음 | — | — | — | 페이지·필터 파라미터 없음 |
| Body | 없음 | — | — | — | GET 요청 본문 없음 |

#### 요청 예시

```http
GET /internal/v1/ai/products/export
Authorization: Bearer <service_token>
Accept: application/json
```

#### 응답 스키마 · 200 OK

> **모델**: `SuccessResponse<ProductExport>`. 최상위 `message`·`data`는 공통 HTTP 봉투를 따릅니다. 아래 키는 모두 포함하며, `description` 값이 없으면 `null`을 반환합니다. null 허용과 키의 필수 여부는 별개입니다.

| 응답 필드 | 타입 | 포함 | Nullable | 원본·계산 | 설명 |
|---|---|---|---|---|---|
| `data.generatedAt` | UTC ISO 8601 | 필수 | N | Backend 생성 시각 | 목록을 만든 시각 |
| `data.products` | array | 필수 | N | 동일 스냅샷의 일관 읽기 결과 | 동기화 대상 전체 상품 |
| `data.products[].productId` | 안전한 양의 정수 | 필수 | N | `products.id` | 상품 ID |
| `data.products[].name` | 문자열 | 필수 | N | `products.name` | 상품명 |
| `data.products[].brand` | 문자열 | 필수 | N | `products.brand` | 브랜드명 |
| `data.products[].description` | 문자열 또는 `null` | 필수 | Y | `products.description` | 상품 설명 |
| `data.products[].categoryId` | 안전한 양의 정수 | 필수 | N | `products.category_id` | 카테고리 ID |
| `data.products[].categoryName` | 문자열 | 필수 | N | `categories.name` | 카테고리명 |
| `data.products[].price` | 0 이상 정수 | 필수 | N | `products.price` | 현재 가격 |
| `data.products[].available` | boolean | 필수 | N | `products.quantity > 0` | 현재 판매·추천 가능 여부 |
| `data.products[].updatedAt` | UTC ISO 8601 | 필수 | N | 상품과 카테고리 DB 컬럼 `updated_at` 중 늦은 값 | 검색 내용이나 판매 가능 상태가 마지막으로 바뀐 시각 |

#### 반환·처리 규칙

| 항목 | 규칙 |
|---|---|
| 반환 범위 | 삭제되지 않고 카테고리가 유효한 전체 상품. `productId` 오름차순 |
| 삭제 제외 | `products.deleted_at` 또는 `categories.deleted_at`이 있는 행 제외 |
| 품절 | 재고 0인 상품도 `available: false`로 포함 |
| 빈 목록 | `200`, `data.products: []` |
| 조회 일관성 | 상품·카테고리 JOIN의 단일 일관 읽기 또는 동일 스냅샷을 유지하는 트랜잭션 |
| 여러 SELECT | read-only만으로 같은 시점이 보장되지 않음. 실제 DB의 격리 수준·스냅샷 범위 확인 |
| 가격·재고 | export 시점의 값. 이후 변경될 수 있으며 결제·재고 확보의 근거가 아님 |
| 현재 상품 표시 | FE는 기존 Backend 상품 API의 현재 상세 모델로 카드 표시. 최종 선물 검증은 Backend 담당 |
| 동기화 지연 | 수동 동기화 사이에는 검색 후보가 오래될 수 있음 |
| 호출 시점 | AI가 결정. API 계약에 주기를 고정하지 않으며 채팅마다 호출하지 않음 |
| 책임 | Backend에 별도 scheduler 요구 없음. embedding·검색 색인은 AI 내부 책임 |

#### 응답 예시

예시는 상품 1건이며 실제 응답은 위 조건의 전체 목록입니다.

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

<details>
<summary>추가 응답 예시 · 빈 목록 / 설명 없음·품절</summary>

**빈 목록 · 200**

```json
{"message":"상품 목록을 조회했습니다.","data":{"generatedAt":"2026-09-09T07:00:00Z","products":[]}}
```

**설명 없음·품절 · products 원소**

```json
{"productId":1203,"name":"데일리 텀블러","brand":"브랜드명","description":null,"categoryId":12,"categoryName":"리빙","price":79000,"available":false,"updatedAt":"2026-09-09T06:00:00Z"}
```

</details>

#### 오류·재시도

| HTTP | 의미 |
|:---:|:---|
| `200` | 전체 목록 반환. 상품이 없으면 `data.products: []` |
| `401` | 서비스 토큰 오류 |
| `403` | 서비스 접근 권한 없음 |
| `5xx` | Backend 또는 상품 DB 오류 |

| 항목 | 처리 |
|---|---|
| 오류 본문 | `{message, error: {code, traceId}}` |
| 401·403 | 서비스 인증·접근 권한 확인 |
| 5xx·통신 실패 | 기존 AI 색인 유지 후 재시도 |
| 상세 error.code | Backend export의 목록은 확인 대상. 채팅 검증 서버 코드를 그대로 적용하지 않음 |

#### 확인이 필요한 값

| 항목 | 현재 규칙·확인 범위 |
|---|---|
| 브랜드 | 현행 `brand`는 문자열. 원본 브랜드가 없는 상품의 처리 정책은 Backend 확인 필요 |
| 가격 | 통화·단위·상한은 Backend 확인 필요 |
| 미확정값 처리 | 확인 전에 nullable 계약으로 넓히거나 필수 키를 생략하지 않음. 예시만으로 새 제약을 도입하지 않음 |
| 날짜·시각 | 기존 UTC ISO 8601(`Z`) 유지 |

<details>
<summary>운영 약속 · 호출 연락과 수동 실행</summary>

> **🤝 호출 시점은 운영 약속으로 정합니다 (코드 아님)**
>
> 상품은 배포 시점에만 바뀌므로 AI는 주기적 폴링을 하지 않고, **Backend가 AI에게 변경을 통지하는 API도 두지 않습니다.** 대신 다음 순서로 진행합니다.
>
> 1. **BE 개발자가 상품 데이터를 업데이트·배포하면 AI팀 개발자에게 사람이 직접 알려줍니다** (슬랙·회의 등). 시스템 호출이 아니며 Backend에 개발할 코드가 없습니다.
> 2. 연락을 받은 **AI팀 개발자가 Catalog CLI를 수동 실행**하고, CLI가 이 엔드포인트를 호출해 전체 목록을 받아 검증·활성화 절차로 색인을 교체합니다.
> 3. 색인 실행 후 **AI팀이 색인 결과를 확인**합니다. 확인 절차는 AI 내부 규격 소관이며 Backend가 할 일은 없습니다.
>
> **연락이 누락되면 AI는 낡은 상품 목록으로 계속 추천하게 되므로**, 이 통지는 배포 절차에 포함되어야 합니다.

</details>

<details>
<summary>설계 참고 · GET과 전체 목록</summary>

상품 원본을 변경하지 않는 조회이므로 GET을 사용합니다. 전체 목록으로 삭제된 ID까지 판단하므로 현재 계약에 페이지네이션은 없습니다. 호출 사이 데이터가 바뀌면 응답은 달라질 수 있습니다.

</details>

---

## 이전 수정 이력

아래 코멘트의 이전 필드명·응답 형식은 변경 경위이며 현행 규칙이 아닙니다. 현재 연동에는 위 본문의 2026-09-08 camelCase 개정을 적용합니다.

<details>
<summary>이전 계약과 수정 경위 펼치기</summary>

### 채팅·export 계약 복원 코멘트 — 2026-09-07 / Dylan

9월 4일 풀스택에 전달한 채팅·상품 export 연동 계약과 Wiki 사이의 차이를 맞췄습니다. 채팅 카드는 `product_id`·`reason`만 반환하고 최신 상품 정보는 Backend에서 조회하도록 복원했습니다. Conversation PUT 복구, Turn 재시도, 취소 경합, 저장형 SSE와 오류 복구 규칙을 보충했으며, export는 `generated_at`과 전체 목록 반환 조건을 복원했습니다.

이번 수정 범위는 채팅·export 계약과 관련 공통 모델·오류 적용 범위입니다. 프로파일링(7.6), 헬스체크(7.8), 내부 검색(7.9), 추천풀 콜백(7.10)은 유지했습니다. 채팅·export의 경로·필드·상태 규칙을 바꿀 때는 FE·Backend 영향 범위를 확인하고 풀스택 연동 명세와 함께 갱신해 주세요. 이 코멘트는 계약 문서 복원 기록이며 구현 완료를 뜻하지 않습니다.

---

</details>

---

<details>
<summary><b>AI 파트 변경 코멘트 — 2026-09-09 / emet</b> (확정본 <code>v3.2.3</code>에 반영 완료, 펼치기)</summary>

### AI 파트 변경 코멘트 — 2026-09-09 / emet

## 1. 엔드포인트 구성 — 2개 제외, 1개 신설, 번호 재정렬

| v3.2.3 |
|---|---|---|
| 7.7 상품 전체 export | **7.9** | 뒤로 이동 |
| 7.8 서빙 헬스체크 | **제외** | 호출자 없음 |
| 7.9 로컬 pgvector 검색 모듈 | **제외** | HTTP 엔드포인트 아님 |
| 7.10 추천풀 콜백 저장 | **7.7** | |
| — | **7.8 수신자 프로필 조회** | 신설 |

**제외 이유**: 이 문서는 연동 계약이므로 **상대편이 호출하거나 상대편이 지켜야 할 것**만 담습니다. 구 7.8은 호출자가 없고(Backend는 호출하지 않으며 쿠버네티스는 이 프로젝트에서 쓰지 않습니다), 구 7.9는 AI 내부 파이썬 모듈이라 둘 다 계약이 아닙니다.

**번호 순서**: 7.6 요청 → 7.7 콜백 → 7.8 조회로 프로파일링 생애주기가 이어지고, 같은 경로를 쓰는 7.7·7.8이 나란히 놓이며, 독립된 관심사인 상품 동기화가 맨 뒤로 갑니다.

## 2. 7.6 프로파일링 웹훅

| 항목 | gitwiki | 이 버전 |
|---|---|---|
| 호출 시점 | 취향·리뷰 변경 시 **즉시 Push** | **디바운스** — 마지막 변경 후 1시간, 구간 시작 후 6시간 상한 |
| `reviews` 개수 | 제한 없음 | **최신순 최대 10개** |
| `reviews` 항목 | `productId`·`productName`·`categoryName`·`rating`·`reviewText` | **`productId`·`rating`·`reviewText`** |
| 분석 중 갱신 | 규정 없음 | **갱신 잠금 명세 신설** |
| 필드·상태 코드 | 예시 JSON만 | **표로 명시** |

**디바운스로 바꾼 이유**: 변경마다 즉시 호출하면 사용자가 짧은 시간에 여러 번 고칠 때마다 LLM 분석이 돌아 불필요한 AI 비용이 발생합니다.
**리뷰 항목을 줄인 이유**: 상품명·카테고리명은 AI가 7.9로 받아둔 상품 카탈로그에서 `productId`로 알아낼 수 있어 중복입니다.
**잠금이 필요한 이유**: 잠금 없이 디바운스 시각을 초기화하면, 분석이 도는 사이 들어온 수정이 덮여 **영영 분석되지 않습니다.**

## 3. 7.7 추천풀 콜백 저장 (구 7.10)

| 항목 | gitwiki | 이 버전 |
|---|---|---|
| 경로 끝 | `/profile-cache` | **`/profile`** |
| `profileEmbedding` | 벡터 포함 | **삭제** |
| 추천 상품 | `recommendedProducts` — 객체 배열(`productName`·`similarityScore` 포함) | **`recommendedProductIds`** — 정수 배열 |
| 요청 `recipientUserId` | 없음 | **추가** + path 일치 검증 |
| 저장 판정 | 규정 없음 | **순서 역전만 `409`** |
| 필드·상태 코드 | 예시 JSON만 | **표로 명시** |

**`profileEmbedding`을 뺀 이유**: Backend가 벡터 인덱스를 갖고 있지 않아 활용할 곳이 없습니다.
**ID 배열로 줄인 이유**: 상품 상세는 Backend가 정본으로 갖고 있어 중복 전달입니다(7.2 카드 응답과 같은 CQRS 패턴). 유사도 점수도 담지 않으며 **배열 순서가 곧 순위**입니다.
**요청에 `recipientUserId`를 넣은 이유**: URL 없이 본문만 보고도 로그·재시도 결과를 비교할 수 있게 하기 위해서입니다.

## 4. 7.8 수신자 프로필 조회 — 신설

`GET /api/internal/v1/recipients/{recipientUserId}/profile` (7.7과 같은 경로, 메서드만 다름)

AI Agent가 대화 도중 **도구(Tool)로 호출**해 저장된 프로필을 직접 읽습니다. 캐시가 없거나 분석 전이어도 **항상 `200`**이며 `profileStatus`로 구분합니다 — `404`면 도구 호출 실패로 처리돼 대화가 끊기기 때문입니다.

## 5. 7.9 상품 전체 export (구 7.7)

경로·응답 규격은 **gitwiki와 동일**하고, **호출 시점만 운영 약속으로 명시**했습니다. 상품은 배포 때만 바뀌므로 폴링도, Backend가 보내는 통지 API도 두지 않고, **BE 개발자가 사람이 직접 알려주면 AI팀 개발자가 색인 작업을 수동 실행**합니다.

> Push(Backend가 AI로 직접 전송)도 검토했으나, 두 배포 파이프라인이 서로 의존하게 되어(그 시점에 AI가 재시작 중이면 실패) 철회했습니다.

## 6. §2 데이터 모델

- **§2.1** — `sourceVersion` 행 추가. 취향·비선호·리뷰가 **등록·수정될 때마다** +1이며 **API 호출 횟수와 무관**합니다.
- **§2.3 신설** — `profileStatus` 4단계(`NONE`/`PENDING`/`COMPLETED`/`FAILED`)와 세팅 주체.

**`FAILED`만 Backend가 판정하는 이유**: AI는 분석 실패 시 재시도 후 콜백 없이 종료하므로, "`PENDING`인데 콜백이 오지 않는 상태"를 Backend가 타임아웃으로 보는 편이 정확합니다. 단 **디바운스 대기 중은 제외**해야 합니다 — 정상 대기가 실패로 표시됩니다.

## 7. §1 다이어그램 · §4 개요표

- Rate Limiter 노드에서 **`1분 3회 쿼터` 수치 삭제** — Backend가 FE를 제한하는 BE 자체 정책이라 이 계약의 범위가 아닙니다.
- 색인 Worker 표기를 **`AI팀 개발자가 수동 실행`**으로 변경, 콜백 경로 `/profile-cache` → `/profile`, **7.8 도구 호출 간선 추가**.
- §1 도입부와 §4 개요표의 *"설계 검토 항목"* 분류를 **BE 요청 대상**으로 갱신.

## 미확정 값

| 값 | 현재 표기 | 상태 |
|---|---|---|
| 디바운스 최대 대기 상한 | 6시간 | AI팀 제안값 — 팀 확정 필요 |
| `FAILED` 판정 타임아웃 | 10분 | AI팀 제안값 — BE 운영 기준에 맞게 조정 가능 |

## 참고

- 이 문서는 **와이어에 오가는 계약**만 담습니다. AI 내부 동작과 Backend 구현 요청은 이 문서의 범위 밖입니다.
- **확정 gitwiki는 수정 금지**라 손대지 않았으며, 이 설계서가 gitwiki를 교체할 때 함께 반영됩니다.

</details>

---

### AI 파트 변경 코멘트 — 2026-09-10 / emet

계약 내용(경로·필드·상태 코드·동작 규칙)은 **하나도 바꾸지 않았고**, 표기 양식만 맞췄습니다.

## 1. 7.6~7.8 스키마 표기를 채팅·export와 동일 양식으로 통일

확정본 `v3.2.3`은 채팅(7.1~7.5)과 상품 export(7.9)에 `요청 스키마`·`응답 스키마` 표와 `포함`·`Nullable` 열을 도입했는데, **AI 파트(7.6~7.8)만 구 표기(`요청 필드` 표·`✅`)가 남아 한 문서 안에 두 양식이 섞여 있었습니다.** 세 절을 새 양식으로 맞췄습니다.

| 항목 | 확정본 `v3.2.3` | 이 버전 |
|---|---|---|
| 절 머리 | `* **통신 방향**` 불릿 나열 | **`제공 / 호출 / 인증` 표** |
| 요청 | `요청 필드` 표 — Header·Path가 표에 없음 | **`요청 스키마` 표** — `위치` 열로 Header·Path·Body 구분 |
| 요청 부가 규칙 | 본문 산문 | **`요청 구성` 표** (Query·Method·호출 주체) |
| 응답 | `필수` 열 없음 | **`포함`·`Nullable` 열** |
| **7.7 응답** | 필드표 없음 (예시 JSON만) | **응답 필드표 신설** |
| **7.7·7.8 Path** | `recipientUserId`가 경로에만 있고 표에 없음 | **Path 행 추가** |
| 7.7 검증 규칙 | 인용문 문단 | **`검증·저장 규칙` 표** |
| 오류 | 표 제목 없이 나열 | **`오류·재시도` 절로 분리** |

**PL 미팅(2026-09-09) 피드백** *"입출력 스키마를 추가하고 각 필드의 필수 여부를 표시할 것"*을 AI 파트에 적용한 결과입니다.

## 2. 7.6~7.8 `제공/호출` 표기 통일

같은 주체를 `AI Backend (FastAPI)`·`Main Backend (Spring Boot)`·`Backend` 세 이름으로 부르고 있었습니다. §4 개요표·Header 행·7.9가 이미 쓰는 **`Backend` / `AI ○○`** 표기로 맞췄습니다. 7.9는 기준이 된 절이라 변경 없습니다.

## 3. 7.6~7.8 `error.code` 정의 — 유일한 계약 추가

§2 봉투 표는 `error.code`를 *"HTTP 실패 시 필수"*로 규정하는데, code 목록은 7.5(채팅)에만 있고 AI 파트는 7.7 `400`의 `RECIPIENT_ID_MISMATCH` 하나뿐이었습니다. **BE가 7.7 `409`를 구현할 때 넣을 문자열이 문서에 없었습니다.** 세 절의 오류표에 `error.code`·조건·처리 열을 넣었습니다.

| 절 | 반환 주체 | 추가된 code |
|---|---|---|
| 7.6 | AI | `INVALID_REQUEST` · `UNAUTHORIZED` / `FORBIDDEN` · `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` — **7.5와 같은 체계** |
| 7.7 | Backend | 위 공통 + **`STALE_SOURCE_VERSION`** (`409`) |
| 7.8 | Backend | 위 공통 |

7.7·7.8은 Backend가 반환하므로 **code 문자열은 AI팀 제안값**입니다. AI는 HTTP 상태로만 분기하므로 BE가 체계를 바꿔도 연동은 깨지지 않습니다.

## 4. §2.3 — `sourceVersion`의 두 가지 의미 명시

§2.1의 `sourceVersion`(현재 데이터 버전)과 7.8 응답의 `sourceVersion`(프로필이 만들어진 버전)이 같은 이름으로 다른 것을 가리켜, 7.8 행에만 굵게 적혀 있던 설명을 §2.3에 올렸습니다. 필드명은 바꾸지 않았습니다 — 7.7 요청과 7.8 응답이 같은 스키마여야 하기 때문입니다.

## 5. 7.7 `sourceVersion` 설명 방향 수정

*"7.6 요청 때 받은 값을 그대로 **반환**"* → *"그대로 **실어 보냄**"*. AI → Backend 요청 필드라 "반환"은 방향이 반대였습니다.

## 미확정 값 (변동 없음)

| 값 | 현재 표기 | 상태 |
|---|---|---|
| 디바운스 최대 대기 상한 | 6시간 | AI팀 제안값 — 팀 확정 필요 |
| `FAILED` 판정 타임아웃 | 10분 | AI팀 제안값 — BE 운영 기준에 맞게 조정 가능 |

---

### AI 파트 변경 코멘트 — 2026-09-16 / emet (v3.2.7)

`v3.2.6` 대비 **본문에 적용한 것**입니다. 팀원이 v3.2.6에서 바꾼 것(§1을 API 연동도·역할표·1.2 선택적 Profile 확장으로 재구성)은 그대로 두었고 외부 계약은 아래 두 가지만 다릅니다.

## 1. 7.7·7.8에서 태그 필드 제거 — 태그는 AI가 보관

| 항목 | 확정본 v3.2.6 | 이 버전 |
|---|---|---|
| 7.7 요청 본문 | `recipientUserId` · `sourceVersion` · `profileStatus` · `preferredTags` · `dislikedTags` · `recommendedProductIds` | **`preferredTags`·`dislikedTags` 삭제** |
| 7.8 응답 `data` | 위와 같은 스키마 | **`preferredTags`·`dislikedTags` 삭제** |
| §1.2 표 | "저장한 분석 결과와 추천 상품 ID" / "저장된 프로필·상태·버전 조회" | 추천 상품 ID만 / AI는 7.8을 호출하지 않음 |
| 태그 저장 위치 | Backend (`recipient_profile_caches`) | **AI `ai_profile.recipient_profiles`** (사용자 ID PK) — 담당파트 상세설계서 §1.7 |

**이유**: 태그는 AI가 만들고 AI(채팅·검색)만 쓰는 값입니다. Backend는 태그로 하는 일이 없고, AI는 외부용 2필드 외에 내부 3축·근거·검증 판정을 함께 보관해야 합니다. Backend 계약에서 빼면 추출 규칙을 바꿔도 계약이 흔들리지 않습니다.

**Backend에 확인할 것**: (1) `recipient_profile_caches`의 태그 컬럼 삭제 (2) 7.8 유지 여부 — AI는 더 이상 호출하지 않으며 FE 상태 표시용이면 `profileStatus`·`recommendedProductIds`로 충분 (3) 사용자 데이터 삭제 시 AI 테이블 삭제 경로.

## 2. 7.6 `reviews[].reviewText` — Nullable Y (2026-09-15 코멘트, 본문 반영)


| 항목 | 확정본 v3.2.5 | 이 버전 |
|---|---|---|
| `reviews[].reviewText` | 필수 · Nullable **N** | 필수 · Nullable **Y** — 글이 없으면 `null` |
| `reviews` 규칙 | (없음) | 리뷰는 **수정·삭제 없음**, 별점 필수·글 선택, 글 없는 리뷰도 포함 |
| §2.1 `sourceVersion` | 취향·비선호·리뷰 "등록·수정" | 취향·비선호 "등록·수정", 리뷰 "등록" |

**이유**: 서비스의 리뷰는 별점 필수·글 선택이고 작성 후 수정·삭제가 없습니다(2026-09-15 확인). 기존 계약은 `reviewText`가 null 불가라 **별점만 있는 리뷰를 보낼 방법이 없었습니다.** 별점만으로도 카테고리 수준 선호 신호가 되므로 제외하지 않고 `null`로 싣습니다. 리뷰 수정이 없으므로 디바운스의 근거는 취향·비선호 수정과 리뷰 연속 작성으로 좁혀집니다.
