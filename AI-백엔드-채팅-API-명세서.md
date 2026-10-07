# AI 백엔드 채팅 API 명세서

BE는 인증된 사용자와 수신자를 연결하고 질문을 전달한다. AI는 답변과 상품 ID를 반환한다. 모델·공급자·추론 설정은 AI 서버가 관리하며 BE 요청에 포함하지 않는다.

이 문서는 제품 연동 기준이다. 현재 HF 시험 서버에서 확인할 수 있는 통신과 아직 구현·합의가 필요한 기능을 아래에서 구분한다. 화면 체험과 무료 API 시험은 [시험 안내](https://wjo-ai-chat-demo.hf.space/guide/testing.md)를 따른다.

## 1. 연결과 책임

제품 API의 base path는 `/v1/chat/conversations`다. 운영 base URL과 서비스 토큰은 AI 담당자가 BE에 전달한다. HF 주소는 시험 환경이며 제품 운영 주소로 확정한 것은 아니다.

BE → AI 요청에는 `Authorization: Bearer <AI_SERVICE_TOKEN>`을 붙인다. BE는 모든 대화·턴 조회, SSE, 취소 요청에서 사용자 로그인·대화 소유권·수신자 접근 권한을 확인한다. 서비스 토큰은 BE의 비공개 설정에 보관한다. FE는 BE만 호출하며 AI 서비스 토큰을 받지 않는다.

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

일반 성공 응답은 `{message, data}`다. 대화의 data는 `{conversationId, turns}`이며 턴의 data는 아래 형태다.

```json
{"turnId":"11111111-1111-4111-8111-111111111111","status":"PROCESSING","message":"3만원 이하 선물 추천해줘","blocks":[],"lastEventId":0}
```

```typescript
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

progressMessage는 처리 중에만 나타난다. FAILED에는 error.message가 있으며 다른 종료 상태에는 없다. 카드 블록은 턴당 최대 하나이고 상품은 중복 없이 1~3개다. 추천 이유는 trim 후 1~200자이며 텍스트만 완료할 수도 있다. 예제 사용자 ID는 형태 설명용이다.

## 3. SSE·재연결·취소

SSE에는 PostgreSQL 저장이 끝난 이벤트만 보낸다. event ID는 턴별 1부터 증가하며 data는 HTTP 성공 봉투로 감싸지 않는다.

| event | data | 처리 |
|---|---|---|
| progress | `{message}` | 진행 상태 표시 |
| answer.delta | `{delta}` | 답변 문자열 추가 |
| cards | `{products:[{productId,reason}]}` | 상품 카드 반영 |
| turn.finished | 전체 최종 Turn | 상태와 블록을 최종 snapshot으로 교체 |

```text
id: 1
event: progress
data: {"message":"조건을 확인하고 있습니다."}

id: 2
event: answer.delta
data: {"delta":"추천 상품을 찾았습니다."}

```

마지막 완전히 처리한 id를 afterEventId로 보내면 그 이후 이벤트를 재생한다. 기본값은 0이며 마지막 저장 번호보다 큰 커서는 409다. 종료 턴의 마지막 번호로 연결하면 이벤트 없이 종료한다. Last-Event-ID 대신 query를 사용한다.

중복 id는 다시 적용하지 않는다. id 누락·커서 오류가 있으면 GET 대화 또는 GET 턴으로 snapshot을 복구하고 lastEventId 이후를 구독한다. HTTP 200이나 EOF만으로 성공을 판단하지 않는다. turn.finished 또는 GET의 COMPLETED·FAILED·CANCELLED를 확인한다.

취소 PUT에는 body가 없다. 먼저 저장된 종료 상태가 유지되며 실패·취소에도 부분 답변을 보존한다. SSE 연결을 닫는 것은 생성 취소가 아니다.

BE 프록시는 스트림을 버퍼링·압축하지 않고 Content-Type: text/event-stream과 Cache-Control: no-store, no-transform을 유지한다. 약 10초 heartbeat를 고려해 idle timeout은 30초보다 길게, 전체 timeout은 현재 최대 생성 기한 180초에 여유를 둔다. FE는 UTF-8·줄·이벤트 경계를 누적 파싱하며, BE 인증 헤더가 필요하면 fetch 스트림을 사용한다.

## 4. 재시도와 오류

BE는 최초 요청의 UUID와 제품 입력을 보관한다. 같은 요청 재전송은 같은 UUID·질문·합의된 컨텍스트를 사용한다. 내용이 바뀐 질문에는 새 turnId를 사용한다. COMPLETED·FAILED·CANCELLED 턴의 동일 요청은 저장 결과를 반환하며 모델을 다시 실행하지 않는다. 한 대화에 PROCESSING 턴은 하나만 허용한다.

오류 응답은 `{"message":"…","error":{"code":"…","traceId":"UUID v4"}}`다.

| HTTP | code | 처리 |
|---|---|---|
| 400 | INVALID_REQUEST | 타입·길이·필드·상태 조합 수정 |
| 401 / 403 | UNAUTHORIZED / FORBIDDEN | 인증·접근 권한 확인 |
| 404 | NOT_FOUND | 대화·턴·binding 확인 |
| 409 | CONFLICT | ID 재사용·다른 활성 턴·수신자·커서 확인 |
| 413 | PAYLOAD_TOO_LARGE | 요청 크기 수정 |
| 429 | TOO_MANY_REQUESTS | 접수 한도 확인, 같은 ID/body로 제한된 backoff |
| 500 / 503 | INTERNAL_SERVER_ERROR / SERVICE_UNAVAILABLE | 저장 상태 확인 후 같은 ID/body로 제한된 재시도 |

응답 유실·일시적 장애를 새 UUID 생성으로 복구하지 않는다. 접수 뒤 검색·모델 실패는 HTTP 오류 대신 FAILED terminal로 전달된다. 부분 답변을 보존하고 새 유료 생성으로 자동 재시도하지 않는다. HF gateway의 HTML 502/503은 AI JSON 오류 형식과 다를 수 있다. traceId를 지원 요청에 전달하되 토큰·취향 원문·raw prompt를 로그에 넣지 않는다.

<a id="recipient-context"></a>

## 5. 수신자·상품 컨텍스트

수신자의 비공개 취향은 추천에 사용하되 발신자에게 원문·비선호 목록이나 요약을 직접 공개하지 않는다. 사용자 본인이 대화에서 밝힌 조건과 수신자의 저장 원본을 구분한다. AI의 공개 응답·SSE에는 비공개 snapshot을 포함하지 않는다. 상품 선택에서 생기는 추론과 모델의 추측까지 완전히 차단한다는 보장은 아니다.

현재 HF는 선택적 recipientContext를 전달받는 v1.5.2 시험 구현이며 BE 프로필을 자동 GET하지 않는다. 제품에서 AI가 새 턴마다 BE 프로필을 조회하는 전환은 아직 구현·배포 전이다. 전환 전 개인화 연동은 아래 합의 없이 완료로 간주하지 않는다.

| 결정할 항목 | 연결 조건 |
|---|---|
| 취향 전달 | 현재 턴 snapshot을 BE가 전달할지, AI가 BE GET으로 조회할지와 전환 시점 |
| sourceVersion | 현재 취향 원본 버전과 분석 요청·완료 버전의 매핑. 실행 시도 번호로 사용하지 않음 |
| 프로필 GET | 경로·서비스 인증 범위·일관 읽기·실패 상태·저장 및 기존 턴 재시도 호환 |
| 준비 후보 | preparedContext를 사용할지와 실제 검색 productIds·snapshotId 전달 주체 |
| 상품 동기화 | BE products.id와 AI 검색 ID·카테고리 ID의 일치, export·카테고리 인증과 실제 갱신 |
| 사용자 크레딧 | 접수·실패·취소·동일 턴 재시도의 차감·환불 의미 |
| 보존·삭제 | 요청·대화·취향 snapshot·분석 자료·백업의 보존과 삭제 전달 범위 |

preparedContext는 별도 합의한 후보 최적화이며 기본 제품 요청에 필수인 필드가 아니다. AI 검색의 실제 숫자 ID와 동일 snapshot만 사용한다. 임의 카카오 ID 변환이나 문서 예제 ID를 사용하지 않는다. 카드는 실제 BE 상품 ID 대조를 마친 뒤 상품 상세와 연결하며 가격·재고·삭제·상세 조회 실패를 BE에서 처리한다.

## 6. 현재 확인 범위

현재 HF에서 대화·턴·저장형 SSE·재연결·취소·멱등성의 직접 통신을 시험할 수 있다. 모델 설정은 서버에서 관리하며 기존 시험 턴에 저장된 model 값의 동일 재시도 호환은 제품 모델 선택 기능을 뜻하지 않는다.

AI 공개 답변 입력 경계와 저장 턴을 먼저 복구하는 수정은 HF에 배포돼 있다. 합성 자료 검증과 실제 사용자 정보 보호·제품 종단 검증은 구분한다. 프로필 GET 전환, 실제 BE 상품 ID 동기화, 제품 FE → BE → AI 권한·SSE 프록시, 운영 부하·고가용성은 별도 검증 대상이다.
