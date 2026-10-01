# AI 메시지 큐 통신 아키텍처 제안

상태: **검토용 제안 · 미합의 · 미구현**  
기준일: 2026-10-01

## 1. 결론부터

**후보 풀 갱신 요청만 MQ로 보내고, 결과는 기존 HTTP 콜백 계약을 유지하는 구조를 우선 제안한다.** 흐름은 `BE → 요청 큐 → AI`, `AI → HTTP 콜백 → BE` 두 가지다. AI의 기존 `profile_runs` 실행·결과 기록을 재사용하고, 별도 Job·Outbox·Inbox 테이블이나 결과 큐는 1차 범위에 넣지 않는다.

현재 v1은 LLM 없이 비선호·재고 없음 상품을 제외하고 조회수순으로 최대 30개 상품 ID를 만든다. 30개는 MQ 처리량 근거가 아니다. 목적은 AI 장애 중 요청 보관과 처리량 제어다. **장애 복구 요구가 작으면 HTTP에 영속 재시도만 보강하는 편이 더 단순하다.** MQ가 가장 좋은 선택인지는 측정 후 결정한다.

## 2. 현재 코드와 필요한 보강

main 코드 기준이며 배포 상태는 별도 확인이 필요하다. 기존 HTTP 요청 경로는 `POST /api/internal/v1/ai/profile/extract-and-pool`, 결과 계약은 `POST /api/internal/v1/recipients/{recipientUserId}/profile`이다.

| 구간 | 현재 있는 것 | 도입 시 필요한 것 |
|---|---|---|
| BE 요청 | 변경 감지·dirty·debounce·dispatch 시 sourceVersion 증가 | 기존 프로필 행에 입력 snapshot·변경 표식·발행 대기를 원자 저장하고 복구 스캐너 추가 |
| AI 실행 | profile_runs, 입력 hash, 실행 상태, callback_payload 저장·재전송 | MQ consumer, 명시적 처리 결과, 실행 중 lease·재시작 복구, 동일 키 입력 검증 |
| BE 결과 | 프로필 entity·repository 보조 로직 | 콜백 controller/service, 원자적 최신성 검사, 멱등 반영, PENDING 만료·재조정 |
| 메시지 전달 | HTTP 202와 AI 콜백 전송 코드 | 내구성 있는 요청 큐, 발행 확인, 제한 재시도·DLQ·모니터링 |

BE 콜백 수신부와 PENDING 재시도 스케줄러는 구현 완료로 간주하지 않는다. 기존 AI `dispatch()`는 오류를 삼키고 `None`을 반환하므로 **함수 반환을 성공 ACK로 연결하면 안 된다.** 실행 중 중복 요청의 단순 skip도 완료를 의미하지 않는다.

## 3. 최소 구조와 처리 순서

```mermaid
flowchart LR
    B["BE · 최신성 관리<br/>프로필 행에 발행 대기"]
    Q["내구성 있는 요청 큐"]
    A["AI 워커<br/>profile_runs 실행·결과"]
    B -->|"고정 입력 + 논리 키"| Q
    Q -->|"요청 전달"| A
    A -->|"HTTP 결과 콜백"| B
    A -.->|"BE 커밋 확인 후 ACK"| Q
```

클라이언트는 BE에만 연결하며 원본 저장 성공과 후보 풀 갱신 완료를 구분한다. 큐에는 갱신 요청만 넣고 분석·검증·검색은 AI 내부에서 처리한다. 아래는 정상 처리 순서다. 재시도·DLQ는 보조 경로이며 별도 업무 결과 큐가 아니다.

```mermaid
sequenceDiagram
    participant B as BE
    participant Q as 요청 큐
    participant A as AI 워커
    B->>B: debounce 후 세대·입력·변경 표식·발행 대기 원자 저장
    B->>Q: 동일 논리 키와 고정 입력 발행
    Q-->>B: 발행 확인
    Q->>A: 요청 전달
    A->>A: 중복 확인 · 실행 또는 저장 결과 재사용
    A->>A: 완료 결과와 프로필 저장 확인
    A->>B: HTTP 결과 콜백
    B->>B: 최신성 확인 · 결과와 상태 원자 커밋
    B-->>A: COMMITTED 또는 확정된 폐기 사유
    A-->>Q: 요청 ACK
```

