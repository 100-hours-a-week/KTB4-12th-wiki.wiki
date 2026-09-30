# AI 백엔드 채팅 API 명세서

> 계약 v1.5 · 2026-09-30 · 담당 Dylan
> Backend → AI의 요청·응답과 SSE는 이 문서를 기준으로 한다. FE·BE 구현 순서와 상품 동기화는 [풀스택 AI 연동 안내](풀스택-AI-기능-연동-명세-v1)를 따른다.

## 1. 연결과 책임

| 환경 | Origin | 용도 |
|---|---|---|
| 실제 모델 | `https://wjo-ai-chat-demo.hf.space` | 검색·LLM 응답과 추천 품질 확인 |
| Mock | `https://wjo-ai-chat-mock.hf.space` | LLM 호출 없이 HTTP·SSE·실패·취소 시험 |

두 환경 모두 API는 `Authorization: Bearer <AI_SERVICE_TOKEN>`을 사용한다. 토큰은 BE에 보관하며 FE에 전달하지 않는다. 팀용 화면 `/`, 안내 `/guide`, Swagger `/docs`는 팀 접속 인증이 필요하다. `/demo/*`는 팀용 화면 내부 경로이며 제품 연동 대상이 아니다.

FE는 서비스 BE만 호출한다. BE는 **모든 대화·턴·SSE·취소 요청에서** 로그인, 대화 소유권, 수신자 접근 권한을 확인한다. AI의 서비스 인증은 사용자별 권한 검증을 대신하지 않는다. 수신자는 친구 관계 ID가 아닌 `users.id`로 식별한다.

## 2. 공통 규칙

- JSON은 UTF-8, 필드 이름은 camelCase. 일반 성공은 `{message, data}`, 오류는 `{message, error: {code, traceId}}`.
- `conversationId`, `turnId`는 호출자가 생성한 UUID v4. 숫자 ID는 안전한 양의 정수 `1..9007199254740991`.
- 질문은 앞뒤 공백 제거 후 1~200 Unicode 코드 포인트. 알 수 없는 요청 필드는 `400`.
- 한 대화에는 `PROCESSING` 턴 하나만 허용한다. 다른 대화의 실행 한도 초과는 `429`.
- 같은 ID의 재시도는 같은 입력을 사용한다. 모델·취향 스냅샷까지 달라지면 `409`이며 새 답변으로 재실행하지 않는다.
- 대화·턴·이벤트는 AI PostgreSQL에 저장한다. SSE에는 저장이 끝난 이벤트만 노출한다.
- 취향 원본은 AI 실행·QA용 입력이다. Conversation·Turn 응답과 SSE에 원본 필드를 반환하지 않는다. 수신자 취향을 FE가 직접 조회하는 API가 아니다.

<a id="1-공통-규격"></a>
<a id="12-공통-데이터-모델-typescript-definition"></a>
<a id="13-제약-조건-및-불변식"></a>

## 3. API 네 개

Base path: `/v1/chat/conversations`

| Method | Base path 뒤 경로 | 성공 |
|---|---|---|
| PUT | `/{conversationId}` | 새 대화 `201`, 기존 대화 `200` |
| PUT | `/{conversationId}/turns/{turnId}` | 처리 중 `202`, 종료된 턴 `200` |
| GET | `/{conversationId}/turns/{turnId}/events?afterEventId=0` | `200 text/event-stream` |
| PUT | `/{conversationId}/turns/{turnId}/cancellation` | `200`, 현재 Turn |

<a id="21-대화-생성복구"></a>
<a id="21-대화-세션-생성-및-복구-conversation"></a>

### 3.1 대화 생성·복구

```http
PUT /v1/chat/conversations/{conversationId}
Authorization: Bearer <AI_SERVICE_TOKEN>
Content-Type: application/json
```

```json
{"senderUserId":7,"recipientUserId":42}
```

`senderUserId`는 BE가 로그인 정보에서 결정한다. 같은 대화 ID의 두 사용자 값은 고정되며 변경하면 `409`. 수신자를 바꾸려면 새 대화를 만든다. 기존 대화에 동일한 본문을 보내면 전체 턴 상태를 복구한다.

```json
{"message":"대화를 조회했습니다.","data":{"conversationId":"6ad38f4a-24d0-4ef7-bdca-75ac4d49026a","turns":[]}}
```

<a id="22-질문-접수상태-조회"></a>
<a id="22-질문-접수-및-상태-조회-turn"></a>

