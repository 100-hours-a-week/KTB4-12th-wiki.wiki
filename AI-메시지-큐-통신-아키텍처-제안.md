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

## 8. 장단점·우리 프로젝트 적용 판단·검증 기준

**MQ는 취향 변경에 따른 후보 풀 갱신을 위한 조건부 후보다.** 갱신 지연을 허용하면서 장애 중 요청 보관·복구와 워커 분산이 필요할 때 가치가 있다. 도입 여부는 V2 동기 기준선 검증 후 판단하며, 아래 내용은 **미합의·미구현 제안**이다. 실제 지연·처리량 개선 수치는 아직 없다.

### 8.1 특징과 함께 따져야 할 비용

| 특징 | 기대 효과 | 비용·한계 |
|---|---|---|
| 생산자와 소비자의 처리 시점 분리 | AI가 잠시 중단돼도 접수한 갱신 요청을 보관하고 복구 후 처리 가능 | 접수 성공과 갱신 완료가 달라진다. 대기·처리·실패 상태를 추적해야 하며, 이 제안은 결과 전달에 BE HTTP 콜백이 계속 필요하다. |
| 일시적인 요청 폭증 완충 | 요청을 대기시켜 AI에 한꺼번에 몰리는 부하를 조절 | 유입량이 처리 능력을 계속 넘으면 backlog와 대기 시간이 증가한다. 큐 상한·만료·구세대 작업 처리 정책과 증설 기준이 필요하다. |
| 워커 분산과 소비량 조절 | 여러 워커에 작업을 나누고 미확인 전달량을 제한 | prefetch는 소비자/채널 범위의 미확인 메시지 수 제한이다. 전역 동시 실행 수나 초당 처리량을 보장하지 않으므로 워커 수·내부 병렬성·DB 및 외부 API 한도를 함께 조절해야 한다. |
| 내구성 설정과 수동 ACK·재전달 | 브로커·워커 재시작 때 미완료 작업을 복구할 기반 제공 | durable queue·persistent message·publisher confirm, 필요한 복제와 적절한 ACK 시점이 함께 필요하다. 중복·역순 완료와 오래된 결과는 애플리케이션이 처리해야 한다. |
| 별도 브로커 운영 | 대기량·재시도·실패 작업을 공통 전달 계층에서 관찰 | 브로커 CPU·메모리·디스크, 장애 대응·패치·복구·모니터링 부담이 추가된다. BE→큐→AI→콜백 전체를 같은 요청 키로 추적해야 한다. |