## 4. 계약은 기존 식별자를 활용

논리 키는 `(recipientUserId, sourceVersion)`으로 한다. 재시도에는 같은 키·입력을 쓰고 의도적 재계산은 새 세대로 준비한다.

| 위치 | 최소 내용 |
|---|---|
| 요청 | schemaVersion, recipientUserId, sourceVersion, 고정 inputSnapshot |
| 결과 콜백 | recipientUserId, sourceVersion, 순서가 보존된 recommendedProductIds |
| BE 내부 발행 대기 | pendingRequest, snapshot의 변경 표식, 발행 상태·기한 |
| AI 내부 | 실행 상태·lease, 입력 hash, callback_payload, 재시도 횟수 |

필드명은 제안이며 새 `jobId`, `eventId`, 외부 `attempt`를 필수화하지 않는다. AI 태그·실행 횟수는 AI가 관리한다. 빈 recommendedProductIds도 정상 결과가 될 수 있다.

**현재 sourceVersion은 dispatch 준비 시 증가하는 요청 세대다.** 원본 변경 버전으로 조용히 바꾸지 않는다. v1.6 문서의 원본 sourceVersion·profileSourceVersion과 의미가 다르므로 GET 계약 전환 전에 증가 시점·저장 위치·호환 규칙을 따로 합의한다. 최신 GET 데이터를 과거 세대의 입력처럼 처리하지 않는다.

## 5. 단순해도 필요한 다섯 가지 안전장치

