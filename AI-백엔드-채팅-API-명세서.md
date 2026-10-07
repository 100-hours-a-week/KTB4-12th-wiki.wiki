# AI 백엔드 채팅 API 명세서

BE는 로그인·대화 소유권·수신자 접근 권한을 확인하고 사용자 ID와 질문을 전달한다. AI는 답변과 상품 ID를 반환한다. 수신자 취향은 프로파일러 자료를 AI 내부에서 활용하며, BE는 취향·recipientContext·sourceVersion·preparedContext·모델·추론 설정을 채팅 요청에 넣지 않는다.

## 1. 연결과 인증

- HF 시험 origin: `https://wjo-ai-chat-demo.hf.space`
- 제품 서비스 API base path: `/v1/chat/conversations`
- 인증: 모든 요청에 `Authorization: Bearer <AI_SERVICE_TOKEN>`
- JSON PUT: `Content-Type: application/json`; SSE GET: `Accept: text/event-stream`

서비스 토큰은 BE의 비공개 설정에 보관한다. 제품 API에는 체험 코드나 쿠키가 필요하지 않다. FE는 BE를 호출하고 BE가 AI를 호출한다. HF는 제품 FE origin에 대한 CORS 허용을 제공하지 않으며, FE → BE의 인증·CORS는 BE가 관리한다. 운영 URL과 서비스 토큰은 AI 담당자가 별도로 전달한다.

`senderUserId`는 BE가 로그인 정보에서 결정한다. `recipientUserId`는 수신자의 `users.id`이며 친구 관계 ID가 아니다. 대화에 연결한 두 ID는 변경할 수 없다.

## 2. 요청과 응답

JSON은 UTF-8·camelCase다. 대화·턴 ID는 BE가 생성한 UUID v4이며, 사용자·상품 ID는 숫자형 정수 `1..9007199254740991`이다. 숫자 문자열·boolean·필수 필드의 null은 허용하지 않는다. 질문은 trim 후 1~200 Unicode 코드 포인트, body는 최대 20,000 bytes다. 알 수 없는 필드는 400이다.

| Method | Base path 뒤 경로 | 응답 |
|---|---|---|
| PUT | `/{conversationId}` | 최초 201, 같은 대화 복구 200 |
| GET | `/{conversationId}` | 대화 200 |
| PUT | `/{conversationId}/turns/{turnId}` | 처리 중 202, 종료 턴 200 |
| GET | `/{conversationId}/turns/{turnId}` | 턴 200 |
| GET | `/{conversationId}/turns/{turnId}/events?afterEventId=0` | 200 text/event-stream |
| PUT | `/{conversationId}/turns/{turnId}/cancellation` | 현재 턴 200 |

대화 PUT의 필수 body:

```json
{"senderUserId":7,"recipientUserId":42}
```

턴 PUT의 필수 body:

```json
{"message":"3만원 이하 선물 추천해줘"}
```

GET과 취소 PUT은 body가 없다. Query는 이벤트 GET의 `afterEventId`만 받는다(선택, 0 이상 정수, 기본 0).

HTTP 성공 응답의 `message`는 문자열이고 `data`는 대화 또는 턴이다. 대화는 `conversationId`와 `turns`를 포함하며 turns는 빈 배열일 수 있다.

```json
{"message":"대화를 조회했습니다.","data":{"conversationId":"22222222-2222-4222-8222-222222222222","turns":[]}}
```

```json
{"message":"질문 상태를 조회했습니다.","data":{"turnId":"11111111-1111-4111-8111-111111111111","status":"PROCESSING","message":"3만원 이하 선물 추천해줘","blocks":[],"lastEventId":0}}
```

| Turn 필드 | 형식·포함 조건 |
|---|---|
| turnId | UUID v4 문자열, 필수 |
| status | PROCESSING, COMPLETED, FAILED, CANCELLED 중 하나, 필수 |
| message | 접수한 질문 문자열, 필수 |
| blocks | 순서가 있는 블록 배열, 필수; 빈 배열 가능 |
| lastEventId | 마지막 저장 이벤트 번호, 0 이상 정수, 필수 |
| progressMessage | 처리 중 진행 문구 문자열, 선택; 종료 시 생략 |
| error | FAILED에서만 필수인 `{message:문자열}`; 다른 상태에서 생략 |

필드는 null 대신 생략 조건을 따른다. 텍스트 블록은 `{"type":"text","text":"답변"}`, 카드 블록은 아래 형식이다. 카드 블록은 턴당 최대 하나, 상품은 중복 없이 1~3개이며 reason은 trim 후 1~200자다. 텍스트만 완료할 수도 있다.

```json
{"type":"cards","products":[{"productId":101,"reason":"조건에 맞는 상품입니다."}]}
```

예제 회원·상품 ID는 형식 설명용이다. 카드는 실제 BE 상품 ID를 대조한 뒤 상세 조회와 연결한다.

## 3. SSE·재연결·취소

저장이 끝난 이벤트만 보낸다. id는 턴별 1부터 증가하고 data는 성공 봉투 없이 UTF-8 JSON으로 보낸다. 각 이벤트는 빈 줄로 끝난다.

| event | data | 반영 |
|---|---|---|
| progress | `{"message":"진행 문구"}` | 진행 문구 교체 |
| answer.delta | `{"delta":"답변 조각"}` | 마지막 텍스트 블록에 추가; 없으면 새 블록 |
| cards | `{products:[{productId,reason}]}` | 카드 블록 추가 |
| turn.finished | 전체 최종 Turn | 상태·blocks·lastEventId를 최종 값으로 교체 |

