# AI 백엔드 채팅 API 명세서

대화를 만들 때 senderUserId·recipientUserId를 보내고, 질문을 보낼 때 message를 보냅니다. 답변과 처리 상태는 Turn으로 반환됩니다. 상품 추천이 있으면 카드에 상품 ID와 추천 이유를 담습니다. 아래 예시는 현재 배포 API의 필수 필드로 구성한 기본 요청입니다.

## 1. 연결과 인증

- 서비스 API Base URL: `https://wjo-ai-chat-demo.hf.space/v1/chat/conversations`
- 인증: 모든 요청에 `Authorization: Bearer <AI_SERVICE_TOKEN>`
- JSON PUT: `Content-Type: application/json`; SSE GET: `Accept: text/event-stream`

아래 요청·응답과 SSE는 이 서비스 API를 기준으로 합니다. AI_SERVICE_TOKEN으로 인증하며 체험 로그인이나 세션 쿠키는 필요하지 않습니다. HF 서비스 API에는 브라우저 교차 출처 접근을 위한 CORS 허용이 설정되어 있지 않습니다. 운영 URL과 서비스 토큰은 AI 담당자가 전달합니다.

서비스 토큰은 호출 서비스를 인증합니다. 대화 조회·취소는 서비스 토큰과 UUID를 기준으로 허용되며, 최종 사용자별 소유권·수신자 접근 정책은 제품 연결 시 별도 확인할 항목입니다.

`senderUserId`·`recipientUserId`는 발신자·수신자를 식별하는 양의 정수입니다. 현재 API는 ID 형식과 대화에 저장된 ID의 일치를 검사합니다. 실제 회원 DB와의 연결은 별도 확인 항목입니다. 대화에 연결한 두 ID는 고정되므로 수신자를 바꿀 때는 새 conversationId를 사용합니다.

## 2. 요청과 응답

JSON은 UTF-8·camelCase를 사용합니다. 대화·턴 ID는 요청 측에서 생성한 UUID v4, 사용자·상품 ID는 숫자형 정수 `1..9007199254740991`입니다. 숫자 문자열·boolean·필수 필드의 null은 받지 않습니다. 질문은 trim 후 1~200 Unicode 코드 포인트입니다. Content-Length가 20,000 bytes를 초과하는 요청은 413을 반환합니다. 정의되지 않은 필드를 보내면 400을 반환합니다.

| Method | Base URL 뒤 경로 | 응답 |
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

GET과 취소 PUT에는 body를 보내지 않습니다. 이벤트 GET의 `afterEventId`는 선택이며 0 이상 정수, 기본값은 0입니다. 이벤트 GET의 다른 Query는 400을 반환합니다. 나머지 요청은 Query를 사용하지 않습니다.

위 예시는 필수 필드로 구성한 기본 요청입니다. 현재 서비스 스키마의 추가 선택 필드·제약은 서비스 인증 후 OpenAPI에서 확인할 수 있습니다. 선택 필드를 사용한 경우에도 재시도는 처음 보낸 전체 요청을 유지합니다.

턴 PUT이 202를 반환하면 질문이 저장·접수된 상태입니다. 답변은 SSE 또는 GET 턴으로 확인합니다. PROCESSING 턴은 COMPLETED·FAILED·CANCELLED 중 하나로 종료되고, 이후에는 PROCESSING으로 돌아가지 않습니다.

HTTP 성공 응답은 문자열 `message`와 대화 또는 턴을 담은 `data`로 구성됩니다. 대화에는 UUID v4 문자열 `conversationId`와 접수 순서의 `turns` 배열이 들어갑니다. turns는 빈 배열일 수 있습니다. createdAt·completedAt 같은 timestamp나 연결 사용자 ID는 응답에 포함되지 않습니다.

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

필수 응답 필드는 항상 포함되며 null을 허용하지 않습니다. 선택 필드는 위 조건에 따라 생략됩니다. 블록 type은 text·cards 중 하나입니다. type·text, 카드의 products·productId·reason은 해당 형식에서 모두 필수입니다. 텍스트 블록은 `{"type":"text","text":"답변"}`, 카드 블록은 아래 형식을 사용합니다. 카드 블록은 턴당 최대 하나이며 상품은 중복 없이 1~3개입니다. productId는 안전한 양의 정수, reason은 trim 후 1~200자 문자열, text는 문자열입니다. 카드 없이 텍스트만으로 완료할 수도 있습니다. 답변 text·delta에는 질문의 200자 상한이 적용되지 않습니다.

```json
{"type":"cards","products":[{"productId":101,"reason":"조건에 맞는 상품입니다."}]}
```

예제의 회원·상품 ID는 형식을 설명하기 위한 값입니다. 카드에는 productId·reason이 담깁니다. 상품명·가격·이미지·재고는 별도 상품 조회로 연결할 수 있습니다. 조회되지 않은 정보는 확정된 값으로 표시하지 않습니다. 추천할 상품이 없으면 카드 없이 텍스트로 COMPLETED가 될 수 있습니다.