1. **입력과 최신성 표식을 함께 고정한다.** BE의 기존 `recipient_profiles` 행에 pendingRequest JSON, 캡처한 변경 표식, PENDING·발행 대기를 한 트랜잭션으로 저장한다. 현재 메모리의 PreparedProfileDispatch로는 재시작 후 입력을 복원하지 못한다. 수신자당 활성 요청 하나를 두고, 준비 시 해당 dirty를 원자적으로 소비한다. 이후 원본 변경은 별도 표식·dirty로 남긴다. 입력·표식도 일관되게 읽는다.
2. **발행 누락을 복구한다.** 스캐너가 미확인 발행을 같은 키·입력으로 재전송한다. 브로커 수락과 라우팅을 확인한다. 발행 후 상태 갱신·최종 실패·만료 처리도 키와 claim 조건부로 하여 빠른 완료나 최신 작업을 덮어쓰지 않는다. 이 기존 행은 영속 발행 의도, 즉 Outbox와 같은 역할을 하며 원자 저장 필요성은 남는다. 발행 확인은 AI 완료 확인이 아니다. [RabbitMQ ACK·confirm](https://www.rabbitmq.com/docs/confirms)
3. **중복 실행보다 잘못된 완료를 막는다.** AI는 재사용 가능한 완료 결과와 필요한 저장 완료를 확인한 뒤 콜백만 재시도한다. 결과와 프로필의 두 DB 저장은 원자화하거나 누락 저장을 복구한다. 같은 키에 다른 입력 hash가 오면 계약 오류로 분류한다. 실행 중 요청은 lease·복구 정책으로 처리하고, 프로세스 종료 후 영구 RUNNING이 되지 않게 한다. 일부 중복 계산은 허용하되 exactly-once를 보장하지 않는다.
4. **BE 커밋을 확인한 뒤 ACK한다.** BE는 활성 요청 세대와 캡처 후 원본이 바뀌지 않았음을 원자적으로 검사한다. 결과·상태 커밋 후 성공을 응답하고, 이미 커밋한 같은 키는 200 no-op으로 응답한다. 오래된 결과는 반영하지 않고 그 콜백 키에 일치하는 이전 PENDING만 해제하며 새 dirty는 보존한다. 현재 dirty는 202 이후 지워지므로 단순 `dirty != null` 검사는 빠른 정상 콜백도 거절할 수 있다. 이 경쟁 조건을 준비 트랜잭션에서 해결해야 한다. ACK 가능한 폐기는 계약상 확정된 구세대·삭제 사유로 한정하고, 임의의 409를 구세대로 간주하지 않는다.
5. **실패를 끝까지 정리한다.** BE 장애·일시 오류는 저장 결과로 지연 재시도하며 즉시 requeue 반복을 피한다. 횟수·기한을 넘거나 잘못된 입력이면 원래 키와 원인을 DLQ에 보존하고 경보를 낸다. DLQ가 BE의 PENDING을 자동 종료하지 않으므로 BE의 deadline·정합성 점검이 실패 또는 재요청으로 정리한다. BE가 내려가 있으면 실패 콜백만으로 해결할 수 없다.

큐·메시지의 내구성, 필요한 복제 범위, 재시도 전환 중 유실 방지도 검증한다. 재전달은 발생할 수 있으므로 멱등 처리는 계속 필요하다. [RabbitMQ 신뢰성](https://www.rabbitmq.com/docs/reliability)

## 6. 이 정도부터 시작하는 이유

기존 콜백과 AI 실행 기록을 활용해 상태·큐를 줄인다. 대신 결과를 마무리할 때 BE 콜백 endpoint가 필요하며, BE 장기 장애는 재시도와 backlog로 이어진다. 결과 전달 분리나 다중 구독이 필요할 때 요청·결과 큐와 별도 Outbox·Inbox를 재검토한다. 고비용 LLM 단계가 생기면 실제 중복 비용을 보고 단계별 checkpoint를 추가한다.

MQ가 필요하면 **RabbitMQ를 PoC 후보**로 둔다. ACK·발행 확인·소비량 제어가 작업 전달에 맞고 Spring·Python 간 JSON 계약을 사용할 수 있다. 브로커 감시·패치·복구·복제 운영 비용은 추가된다. 단일 브로커는 HA가 아니며 최종 스택·도입 확정은 아니다. AWS 운영 조건이면 [SQS Standard](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html), 기존 Redis 운영 경험이면 [Streams](https://redis.io/docs/latest/develop/use-cases/streaming/)도 비교할 수 있다.

**HTTP 영속 복구안과 요청 큐 한 경로**를 같은 부하로 비교한다. 발행 전후 종료, confirm·ACK 유실, AI 재시작, BE 장기 장애, 변경 직후 빠른 콜백, 중복·역순 결과, 탈퇴 후 재전달을 주입한다. 누락·잘못된 최신 결과·영구 PENDING이 없는지, 복구 시간·가장 오래된 작업·결과 지연·운영 비용을 측정한다. 성능 개선 수치는 아직 없다.

상품 동기화는 이후 선택 사항으로 기존 export·snapshot 교체 경로를 재사용한다. 채팅 HTTP/SSE·동기 GET·검색은 유지한다. 갱신 중 이전 후보를 노출한다면 현재 비선호·판매 가능성을 재검증하고, 안전하지 않으면 대기 상태를 보여준다. 입력·DLQ 보관 기간과 탈퇴 시 삭제·재전달 차단도 합의한다. **기존 API 명세와 BE·Cloud·소스 코드 변경은 별도 합의와 구현 작업이다.**

## 7. 채팅 포인트 차감에 적용한다면

**포인트 차감은 BE의 원자적 처리부터 구현하고, MQ는 종료 결과 전달을 복구해야 할 때 선택한다.** 아래는 미합의 제안이다. 현재 확인한 문서·코드에는 채팅 차감액·환급 계약이 없다. 차감 대상 사용자, 정액/사용량 기준, 접수/성공 시점, 취소·부분 답변 환급, 포인트 지급 정책을 먼저 합의해야 한다.

### 먼저 보장할 BE 처리

- **정액 선차감 방식이면**, BE가 로그인·대화 소유권·수신자 권한과 서버 가격을 검증한 뒤, 잔액 조건부 차감·차감 원장·고정된 턴 요청의 전송 대기를 한 DB 트랜잭션에 저장한다. 커밋 후 AI를 호출하며 네트워크 응답 동안 DB 트랜잭션을 유지하지 않는다. 단순 잔액 조회 후 나중에 차감하면 동시 요청이 잔액을 초과할 수 있다. [MySQL 잠금 읽기](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)
- 차감 대상 사용자·conversationId·turnId와 원장 행위에 유일 제약을 두고, 같은 키의 다른 입력은 거절한다. 재시도·SSE 재연결은 같은 유료 턴이다. 차감 후 서버가 종료되거나 AI 접수 응답이 유실되면 저장한 같은 ID·입력으로 복구하고 다시 차감하지 않는다. 환급은 확정된 결과가 정책에 해당할 때만 원차감과 연결해 원장·잔액을 원자 반영하며 중복 환급을 막는다.
- **성공 시 차감 방식이면**, 실행 전에 잔액을 예약해 다른 턴이 쓰지 못하게 하고, 종료 결과에 따라 차감을 확정하거나 예약을 해제한다. 생성 후 잔액만 확인하는 방식은 무료 실행·초과 사용을 막지 못한다.

### MQ가 유용해지는 조건

채팅 요청·답변의 HTTP/SSE는 유지한다. BE 장애 중에도 AI의 종료 상태·사용량을 보관하고 정산을 나중에 재개해야 한다면 서버 간 이벤트 전달에 MQ를 검토한다. 단순 정액 차감만 필요하면 MQ 없이 BE 원장과 영속 재시도로 시작할 수 있다.

이벤트를 도입할 때는 AI의 최종 상태와 발행 대기를 원자 저장하고, 발행 확인·제한 재시도·실패 경보를 둔다. 기존 기록을 확장할 수 있으면 별도 Outbox 테이블부터 추가하지 않는다. BE는 멱등 정산을 커밋한 뒤 ACK한다. 전달 이벤트 식별자와 차감 대상 turnId를 구분하며, SSE의 턴별 순번을 전역 이벤트 키로 쓰지 않는다. [RabbitMQ 신뢰성](https://www.rabbitmq.com/docs/reliability)

**FE의 SSE 수신 여부는 정산 근거로 쓰지 않는다.** [채팅 API 계약](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/AI-백엔드-채팅-API-명세서)상 202는 접수이며, 연결 종료는 생성 취소가 아니다. FAILED·CANCELLED에도 부분 답변과 비용이 남을 수 있으므로 끊김·타임아웃만으로 자동 환급하지 않는다. 같은 턴의 영속 상태를 재조회하고, 기한을 넘긴 미확정 건은 경보·수동 검토로 넘긴다.

도입 전 동시 잔액 소진, 중복 차감·환급, 차감 직후 종료, 접수 응답 유실, 취소·완료 경합, 이벤트 재전달을 시험한다. **잔액·원장 정합성이 우선이며, MQ는 이를 대신하지 않는다.**

### 근거 문서와 코드

- [풀스택 AI 기능 연동 명세 v1](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/풀스택-AI-기능-연동-명세-v1) · [상품 검색기 실행 안내](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품-검색기-실행-안내)
- [AI 결과 저장](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/pipeline.py#L193-L210) · [중복·dispatch](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/intake.py#L104-L257) · [콜백 응답 분류](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/backend.py#L67-L75)
- [BE 취향 저장](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/main/src/main/java/com/gift/gift/domain/preference/service/PreferenceSaveService.java) · [BE dispatch 준비](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/864d077dd0e2ffd066a88a6e4ae3a23eb97b987f/src/main/java/com/gift/gift/domain/recommendation/service/ProfileDispatchTransactionService.java#L29-L79)
- [BE 현재 구현 범위](https://github.com/100-hours-a-week/KTB4-12th-BE/pull/175) · [dirty 처리](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/864d077dd0e2ffd066a88a6e4ae3a23eb97b987f/src/main/java/com/gift/gift/domain/recommendation/entity/RecipientProfile.java#L293-L330)