```text
id: 1
event: answer.delta
data: {"delta":"조건에 맞는 선물을 찾아볼게요."}

id: 2
event: turn.finished
data: {"turnId":"11111111-1111-4111-8111-111111111111","status":"COMPLETED","message":"3만원 이하 선물 추천해줘","blocks":[{"type":"text","text":"조건에 맞는 선물을 찾아볼게요."}],"lastEventId":2}

```

이벤트는 id 순서대로 반영한다. progress·delta·cards의 고정 조합을 가정하지 않는다. 마지막 이벤트는 turn.finished이고 status는 COMPLETED·FAILED·CANCELLED 중 하나다. FAILED는 error.message를 포함하며 실패·취소에도 부분 blocks를 보존한다.

마지막 완전히 처리한 id를 `afterEventId`로 보내면 그 이후를 재생한다. Last-Event-ID 헤더는 사용하지 않는다. 중복 id는 재적용하지 않는다. 저장된 마지막 번호보다 큰 cursor는 409이며 GET 턴의 snapshot과 lastEventId로 복구한다. 종료 턴의 마지막 번호로 구독하면 이벤트 없이 종료한다. HTTP 200이나 EOF만으로 완료를 판단하지 않는다.

Heartbeat는 약 10초마다 `: keep-alive` 주석과 빈 줄이며 id가 없다. BE 프록시는 버퍼링·압축 없이 `Content-Type: text/event-stream`, `Cache-Control: no-store, no-transform`을 유지한다. Idle timeout은 30초보다 길게, 전체 timeout은 현재 생성 기한 180초에 여유를 둔다. UTF-8·줄·이벤트 경계를 누적 파싱한다.

취소는 body 없는 cancellation PUT이다. 먼저 저장된 종료 상태가 유지된다. SSE 연결 종료는 생성 취소가 아니다.

## 4. 재시도와 오류

같은 대화 PUT은 같은 두 사용자 ID, 같은 턴 PUT은 같은 conversationId·turnId·정규화된 질문을 사용한다. ID를 다른 입력에 재사용하면 409다. 종료 턴의 동일 요청은 저장 결과를 반환하며 다시 생성하지 않는다. 한 대화에서 PROCESSING 턴은 하나만 허용한다.

```json
{"message":"요청 형식이나 값이 올바르지 않습니다.","error":{"code":"INVALID_REQUEST","traceId":"33333333-3333-4333-8333-333333333333"}}
```

| HTTP | error.code | 처리 |
|---|---|---|
| 400 | INVALID_REQUEST | 필드·타입·길이 수정 |
| 401 / 403 | UNAUTHORIZED / FORBIDDEN | 인증·권한 확인 |
| 404 | NOT_FOUND | 대화·턴 연결 확인 |
| 405 | METHOD_NOT_ALLOWED | HTTP Method 확인 |
| 409 | CONFLICT | ID 재사용·활성 턴·수신자·cursor 확인 |
| 413 | PAYLOAD_TOO_LARGE | body 크기 수정 |
| 429 | TOO_MANY_REQUESTS | 제한된 backoff 후 같은 ID/body로 복구 |
| 500 / 503 | INTERNAL_SERVER_ERROR / SERVICE_UNAVAILABLE | GET 상태 확인 후 같은 ID/body로 제한된 재시도 |

응답 유실을 새 UUID로 복구하지 않는다. Retry-After가 있으면 따른다. 접수 뒤 생성 실패는 FAILED terminal로 확인하며 새 유료 생성을 자동 재시도하지 않는다. HF gateway의 HTML 502/503은 위 JSON 형식과 다를 수 있다. 지원 요청에는 traceId를 사용하고 토큰·비공개 취향 원문을 로그에 넣지 않는다.

<a id="recipient-context"></a>

## 5. 제품 연결 확인

AI는 프로파일러 자료의 취향 활용·버전 처리·실패 대응을 내부에서 담당한다. BE에 취향 snapshot 전달이나 채팅용 새 프로필 GET을 요구하지 않는다. 비공개 원문·비선호 목록·snapshot은 공개 응답과 SSE에 포함하지 않는다.

| 확인 항목 | 남은 범위 |
|---|---|
| 상품·자료 버전 | AI 검색 ID와 BE products.id·categoryId 대조, 상품 동기화 자료 버전과 상세 조회 연결 |
| 사용자 크레딧 | 접수·실패·취소·동일 턴 재시도의 차감·환불 정책 |
| 보존·삭제 | 대화·취향 자료의 보존과 삭제 전달 범위 |

## 6. 현재 확인 범위

HF에서는 위 HTTP·저장형 SSE·재연결·취소·멱등성을 시험할 수 있다. [무료 시험 인증과 경로](https://wjo-ai-chat-demo.hf.space/guide#testing)는 제품 서비스 인증과 구분한다. AI 내부 프로파일러 자료 연결, 실상품 ID 대조, 제품 FE → BE → AI 종단 검증과 운영 부하는 별도 확인 대상이다.

필수 채팅 계약은 이 문서에 모두 있다. OpenAPI(`/docs`, `/openapi.json`)는 기존 인증을 유지하는 참고 자료다.
