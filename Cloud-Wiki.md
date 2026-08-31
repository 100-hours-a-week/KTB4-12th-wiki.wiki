# 선잘알 Cloud Wiki

### [서비스 바로가기](#)

[Cloud Repository](https://github.com/100-hours-a-week/KTB4-12th-Cloud)


## 목차

> - [초기 서비스 요구사항](#초기-서비스-요구사항)
> - [아키텍처 설계](#아키텍처-설계)
> - [컨테이너 구성](#컨테이너-구성)
> - [Docker Compose 운영 전략](#docker-compose-운영-전략)
> - [이미지 빌드·저장·Tag 전략](#이미지-빌드저장tag-전략)
> - [Secret·환경변수 관리 전략](#secret환경변수-관리-전략)
> - [현재 구조의 장점과 한계](#현재-구조의-장점과-한계)
> - [향후 구조 재검토 기준](#향후-구조-재검토-기준)
> - [현재까지 결정된 사항](#현재까지-결정된-사항)
> - [이후 조사 및 결정 사항](#이후-조사-및-결정-사항)
> - [현재 단계 결론](#현재-단계-결론)


## 초기 서비스 요구사항

### V1 서비스 및 운영 조건

선잘알 V1은 부트캠프 파이널 프로젝트로 처음 외부에 공개하는 MVP 서비스이다.

현재 단계에서는 대규모 트래픽을 처리하기 위한 구조보다 **예상되는 초기 규모를 안정적으로 처리하면서 비용과 운영 복잡도를 최소화하는 것**을 우선한다.

아직 실제 운영 데이터가 존재하지 않으므로 사용자 수, DAU, RPS 등의 수치는 모두 **V1 출시 전 설계를 위한 가정값**이다. 실제 구현 이후에는 부하 테스트와 운영 지표를 통해 검증하고 필요하면 수정한다.

| 항목          | V1 기준                        | 근거                                               |
| ----------- | ---------------------------- | ------------------------------------------------ |
| 서비스 단계      | MVP / 초기 출시                  | V1 첫 실제 공개                                       |
| 예상 초기 사용자   | 약 250명                       | 교육생 약 130명 + 운영진·강사진 약 10명 + 외부 사용자 최대 약 100명 가정 |
| 기준 DAU      | 약 75명                        | 가입자의 약 30%가 하루에 이용한다고 가정                         |
| DAU 예상 범위   | 약 50\~100명                   | 가입자의 약 20\~40%                                   |
| 목표 Peak RPS | **5 RPS**                    | 계산상 Peak 1\~2 RPS에 Burst 및 추정 오차를 반영             |
| Workload    | **READ 약 90% / WRITE 약 10%** | 기존 사용자의 상품 탐색 중심 흐름                              |
| 개발 인원       | 6명                           | Fullstack 3 / AI 2 / Cloud 1                     |
| 인프라 운영 인원   | Cloud 1명 중심                  | 전담 SRE·인프라 조직 없음                                 |
| 배포 빈도       | 약 주 1회                       | 팀 개발·배포 계획                                       |
| AI 기능       | V1 제외                        | V2 이후 도입 검토                                      |
| 실제 결제       | 없음                           | 결제 완료 상태만 모사                                     |
| 실제 주문·배송    | 없음                           | V1 범위에서 제외                                       |
| 장애 허용 수준    | 짧은 서비스 중단 허용                 | MVP이며 실제 결제·배송 없음                                |
| 데이터 안정성     | 데이터 손실 및 상태 불일치 최소화          | 사용자·선물·재고 등 상태 데이터 존재                            |
| 월 인프라 예산    | 최대 30만 원                     | 프로젝트 지원금                                         |
| 설계 우선순위     | 단순성, 비용, 빠른 출시, 데이터 안정성      | 초기 서비스 + Cloud 운영 1명                             |

### 초기 사용자 수

선잘알은 부트캠프 내부에서 개발되는 서비스이며, 첫 공개 시점에 별도의 마케팅 조직이나 대규모 사용자 확보 계획은 존재하지 않는다.

초기 사용자는 다음과 같이 가정한다.

```text
카테부 교육생        약 130명
운영진·강사진         약 10명
외부 사용자         약 50~100명
────────────────────────
초기 사용자          약 250명
```

웹 서비스이므로 외부 사용자의 접근 자체는 가능하지만, 현재 단계에서는 별도의 홍보 계획이 없기 때문에 **약 250명을 V1의 초기 설계 기준**으로 설정한다.

### 사용자 행동 기반 Backend 요청량

선잘알의 대표 사용자 흐름은 다음과 같다.

```text
로그인
→ 친구 목록 확인
→ 선물 목록 조회
→ 상품 검색 / 필터 / 정렬
→ 상품 상세 조회
→ 받는 사람 선택
→ 선물하기
→ 선물 완료
```

이 과정에서는 대략 다음과 같은 요청이 발생한다.

| 사용자 행동       |      예상 요청 수 |
| ------------ | -----------: |
| 로그인          |            1 |
| 친구 목록 조회     |            1 |
| 상품 목록 최초 조회  |            1 |
| 검색 / 필터 / 정렬 |         2\~4 |
| 상품 상세 조회     |            1 |
| 친구 조회 또는 검색  |            1 |
| 선물 생성        |            1 |
| 선물 완료 정보 조회  |            1 |
| **합계**       | **약 9\~11회** |

상품을 여러 개 비교하거나 추가 페이지를 조회하는 상황까지 고려하여, **한 번의 서비스 이용 세션에서 약 10\~15회의 Backend 요청이 발생한다고 가정**한다.

계산에는 중간값인 약 12 requests/session을 사용한다.

### 평상시 트래픽

선잘알은 SNS나 메신저처럼 매일 반복적으로 사용하는 서비스라기보다, 생일·기념일·감사 표현 등 **선물이 필요한 특정 상황에서 사용하는 목적형 서비스**에 가깝다.

따라서 전체 가입자 250명 중 매일 접속하는 사용자를 다음과 같이 가정하였다.

| 시나리오   |  DAU | 가입자 대비 |
| ------ | ---: | -----: |
| 낮은 이용률 |  50명 |    20% |
| 기준 이용률 |  75명 |    30% |
| 높은 이용률 | 100명 |    40% |

V1의 기준값으로 DAU 75명을 사용한다.

사용자 1명이 하루 평균 1.2회 서비스를 이용하고, 세션당 평균 12회의 Backend 요청을 발생시킨다고 가정하면 다음과 같다.

```text
75 users
× 1.2 sessions/day
× 12 requests/session

= 약 1,080 requests/day
```

서비스 이용이 하루 24시간에 균등하게 발생하지 않는다고 보고, 실제 사용 시간이 약 12시간이라고 가정한다.

```text
1,080 requests
────────────────────────────
12시간 × 60분 × 60초

≈ 0.025 RPS
```

따라서 평상시 평균 Backend 트래픽은 약 **0.02\~0.03 RPS** 수준으로 예상한다.

다만 평균 RPS는 인프라 처리량을 결정하기 위한 핵심 기준으로 사용하지 않는다. 실제 사용자는 짧은 시간 동안 상품 검색, 필터 변경, 정렬 변경, 상세 조회 등을 연속적으로 수행할 수 있기 때문이다.

### Peak Traffic

한 번의 핵심 사용자 흐름을 수행하는 데 약 3분이 소요되고, 그동안 평균 12회의 요청이 발생한다고 가정하였다.

```text
12 requests
────────────
180 seconds

≈ 0.067 RPS / user
```

Peak 시간의 동시 사용자 수를 기준으로 계산하면 다음과 같다.

| 동시 사용자 |    계산상 RPS |
| -----: | ---------: |
|    10명 | 약 0.67 RPS |
|    20명 | 약 1.34 RPS |
|    30명 | 약 2.01 RPS |
|    50명 | 약 3.35 RPS |

평상시에는 약 10\~20명, 배포 및 발표 직후에는 약 20\~30명의 동시 사용자가 발생할 수 있다고 가정한다.

따라서 계산상 예상 Peak는 약 **1\~2 RPS** 수준이다.

그러나 다음과 같은 불확실성이 존재한다.

- 실제 구현 시 API 호출 수 증가 가능성
- 검색·필터·정렬 반복
- 여러 상품을 연속적으로 비교
- 발표 직후 접속 집중
- 페이지네이션
- 클라이언트 재시도
- 네트워크 오류에 따른 추가 요청

이에 따라 계산상 Peak 1\~2 RPS보다 약 2.5배 이상의 여유를 두어 **Peak 5 RPS를 V1 초기 인프라 설계 목표**로 설정한다.

```text
계산상 Peak
약 1~2 RPS

        ↓

순간 Burst
+ 발표 직후 동시 접속
+ API 구현 변경
+ 재요청 및 추정 오차

        ↓

V1 인프라 설계 목표
Peak 5 RPS
```

### Read / Write 특성

최초 사용자와 기존 사용자는 서비스 사용 패턴이 다르다.

#### 최초 사용자

회원가입, 비선호 카테고리 저장, 친구 추가 등의 데이터 생성 작업이 존재한다.

```text
총 요청 약 20회
READ  약 16회
WRITE 약 4회

→ READ : WRITE ≈ 80 : 20
```

#### 기존 사용자

기존 사용자는 주로 상품을 탐색하며 다음과 같은 조회가 반복된다.

- 친구 목록
- 상품 목록
- 상품 검색
- 카테고리 필터
- 정렬
- 상품 상세
- 수신자 정보
- 비선호 정보
- 최근 선물 이력

```text
총 요청 약 16회
READ  약 15회
WRITE 약 1회

→ READ : WRITE ≈ 94 : 6
```

회원가입은 사용자당 한 번만 발생하지만 상품 탐색은 반복적으로 발생하므로, V1 전체 workload는 다음과 같이 가정한다.

> **READ 약 90% / WRITE 약 10%의 Read-heavy 서비스**

이 값은 API 요청 성격을 기준으로 한 초기 설계 가정이며, 실제 구현 이후에는 DB Query 수준의 workload와 별도로 분석한다.

### 인증 및 Redis 관련 전제

V1에서는 JWT Access Token을 사용한다.

| 항목                 | V1 정책                   |
| ------------------ | ----------------------- |
| 인증 방식              | JWT                     |
| Access Token 유효기간  | 60분                     |
| Refresh Token      | 사용하지 않음                 |
| Access Token 서버 저장 | 하지 않음                   |
| Token 만료 시         | 재로그인                    |
| 장기 로그인 유지          | 지원하지 않음                 |
| 로그아웃               | Client의 Access Token 제거 |

선잘알은 짧은 시간 동안 선물을 탐색하고 완료한 뒤 이탈하는 목적형 서비스이므로, V1에서는 장기 로그인 유지 요구를 필수 요구사항으로 두지 않는다.

이에 따라 Refresh Token 저장을 위한 Redis 역시 필요하지 않다.

또한 현재 목표 Peak 5 RPS 수준에서는 Cache를 통해 해결해야 할 명확한 DB 성능 병목도 아직 존재하지 않는다.

따라서 **Redis는 V1 기본 구조에 포함하지 않는다.**

다음과 같은 요구가 생길 경우 도입을 재검토한다.

- DB 조회 병목 발생
- 다중 Application Server에서 분산 락 필요
- Rate Limiting 요구 증가
- Refresh Token 도입
- 비동기 처리 또는 실시간 처리 요구 발생


## 아키텍처 설계

### Compute Instance 수 결정

V1의 Application Compute는 **EC2 1대로 시작하는 것을 기본안**으로 한다.

현재 조건은 다음과 같다.

- 초기 사용자 약 250명
- 목표 Peak 약 5 RPS
- AI 없음
- 실제 결제·주문·배송 없음
- 짧은 서비스 장애 허용
- Cloud 운영 인력 1명
- 월 예산 최대 30만 원
- Read-heavy workload

현재 5 RPS 수준에서는 Frontend와 Backend를 서로 다른 EC2에 배치하거나 Application Server 여러 대를 구성해야 할 성능상의 근거가 부족하다.

반면 EC2 수를 늘리면 다음과 같은 관리 대상이 증가한다.

- OS
- Container 배포 대상
- 보안 설정
- Network 설정
- Monitoring 대상
- 장애 원인 추적 범위
- 비용

따라서 Cloud 운영 인력이 1명이라는 조건에서는 서버 수 증가 자체도 하나의 운영 비용으로 본다.

V1에서는 다음 원칙을 사용한다.

> **현재 예상 트래픽을 처리할 수 있는 최소 Compute 단위인 EC2 1대로 시작하고, CPU·Memory·응답시간 등의 실제 지표가 한계에 도달하면 Scale-up 또는 Scale-out을 검토한다.**

### Application 구성 초안

현재까지 확정 가능한 Application 구조는 다음과 같다.

```text
                    Internet
                       │
                       ▼
                ┌─────────────┐
                │    EC2 #1   │
                │             │
                │ Docker      │
                │ Compose     │
                │             │
                │ ┌─────────┐ │
                │ │ Reverse │ │
                │ │ Proxy   │ │
                │ └────┬────┘ │
                │      │      │
                │ ┌────▼────┐ │
                │ │Frontend │ │
                │ └─────────┘ │
                │             │
                │ ┌─────────┐ │
                │ │Backend  │ │
                │ └────┬────┘ │
                │      │      │
                └──────┼──────┘
                       │
                       ▼
               Database 위치
                 [미정]
```

현재 Application Compute를 EC2 1대로 구성하는 것은 결정했지만, Database의 최종 배치 위치는 아직 확정하지 않는다.

### Database 배치 후보

현재 검토 중인 DB 배치 방식은 다음 세 가지이다.

#### A안. Same EC2 + DB Container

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

#### B안. Application EC2 + DB EC2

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

#### C안. Application EC2 + Managed DB

```text
Application EC2
│
├─ Reverse Proxy
├─ Frontend
└─ Backend
       │
       ▼
Managed Database
```

현재까지의 비교는 다음과 같다.

| 기준              | Same EC2 + DB Container | 별도 DB EC2 | Managed DB       |
| --------------- | ----------------------- | --------- | ---------------- |
| 초기 비용           | 낮음                      | 중간        | 상대적으로 높음         |
| 관리 서버           | 1대                      | 2대        | App EC2 중심       |
| App/DB 장애 영역 분리 | X                       | O         | O                |
| App/DB 자원 분리    | X                       | O         | O                |
| DB OS 관리        | Container 및 Host 직접 관리  | 직접 관리     | 대부분 Provider     |
| Backup          | 직접 구성                   | 직접 구성     | Managed 기능 활용 가능 |
| Restore         | 직접 수행                   | 직접 수행     | Managed 기능 활용 가능 |
| 5 RPS 성능 요구     | 충분할 가능성 높음              | 충분        | 충분               |
| 운영 복잡도          | 낮음                      | 높음        | 중간 또는 낮음         |
| Cloud 1명 운영     | 상대적으로 유리                | 부담 증가     | 운영 작업 감소 가능      |

현재 단계에서는 **Same EC2 + DB Container를 Draft 0의 기본안으로 두고 비교 중**이지만, 최종 결정하지 않는다.

최종 DB 배치 결정은 다음 항목을 추가로 분석한 후 진행한다.

- 동일 EC2 장애 시 실제 Restore 방법
- EBS 구성
- EBS Snapshot 정책
- DB Dump 정책
- DB Container와 DB EC2의 장애 범위 차이
- 실제 비용 비교
- Managed DB 비용 대비 운영 절감 효과


## 컨테이너 구성

현재까지 확정된 V1 컨테이너 후보는 다음과 같다.

| 구성요소           | Container 여부 | 역할                                  | 현재 결정 상태   |
| -------------- | ------------ | ----------------------------------- | ---------- |
| Reverse Proxy  | Container    | 외부 요청 진입 및 Frontend·Backend Routing | 후보         |
| Frontend       | Container    | 사용자 Web UI 제공                       | 포함         |
| Backend        | Container    | REST API 및 Business Logic 처리        | 포함         |
| Database       | 미정           | 사용자·상품·선물 등의 영속 데이터 저장              | 배치 방식 검토 중 |
| Redis          | 사용하지 않음      | Cache·Session·Token 등               | V1 제외      |
| AI Server      | 사용하지 않음      | AI 추천·분석                            | V1 제외      |
| Worker / Batch | 자료 없음        |                                     |            |

### Reverse Proxy

> TODO

- Nginx 사용 여부
- Reverse Proxy가 필요한 이유
- HTTPS 종료 위치
- Frontend·Backend Routing 방식
- 외부 공개 Port

### Frontend Container

> TODO

- 사용 Framework
- Build 방식
- 정적 파일 Serving 방식
- Reverse Proxy와의 역할 분리

### Backend Container

현재 Backend는 V1의 주요 Business Logic을 담당한다.

주요 데이터는 다음과 같다.

- 사용자
- 친구 관계
- 선호·비선호
- 상품
- 재고
- 선물 이력
- 리뷰
- 알림

Backend는 초기 목표 Peak 5 RPS와 약 90:10의 Read-heavy workload를 처리하는 것을 기준으로 한다.

세부 Container Resource Limit 및 JVM Option 등은 아직 결정하지 않는다.

> TODO
>
> - Container Port
> - JVM Memory
> - CPU·Memory Limit
> - Health Check
> - Graceful Shutdown

### Database

DB에는 단순 조회 데이터뿐 아니라 다음과 같은 상태 데이터가 포함된다.

| 데이터    | 성격         | 손실 시 영향          |
| ------ | ---------- | ---------------- |
| 사용자 계정 | 핵심 데이터     | 로그인 및 사용자 식별 불가  |
| 친구 관계  | 사용자 관계 데이터 | 기존 관계 손실         |
| 선호·비선호 | 핵심 개인화 데이터 | 서비스 핵심 가치 저하     |
| 상품     | 서비스 제공 데이터 | 상품 탐색 및 선물 불가    |
| 재고     | 핵심 상태 데이터  | 실제 상태와 DB 상태 불일치 |
| 선물 이력  | 핵심 이력 데이터  | 사용자 스스로 재생성 불가   |
| 리뷰     | 사용자 생성 데이터 | 재작성 기대 어려움       |
| 알림     | 보조 데이터     | 상대적으로 손실 영향이 낮음  |

특히 재고와 선물 이력은 서로 연관되어 있기 때문에 상태 불일치가 발생하지 않도록 관리할 필요가 있다.

```text
A가 B에게 상품 X를 선물
        │
        ├─ Gift 생성
        │
        └─ Stock 10 → 9
```

따라서 DB 배치 결정에서는 단순한 RPS나 성능보다 다음 항목이 더 중요하다.

- 데이터 손실 가능성
- 장애 범위
- Backup
- Restore
- 상태 정합성
- 운영 복잡도
- 비용

> **DB 최종 배치: 미정**


## Docker Compose 운영 전략

> **현재 조사 자료 부족으로 추후 작성**

### Docker Compose를 사용하는 이유

TODO

### Docker Network

TODO

### Container 간 통신

TODO

### 외부 진입 경로 및 Port

TODO

### Volume

현재까지 DB Container를 사용할 경우 Container의 생명주기와 데이터를 분리하기 위해 Persistent Volume이 필요하다는 점까지 검토하였다.

개념적으로는 다음과 같다.

```text
DB Container 삭제 / 재생성
        │
        ▼
Persistent Volume 유지
        │
        ▼
새 DB Container에 재연결
```

다만 EC2 Host 자체의 장애까지 고려하면 Volume만으로는 충분하지 않다.

추가로 조사할 항목:

- Docker Volume 저장 위치
- EBS Data Volume 사용 여부
- EC2 Root Volume과 분리 여부
- DeleteOnTermination 정책
- EBS Snapshot
- DB Dump
- Restore 절차

### Container Restart 정책

TODO

### Health Check

TODO

### 배포 절차

TODO


## 이미지 빌드·저장·Tag 전략

> **현재 조사 자료 부족으로 추후 작성**

### 이미지 빌드

TODO

### Image Registry

TODO

검토 예시:

- Docker Hub
- GitHub Container Registry
- Amazon ECR

### Image Tag 정책

TODO

예시 후보만 기록하며 현재 정책으로 확정하지 않는다.

```text
latest
commit SHA
semantic version
release version
```

### Rollback과 Image Tag 관계

TODO


## Secret·환경변수 관리 전략

> **현재 조사 자료 부족으로 추후 작성**

### 환경변수

TODO

### Secret

TODO

검토가 필요한 Secret 예시:

```text
DB_USERNAME
DB_PASSWORD
JWT_SECRET
외부 API Key
```

### 저장 위치

TODO

검토 후보:

- EC2 내부 `.env`
- GitHub Actions Secrets
- AWS Systems Manager Parameter Store
- AWS Secrets Manager

### Git Repository 관리 원칙

TODO


## 현재 구조의 장점과 한계

### 현재 구조에서 얻는 것

#### 1. 현재 서비스 규모에 맞는 낮은 비용

선잘알 V1의 목표 Peak Traffic은 약 5 RPS이다.

현재 규모에서 여러 Application Instance를 배치하는 것은 해결해야 할 성능 문제가 명확하지 않은 상태에서 서버 비용만 증가시킬 가능성이 있다.

따라서 EC2 1대에서 시작함으로써 현재 필요한 수준의 Compute만 사용한다.

#### 2. 운영 단순성

Cloud 운영 인력이 1명이므로 관리해야 할 서버 수는 중요한 설계 요소이다.

EC2 1대로 시작하면 다음 운영 대상을 줄일 수 있다.

- OS
- Security 설정
- Docker Host
- Monitoring 대상
- 배포 대상
- 장애 분석 범위

#### 3. Docker를 통한 실행 환경 표준화

Frontend, Backend 등의 구성요소를 Container 단위로 분리하면 하나의 EC2를 사용하더라도 각 Application의 실행 환경을 독립적으로 관리할 수 있다.

Docker Compose를 통해 여러 Container를 하나의 배포 단위로 관리하는 방향을 사용한다.

#### 4. 초기 출시 속도

현재 목표는 대규모 확장성을 먼저 확보하는 것이 아니라 실제 사용자가 접근할 수 있는 V1을 빠르게 배포하는 것이다.

복잡한 Multi-Instance나 Orchestration 환경을 먼저 구축하지 않기 때문에 초기 구현과 운영에 필요한 범위를 줄일 수 있다.

### 현재 구조에서 감수하는 한계

#### 1. EC2가 Single Point of Failure가 된다

Application을 하나의 EC2에서 운영하면 해당 EC2에 장애가 발생했을 때 Frontend와 Backend가 함께 중단될 수 있다.

DB까지 같은 EC2에 배치하는 경우 장애 범위는 더 커진다.

```text
EC2 장애
   │
   ├─ Reverse Proxy 중단
   ├─ Frontend 중단
   ├─ Backend 중단
   └─ DB 영향 가능
```

V1에서는 짧은 장애를 허용하기 때문에 이 Trade-off를 수용할 수 있지만, 서비스 중요도가 증가하면 재검토해야 한다.

#### 2. 구성요소별 독립적인 Scale-out이 어렵다

예를 들어 향후 Backend 부하만 증가하더라도 현재 구조에서는 Backend Container를 다른 Host로 자동 분산하거나 여러 서버에 배치하는 기능을 Docker Compose가 제공하지 않는다.

#### 3. Auto Scaling이 어렵다

Docker Compose는 하나의 Host에서 여러 Container를 관리하는 데 적합하지만, 여러 EC2에 걸쳐 자동으로 Container를 배치하고 확장하는 역할을 수행하지 않는다.

#### 4. 자동 장애 복구의 한계

Container 자체의 재시작은 Restart Policy 등을 통해 일부 대응할 수 있지만, EC2 자체의 장애나 여러 서버 사이의 Container 재배치는 별도 대응이 필요하다.

#### 5. App과 DB를 같은 EC2에 둘 경우 장애 영역을 공유한다

DB를 Same EC2 Container로 선택하는 경우 다음 문제를 감수해야 한다.

- Application CPU·Memory 고갈이 DB에 영향을 줄 수 있음
- Host Disk 문제가 App과 DB 모두에 영향을 줄 수 있음
- OS 장애가 App과 DB를 함께 중단시킬 수 있음
- Application 운영 실수가 DB Host까지 영향을 줄 가능성

따라서 Same EC2 + DB Container를 최종 선택할 경우에는 Backup·Restore 전략이 반드시 함께 설계되어야 한다.


## 향후 구조 재검토 기준

현재 V1에서는 Peak 5 RPS를 목표로 단순한 구조를 우선한다.

그러나 사용자 수가 증가할 경우 단순한 평균 RPS가 아니라 다음 운영 지표를 함께 확인한다.

- Peak RPS
- CPU 사용률
- Memory 사용률
- Backend 응답시간
- 오류율
- DB Connection 사용량
- DB Query 응답시간
- Disk I/O
- 재고 처리 동시성 문제

실제 운영 지표가 현재 서버의 처리 한계에 가까워지면 다음 순서의 확장을 검토한다.

```text
현재
단일 EC2 + Docker Compose

        ↓

필요 시
EC2 Scale-up

        ↓

Application / Database 분리

        ↓

Application Scale-out
+ Load Balancer

        ↓

다중 Host Container 관리 필요

        ↓

Container Orchestration 검토
```

즉 현재 구조의 한계는 단순한 단점으로 끝나는 것이 아니라, **다음 단계의 아키텍처를 도입해야 하는 근거**로 사용한다.


## 현재까지 결정된 사항

| 항목               | 현재 결정                    |
| ---------------- | ------------------------ |
| 초기 사용자           | 약 250명                   |
| 기준 DAU           | 약 75명                    |
| 계산상 Peak         | 약 1\~2 RPS               |
| 인프라 설계 목표        | **Peak 5 RPS**           |
| Workload         | **READ 90% / WRITE 10%** |
| Application EC2  | **1대**                   |
| Application 배포   | Docker Container         |
| Frontend         | Container                |
| Backend          | Container                |
| Reverse Proxy    | 도입 검토                    |
| Database         | **최종 배치 미정**             |
| Redis            | V1에서는 사용하지 않음            |
| AI Server        | V1에서는 사용하지 않음            |
| Refresh Token    | 사용하지 않음                  |
| Docker Compose   | 사용 예정                    |
| Image Registry   | **미정**                   |
| Image Tag        | **미정**                   |
| Secret 관리        | **미정**                   |
| Backup / Restore | **추가 조사 필요**             |


## 이후 조사 및 결정 사항

### Architecture

- [ ] Reverse Proxy 도입 여부 및 필요성
- [ ] Same EC2 DB Container·별도 DB EC2·Managed DB 최종 비교
- [ ] AWS 내 실제 Instance Type 선정
- [ ] DB Instance Type 또는 Container Resource 결정

### Database / Backup

- [ ] Docker Volume 동작 방식 정리
- [ ] 별도 EBS Data Volume 사용 여부
- [ ] EBS `DeleteOnTermination` 정책
- [ ] EBS Snapshot 정책
- [ ] DB Dump 정책
- [ ] 동일 EC2 전체 장애 시 Restore 절차 작성
- [ ] Same EC2·DB EC2·Managed DB 비용 비교

### Docker Compose

- [ ] Docker Network 설계
- [ ] Container 간 통신 방식
- [ ] Port 구성
- [ ] Restart Policy
- [ ] Health Check
- [ ] Volume Mount
- [ ] 배포 및 재시작 절차

### Image

- [ ] Image Registry 선정
- [ ] Image Build 위치 결정
- [ ] Image Tag 정책 결정
- [ ] Rollback 전략 결정

### Secret / Environment

- [ ] Environment Variable 목록 작성
- [ ] Secret 목록 작성
- [ ] Secret 저장 위치 결정
- [ ] GitHub Actions와 EC2 간 Secret 전달 방식 결정
- [ ] `.env` 관리 정책 결정


## 현재 단계 결론

선잘알 V1은 초기 사용자 약 250명, 목표 Peak 약 5 RPS의 작은 Read-heavy 서비스이다.

현재 예상 트래픽만을 기준으로 보면 여러 Application Server를 구성하거나 Auto Scaling, Container Orchestration 등을 미리 구축해야 할 명확한 필요성이 존재하지 않는다.

또한 Cloud 운영 인력이 1명이므로 인프라의 복잡도 자체를 운영 비용으로 판단한다.

따라서 Application Compute는 **EC2 1대에서 시작하고, Frontend와 Backend 등의 구성요소는 Docker Container로 분리하여 Docker Compose를 통해 관리하는 방향**을 기본안으로 한다.

이 선택으로 비용과 운영 복잡도를 낮추는 대신 EC2가 Single Point of Failure가 되고, 구성요소별 독립적인 Scale-out과 자동 장애 복구가 어렵다는 한계를 감수한다.

Database는 현재 가장 중요한 미결정 사항이다.

Same EC2의 DB Container는 현재 규모에서 가장 단순하고 비용 효율적인 후보지만 Application과 DB가 동일한 장애 영역을 공유한다.

별도 DB EC2는 장애 영역을 분리할 수 있으나 서버 및 DB 운영 부담이 증가하고, Managed DB는 Backup·Restore 등의 운영 작업을 줄일 수 있으나 추가 비용이 발생한다.

따라서 Database는 단순히 성능을 기준으로 결정하지 않고 다음 항목을 기준으로 최종 선택한다.

> **데이터 중요도 → 장애 범위 → Backup·Restore → 운영 복잡도 → 비용**

현재 단계에서는 아직 조사하지 않은 항목을 임의로 결정하지 않고, 위 내용을 다음 설계 과정에서 순차적으로 검증한 뒤 최종 V1 아키텍처를 완성한다.
