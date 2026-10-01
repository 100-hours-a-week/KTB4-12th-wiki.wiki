# AI 메시지 큐 통신 아키텍처 제안

상태: **검토용 제안 · 미합의 · 미구현**  
기준일: 2026-10-01

추천 후보 풀 갱신과 상품 카탈로그 동기화에 메시지 큐(MQ)를 적용하는 안이다. 적용 범위, BE·AI 책임, 중복·실패·늦은 결과 처리와 선택 근거를 설명한다. 메시지명·필드명은 제안이며 기존 API 계약을 대체하는 확정 명세가 아니다.

## 1. 현재 흐름과 도입 목적

확인한 main 코드 기준이며 실제 배포 상태는 별도 확인이 필요하다. BE는 비선호 선택이 실제로 달라지면 프로필을 `dirty`로 표시하고, debounce 이후 AI의 `POST /api/internal/v1/ai/profile/extract-and-pool`을 호출한다. AI는 `202 Accepted`로 접수하고, 결과를 BE의 `POST /api/internal/v1/recipients/{recipientUserId}/profile`로 콜백한다.

현재 v1은 LLM 없이 비선호·재고 없음 상품을 제외하고 조회수순으로 **최대 30개 상품 ID**를 만든다. 취향·리뷰 분석은 향후 확장이다. MQ 대상은 **수신자 후보 풀 갱신 전체**다. 30개는 결과 개수이며 MQ 처리량 근거가 아니다.

MQ 적용 목적은 이 비동기 요청·결과의 내구성 있는 전달, AI 장애 중 요청 보관, 처리량 제어와 실패 추적이다. HTTP 202·콜백도 이미 비동기이므로 MQ 도입 자체가 속도 개선 근거는 아니다. 작업량·장애 비용이 작으면 HTTP 유지가 단순할 수 있다.

## 2. 적용 범위와 책임

| 구간 | 제안 | 이유 |
|---|---|---|
| 취향·비선호 변경 후 후보 풀 갱신 | 우선 적용 | 저장 응답과 분리하고, 최신 조건을 만족하는 fallback을 제공할 수 있음 |
| 상품 변경 후 AI 카탈로그·색인 갱신 | 다음 적용 후보 | 변경을 모아서 동기화하고 실패 시 기존 snapshot 유지 가능 |
| 향후 리뷰 기반 갱신 | 같은 후보 풀 갱신 경로 재사용 | 별도 학습 큐 대신 원본 변경 → dirty → debounce에 연결 |
| 채팅 토큰 스트리밍 | 기존 HTTP/SSE 유지 | 사용자가 현재 응답을 기다리는 경로 |
| 현재 요청에 필요한 프로필 GET·상품 검색 | 동기 호출 유지 | 그 요청의 판단에 필요한 결과를 즉시 받아야 함 |
| 사용자 취향 저장 | BE DB 커밋 후 성공 응답 유지 | 저장 성공과 추천 갱신 완료는 서로 다른 상태 |

- **BE**: 원본 데이터, 갱신 시점, debounce·병합, 논리 작업 생성, 결과의 최신성 판단, 사용자에게 보여줄 상태를 소유한다.
- **AI**: 작업 중복 처리 방지, 내부 분석·검증·검색 단계, AI 전용 태그와 실행 기록, 결과 생성·재전송을 소유한다.
- **브로커**: 메시지 보관·전달·재전달을 담당한다. 업무 버전이나 최신 결과를 판단하지 않는다.

## 3. 제안 구조

**요청·결과 큐를 분리**하고 재시도·DLQ 경로를 둔다. 추출·검증·검색은 AI 워커 내부 파이프라인으로 유지한다. Outbox·Inbox·영속 작업 기록은 도입 시 추가할 구성이다.

```mermaid
flowchart TB
    client["클라이언트"]
    be["BE API · 갱신 조정"]
    beDb[("BE DB · Job · Outbox · Inbox")]
    req["요청 큐 · RefreshRecipientPool"]
    worker["AI 워커 · 내부 파이프라인"]
    aiDb[("AI DB · 중복 처리 기록 · 결과 · Outbox")]
    res["결과 큐 · RecipientPoolRefreshed"]
    retry["제한 재시도 · DLQ · 운영자 복구"]

    client -->|"저장 · 조회 HTTP"| be
    be <-->|"로컬 트랜잭션"| beDb
    beDb -->|"Outbox relay"| req
    req -->|"작업 전달"| worker
    worker <-->|"실행·결과 영속화"| aiDb
    aiDb -->|"Outbox relay"| res
    res -->|"최신성 확인 후 반영"| be
    req -.-> retry
    res -.-> retry
    be -->|"조회·폴링 · 필요 시 SSE"| client
```