## 3. SSE·재연결·취소

SSE는 저장이 끝난 이벤트만 보냅니다. id는 턴별로 1부터 증가하고, data에는 `{message,data}` 봉투 없이 UTF-8 JSON을 담습니다. 각 이벤트는 빈 줄로 끝납니다.

| event | data | 반영 |
|---|---|---|
| progress | `{"message":"진행 문구"}` | 진행 문구 교체 |
| answer.delta | `{"delta":"답변 조각"}` | 진행 문구 제거; 마지막 블록이 text면 추가, 아니면 새 text 블록 |
| cards | `{"products":[{"productId":101,"reason":"조건에 맞는 상품입니다."}]}` | 카드 블록 추가 |
| turn.finished | 전체 최종 Turn | 상태·blocks·lastEventId를 최종 값으로 교체 |

```text
id: 1
event: answer.delta
data: {"delta":"조건에 맞는 선물을 찾아볼게요."}

id: 2
event: turn.finished
data: {"turnId":"11111111-1111-4111-8111-111111111111","status":"COMPLETED","message":"3만원 이하 선물 추천해줘","blocks":[{"type":"text","text":"조건에 맞는 선물을 찾아볼게요."}],"lastEventId":2}

```

이벤트는 id 순서대로 반영합니다. progress·delta·cards가 항상 같은 조합으로 오는 것은 아닙니다. 마지막 turn.finished에는 COMPLETED·FAILED·CANCELLED 중 하나의 status가 들어갑니다. FAILED에는 error.message가 포함되고, 실패하거나 취소한 경우에도 부분 blocks는 남습니다.

마지막으로 완전히 반영한 id를 `afterEventId`로 보내면 다음 이벤트부터 받습니다. Last-Event-ID 헤더는 사용하지 않으며, 이미 반영한 id는 건너뜁니다. 음수·정수로 해석할 수 없는 cursor는 400, 저장된 마지막 번호보다 큰 cursor는 409입니다. 이벤트가 누락됐거나 복구 상태가 불확실하면 GET 턴의 snapshot 전체를 반영한 뒤 lastEventId 다음부터 이어받습니다. 종료된 턴의 마지막 번호로 연결하면 이벤트 없이 끝납니다. 완료 여부는 HTTP 200이나 EOF가 아닌 턴 상태로 확인합니다.

Heartbeat는 약 10초마다 `: keep-alive` 주석과 빈 줄로 오며 id는 없습니다. BE 프록시는 버퍼링·압축을 끄고 `Content-Type: text/event-stream`, `Cache-Control: no-store, no-transform`을 유지합니다. Idle timeout은 30초보다 길게, 전체 timeout은 현재 생성 기한 180초보다 여유 있게 설정합니다. 수신 데이터는 UTF-8·줄·이벤트 경계가 완성될 때까지 누적해서 파싱합니다.

취소할 때는 body 없이 cancellation PUT을 호출합니다. 성공 응답은 `{message,data:Turn}`입니다. 완료와 취소가 겹치면 먼저 저장된 종료 상태가 유지됩니다. 따라서 취소 요청이 200이어도 응답의 status를 확인해야 합니다. 반복 취소로 종료 상태가 바뀌지는 않으며, 없는 대화·턴은 404를 반환합니다. SSE 연결을 닫거나 PUT 응답이 timeout돼도 생성은 취소되지 않습니다.

## 4. 재시도와 오류

재시도할 때는 원래 입력을 유지합니다. 대화 PUT은 같은 두 사용자 ID, 턴 PUT은 같은 conversationId·turnId와 처음 보낸 전체 body를 유지합니다. 질문은 trim, 선택 필드는 스키마의 정규화 규칙을 적용한 뒤 비교합니다. turnId는 다른 대화에도 재사용하지 않습니다. 같은 ID에 다른 입력을 보내면 409입니다. 동일 질문이어도 선택 필드의 값을 바꾸면 같은 턴으로 처리되지 않습니다. 종료된 턴에 같은 요청을 보내면 저장된 결과를 받으며 답변을 다시 생성하지 않습니다. 한 대화에는 PROCESSING 턴 하나만 허용합니다.

```json
{"message":"요청 형식이나 값이 올바르지 않습니다.","error":{"code":"INVALID_REQUEST","traceId":"33333333-3333-4333-8333-333333333333"}}
```

| HTTP | error.code | 처리 |
|---|---|---|
| 400 | INVALID_REQUEST | 필드·타입·길이 수정 |
| 401 | UNAUTHORIZED | 서비스 토큰 확인 |
| 404 | NOT_FOUND | 대화·턴 연결 확인 |
| 405 | METHOD_NOT_ALLOWED | HTTP Method 확인 |
| 409 | CONFLICT | ID 재사용·활성 턴·수신자·cursor 확인 |
| 413 | PAYLOAD_TOO_LARGE | body 크기 수정 |
| 429 | TOO_MANY_REQUESTS | 제한된 backoff 후 같은 ID/body로 복구 |
| 500 / 503 | INTERNAL_SERVER_ERROR / SERVICE_UNAVAILABLE | GET 상태 확인 후 같은 ID/body로 제한된 재시도 |