### 3.2 질문 접수·상태 조회

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}
Authorization: Bearer <AI_SERVICE_TOKEN>
Content-Type: application/json
```

```json
{
  "message":"3만원 이하 선물 추천해줘",
  "recipientContext":{
    "recipientUserId":42,
    "status":"AVAILABLE",
    "sourceVersion":8,
    "giftPreference":"차를 좋아하고 강한 향은 좋아하지 않습니다.",
    "dislikedCategories":[{"categoryId":12,"categoryName":"향수"}]
  }
}
```

| 필드 | 규칙 |
|---|---|
| `message` | 필수. 정규화된 질문 1~200자 |
| `recipientContext` | 선택. 매 새 턴에 BE가 자기 DB에서 읽어 제공하는 취향 원본. 상세는 §4 |
| `model` | 선택. 실제 모델 서버에서 OpenRouter 모델 ID 지정. 생략하면 서버 기본 모델. Mock에는 보내지 않음 |

```json
{"message":"질문 상태를 조회했습니다.","data":{"turnId":"447074ab-061c-4071-9c75-6c0d355f7c7a","status":"PROCESSING","message":"3만원 이하 선물 추천해줘","blocks":[],"lastEventId":0}}
```

`202`는 접수이며 답변 완료가 아니다. 동일 ID·동일 입력으로 다시 PUT하면 저장된 상태를 돌려준다. 종료된 턴을 재전송해도 LLM을 다시 호출하지 않는다. 본문이 바뀐 요청은 새 `turnId`가 필요하다.

모델 기본값은 `openai/gpt-6-luna`(reasoning off). 테스트 화면에서 Gemini 3.8 Flash·Claude Sonnet 5.5 선택 또는 모델 ID 입력이 가능하다. 추론 필수 모델은 지원하는 최소 추론 설정을 사용한다. 모델 선택은 턴에 고정되며 키는 AI 서버에만 둔다.

<a id="23-답변-이벤트-구독재생"></a>
<a id="23-답변-이벤트-구독-및-재생-sse"></a>

### 3.3 답변 이벤트 구독·재생

```http
GET /v1/chat/conversations/{conversationId}/turns/{turnId}/events?afterEventId=0
Authorization: Bearer <AI_SERVICE_TOKEN>
Accept: text/event-stream
```

`afterEventId`는 0 이상 정수이며 기본값은 0. 해당 번호 **이후**의 저장 이벤트부터 재생한 뒤 새 이벤트를 전달한다. 마지막 저장 번호보다 크면 `409`. 종료된 턴의 마지막 번호로 연결하면 이벤트 없이 정상 종료한다. 지원하는 Query는 `afterEventId`뿐이다.

<a id="24-답변-생성-취소"></a>

### 3.4 답변 생성 취소

```http
PUT /v1/chat/conversations/{conversationId}/turns/{turnId}/cancellation
Authorization: Bearer <AI_SERVICE_TOKEN>
```

본문은 없다. 생성 중이면 `CANCELLED`로 종료하고 이미 생성한 블록을 보존한다. 이미 종료됐다면 기존 상태를 반환한다. 여러 번 취소해도 결과는 같고, 완료와 경합하면 먼저 저장된 종료 상태가 유지된다. **SSE 연결을 닫는 것만으로 생성이 취소되지는 않는다.**

## 4. 수신자 취향 전달

**BE가 매 새 턴에 취향 원본을 전달한다.** 추천풀 보조 조회는 [수신자 프로필 캐시 GET](모델-API-설계#78-수신자-프로필-캐시-조회)으로 별도 추가한다. 이 GET은 취향 원본 전달을 대체하지 않으며 현재 데모에는 미연동이다. 첫 대화 생성 때만 보내고 계속 재사용하지 않는다. FE는 수신자 선택과 질문만 보내며, BE가 접근 권한을 확인한 뒤 원본을 조회한다.

| `recipientContext` 필드 | 타입·규칙 |
|---|---|
| `recipientUserId` | 대화에 고정된 수신자 ID와 일치. 불일치는 `409` |
| `status` | `AVAILABLE`, `NONE`, `UNAVAILABLE` |
| `sourceVersion` | `0..9007199254740991` 정수. `UNAVAILABLE`일 때만 `null` |
| `giftPreference` | 원본 취향 문자열, 최대 500자. 없으면 `null` |
| `dislikedCategories` | 최대 5개. `{categoryId, categoryName}`. ID 중복 불가, 이름 1~200자 |

객체를 제공하면 위 다섯 필드를 모두 포함한다. 카테고리 순서는 의미가 없는 집합으로 처리한다. 이름과 ID는 같은 Backend 카테고리 자료를 사용한다.

| 상태 | 의미 | 필드 제약 |
|---|---|---|
| `AVAILABLE` | 취향 원본 조회 성공, 등록 데이터 있음 | 버전 필수. 비어 있지 않은 취향 문장 또는 카테고리 필요 |
| `NONE` | 조회 성공, 등록된 취향·비선호 없음 | 버전 필수, `giftPreference:null`, `dislikedCategories:[]` |
| `UNAVAILABLE` | 조회 실패. 취향이 없다는 뜻이 아님 | `sourceVersion:null`, `giftPreference:null`, `dislikedCategories:[]` |
| 객체 생략 또는 `null` | 기존 클라이언트 호환, 이번 턴에 취향 미제공 | 이전 턴의 저장 프로필을 자동 복사하지 않음 |

`NONE`의 버전은 최초 미등록이면 0, 사용자가 기존 취향을 지웠다면 삭제가 반영된 현재 버전이다. `sourceVersion`은 원본 변경 시 증가하며 재시도 횟수로 증가시키지 않는다. BE는 버전과 원본을 일관되게 읽는다. 조회 실패 시 기본 동작은 `UNAVAILABLE`로 넘겨 대화에서 확인한 조건으로 일반 상담을 진행하는 것이다. 저장 취향을 반영한 개인화 응답이라고 설명하지 않는다. 제한된 조회 재시도는 가능하지만 실패를 `NONE`으로 바꾸지 않는다. 수신자 접근 권한이 없는 경우는 장애와 다르며, BE가 요청을 차단한다.

AI는 접수 트랜잭션에서 입력을 턴과 함께 저장한다. 같은 `turnId`에는 질문·모델·취향 입력을 그대로 재전송한다. 그 사이 원본이 변경됐어도 진행 중인 턴을 덮어쓰지 않고 다음 새 턴에 반영한다. 이전 요청에 객체를 생략했다면 그 요청의 재시도도 생략한다. **BE는 응답 유실 후 재시도할 원래 요청을 복원할 수 있어야 한다.**

취향 원본은 BE 소유, AI가 분석한 태그·근거는 AI 소유다. AI 분석 태그는 원본 버전이 맞는 경우에만 보조 자료로 사용하고 최신 원본을 덮어쓰지 않는다. 현재 데모는 전달받은 원본을 사용하며 실제 프로파일링 결과 DB와의 결합은 별도 연동 대상이다. 등록된 비선호는 추천 회피 자료이며 검색의 강제 제외·안전상 금지와 동일한 계약이 아니다.

### 4.1 취향 공개 정책 · 2026-09-30 확정

수신자의 저장 취향은 추천에 활용하되, 발신자에게 원문·비선호 목록을 직접 공개하거나 요약해 알려주지 않는다. 사용자가 이번 대화에서 직접 밝힌 조건을 설명하는 것과 BE가 제공한 비공개 원본을 공개하는 것은 구분한다. 비선호는 기본적으로 피해서 추천하고 명시적 요청과 충돌하면 확인하되, 저장된 목록을 확인 질문의 근거로 노출하지 않는다. 선물 구매의 강제 차단 조건으로 취급하지 않는다.

AI는 비공개 원본을 검색·후보 선정에서 사용하고 최종 답변 생성에 전달하는 자료와 분리하는 방향으로 구현한다. 중간 추천 이유·분석 태그·과거 답변을 통해 원본이 다시 넘어오는 경로도 확인한다. 원문 필드 제거나 비공개 지시 프롬프트만으로 보호가 완료됐다고 보지 않는다.

**현재 구현과의 차이:** 공개 HTTP·SSE에 원본 필드를 반환하지 않는 처리는 구현되어 있다. 그러나 현재 생성 모델에도 취향 문맥이 제공되므로, 답변을 통한 공개 방지와 단계별 정보 분리는 아직 미구현·미검증이다. 실제 수신자 비공개 정보를 연결하기 전에 이 경계를 구현하고 직접 목록 요구·간접 요약·다중 턴 유도에 대한 검증이 필요하다. 가상 fixture를 사용한 기존 테스트를 비공개 보호 검증으로 해석하지 않는다.

원본 스냅샷은 접근이 제한된 AI 관리자·QA에서 확인한다. 보존·삭제와 BE 요청 기록 정책은 [연동 안내 §4.1](풀스택-AI-기능-연동-명세-v1#41-확정한-운영-정책과-구현-책임)을 따른다.

## 5. 응답 모델과 SSE

```typescript
type Conversation = { conversationId: string; turns: Turn[] };
type Turn = {
  turnId: string;
  status: "PROCESSING" | "COMPLETED" | "CANCELLED" | "FAILED";
  message: string;
  progressMessage?: string;
  blocks: Block[];
  lastEventId: number;
  error?: { message: string };
};
type Block = { type: "text"; text: string }
  | { type: "cards"; products: { productId: number; reason: string }[] };