Outbox는 업무 변경과 함께 저장하는 **발행 대기 기록**이며 relay가 재발행한다. Inbox는 처리한 이벤트 ID를 기록해 중복 반영을 막는다.

클라이언트는 BE에만 연결한다. 원본 저장 후 응답하고, 갱신 중·완료·실패는 조회·폴링으로 확인한다. SSE 알림은 별도 선택이다. 이전 풀을 보여준다면 stale 상태를 표시하고 현재 비선호·판매 가능성으로 재필터해야 한다. 안전성을 만족하지 못하면 안전한 일반 후보 또는 갱신 대기 화면을 사용한다.

## 4. 한 번의 갱신이 처리되는 순서

```mermaid
sequenceDiagram
    participant U as 클라이언트
    participant B as BE
    participant Q as 요청 큐
    participant A as AI 워커
    participant R as 결과 큐

    U->>B: 취향·비선호 저장
    B->>B: Tx1 원본 + preferenceVersion + dirty 커밋
    B-->>U: 저장 성공 · 추천 갱신 대기
    B->>B: debounce 후 Tx2 Job + 입력 snapshot + Outbox 커밋
    B->>Q: relay가 RefreshRecipientPool 발행
    Q->>A: 작업 전달
    A->>A: jobId 중복 검사 · 내부 파이프라인 실행
    A->>A: 결과 + 결과 Outbox 원자적 커밋
    A-->>Q: 요청 ACK
    A->>R: relay가 RecipientPoolRefreshed 발행
    R->>B: 결과 전달
    B->>B: Tx3 Inbox + Job 상태 + 최신성 검사 후 조건부 반영
    B-->>R: 결과 ACK
    U->>B: 추천 상태·결과 조회
    B-->>U: 현재 유효한 후보 풀
```

1. **원본과 작업은 별도 트랜잭션이다.** 원본 변경·버전·dirty를 Tx1에 저장한다. debounce 후 일관된 입력 snapshot을 읽고 Job·Outbox를 Tx2에 만든다. 그 사이 새 변경은 다음 갱신 대상으로 남긴다.
2. **접수한 버전의 입력을 처리한다.** 작은 입력은 불변 snapshot으로 메시지에 넣는다. 크면 정확한 버전 조회 API를 별도 마련한다. 7번 메시지에 최신 GET의 9번 데이터를 섞어 7번 결과로 기록하면 안 된다. 버전 조회 불가 시 재조정한다.
3. **재시도는 같은 `jobId`로 한다.** 완료한 중복 요청은 저장된 결과를 재사용한다. 실행 중 중복은 영속 상태·lease로 제어하고 프로세스 종료 시 만료 후 복구한다.
4. **최신 결과만 조건부 반영한다.** BE의 현재 `preferenceVersion`과 원하는 최신 `jobId`가 모두 맞을 때만 결과 포인터를 바꾼다. 오래된 결과는 처리 기록만 남긴다. Inbox·작업 상태·조건부 결과 반영은 Tx3에 묶는다.

## 5. 최소 메시지 계약과 버전 의미

| 필드 | 포함 위치 | 의미 |
|---|---|---|
| `schemaVersion`, `type` | 공통 | 메시지 구조 버전과 종류 |
| `jobId` | 요청·성공·실패 | 한 번의 논리적 갱신 작업 ID. 전달·실행 재시도 동안 동일 |
| `recipientUserId` | 요청·성공·실패 | 갱신할 수신자 |
| `preferenceVersion` | 요청·성공·실패 | 분석 입력 원본이 바뀔 때 증가하는 버전 |
| `inputSnapshot` 또는 버전 고정 참조 | 요청 | 해당 원본 버전의 취향·비선호·향후 리뷰 입력 |
| `eventId` | 성공·실패 | 결과 이벤트 중복 제거 키. 같은 이벤트 재발행 시 유지 |
| `productIds` | 성공 | 순위가 보존된 최대 30개 ID. 빈 배열도 성공 결과가 될 수 있음 |
| `failureCode` | 실패 | 최종 실패 분류. 상세 오류·재시도 횟수는 내부 기록 |