응답을 받지 못했거나 timeout이 발생하면 같은 ID로 GET 턴을 호출해 접수 여부부터 확인합니다.

| 조회 결과 | 복구 |
|---|---|
| PROCESSING | snapshot을 반영하고 lastEventId 이후 SSE 구독 |
| COMPLETED·FAILED·CANCELLED | 저장 결과 사용; 같은 턴 재생성 없음 |
| 404 | 접수가 불확실한 경우 인증·대화 ID를 확인하고 원래 UUID·body로 PUT 재전송 |

접수 전에 한도에 걸리면 429를 받고, 접수 후 생성에 실패하면 턴이 FAILED로 종료됩니다. 429·503은 횟수를 제한해 간격을 두고 재시도하며 Retry-After가 있으면 따릅니다. 복구를 위해 새 UUID를 자동으로 만들지 않습니다. FAILED의 Turn.error에는 message만 포함됩니다. HTTP 오류의 code·traceId와는 별도입니다. 생성 기한이 지나도 FAILED로 종료됩니다. 종료된 턴에서 답변을 새로 생성하는 요청은 자동으로 보내지 않습니다. FAILED 턴의 예시는 아래와 같습니다.

```json
{"turnId":"11111111-1111-4111-8111-111111111111","status":"FAILED","message":"3만원 이하 선물 추천해줘","blocks":[],"lastEventId":1,"error":{"message":"답변 생성에 실패했습니다."}}
```
HF gateway의 502/503은 위 JSON 형식과 다를 수 있으므로 Content-Type과 HTTP 상태도 확인합니다. 오류를 공유할 때는 traceId를 사용하고, 토큰이나 비공개 취향 원문은 로그에 남기지 않습니다.

<a id="recipient-context"></a>

## 5. 제품 연결 확인

공개 응답은 §2의 Turn 스키마를 사용합니다. 텍스트는 text 블록, 상품은 productId·reason을 담은 cards 블록으로 반환됩니다.

| 확인 항목 | 남은 범위 |
|---|---|
| 상품·자료 버전 | AI 검색 ID와 BE products.id·categoryId 대조, 상품 동기화 자료 버전과 상세 조회 연결 |
| 사용자 크레딧 | 접수·실패·취소·동일 턴 재시도의 차감·환불 정책 |
| 보존·삭제 | 대화·취향 자료의 보존과 삭제 전달 범위 |

## 6. 현재 확인 범위

서비스 API를 직접 확인할 때는 위 Base URL에 대화·턴 UUID를 붙여 대화 PUT → 턴 PUT → SSE GET 순서로 호출합니다. 매 요청에 같은 AI_SERVICE_TOKEN을 사용하고, turn.finished의 status로 최종 결과를 확인합니다. OpenAPI(`/docs`, `/openapi.json`)와 준비 상태(`/readyz`)도 같은 서비스 토큰으로 조회합니다.

기존 AI 소스의 `app/integration_client.py`는 Python 3.10+·httpx로 실행하는 서비스 토큰용 클라이언트입니다. 실행환경에 `AI_CHAT_URL=https://wjo-ai-chat-demo.hf.space`와 AI_SERVICE_TOKEN을 설정합니다. AI_CHAT_URL에는 `/v1/chat` 경로 없이 서버 origin만 넣습니다. 토큰 값을 코드나 명령행 인자에 넣지 않습니다. 클라이언트 파일은 AI 담당자로부터 전달받거나 접근 권한이 있는 AI 소스에서 가져옵니다.

```sh
python app/integration_client.py probe
python app/integration_client.py start --sender 7 --recipient 42 --message "안녕! 짧은 응원 한 문장만 써줘." --state live-smoke.json
python app/integration_client.py status --state live-smoke.json
```

probe는 유료 모델을 호출하지 않고 준비 상태를 조회합니다. 위 start는 실제 모델을 호출하므로 승인된 비용 범위에서 실행합니다. 예제의 7·42는 합성 테스트 ID이며 실제 회원 연결을 검증한 값이 아닙니다. state 파일에는 원래 UUID·질문·수신 결과가 저장되며, 복구할 때 같은 파일을 사용합니다. 고정 응답으로 통신만 확인하는 방법은 [별도 테스트 절](https://wjo-ai-chat-demo.hf.space/guide#testing)을 참고합니다.

[채팅 체험 화면](https://wjo-ai-chat-demo.hf.space/)은 체험 코드로 로그인해 사용합니다. 이전 화면 테스트는 실제 모델·제품 턴/SSE와 서버 내부 서비스 인증을 확인한 결과이며, 외부 BE의 대화 생성부터 이어지는 직접 호출 검증은 아닙니다. 프로파일링 자료 연결, 실상품 ID 대조, 제품의 전체 연동 흐름과 운영 부하는 별도 확인 항목입니다.