prefetch의 적용 범위는 [RabbitMQ Consumer Prefetch](https://www.rabbitmq.com/docs/consumer-prefetch), 내구성과 재전달의 전제는 [RabbitMQ Reliability](https://www.rabbitmq.com/docs/reliability)를 따른다. **DB 저장과 메시지 발행 사이의 이중 쓰기 공백은 MQ만으로 없어지지 않는다.** 발행 대기 원자 저장·복구 스캐너·멱등 반영 등 5절의 안전장치는 그대로 필요하다.

### 8.2 우리 프로젝트에 적용할 범위

- **취향 변경 → 후보 풀 갱신: 우선 검증할 후보.** 즉시 완료가 필수가 아니고 재시작 후에도 요청을 보존해야 한다면 적합하다. 같은 수신자의 연속 변경을 모두 계산하기보다 기존 debounce와 수신자당 활성 요청 구조를 활용해 변경을 합치고, 합의한 최신성 규칙으로 확정된 구세대 작업은 안전하게 건너뛴다. sourceVersion 의미는 4절을 유지한다.
- **채팅·검색: 현재 HTTP/SSE 유지.** 즉시 답변·스트리밍 경로를 바꿀 근거는 아직 없다. 작업 대기가 추가되므로 MQ 자체가 응답 지연이나 처리량 개선을 보장하지 않는다.
- **채팅 포인트: 7절의 BE 원자적 차감·예약이 우선.** AI 실행 전에 잔액 사용을 통제한다. MQ는 필요할 때 종료 상태·사용량 이벤트를 복구하는 선택지이며, 잔액 검사나 중복 정산 방지를 대신하지 않는다.

PoC 범위는 **요청 큐 하나 + AI의 기존 profile_runs + HTTP 결과 콜백**으로 유지한다. 실제 도입 전에는 V2 배포 구성과 맞춰 브로커·워커의 배포 및 운영 담당, 자원 예산, 장애 대응 범위를 합의한다.

### 8.3 HTTP 영속 복구안과 공정하게 비교하기

비교 대상은 **영속 대기·재시도·재시작 복구를 갖춘 HTTP 방식**과 **RabbitMQ 요청 큐 방식**이다. 현재의 복구가 부족한 HTTP 구현만 기준으로 삼아 MQ의 내구성 우위를 결론내리지 않는다. 두 방식의 입력·AI 처리 로직·워커 수·자원 한도와 요구하는 유실 방지·멱등성·최신성 보장을 맞춘다.

| 시험 | 관찰할 결과 |
|---|---|
| 평상시 부하와 짧은 폭증 | 취향 저장부터 최신 후보가 실제 반영될 때까지의 전체 지연(p50·p95), 완료 처리량, 대기량·가장 오래된 작업의 나이 |
| 처리 중 워커 종료·재시작 | 유실·중복 실행·중복 반영 여부, 복구 시간, 영구 RUNNING/PENDING 잔존 여부 |
| 발행·confirm·ACK 유실, BE 장기 장애 | 미확인 작업의 재전송·콜백 복구, 잘못된 완료 처리 여부, backlog 해소 시간 |
| 같은 수신자의 연속 변경·역순 완료 | 합쳐진 변경 수, 불필요한 계산량, 최신 결과 반영 시간, 구세대 결과가 최신 상태를 덮는지 |
| 지속 과부하와 운영 부담 | backlog 증가·해소, 큐 상한·만료 정책의 영향, BE·AI·브로커 CPU/메모리·디스크, 구현량과 장애 대응 절차 |

**202 응답 시간만으로 성능을 판단하지 않는다.** 202는 접수 시간이고, 사용자에게 중요한 값은 최신 추천이 준비되는 시간이다. 두 방식 모두 같은 정상·폭증·장애 시나리오에서 측정한다.

### 8.4 도입 판단 기준

1. **시험 전에 합의:** 허용 가능한 추천 갱신 지연·복구 시간, 요청 보존 범위, 중복 계산 허용 비용, 구세대 작업 정책을 정한다. 아직 합의하지 않은 수치를 목표값처럼 쓰지 않는다.
2. **HTTP로 요구사항을 만족하면:** 영속 복구안을 유지하는 편의 구현·운영 비용을 우선 비교한다.
3. **MQ를 선택하려면:** 장애 복구·부하 완충·워커 분산의 이득이 추가 운영 비용을 정당화하는지 결과로 확인한다. 단순한 밀리초 단축이나 막연한 확장성만으로 도입을 확정하지 않는다.

### 근거 문서와 코드

- [풀스택 AI 기능 연동 명세 v1](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/풀스택-AI-기능-연동-명세-v1) · [상품 검색기 실행 안내](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품-검색기-실행-안내)
- [AI 결과 저장](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/pipeline.py#L193-L210) · [중복·dispatch](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/intake.py#L104-L257) · [콜백 응답 분류](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/22fbc684c1d95679be324981cebd9bbd724a57fe/profiling/src/profiling/backend.py#L67-L75)
- [BE 취향 저장](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/main/src/main/java/com/gift/gift/domain/preference/service/PreferenceSaveService.java) · [BE dispatch 준비](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/864d077dd0e2ffd066a88a6e4ae3a23eb97b987f/src/main/java/com/gift/gift/domain/recommendation/service/ProfileDispatchTransactionService.java#L29-L79)
- [BE 현재 구현 범위](https://github.com/100-hours-a-week/KTB4-12th-BE/pull/175) · [dirty 처리](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/864d077dd0e2ffd066a88a6e4ae3a23eb97b987f/src/main/java/com/gift/gift/domain/recommendation/entity/RecipientProfile.java#L293-L330)