요청은 **`RefreshRecipientPool` 명령**, 성공은 **`RecipientPoolRefreshed`**, 최종 실패는 **`RecipientPoolRefreshFailed` 이벤트**다. AI 태그는 AI가 보관한다. 추적 ID·발생 시각·카탈로그 버전은 운영 요구에 따라 보완한다.

**`attempt`는 외부 필수 필드가 아니다.** 실행 횟수·백오프·모델 재시도는 AI 내부 정보다. 같은 원본의 의도적 재계산은 새 `jobId`를 발급하되 원본 버전은 유지한다.

**기존 `sourceVersion`과의 전환 합의가 필요하다.** 현재 BE 코드는 dispatch 시 `sourceVersion`을 증가시키지만, v1.6 연동 문서는 원본 `sourceVersion`과 결과의 `profileSourceVersion`을 구분한다. 이 제안의 `preferenceVersion`은 원본 변경 버전, `jobId`는 작업 식별자다. 기존 필드의 이름만 바꾸어 동일하다고 가정하지 말고, 전환 시 증가 시점·저장 위치·콜백/이벤트 호환 규칙을 먼저 확정한다. 현재 HF 채팅은 v1.5이며 v1.6 프로필 GET 전환은 별도 구현·배포 대상이다.

## 6. 중복과 실패를 견디는 조건

**at-least-once 전달이 되도록 구성**한다. 내구성 있는 큐·메시지, 발행 확인, 재전달과 필요한 복제 범위를 함께 정한다. 브로커 추가만으로 보장되지 않으며 ACK·발행 확인 유실 시 중복될 수 있다.

- **DB 저장 후 발행 누락**: BE의 Job·요청 Outbox, AI의 결과·결과 Outbox를 각각 원자 저장한다. relay는 브로커의 내구성 있는 수락 후 발행 완료로 표시한다. RabbitMQ는 publisher confirm과 라우팅 실패를 확인한다. confirm은 소비자 업무 완료 확인이 아니다.
- **ACK 시점**: AI는 결과·결과 Outbox 커밋 후 요청을 ACK한다. BE는 Inbox·작업 상태·결과 반영 커밋 후 결과를 ACK한다. 실패 시에도 최종 실패 기록과 이벤트 발행 대기를 먼저 영속화한다.
- **재시도 한도**: 일시 오류만 백오프로 제한 재시도한다. 계약 위반·잘못된 입력은 무한 재시도하지 않는다. DLQ에는 원인과 원래 ID를 보존하고, 경보·조회·재처리 담당자를 정한다.
- **영구 대기 방지**: BE 타임아웃과 AI 실행 기록을 대조한다. DLQ 진입만으로 BE 작업이 종결되지는 않으므로 실패 이벤트 또는 운영 재조정으로 끝낸다.
- **관측 항목**: 큐 대기 시간, 가장 오래된 작업 나이, 처리 시간, 재시도·DLQ 건수, Outbox 미발행 건수, 오래된 결과 폐기 수, 최신 원본 대비 결과 지연을 본다.

외부 모델 호출 직후 프로세스가 죽으면 재호출될 수 있다. **LLM exactly-once는 보장하지 않는다.** 비용 제한·체크포인트는 AI 내부에서 관리한다.

## 7. 상품 동기화로 확장하는 방법

BE 상품 변경 후 **`CatalogChanged` 사실 이벤트**를 모아서 기존 전체 export 기반 동기화를 실행하는 방향을 제안한다. 상품별 증분 upsert가 구현됐다고 전제하지 않는다.

현재 수동 `sync_catalog`의 export 조회·검증·선택적 재임베딩·snapshot 교체를 재사용한다. 실패 시 기존 snapshot을 유지하고 실제로 가져온 버전을 기록한다. 가격·조회수 변경마다 재임베딩할 필요는 없다. 삭제·품절 반영 지연에 대비해 노출·선택 시 최신 상품 상태를 검증한다.

## 8. 선택 근거와 도입 판단

현재 자료는 구현 구조를 보여줄 뿐, 장애율·성능 개선 수치는 없다. 아래 판단을 계측으로 검증한다.

