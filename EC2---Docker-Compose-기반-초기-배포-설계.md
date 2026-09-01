# V1 초기 인프라 설계

> 본 문서는 선잘알 V1의 초기 서비스 규모와 운영 조건을 기준으로,
> 현재 서비스에 필요한 수준의 인프라를 설계하기 위한 의사결정 과정을 정리한다.
>
> 아직 실제 운영 데이터가 존재하지 않으므로 사용자 수, DAU, RPS 등의 수치는
> 모두 **V1 출시 전 설계를 위한 가정값**이다.
>
> 또한 V1에서는 실제 PG사와 연동한 결제 기능은 구현하지 않지만,
> 서비스 흐름상 `결제 완료 → 선물 생성 → 재고 변경 → 선물 이력 저장`의 상태 전이가 존재한다고 보고
> 커머스 서비스의 데이터 정합성을 고려하여 인프라를 설계한다.

## 목차

- [초기 서비스 요구사항 정의](#초기-서비스-요구사항-정의)
- [EC2 + Docker Compose 아키텍처 다이어그램](#ec2--docker-compose-아키텍처-다이어그램)
- [컨테이너 구성 명세](#컨테이너-구성-명세)
- [Docker Compose 운영 전략](#docker-compose-운영-전략)
- [이미지 빌드 / 저장 / Tag 전략](#이미지-빌드--저장--tag-전략)
- [Secret / 환경변수 관리 전략](#secret--환경변수-관리-전략)
- [현재 구조의 장점과 한계](#현재-구조의-장점과-한계)

---

## 초기 서비스 요구사항 정의

**V1 서비스 및 운영 조건**

선잘알 V1은 부트캠프 파이널 프로젝트로 처음 외부에 공개하는 MVP 서비스이다.

초기 사용자와 트래픽 규모는 크지 않기 때문에 대규모 트래픽을 처리하기 위한 복잡한 확장 구조를 처음부터 구성하지 않는다.

다만 선잘알은 단순 조회 서비스가 아니라 사용자, 친구 관계, 취향, 상품, 재고, 선물 이력 등의 상태 데이터를 관리하며, 선물 완료 과정에서는 여러 데이터의 상태가 함께 변경된다.

따라서 V1에서는 다음 두 가지를 동시에 고려한다.

1. Application Compute는 현재 트래픽에 맞게 단순하게 구성한다.
2. Database는 트래픽 규모와 별개로 데이터 안정성과 정합성을 중요하게 고려한다.

| 항목 | V1 기준 | 근거 |
| --- | --- | --- |
| 서비스 단계 | MVP / 초기 출시 | V1 첫 실제 공개 |
| 예상 초기 사용자 | 약 250명 | 교육생 약 130명 + 운영진·강사진 약 10명 + 외부 사용자 최대 약 100명 가정 |
| 기준 DAU | 약 75명 | 가입자의 약 30%가 하루에 이용한다고 가정 |
| DAU 예상 범위 | 약 50~100명 | 가입자의 약 20~40% |
| 목표 Peak RPS | **5 RPS** | 계산상 Peak 1~2 RPS에 Burst 및 추정 오차 반영 |
| Workload | **READ 약 90% / WRITE 약 10%** | 기존 사용자의 상품 탐색 중심 흐름 |
| 개발 인원 | 6명 | Fullstack 3 / AI 2 / Cloud 1 |
| 인프라 운영 인원 | Cloud 1명 중심 | 전담 SRE/인프라 조직 없음 |
| 배포 빈도 | 약 주 1회 | 팀 개발·배포 계획 |
| AI 기능 | V1 제외 | V2 이후 도입 검토 |
| 실제 PG 결제 | 구현하지 않음 | 결제 완료 상태를 모사 |
| 커머스 상태 전이 | 존재 | 결제 완료 이후 선물·재고·이력 상태 변경 |
| 실제 주문·배송 | 없음 | V1 범위에서 제외 |
| 서비스 중단 | 최소화하는 방향으로 검토 | 선물 진행 중 배포 중단 가능성 고려 |
| 데이터 안정성 | **중요** | 사용자·친구·재고·선물 이력 등 Stateful Data 존재 |
| 월 인프라 예산 | 최대 30만 원 | 프로젝트 지원금 |
| 설계 우선순위 | 단순성, 비용, 빠른 출시, 데이터 안정성, 상태 정합성 | 초기 서비스 + Cloud 운영 1명 |

**초기 사용자 수**

선잘알은 부트캠프 내부에서 개발되는 서비스이며, 첫 공개 시점에 별도의 마케팅 조직이나 대규모 사용자 확보 계획은 존재하지 않는다.

```text
카테부 교육생        약 130명
운영진·강사진         약 10명
외부 사용자         약 50~100명
────────────────────────
초기 사용자          약 250명
```

웹 서비스이므로 외부 사용자의 접근 자체는 가능하지만, 현재 단계에서는 별도의 대규모 홍보 계획이 없기 때문에 **약 250명을 V1의 초기 설계 기준**으로 설정한다.

**사용자 행동 기반 Backend 요청량**


**최초 사용자 흐름**

최초 사용자는 회원가입, 비선호 카테고리 설정, 친구 추가 등 초기 데이터 생성 과정이 포함되기 때문에 기존 사용자보다 WRITE 비율이 높다.

| 순서 | 사용자 행동 | 예상 Backend 처리 | 유형 |
| ---: | --- | --- | --- |
| 1 | 회원가입 화면 진입 | 약관 / 초기 데이터 조회 | READ |
| 2 | 이메일 중복 확인 | 이메일 중복 조회 | READ |
| 3 | 회원가입 완료 | 사용자 생성 | WRITE |
| 4 | 로그인 | 사용자 인증 정보 조회 | READ |
| 5 | 비선호 카테고리 화면 진입 | 카테고리 목록 조회 | READ |
| 6 | 비선호 카테고리 설정 | 비선호 정보 저장 | WRITE |
| 7 | 친구 페이지 진입 | 친구 목록 조회 | READ |
| 8 | 친구 검색 | 사용자 검색 | READ |
| 9 | 친구 추가 | 친구 관계 생성 | WRITE |
| 10 | 선물 페이지 진입 | 상품 목록 조회 | READ |
| 11 | 카테고리 / 조건 필터 적용 | 상품 목록 재조회 | READ |
| 12 | 정렬 변경 | 상품 목록 재조회 | READ |
| 13 | 상품 상세 조회 1 | 상품 상세 조회 | READ |
| 14 | 상품 상세 조회 2 | 상품 상세 조회 | READ |
| 15 | 상품 상세 조회 3 | 상품 상세 조회 | READ |
| 16 | 선물할 친구 선택 | 수신자 정보 조회 | READ |
| 17 | 비선호 정보 확인 | 수신자 비선호 정보 조회 | READ |
| 18 | 최근 받은 선물 확인 | 최근 수령 이력 조회 | READ |
| 19 | 선물 완료 | 선물 생성 및 관련 상태 변경 | WRITE |
| 20 | 완료 정보 확인 | 선물 결과 조회 | READ |

```text
총 요청 약 20회
READ  약 16회
WRITE 약 4회

→ READ : WRITE ≈ 80 : 20
```

최초 사용자는 사용자 생성, 비선호 설정, 친구 관계 생성 등 초기 WRITE 작업이 포함되기 때문에 기존 사용자보다 WRITE 비율이 높다.

**기존 사용자 흐름**

기존 사용자는 이미 회원가입과 초기 설정이 완료되어 있고, 일정 수준의 친구 관계가 형성되어 있다고 가정한다.

선물을 하나 보내기 위해 상품을 탐색하고 비교한 뒤 선물을 완료하는 흐름을 대표 시나리오로 사용한다.

| 순서 | 사용자 행동 | 예상 Backend 처리 | 유형 |
| ---: | --- | --- | --- |
| 1 | 로그인 | 사용자 인증 정보 조회 | READ |
| 2 | 친구 페이지 진입 | 친구 목록 조회 | READ |
| 3 | 선물할 친구 확인 | 수신자 정보 조회 | READ |
| 4 | 선물 페이지 진입 | 상품 목록 조회 | READ |
| 5 | 상품 검색 | 상품 목록 조회 | READ |
| 6 | 카테고리 필터 적용 | 상품 목록 조회 | READ |
| 7 | 추가 필터 변경 | 상품 목록 조회 | READ |
| 8 | 정렬 변경 | 상품 목록 조회 | READ |
| 9 | 상품 상세 조회 1 | 상품 상세 조회 | READ |
| 10 | 상품 상세 조회 2 | 상품 상세 조회 | READ |
| 11 | 상품 상세 조회 3 | 상품 상세 조회 | READ |
| 12 | 상품 상세 조회 4 | 상품 상세 조회 | READ |
| 13 | 수신자 비선호 확인 | 비선호 정보 조회 | READ |
| 14 | 최근 받은 선물 확인 | 최근 수령 이력 조회 | READ |
| 15 | 선물 완료 | 선물 생성 및 관련 상태 변경 | WRITE |
| 16 | 완료 정보 확인 | 선물 결과 조회 | READ |

```text
총 요청 약 16회
READ  약 15회
WRITE 약 1회

→ READ : WRITE ≈ 94 : 6
```

기존 사용자의 정상 흐름에서는 상품 목록, 검색, 필터, 정렬, 상품 상세, 수신자 정보 등 조회 작업이 반복되기 때문에 READ 비중이 매우 높다.

**로그인을 READ로 분류한 이유**

로그인 API는 HTTP Method 기준으로는 일반적으로 `POST`를 사용하지만, 현재 문서의 READ / WRITE 분류는 HTTP Method가 아니라 **Backend 및 Database workload 관점**에서 구분한다.

V1의 인증 흐름은 다음과 같다.

```text
이메일 / 비밀번호 입력
        ↓
사용자 정보 조회
        ↓
비밀번호 Hash 검증
        ↓
Access Token 생성
        ↓
Client에 Token 반환
```

각 작업을 구분하면 다음과 같다.

| 작업 | 처리 성격 |
| --- | --- |
| 사용자 조회 | DB READ |
| 비밀번호 검증 | Application CPU 연산 |
| JWT Access Token 생성 | Application CPU 연산 |
| Access Token 반환 | Network |
| Access Token DB 저장 | 없음 |
| Refresh Token 저장 | 없음 |

V1에서는 Access Token만 사용하고 Refresh Token은 발급하지 않는다.

또한 Access Token을 Database나 Redis에 저장하지 않는 Stateless 인증 구조를 사용한다.

따라서 로그인 과정에서는 사용자 조회를 위한 DB READ는 발생하지만, 인증 정보를 저장하기 위한 DB WRITE는 발생하지 않는다.

이 때문에 V1의 로그인 요청을 **READ 중심 요청**으로 분류한다.

단, 향후 Refresh Token을 도입하여 Database나 Redis에 저장하거나, 로그인 이력 등을 별도로 기록하는 요구사항이 추가되면 로그인 요청에는 WRITE 연산이 포함될 수 있다.

**최종 Workload 판단**

최초 사용자의 경우 약 `READ 80% / WRITE 20%`, 기존 사용자의 경우 약 `READ 94% / WRITE 6%` 수준으로 예상한다.

회원가입, 초기 비선호 설정, 최초 친구 추가 등의 WRITE 작업은 사용자당 최초 또는 낮은 빈도로 발생한다.

반면 상품 탐색, 검색, 필터, 정렬, 상품 상세 조회, 수신자 정보 조회 등은 서비스 이용 때마다 반복될 가능성이 높다.

따라서 두 비율을 단순 평균하지 않고, 정상 운영 시 기존 사용자의 탐색 흐름이 더 많이 발생한다고 보고 V1 전체 workload를 다음과 같이 가정한다.

> **READ 약 90% / WRITE 약 10%의 Read-heavy 서비스**

다만 이 비율은 사용자 행동에 따른 API 요청을 단순 분류한 값이다.

예를 들어 `선물 완료` API 하나도 내부에서는 다음처럼 여러 DB 연산을 수행할 수 있다.

```text
상품 조회
→ 재고 조회
→ 수신자 조회
→ 최근 선물 이력 조회
→ 선물 생성
→ 재고 감소
→ 선물 이력 저장
→ 알림 생성
```

따라서 추후 Database workload를 더 구체적으로 분석할 때는 API 요청 비율과 실제 DB Query의 READ / WRITE 연산 수를 별도로 구분한다.

**평상시 및 Peak Traffic**

선잘알은 SNS나 메신저처럼 매일 반복적으로 사용하는 서비스라기보다 생일·기념일·감사 표현 등 **선물이 필요한 특정 상황에서 사용하는 목적형 서비스**에 가깝다.

기준 DAU는 75명으로 설정한다.

평상시에는 활성 사용자 대부분이 하루에 한 번 정도 선물 탐색 목적의 세션을 수행한다고 보는 것이 자연스럽다.

기존의 `1.2 sessions/day`는 실제 통계값이 아니라 일부 재접속 가능성을 고려한 설계 가정이다.

| 시나리오 | 특징 |
| --- | --- |
| 평상시 | 생일·기념일 등의 개별적인 선물 수요 |
| 이벤트성 기간 | 명절, 크리스마스 등 다수 사용자의 선물 수요 집중 |
| 발표·배포 직후 | 프로젝트 특성상 교육생의 동시 접속 가능 |

계산상 Peak Traffic은 약 1~2 RPS 수준으로 예상한다.

다만 실제 구현 시 API 호출 수 증가, 검색·필터 반복, 여러 상품 비교, 발표 직후 동시 접속, 이벤트성 날짜의 사용자 집중, 페이지네이션, Client Retry 등의 불확실성이 존재한다.

따라서 V1 인프라 설계 목표를 **Peak 5 RPS**로 설정한다.

```text
계산상 Peak
약 1~2 RPS

        ↓

순간 Burst
+ 발표 직후 동시 접속
+ 이벤트성 사용자 집중
+ API 구현 변경
+ 재요청 및 추정 오차

        ↓

V1 인프라 설계 목표
Peak 5 RPS
```

**Read / Write 특성**

최초 사용자:

```text
총 요청 약 20회
READ  약 16회
WRITE 약 4회

→ READ : WRITE ≈ 80 : 20
```

기존 사용자:

```text
총 요청 약 16회
READ  약 15회
WRITE 약 1회

→ READ : WRITE ≈ 94 : 6
```

정상 운영 상태에서는 회원가입보다 상품 탐색이 반복적으로 발생하므로 V1 전체 Workload는 다음과 같이 설정한다.

> **READ 약 90% / WRITE 약 10%의 Read-heavy 서비스**

단, `선물 완료` API 하나에서도 실제로는 여러 DB 작업이 발생할 수 있다.

```text
상품 조회
→ 재고 조회
→ 수신자 조회
→ 최근 선물 이력 조회
→ 선물 생성
→ 재고 감소
→ 선물 이력 저장
→ 알림 생성
```

따라서 DB Architecture를 검토할 때는 API 수준의 90:10뿐 아니라 **하나의 Business Transaction 내부에서 발생하는 데이터 정합성**도 함께 고려한다.

**인증 및 Redis 관련 전제**

| 항목 | V1 정책 |
| --- | --- |
| 인증 방식 | JWT |
| Access Token 유효기간 | 60분 |
| Refresh Token | 사용하지 않음 |
| Access Token 서버 저장 | 하지 않음 |
| Token 만료 시 | 재로그인 |
| 장기 로그인 유지 | 지원하지 않음 |
| 로그아웃 | Client의 Access Token 제거 |

V1에서는 장기 로그인 상태 유지가 필수 요구사항이라고 판단하지 않는다.

따라서 Refresh Token 저장을 위한 Redis는 사용하지 않는다.

또한 목표 Peak 5 RPS 수준에서는 Cache로 해결해야 할 명확한 DB 조회 병목도 아직 확인되지 않았다.

따라서 **Redis는 V1 기본 구조에 포함하지 않는다.**

---

## EC2 + Docker Compose 아키텍처 다이어그램

**Application Compute Instance 수 결정**

V1의 Application Compute는 **EC2 1대로 시작한다.**

현재 5 RPS 수준에서는 Frontend와 Backend를 서로 다른 EC2에 배치하거나 Application Server를 여러 대 Scale-out해야 할 성능상의 근거가 부족하다.

반대로 EC2 수를 늘리면 OS, Container 배포 대상, Security 설정, Network 설정, Monitoring 대상, 장애 분석 범위, 비용이 함께 증가한다.

따라서 다음 원칙을 사용한다.

> **현재 예상 트래픽을 처리할 수 있는 최소 Compute 단위인 EC2 1대로 시작한다.**
>
> 향후 CPU, Memory, 응답시간, 오류율 등의 실제 지표가 한계에 도달하면 Scale-up 또는 Scale-out을 검토한다.

**Database 배치에 대한 고민**

처음에는 다음과 같은 구조를 가장 단순한 Draft로 고려하였다.

```text
EC2
├─ Reverse Proxy
├─ Frontend
├─ Backend
└─ Database Container
```

초기 사용자 250명과 Peak 5 RPS 수준에서는 DB 성능이나 저장 용량 때문에 별도의 DB Server가 반드시 필요한 것은 아니다.

그러나 서비스를 트래픽 관점이 아닌 **데이터의 성격과 장애 영향 범위 관점**에서 다시 검토하면서 생각이 변경되었다.

선잘알 Database에는 다음 데이터가 저장된다.

| 데이터 | 성격 | 손실 시 영향 |
| --- | --- | --- |
| 사용자 계정 | 핵심 데이터 | 로그인 및 사용자 식별 불가 |
| 친구 관계 | 사용자 관계 데이터 | 다시 친구를 추가해야 함 |
| 선호·비선호 | 서비스 핵심 데이터 | 개인화 정보 재설정 필요 |
| 상품 | 서비스 제공 데이터 | 상품 탐색 및 선물 진행 불가 |
| 재고 | 핵심 상태 데이터 | 현재 선물 가능 수량 불일치 |
| 선물 이력 | 핵심 이력 데이터 | 사용자 스스로 재생성 어려움 |
| 리뷰 | 사용자 생성 데이터 | 재작성 기대 어려움 |
| 알림 | 보조 데이터 | 상대적으로 손실 영향 낮음 |

특히 선물 완료 과정에서는 여러 상태가 함께 변경된다.

```text
결제 완료 상태
       │
       ▼
Gift 생성
       │
       ├─ Stock 감소
       ├─ Gift History 저장
       └─ Notification 생성
```

V1에서는 실제 PG 결제를 구현하지 않지만 시스템 내부에서는 `결제 완료`라는 상태를 기준으로 선물과 재고 등의 상태가 변경된다.

따라서 실제 금전 거래의 유무와 별개로 **커머스 서비스의 상태 정합성**을 고려해야 한다.

**Database 배치 후보**

A안. Same EC2 + DB Container

```text
EC2
│
├─ Reverse Proxy
├─ Frontend
├─ Backend
└─ Database
      │
      └─ Persistent Volume
```

장점:
- 비용이 가장 낮음
- EC2 한 대만 관리
- Docker Compose를 통한 단순한 운영
- V1 Peak 5 RPS 처리에 충분할 가능성이 높음

단점:
- Application과 Database가 동일한 Failure Domain을 공유
- CPU, Memory, Disk I/O를 함께 사용
- Host 장애가 App과 DB에 동시에 영향을 줄 수 있음

B안. Application EC2 + Standalone Database EC2

```text
Application EC2
│
├─ Reverse Proxy
├─ Frontend
└─ Backend
       │
       │ Private Network
       ▼
Database EC2
└─ Database
```

장점:
- Application과 Database의 장애 영역 분리
- CPU, Memory, Storage, Disk I/O 독립
- Database만 독립적으로 Scale-up 가능

단점:
- EC2 비용 증가
- 관리 OS 증가
- DB Server Patch 직접 관리
- Monitoring 증가
- Backup / Restore 직접 관리
- Network 및 Security 설정 증가

Trade-off:

> **추가 비용과 운영 복잡도를 감수하는 대신 Application과 Database의 장애 영역 및 자원을 분리한다.**

C안. Application EC2 + Managed Database

장점:
- 자동 Backup
- Restore 지원
- DB Engine 운영 부담 감소
- Monitoring 연계
- Storage 관리
- 장애 대응 기능 활용 가능

단점:
- 비용 증가
- V1 규모에서 Managed 기능이 비용을 정당화하는지 검토 필요

**현재 Database 배치 방향**

현재는 **Standalone Database Instance를 우선안으로 검토한다.**

그 이유는 성능이나 저장 용량 때문이 아니다.

> **Application과 Database의 장애 영역을 분리하여 사용자, 친구 관계, 선호·비선호, 재고, 선물 이력 등의 Stateful Data를 Application 장애와 분리하여 관리하기 위함이다.**

다만 DB Instance를 분리한다고 해서 데이터가 자동으로 안전해지는 것은 아니다.

```text
DB Instance 분리
→ Failure Domain 분리

Backup / Snapshot / Dump
→ 데이터 복구

Transaction
→ 상태 정합성

Monitoring
→ 장애 탐지
```

따라서 Standalone DB를 최종 선택할 경우 Backup / Restore 전략을 반드시 함께 설계한다.

**현재 Architecture Draft**

```text
                         Internet
                            │
                         HTTPS
                            │
                            ▼
                    ┌────────────────┐
                    │ Application EC2│
                    │                │
                    │ Docker Compose │
                    │                │
                    │ ┌────────────┐ │
                    │ │   Nginx    │ │
                    │ └─────┬──────┘ │
                    │       │        │
                    │ ┌─────▼──────┐ │
                    │ │  Frontend  │ │
                    │ └────────────┘ │
                    │                │
                    │ ┌────────────┐ │
                    │ │  Backend   │ │
                    │ └─────┬──────┘ │
                    └───────┼────────┘
                            │
                     Private Network
                            │
                            ▼
                    ┌────────────────┐
                    │  Database EC2 │
                    │                │
                    │   Database     │
                    └────────────────┘
```

---

## 컨테이너 구성 명세

| 구성요소 | Container 여부 | 역할 | 현재 결정 상태 |
| --- | --- | --- | --- |
| Nginx | O | HTTPS / Reverse Proxy / Routing / Traffic Switching 검토 | 도입 검토 |
| Frontend | O | 사용자 Web UI | 포함 |
| Backend | O | REST API 및 Business Logic | 포함 |
| Database | X 방향 검토 | Stateful Data 저장 | 별도 DB Instance 우선 검토 |
| Redis | X | Cache / Session / Token 등 | V1 제외 |
| AI Server | X | AI 추천/분석 | V1 제외 |

**Nginx**

현재 Nginx의 역할은 다음 세 가지로 검토한다.

- HTTPS Termination
- Reverse Proxy
- Blue-Green 배포 시 Traffic Switching

Nginx 하나만으로 무중단 배포가 되는 것은 아니며, 기존 Backend와 신규 Backend가 동시에 실행되는 구조가 필요하다.

**Frontend**

- 사용자 Web UI 제공
- 정적 파일 Serving 방식 추후 결정
- Nginx와 역할 분리 방식 추후 결정

**Backend**

- REST API 및 Business Logic
- 사용자, 친구 관계, 선호·비선호, 상품, 재고, 선물 이력, 리뷰, 알림 처리
- 목표 Peak 5 RPS 및 Read-heavy Workload 처리 기준

추가 검토 항목:

- Container Port
- JVM Memory
- CPU / Memory Limit
- Health Check
- Graceful Shutdown

**Database**

Database는 별도 EC2에서 운영하는 방안을 우선 검토한다.

추가 검토 항목:

- DB Engine
- Instance Spec
- Storage
- EBS
- Backup
- Snapshot
- Restore
- Monitoring
- RPO / RTO

---

## Docker Compose 운영 전략

**Docker Compose를 사용하는 이유**

Application Compute는 EC2 한 대로 구성하며 해당 Host에서 여러 Application Component를 관리해야 한다.

현재 예상 Component는 다음과 같다.

```text
Nginx
Frontend
Backend Blue / Green
```

Docker Compose를 사용하면 하나의 Host 안에서 여러 Container의 실행 설정, Network, Environment Variable 등을 하나의 구성 파일에서 관리할 수 있다.

현재 V1에서는 Kubernetes와 같은 Multi-Host Orchestration이 필요한 규모가 아니므로 단일 Host의 Container 운영에 필요한 범위에서 Docker Compose를 사용한다.

**Docker Network**

Container 간 통신은 Docker 내부 Network를 사용한다.

```text
Internet
   │
   ▼
Nginx :443
   │
   ▼
Backend :8080
```

Backend의 Application Port는 외부에 직접 노출하지 않는 방향으로 검토한다.

Database는 별도의 Instance로 구성할 경우 Public Internet이 아니라 Private Network를 통해 Backend에서 접근하도록 한다.

**무중단 배포 검토**

현재 Blue-Green 방식의 Application 배포를 후보로 검토한다.

```text
현재 서비스
Backend Blue
      │
      ▼
신규 Image Pull
      │
      ▼
Backend Green 실행
      │
      ▼
Health Check
      │
      ▼
Nginx Traffic
Blue → Green
      │
      ▼
기존 Blue 종료
```

목적은 Host 장애에 대한 High Availability가 아니라 **주 1회 Application 배포 과정의 중단을 최소화하는 것**이다.

추가 검토 항목:

- 동일 EC2에서 Blue / Green 동시 실행 시 Memory 여유
- Nginx Upstream 전환 방식
- Health Check
- Graceful Shutdown
- 기존 요청 처리 완료
- Rollback
- DB Migration Backward Compatibility

**Backup / Restore**

Database를 분리한다고 해서 데이터가 자동으로 안전해지는 것은 아니다.

추가로 다음을 설계한다.

- EBS
- EBS Snapshot
- DB Dump
- Backup 주기
- Backup 저장 위치
- Restore 절차
- RPO / RTO

---

## 이미지 빌드 / 저장 / Tag 전략

> **현재 조사 자료 부족으로 추후 작성**

검토 대상:

- Docker Hub
- GitHub Container Registry
- Amazon ECR
- Commit SHA
- Semantic Version
- Release Tag
- Rollback 정책

Blue-Green 배포를 적용할 경우 배포 실패 시 이전 Image로 빠르게 돌아갈 수 있도록 `latest`만 사용하는 방식은 피하는 방향으로 검토한다.

---

## Secret / 환경변수 관리 전략

> **현재 조사 자료 부족으로 추후 작성**

검토 대상 Secret:

```text
DB_USERNAME
DB_PASSWORD
JWT_SECRET
외부 API KEY
```

후보:

- EC2 내부 `.env`
- GitHub Actions Secrets
- AWS Systems Manager Parameter Store
- AWS Secrets Manager

Git Repository에는 Secret 값을 직접 저장하지 않는다.

---

## 현재 구조의 장점과 한계

**현재 구조에서 얻는 것**

1. **현재 트래픽 규모에 맞는 Application Compute**
   - Peak 5 RPS 수준에서는 여러 Application Instance를 구성할 성능상의 필요성이 낮다.
   - Application EC2 1대로 유지하여 비용과 운영 복잡도를 낮춘다.

2. **Database와 Application의 장애 영역 분리**
   - Database는 성능 때문이 아니라 데이터의 중요성과 상태 정합성을 고려하여 분리한다.
   - Application 장애 또는 배포 문제가 Database Host에 직접 영향을 주는 범위를 줄일 수 있다.

3. **Application과 Database Lifecycle 분리**
   - Application은 Container 단위로 빈번하게 교체할 수 있다.
   - Database는 상대적으로 변경 빈도가 낮은 Stateful Component로 별도 관리한다.

4. **Docker Compose를 통한 운영 단순화**
   - Nginx, Frontend, Backend 등 Stateless Component를 하나의 EC2에서 관리한다.
   - Kubernetes 같은 Multi-Host Orchestration 없이도 Component별 실행 환경을 분리할 수 있다.

5. **무중단 배포로 확장 가능한 구조**
   - Nginx와 Blue-Green Backend Container를 이용하여 배포 과정의 서비스 중단을 줄일 수 있다.

**현재 구조에서 감수하는 한계**

1. **Application EC2는 Single Point of Failure**
   - Database를 분리해도 Application EC2 한 대가 장애 나면 서비스는 중단된다.
   - V1에서는 Multi-Instance + Load Balancer까지는 우선 적용하지 않는다.

2. **Standalone Database 직접 운영 부담**
   - OS, DB Engine, Security, Patch, Monitoring, Backup, Restore를 직접 관리해야 한다.
   - Managed DB보다 운영 부담이 크다.

3. **Blue-Green은 Host 장애를 해결하지 못함**
   - 동일 EC2에서 Blue와 Green을 실행하더라도 EC2 자체가 장애 나면 모두 중단된다.
   - 이는 High Availability가 아니라 Deployment Availability 개선이다.

4. **무중단 배포 시 운영 복잡도 증가**
   - Blue / Green 관리
   - Health Check
   - Traffic Switching
   - Graceful Shutdown
   - Rollback
   - DB Migration Compatibility

**현재까지의 의사결정 요약**

| 항목 | 현재 판단 |
| --- | --- |
| 초기 사용자 | 약 250명 |
| 목표 Peak | 약 5 RPS |
| Workload | READ 약 90% / WRITE 약 10% |
| Application Compute | EC2 1대 |
| Application 실행 | Docker Compose |
| Database | **별도 Standalone DB Instance 우선 검토** |
| DB 분리 이유 | 장애 영역 분리 및 Stateful Data 보호 |
| Managed DB | 비용·운영성 비교 후 판단 |
| Redis | V1 제외 |
| Nginx | HTTPS / Reverse Proxy / Traffic Switching 목적으로 검토 |
| 배포 | Blue-Green 기반 무중단 배포 검토 |
| High Availability | V1에서 Multi-Instance HA는 우선 제외 |
| AI | V1 제외 |

**다음 조사 항목**

- [ ] Standalone DB EC2와 Managed DB 실제 비용 비교
- [ ] DB Instance 사양 산정
- [ ] EBS 구성
- [ ] EBS Snapshot
- [ ] DB Dump
- [ ] Backup 주기
- [ ] Restore 절차
- [ ] RPO / RTO 설정
- [ ] Nginx HTTPS 구성
- [ ] Reverse Proxy Routing
- [ ] Blue-Green Deployment 방식
- [ ] Nginx Traffic Switching
- [ ] Backend Health Check
- [ ] Graceful Shutdown
- [ ] DB Migration의 Backward Compatibility
- [ ] Docker Compose Network
- [ ] Image Registry
- [ ] Image Tag 및 Rollback 정책
- [ ] Secret / Environment Variable 관리
- [ ] Cloud Provider 비교