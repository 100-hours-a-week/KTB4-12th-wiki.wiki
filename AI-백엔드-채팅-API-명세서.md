# AI 백엔드 채팅 API 명세서

BE는 인증된 사용자와 수신자를 연결하고 질문을 전달한다. AI는 답변과 상품 ID를 반환한다. 수신자 취향은 프로파일러가 받아온 자료를 AI 내부에서 활용하며 BE가 채팅 요청으로 다시 전달하지 않는다. 모델·공급자·추론 설정도 AI 서버가 관리한다.

이 문서는 제품 연동 기준이다. 현재 HF 시험 서버에서 확인할 수 있는 통신과 아직 구현·합의가 필요한 기능을 아래에서 구분한다. 화면 체험과 무료 API 시험은 [시험 안내](https://wjo-ai-chat-demo.hf.space/guide#testing)를 따른다.

## 1. 연결과 책임

제품 API의 base path는 `/v1/chat/conversations`다. 현재 HF 시험 origin은 `https://wjo-ai-chat-demo.hf.space`이므로 서비스 인증을 사용하는 전체 URL은 `https://wjo-ai-chat-demo.hf.space/v1/chat/conversations/{conversationId}`다. 운영 base URL과 서비스 토큰은 AI 담당자가 BE에 전달한다. HF 주소는 제품 운영 주소로 확정한 것은 아니다.

BE → AI 요청에는 `Authorization: Bearer <AI_SERVICE_TOKEN>`을 붙인다. BE는 모든 대화·턴 조회, SSE, 취소 요청에서 사용자 로그인·대화 소유권·수신자 접근 권한을 확인한다. 서비스 토큰은 BE의 비공개 설정에 보관한다. FE는 BE만 호출하며 AI 서비스 토큰을 받지 않는다.

JSON body가 있는 PUT은 `Content-Type: application/json`, SSE GET은 `Accept: text/event-stream`을 사용한다. 제품 서비스 API에는 체험 코드·쿠키·별도 저장소 인증 헤더가 필요하지 않다. 서비스 토큰은 공유 서비스 권한이므로 AI가 제품 사용자의 로그인을 대신 확인하는 것으로 해석하지 않는다. AI는 저장된 대화와 턴의 연결을 검증한다.

HF는 제품 FE origin에 대한 CORS 허용을 제공하지 않는다. 서버인 BE → AI 호출과 FE → BE 호출로 구성하고, FE → BE의 CORS·로그인 정책은 BE에서 적용한다. 무료 시험의 코드·개인 세션 쿠키 인증은 [시험 안내](https://wjo-ai-chat-demo.hf.space/guide#testing)에서 별도로 설명한다.

`senderUserId`는 BE가 로그인 정보에서 결정한다. `recipientUserId`는 수신자의 `users.id`이며 친구 관계 ID가 아니다. 대화에 연결한 두 사용자 ID는 이후 변경할 수 없다.

## 2. 요청과 응답

JSON은 UTF-8·camelCase다. `conversationId`와 `turnId`는 BE가 생성한 UUID v4를 사용한다. 사용자·수신자·상품 ID는 안전한 양의 정수 `1..9007199254740991`이며 숫자 문자열·boolean은 허용하지 않는다.

질문은 앞뒤 공백 제거 후 1~200 Unicode 코드 포인트다. HTTP 요청 body는 최대 20,000 bytes이며 알 수 없는 필드는 400이다.

| Method | Base path 뒤 경로 | 정상 응답 |
|---|---|---|
| PUT | `/{conversationId}` | 최초 201, 동일 대화 복구 200 |
| GET | `/{conversationId}` | 저장된 대화 200 |
| PUT | `/{conversationId}/turns/{turnId}` | 처리 중 202, 종료 턴 200 |
| GET | `/{conversationId}/turns/{turnId}` | 저장된 턴 200 |
| GET | `/{conversationId}/turns/{turnId}/events?afterEventId=0` | 200 text/event-stream |
| PUT | `/{conversationId}/turns/{turnId}/cancellation` | 현재 턴 200 |

대화 생성 body:

```json
{"senderUserId":7,"recipientUserId":42}
```

새 턴 body:

```json
{"message":"3만원 이하 선물 추천해줘"}
```

대화 PUT의 `senderUserId`·`recipientUserId`, 턴 PUT의 `message`는 모두 필수이며 null을 허용하지 않는다. BE의 제품 턴 입력은 message 하나다. `recipientContext`·취향 원문·`sourceVersion`·`preparedContext`·모델 설정은 BE 채팅 입력 요구사항이 아니다. GET과 취소 PUT은 body가 없다. Query는 이벤트 GET의 선택적 정수 `afterEventId`(0 이상, 기본 0)만 사용한다.

일반 성공 응답은 `{message, data}`다. 대화의 data는 `{conversationId, turns}`이며 턴의 data는 아래 형태다.

```json
{"message":"대화를 조회했습니다.","data":{"conversationId":"22222222-2222-4222-8222-222222222222","turns":[]}}
```

```json
{"turnId":"11111111-1111-4111-8111-111111111111","status":"PROCESSING","message":"3만원 이하 선물 추천해줘","blocks":[],"lastEventId":0}
```

```typescript
type Success<T> = { message: string; data: T };
type Conversation = { conversationId: string; turns: Turn[] };
type Turn = {
  turnId: string;
  status: "PROCESSING" | "COMPLETED" | "FAILED" | "CANCELLED";
  message: string;
  progressMessage?: string;
  blocks: Block[];
  lastEventId: number;
  error?: { message: string };
};
type Block = { type: "text"; text: string }
  | { type: "cards"; products: { productId: number; reason: string }[] };
```

위 타입의 `?` 이외 필드는 필수이며 null을 허용하지 않는다. `lastEventId`는 0 이상의 정수이며 blocks와 turns는 빈 배열일 수 있다. progressMessage는 처리 중에만 나타난다. FAILED에는 error.message가 있으며 다른 종료 상태에는 없다. 카드 블록은 턴당 최대 하나이고 상품은 중복 없이 1~3개다. 추천 이유는 trim 후 1~200자이며 텍스트만 완료할 수도 있다. 예제 사용자·상품 ID는 형태 설명용이다.

## 3. SSE·재연결·취소

SSE에는 PostgreSQL 저장이 끝난 이벤트만 보낸다. event ID는 턴별 1부터 증가하며 data는 HTTP 성공 봉투로 감싸지 않는다.

| event | data | 처리 |
|---|---|---|
| progress | `{message}` | 진행 상태 표시 |
| answer.delta | `{delta}` | 답변 문자열 추가 |
| cards | `{products:[{productId,reason}]}` | 상품 카드 반영 |
| turn.finished | 전체 최종 Turn | 상태와 블록을 최종 snapshot으로 교체 |

message·delta·reason은 문자열이다. 각 이벤트는 빈 줄로 끝나며 UTF-8 JSON을 사용한다. event ID 순서대로 반영하되 progress·delta·cards가 항상 모두 오거나 정해진 조합으로 오는 것으로 가정하지 않는다. progress는 표시 문구를 교체하고, delta는 마지막 텍스트 블록에 덧붙인다(마지막 블록이 텍스트가 아니면 새 텍스트 블록). cards는 카드 블록 하나를 추가한다. 마지막 저장 이벤트는 turn.finished이며 status는 COMPLETED·FAILED·CANCELLED 중 하나다. 이후 답변 이벤트는 추가되지 않는다.

```text
id: 1
event: progress
data: {"message":"조건을 확인하고 있습니다."}

id: 2
event: answer.delta
data: {"delta":"추천 상품을 찾았습니다."}

id: 3
event: cards
data: {"products":[{"productId":101,"reason":"조건에 맞는 상품입니다."}]}

id: 4
event: turn.finished
data: {"turnId":"11111111-1111-4111-8111-111111111111","status":"COMPLETED","message":"3만원 이하 선물 추천해줘","blocks":[{"type":"text","text":"추천 상품을 찾았습니다."},{"type":"cards","products":[{"productId":101,"reason":"조건에 맞는 상품입니다."}]}],"lastEventId":4}

```

heartbeat는 `: keep-alive` 주석과 빈 줄이며 event ID가 없다. cursor를 바꾸거나 답변으로 표시하지 않는다. FAILED의 최종 Turn은 `error:{message:"…"}`를 포함하고 CANCELLED는 error 없이 부분 blocks를 유지한다. 위 상품 101은 통신 형식 예제이며 실상품으로 연결하지 않는다.

마지막 완전히 처리한 id를 afterEventId로 보내면 그 이후 이벤트를 재생한다. 기본값은 0이며 마지막 저장 번호보다 큰 커서는 409다. 종료 턴의 마지막 번호로 연결하면 이벤트 없이 종료한다. Last-Event-ID 대신 query를 사용한다.

중복 id는 다시 적용하지 않는다. id 누락·커서 오류가 있으면 GET 대화 또는 GET 턴으로 snapshot을 복구하고 lastEventId 이후를 구독한다. HTTP 200이나 EOF만으로 성공을 판단하지 않는다. turn.finished 또는 GET의 COMPLETED·FAILED·CANCELLED를 확인한다.

취소 PUT에는 body가 없다. 먼저 저장된 종료 상태가 유지되며 실패·취소에도 부분 답변을 보존한다. SSE 연결을 닫는 것은 생성 취소가 아니다.

BE 프록시는 스트림을 버퍼링·압축하지 않고 Content-Type: text/event-stream과 Cache-Control: no-store, no-transform을 유지한다. 약 10초 heartbeat를 고려해 idle timeout은 30초보다 길게, 전체 timeout은 현재 최대 생성 기한 180초에 여유를 둔다. FE는 UTF-8·줄·이벤트 경계를 누적 파싱하며, BE 인증 헤더가 필요하면 fetch 스트림을 사용한다.

## 4. 재시도와 오류

BE는 최초 요청의 UUID와 제품 입력을 보관한다. 같은 대화 PUT은 같은 두 사용자 ID, 같은 턴 PUT은 같은 conversationId·turnId·정규화된 질문을 사용한다. 내용이나 연결 대화가 다르면 409다. 내용이 바뀐 질문에는 새 turnId를 사용한다. COMPLETED·FAILED·CANCELLED 턴의 동일 요청은 저장 결과를 반환하며 모델을 다시 실행하지 않는다. 한 대화에 PROCESSING 턴은 하나만 허용한다. 기존 시험 턴에 선택적 입력을 저장한 경우 그 재시도 호환은 기존 입력으로 유지하며, 새로운 제품 턴에는 그 입력을 요구하지 않는다.

오류 응답은 `{"message":"…","error":{"code":"…","traceId":"UUID v4"}}`다.

| HTTP | code | 처리 |
|---|---|---|
| 400 | INVALID_REQUEST | 타입·길이·필드·상태 조합 수정 |
| 401 / 403 | UNAUTHORIZED / FORBIDDEN | 인증·접근 권한 확인 |
| 404 | NOT_FOUND | 대화·턴·binding 확인 |
| 405 | METHOD_NOT_ALLOWED | 지정된 HTTP Method 확인 |
| 409 | CONFLICT | ID 재사용·다른 활성 턴·수신자·커서 확인 |
| 413 | PAYLOAD_TOO_LARGE | 요청 크기 수정 |
| 429 | TOO_MANY_REQUESTS | 접수 한도 확인, 같은 ID/body로 제한된 backoff |
| 500 / 503 | INTERNAL_SERVER_ERROR / SERVICE_UNAVAILABLE | 저장 상태 확인 후 같은 ID/body로 제한된 재시도 |

응답 유실·일시적 장애를 새 UUID 생성으로 복구하지 않는다. 접수 뒤 검색·모델 실패는 HTTP 오류 대신 FAILED terminal로 전달된다. 부분 답변을 보존하고 새 유료 생성으로 자동 재시도하지 않는다. HF gateway의 HTML 502/503은 AI JSON 오류 형식과 다를 수 있다. traceId를 지원 요청에 전달하되 토큰·취향 원문·raw prompt를 로그에 넣지 않는다.

429·503에 Retry-After가 있으면 따른다. 없으면 횟수와 대기 시간을 제한한 backoff 뒤 GET 상태를 확인한다. 무한 재시도나 terminal 턴의 자동 새 질문 생성은 하지 않는다. HF는 신규 접수에 전체 활성 턴·최근 24시간 접수 한도를 적용하며 무료 시험도 포함한다. 코드 기본값은 각각 4·200이고 운영 설정에 따라 다르므로 고정 SLA로 사용하지 않는다. 체험 경로에는 개인 세션별 시간당 30회 턴 PUT 제한도 있다. 유료 생성에는 AI 내부 예산 게이트를 적용하며, 접수 후 예산·모델 실패는 FAILED로 확인할 수 있다. 시험 예산은 제품 사용자 크레딧 정책과 별개다.

<a id="recipient-context"></a>

## 5. 수신자 취향과 상품 연결

수신자의 비공개 취향은 추천에 사용하되 발신자에게 원문·비선호 목록이나 요약을 직접 공개하지 않는다. 사용자 본인이 대화에서 밝힌 조건과 수신자의 저장 원본을 구분한다. AI의 공개 응답·SSE에는 비공개 snapshot을 포함하지 않는다. 상품 선택에서 생기는 추론과 모델의 추측까지 완전히 차단한다는 보장은 아니다.

제품 책임은 확정됐다. BE는 권한을 확인한 수신자 ID를 대화에 연결하고, AI는 프로파일러가 받아온 취향 자료를 내부에서 활용한다. BE가 채팅마다 취향 snapshot을 보내거나 채팅을 위해 새 프로필 GET API를 구현할 필요는 없다. 내부 자료 연결·버전 처리·조회 실패 대응·같은 턴의 복구는 AI 책임이다. 내부 저장 스키마·최신성 보장·실패 정책은 이 문서에서 임의로 확정하지 않는다.

현재 HF의 v1.5.2 시험 구현에는 기존 선택적 컨텍스트 입력 호환이 남아 있지만, 프로파일러 자료를 제품 채팅에 자동 연결하는 기능은 이번 문서 게시·통신 시험으로 구현 또는 검증됐다고 주장하지 않는다. 이 AI 내부 연결은 AI가 구현·검증할 작업이며 BE의 추가 채팅 입력으로 대체하지 않는다.

제품 출시 전에 아래 실제 연결·정책을 확인한다. 기본 HTTP·SSE 어댑터 구현은 이 결정과 별도로 진행할 수 있다.

| 결정할 항목 | 연결 조건 |
|---|---|
| 상품 동기화 | BE products.id와 AI 검색 ID·카테고리 ID의 일치, export·카테고리 인증과 실제 갱신 |
| 사용자 크레딧 | 접수·실패·취소·동일 턴 재시도의 차감·환불 의미 |
| 보존·삭제 | 요청·대화·취향 snapshot·분석 자료·백업의 보존과 삭제 전달 범위 |

후보 준비와 검색 snapshot 관리는 AI 내부 최적화이며 BE에 preparedContext를 요구하지 않는다. AI 검색 ID를 임의 카카오 ID 변환이나 문서 예제 ID로 대체하지 않는다. 카드는 실제 BE 상품 ID 대조를 마친 뒤 상품 상세와 연결하며 가격·재고·삭제·상세 조회 실패를 BE에서 처리한다.

## 6. 현재 확인 범위

현재 HF에서 대화·턴·저장형 SSE·재연결·취소·멱등성의 직접 통신을 시험할 수 있다. 모델 설정은 서버에서 관리하며 기존 시험 턴에 저장된 model 값의 동일 재시도 호환은 제품 모델 선택 기능을 뜻하지 않는다.

AI 공개 답변 입력 경계와 저장 턴을 먼저 복구하는 수정은 HF에 배포돼 있다. 합성 자료 검증과 실제 사용자 정보 보호·제품 종단 검증은 구분한다. 프로파일러 자료의 AI 내부 연결, 실제 BE 상품 ID 동기화, 제품 FE → BE → AI 권한·SSE 프록시, 운영 부하·고가용성은 별도 검증 대상이다.

이 문서와 같은 공개 가이드의 시험 안내·클라이언트만으로 기본 BE 연동 서버를 구현하고 무료 통신 시험을 준비할 수 있다. Wiki에만 있는 필수 채팅 스키마는 없다. 상세 자동 생성 OpenAPI는 `/docs`·`/openapi.json`에서 기존 인증으로 볼 수 있으며 이 기본 구현의 필수 읽기 자료가 아니다. 운영 URL·서비스 토큰 전달, AI 개인화 연결과 §5의 제품 출시 확인은 별도로 필요하다.