| 확인된 구조·요구 | 선택과 이유 | 비용·검증 기준 |
|---|---|---|
| 이미 HTTP 202 + 콜백 비동기 구조가 있음 | HTTP + 영속 Job·Outbox도 비교안으로 유지. 브로커 없이 전달 복구를 강화 가능 | 전송·재시도·백프레셔를 애플리케이션이 운영. 장애 복구 시간·운영 코드 비용 비교 |
| 프로필 갱신은 현재 턴 응답과 분리 가능 | MQ로 버퍼링하고 소비자 처리량 제어 | 브로커 운영·큐 지연 증가. 요청량, 가장 오래된 작업 나이, 최신 결과 지연으로 효과 검증 |
| 연속 변경과 결과 순서 역전 가능 | BE debounce + 원본 버전·jobId 검사 | 상태 관리 복잡도. 변경 폭주·역순 결과 주입 테스트 |
| 카탈로그는 snapshot 교체 경로가 있음 | 이벤트 병합 후 기존 batch sync 재사용 | 실시간성이 낮음. 변경 반영 지연·임베딩 건수·실패 시 기존 검색 유지 검증 |

**MQ를 선택한다면 RabbitMQ를 PoC 기준안으로 제안한다.** 작업 큐·ACK·발행 확인·라우팅이 이 흐름에 맞고 Spring·Python 간 JSON 계약을 사용할 수 있다. 감시·패치·복구·HA 비용은 추가된다. 단일 브로커는 HA가 아니며 복제 큐와 장애 격리를 검증해야 한다. [공식 신뢰성 문서](https://www.rabbitmq.com/docs/reliability)

[Redis Streams](https://redis.io/docs/latest/develop/use-cases/streaming/)는 실제 Redis 운영 경험과 persistence·미확인 메시지 회수·보존 정책이 확인될 때 비교한다. [Kafka](https://kafka.apache.org/43/design/design/)는 장기 재생·다수 독립 구독자 요구가 확인될 때 재검토한다. [SQS Standard](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)는 AWS 배포 적합성·과금·중복 전달·가시성 시간을 확인할 관리형 대안이다. 현재 배포 환경만으로 어느 스택도 채택을 확정하지 않는다.

최소 1차 범위는 **후보 풀 갱신 한 경로 + 영속 Job/Outbox/Inbox + 요청·결과 큐 + 제한 재시도·DLQ + 상태 조회**다. 새 마이크로서비스나 단계별 큐를 추가하기 전에, 다음을 합의한다.

1. **운영·비용**: 브로커, 장애 복제 범위, 소비자 동시성, 운영 담당과 월 비용
2. **계약·전환**: 원본 버전 증가 시점, snapshot, 메시지 스키마, HTTP↔MQ 전환·롤백
3. **서비스 목표**: debounce, 허용 결과 지연, 안전한 fallback, 실패 표시 기준
4. **복구**: 재시도·lease·타임아웃, 중복 기록 보관, DLQ 재처리·정합성 점검
5. **개인정보**: 큐·Outbox·DLQ 입력 최소화·보관 기간·접근 권한·삭제 전파. 탈퇴 후 재전달로 데이터가 복원되지 않게 한다. MQ만으로 전체 삭제를 보장하지 않는다.

동일 워크로드에서 HTTP 강화안과 비교한다. worker 종료, DB 커밋 직후 종료, 브로커·네트워크 장애, confirm/ACK 유실, 중복·역순 결과, 탈퇴 후 재전달을 주입해 누락·중복 반영·복구 시간·backlog 해소 시간을 측정한다. 목표치는 팀에서 합의한다. **기존 명세와 BE·Cloud 구현 변경은 별도 합의와 작업으로 진행한다.**

### 근거 문서와 코드

- [풀스택 AI 기능 연동 명세 v1](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/풀스택-AI-기능-연동-명세-v1): 현재 연동 상태와 v1.6 전환 방향
- [상품 검색기 실행 안내](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품-검색기-실행-안내): 검색 서비스·카탈로그 동기화 기준
- [AI 프로파일링 파이프라인](https://github.com/100-hours-a-week/KTB4-12th-AI/blob/main/profiling/src/profiling/pipeline.py): v1 필터링·최대 30개 풀, 향후 모델 분석 자리
- [BE 취향 저장](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/main/src/main/java/com/gift/gift/domain/preference/service/PreferenceSaveService.java) · [BE dispatch 준비](https://github.com/100-hours-a-week/KTB4-12th-BE/blob/main/src/main/java/com/gift/gift/domain/recommendation/service/ProfileDispatchTransactionService.java): 변경 감지와 현재 `sourceVersion` 증가 시점