```

`progressMessage`는 처리 중에만 나타나며 종료 시 제거한다. `FAILED`에는 `error.message`가 있고 다른 상태에는 없다. 카드 블록은 턴당 최대 하나, 상품은 중복 없이 1~3개, 추천 이유는 trim 후 1~200자다. 카드 없이 텍스트만 완료할 수도 있다.

| event | SSE `data` | FE 처리 |
|---|---|---|
| `progress` | `{message}` | 진행 상태 표시 |
| `answer.delta` | `{delta}` | 현재 답변 뒤에 문자열 추가 |
| `cards` | `{products:[{productId,reason}]}` | 상품 카드 반영 |
| `turn.finished` | 최종 Turn 객체 | 전체 턴 상태로 교체하고 완료·취소·실패 판정 |

```text
id: 1
event: progress
data: {"message":"조건을 확인하고 있습니다."}

id: 2
event: answer.delta
data: {"delta":"추천 상품을 찾았습니다."}

```

SSE `data`는 HTTP 성공 봉투로 감싸지 않는다. `turn.finished` 역시 `{message,data}`가 아닌 Turn 자체다. event ID는 **턴별** 1부터 증가한다. 약 10초 간격의 `: keep-alive` 주석은 상태 변경이나 event ID가 아니다.

복구 규칙:

1. 마지막으로 화면에 반영한 event ID를 저장하고, 중복 ID는 다시 적용하지 않는다.
2. 연결 종료·일시적 오류는 마지막 ID의 `afterEventId`로 재연결한다. HTTP 200이나 EOF만으로 성공 처리하지 않는다.
3. ID 누락·커서 오류는 대화 PUT으로 전체 상태를 복구한다. 화면을 스냅샷으로 교체한 뒤 해당 턴의 `lastEventId` 이후를 구독한다.
4. `turn.finished`의 `COMPLETED`·`CANCELLED`·`FAILED`로 종료를 판단한다. 실패·취소에도 부분 답변이 남을 수 있다.
5. `404`이면 대화 binding과 최초 접수 여부부터 확인한다. 다른 UUID로 자동 재생성하거나 같은 질문을 중복 실행하지 않는다.

## 6. 오류와 재시도

<a id="3-http-에러-코드-매핑-요약"></a>

| HTTP | 처리 |
|---|---|
| 400 | 필드·타입·길이·상태 조합 오류. 요청 수정 |
| 401 / 403 | 인증·접근 정책 확인. 무조건 재시도하지 않음 |
| 404 | 대화·턴 존재 및 binding 확인 |
| 409 | ID 재사용 시 입력 불일치, 다른 활성 턴, 수신자 불일치, 잘못된 커서. 원인별 복구 |
| 413 | 요청 크기 초과 |
| 429 | 동시 실행·일일 한도. 대기 또는 운영 확인 |
| 5xx / 응답 유실 | 동일 UUID·동일 입력으로 제한된 재시도. 재실행 성공을 추정하지 말고 저장 상태 확인 |

AI 서버의 오류 코드는 HTTP 순서대로 `400 INVALID_REQUEST`, `401 UNAUTHORIZED`, `403 FORBIDDEN`, `404 NOT_FOUND`, `409 CONFLICT`, `413 PAYLOAD_TOO_LARGE`, `429 TOO_MANY_REQUESTS`, `500 INTERNAL_SERVER_ERROR`, `503 SERVICE_UNAVAILABLE`이다.

AI 오류 예: `{"message":"요청을 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"..."}}`.
생성 중 실패는 HTTP 접수 오류와 달리 `turn.finished`의 `FAILED`로 전달한다. HF 게이트웨이가 반환하는 HTML 502/503 등은 위 JSON 형식이 아닐 수 있다.

## 7. 검증 범위

실제 모델·Mock 서버는 네 API와 저장형 SSE를 제공한다. Mock은 `/mock cards`, `/mock text`, `/mock no_match`, `/mock slow`, `/mock failed`로 통신 시나리오를 시험하며 실제 취향에 맞는 추천은 하지 않는다. `recipientContext`의 검증·저장·재시도 계약은 동일하다.

제품 FE → BE → AI의 사용자 권한, 취향 원본 공급, 실제 상품 ID 대조와 SSE 프록시는 해당 환경에서 별도 확인해야 한다. HF + NUC 시험 환경의 동작을 운영 고가용성·부하 검증 완료로 해석하지 않는다. 최신 배포 검증은 [연동 안내](풀스택-AI-기능-연동-명세-v1)의 상태를 따른다.
