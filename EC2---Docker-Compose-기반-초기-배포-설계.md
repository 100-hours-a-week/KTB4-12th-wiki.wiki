> 본 문서는 선잘알 V1의 초기 서비스 규모와 운영 조건을 기준으로, “어떤 기술을 쓸 것인가”보다 “왜 이 기술이 현재 서비스에 필요한가”를 설명하기 위한 의사결정 기록이다.
>
> 아직 실제 운영 데이터가 없으므로 사용자 수, DAU, RPS, READ/WRITE 비율 등은 **운영 사실이 아니라 V1 설계를 위한 가정 또는 검증 전 추정치**로 구분해서 기록한다.
>
> 또한 V1에서는 실제 PG사와 결제 승인 연동을 구현하지 않지만, 서비스 내부에서는 `결제 완료 상태 → 선물 생성 → 재고 변경 → 선물 이력 저장`의 상태 전이가 존재한다. 따라서 실제 금전 결제 여부와 별개로 데이터의 정합성, 핵심 흐름의 정확성, 보안이 중요하다.

# 목차

- [초기 서비스 요구사항 정의](#초기-서비스-요구사항-정의)
- [EC2 + Docker Compose 아키텍처 다이어그램](#ec2--docker-compose-아키텍처-다이어그램)
- [컨테이너 구성 명세](#컨테이너-구성-명세)
- [Docker Compose 운영 전략](#docker-compose-운영-전략)
- [이미지 빌드 / 저장 / Tag 전략](#이미지-빌드--저장--tag-전략)
- [Secret / 환경변수 관리 전략](#secret--환경변수-관리-전략)
- [현재 구조의 장점과 한계](#현재-구조의-장점과-한계)

---

# 초기 서비스 요구사항 정의

**처음에는 사용자 수를 먼저 정하면 인프라 규모를 결정할 수 있다고 생각했다.**

선잘알 V1의 초기 접근 가능 사용자를 다음처럼 가정했다.

```text
카테부 교육생        약 130명
운영진·강사진         약 10명
외부 사용자         약 50~100명
────────────────────────
초기 가입 가능 사용자 약 250명
```

그러나 가입자 수만으로 서버 부하를 설명하기에는 부족했다.

```text
가입자 수
≠ 매일 사용하는 사용자 수
≠ 동시에 사용하는 사용자 수
≠ 초당 요청 수
```

따라서 인프라 설계에는 `가입자 → 활성 사용자 → 사용 행동 → 요청량 → Peak` 순서로 접근하기로 했다.

**왜 DAU를 75명으로 잡았는가?**

원래는 `가입자의 30% = 75명`을 기준 DAU로 두었으나, 다시 검토해보니 **“가입자의 30%가 매일 사용한다”는 수치 자체에는 우리 서비스의 실제 운영 데이터가 없으므로 확정적인 근거가 없다.**

그래서 외부 Benchmark를 참고할 수는 있다. Mixpanel의 2024 Benchmark에서는 Ecommerce의 평균 DAU/MAU Stickiness가 약 29%였고, 2026 자료에서도 Ecommerce Stickiness가 지역별로 20%대 수준으로 제시된다. 다만 이 수치를 그대로 `가입자 250명 × 30% = DAU 75명`에 대입하면 안 된다.

```text
외부 Benchmark: DAU / MAU
현재 우리 계산: DAU / 전체 가입 가능 사용자
```

분모가 다르기 때문이다. 또한 선잘알은 일반 Ecommerce처럼 매일 상품을 구매하는 서비스라기보다 생일·기념일 등 **선물이 필요한 시점에 방문하는 목적형 서비스**이므로 일반 Ecommerce의 사용 빈도를 그대로 적용할 수도 없다.

그래서 DAU를 75명에서 아닌 50으로 수정하였다.

| 시나리오 | DAU 가정 | 의미 |
| --- | ---: | --- |
| 낮은 이용 | 약 25명 | 초기 사용자의 약 10%가 하루에 이용 |
| 보통 이용 | 약 50명 | 초기 사용자의 약 20%가 하루에 이용 |
| 높은 이용 | 약 75명 | 초기 사용자의 약 30%가 하루에 이용 |


**평균 RPS보다 Peak를 더 중요하게 본 이유**

평상시 요청량을 하루 전체로 나누면 평균 RPS는 매우 작다. 하지만 사용자는 요청을 하루 동안 균등하게 보내지 않는다.

```text
상품 목록
→ 검색
→ 필터
→ 정렬
→ 상품 상세
→ 다른 상품 상세
→ 수신자 정보
```

이처럼 짧은 시간에 요청이 몰리므로 평균 RPS보다 동시 사용자와 Burst가 인프라 검토에 더 중요하다. 현재 Peak 5 RPS는 정밀 예측값이 아니라, 계산상 1~2 RPS 수준보다 여유를 둔 **V1 부하테스트 목표값**으로 사용한다.

**사용자 입장에서 생각했던 우선순위**

| V1 Must-have 가치 | 사용자가 기대하는 것 | 인프라 / 기술에 미치는 영향 |
| --- | --- | --- |
| 데이터 신뢰성·정합성 | 정보가 사라지지 않고 서로 모순되지 않음 | DB 분리, Transaction, Backup/Restore |
| 핵심 흐름 정확성 | 선물 완료 결과가 중간 상태로 꼬이지 않음 | Transaction, Error Handling, Idempotency 검토 |
| 허용 가능한 응답 속도 | 상품 탐색이 답답하지 않음 | Compute, Query/Index, 정적 파일 분리 |
| 기본 보안 | 계정과 내부 데이터가 안전하게 보호됨 | HTTPS, Private DB, Secret 분리, 최소 권한 |

**선잘알 v1의 가용성**

V1에서 하는 것:

- Container Restart Policy
- Application Health Check
- VM 상태 확인
- Application Log 확인
- 기본 Monitoring
- 장애 발생 시 수동 재시작·복구 절차
- 계획된 Maintenance Window
- 배포 전 신규 선물 완료 요청 제한 검토

V1에서 하지 않는 것:

- Application Multi-Instance
- Load Balancer 기반 Active-Active
- Auto Scaling
- Multi-AZ Application
- Blue-Green 무중단 배포
- Kubernetes 기반 자동 재배치

V1의 가용성 정책은 **단순 프로세스 장애는 탐지·재시작할 수 있게 하지만, VM 한 대가 죽어도 자동으로 다른 VM으로 서비스가 이어지는 High Availability까지는 구성하지 않는다**.


**왜 무중단 배포를 하지 않는가?**

처음에는 “선물 완료 중 서버가 끊기면 안 된다”는 이유로 Blue-Green 무중단 배포를 고려했다. 그러나 V1 규모를 함께 보면 다음과 같다.

```text
초기 사용자 약 250명
높은 DAU 시나리오 약 75명
평균 RPS 매우 낮음
Peak 설계값 5 RPS
주 1회 배포
Cloud 운영 1명
```

Blue-Green을 적용하면 Blue/Green Container, Health Check, Traffic Switching, Graceful Shutdown, Rollback, 동시 Resource, DB Migration 호환성까지 운영해야 한다.

V1에서는 얻는 가용성 이득보다 운영 복잡도가 더 클 수 있으므로 Maintenance Window를 사용한다.

```text
점검 공지
→ Maintenance Mode
→ 신규 핵심 WRITE 제한
→ 기존 요청 종료 대기
→ App 종료 / 배포
→ DB Migration
→ Health Check
→ 서비스 재개
```

Trade-off:

```text
얻는 것
→ 배포 구조 단순화
→ 운영자가 이해하고 복구하기 쉬움

포기하는 것
→ 배포 시간 동안 서비스 이용 불가
→ 24/7 Continuous Availability
```

**최초 사용자와 기존 사용자 Flow를 왜 그렇게 잡았는가?**

기존에는 최초 사용자가 가입 직후 친구를 추가하고 선물까지 완료하는 하나의 고정 Flow를 만들었다. 다시 검토하면 이 가정은 지나칠 수도 있다.

최초 사용자는 오히려 다음처럼 행동할 수 있다.

```text
회원가입
→ 서비스 탐색
→ 상품 목록 확인
→ 여러 상품 상세 확인
→ 종료

며칠 후
→ 친구 검색 / 추가
→ 상품 탐색
→ 선물 완료
```

또는 가입만 하고 이탈할 수도 있다. 따라서 행동 Scenario로 나눴다.

| Scenario | 대표 행동 | READ / WRITE 특성 |
| --- | --- | --- |
| 신규 가입 | 약관/중복 확인 → 가입 → 로그인 | READ + 사용자 생성 WRITE |
| 신규 탐색 | 카테고리 → 목록 → 검색/필터 → 여러 상세 | 거의 READ |
| 친구 설정 | 친구 목록 → 검색 → 친구 추가 | READ 중심 + 관계 생성 WRITE |
| 선물 탐색 | 목록 → 검색/필터/정렬 → 상세 반복 | READ-heavy |
| 선물 완료 | 수신자/비선호/최근 이력 조회 → 선물 완료 | READ + 핵심 WRITE |
| 재방문 조회 | 받은/보낸 선물, 리뷰, 알림 확인 | READ-heavy |

위 표를 살펴봐도 상품 탐색 과정에서 발생하는 READ 요청의 비율이 WRITE 요청보다 압도적으로 높은 것을 확인할 수 있었다. 회원가입, 친구 추가, 선물 완료처럼 데이터를 변경하는 요청도 존재하지만 이러한 작업은 상품 조회·검색·필터·상세 조회처럼 반복적으로 발생하지 않는다.
그래서 V1의 전체적인 트래픽 특성은 Read-heavy에 가깝다고 판단했다. 다만 아직 실제 운영 데이터를 측정한 것은 아니기 때문에 READ 90% / WRITE 10%는 확정된 비율이 아니라 현재 사용자 시나리오를 바탕으로 잡은 초기 가정값으로 뒀다.

**로그인은 왜 READ인가?**

로그인 Endpoint는 HTTP Method로는 `POST`인 경우가 많지만, READ/WRITE는 Database workload 기준이다.

서비스 관점에서 가장 이상적인 인증 정책:

```text
Access Token만 발급
Refresh Token 없음
Access Token 서버 저장 없음
Token 만료 시 재로그인
```

| 처리 | 성격 |
| --- | --- |
| 이메일로 사용자 조회 | DB READ |
| Password Hash 비교 | Application CPU |
| JWT 서명 | Application CPU |
| Token 반환 | Network |
| Access Token 저장 | 없음 |
| Refresh Token 저장 | 없음 |

따라서 현재 정책에서는 로그인 요청을 READ 중심으로 분류한다.

---

# EC2 + Docker Compose 아키텍처 다이어그램

**인프라 구조를 왜 이와 같이 설계했는가?**

처음에는 모든 것을 한 VM에 넣는 구조가 가장 단순하다고 생각했다.

```text
VM
├─ Nginx
├─ Frontend
├─ Spring App
└─ Database
```

Peak 5 RPS만 본다면 충분히 가능하다. 그러나 각 구성요소의 Lifecycle이 다르다.

- Application은 자주 배포·교체됨
- Database는 오래 유지되어야 하는 Stateful Data를 가짐
- Frontend Build 결과물과 상품 이미지는 정적 Object임

그래서 역할을 분리한다.

```text
                           User
                            │
              ┌─────────────┴─────────────┐
              │                           │
              ▼                           ▼
       Frontend Static                Backend API
              │                           │
              ▼                           ▼
      Object Storage.              Application EC2
                                  Ubuntu Server LTS
                                        │
                                 Docker Compose
                                        │
                                ┌───────┴───────┐
                                │               │
                             Nginx          Spring App
                                                │
                                         Private Network
                                                │
                                                ▼
                                      Standalone DB EC2

Product Images
      │
      ▼
Object Storage(S3)
```

설계 논리:

```text
낮은 Traffic
→ App Scale-out 불필요
→ Application Compute 1대

Stateful Data 중요
→ App과 DB Failure Domain 분리
→ Standalone DB

Frontend / Image는 정적 Object
→ App VM Local Disk에서 분리
→ Object Storage

외부 Backend 진입
→ HTTPS / Reverse Proxy 필요
→ Nginx 검토
```

**Database를 왜 분리하는가?**

Same VM + DB Container도 가능하다. 가장 저렴하고 관리 대상도 적다. 그러나 Application과 DB가 동일한 Failure Domain을 공유한다.

```text
Host OS 장애
Memory 고갈
Disk 문제
운영 실수
VM 종료

→ App + DB 동시 영향
```

Standalone DB를 선택하면 App과 DB의 장애 영역과 CPU/Memory/Disk I/O를 분리하고 Application 배포 Lifecycle과 DB Lifecycle을 분리할 수 있다.

Trade-off는 VM 비용, OS/Patch/Monitoring 증가, Backup/Restore 직접 운영, Network/Security 설정 증가이며 단일 DB VM도 여전히 SPOF이다.

중요한 점은 DB 분리, 복구, 정합성이 서로 다른 문제라는 것이다.

```text
Failure Domain 분리 → Standalone DB
데이터 복구 → Snapshot / Dump / Restore
상태 정합성 → Transaction / Constraint / 동시성 제어
```

**EC2 운영체제는 왜 Ubuntu인가?**

Java이므로 Windows에서도 실행할 수 있고, AWS는 Amazon Linux, Ubuntu, Windows, RHEL, Debian 등 다양한 OS를 지원한다. EC2 Mac 계열을 통해 macOS Workload도 운영할 수 있다.

현재 서버 Workload:

```text
Java
Spring Boot
Docker
Nginx
SSH 기반 운영
```

| OS | 장점 | 단점 | 판단 |
| --- | --- | --- | --- |
| Ubuntu Server LTS | Docker/Nginx/Java 자료 풍부, LTS, 여러 Cloud에서 사용 가능, 별도 상용 OS 라이선스 없음 | OS Patch 직접 관리, AWS 특화 통합은 Amazon Linux보다 약함 | **선택** |
| Amazon Linux | EC2/SSM 등 AWS와 자연스러운 통합 | AWS 중심 배포판, Provider 독립성 감소 | AWS를 강하게 고정한다면 좋은 후보 |
| Debian | 안정적이고 가벼움, 무료, 범용 Linux | Ubuntu 대비 V1에서 결정적 추가 이점이 약함 | 대안 가능 |
| RHEL 계열 | Enterprise Support, SELinux, 기업 표준화 | V1에서 장점 활용도가 낮고 비용 가능 | 제외 |
| Windows Server | IIS/.NET/AD/SQL Server 등 Microsoft 생태계 | 현재 Workload에 Windows 전용 요구 없음, 라이선스/운영 방식 증가 | 제외 |
| macOS | Xcode/iOS/macOS Build에 강점 | 일반 Web Backend에 불필요, 특수·고비용 | 제외 |

Docker의 Linux Container는 Linux Kernel 기능을 기반으로 동작하므로 Linux Host에서 가장 직접적인 운영 모델을 구성할 수 있다.

```text
Ubuntu
  ↓
Docker Engine
  ↓
Linux Containers
```

V1에는 IIS/.NET/AD나 Xcode 같은 OS 전용 기능이 없다. Ubuntu를 선택함으로써 Docker/Nginx 운영 단순성, 상용 OS 라이선스 불필요, Cloud 범용성을 얻고 Amazon Linux의 AWS 통합성, RHEL의 Enterprise Support, Windows의 Microsoft 생태계, macOS의 Apple Build 환경을 포기한다.

**AWS, GCP, Azure, NAVER Cloud, kt cloud 중 왜 AWS인가?**

먼저 현재 V1 구조는 다섯 Provider에서 모두 구현 가능하다. 따라서 “AWS만 이 기능이 있다”는 이유로 선택하지 않았다.

| 역할 | AWS | GCP | Azure | NAVER Cloud | kt cloud |
| --- | --- | --- | --- | --- | --- |
| VM | EC2 | Compute Engine | Virtual Machines | Server | Server |
| Object Storage | S3 | Cloud Storage | Blob Storage | Object Storage | Object Storage |
| Container Registry | ECR | Artifact Registry | ACR | Container Registry | Container Registry 계열 |
| Monitoring | CloudWatch | Cloud Monitoring | Azure Monitor | Cloud Insight 계열 | Monitoring 계열 |

Provider 판단 기준:

1. 한국 사용자를 위한 국내/서울 Region
2. VM + Object Storage + Registry의 구성 가능성
3. Cloud 운영 1명이 문제를 해결하기 쉬운가
4. 문서와 운영 사례가 충분한가
5. IAM / Network / Secret 관리가 일관적인가
6. V1 예산 안에서 비용을 통제하기 쉬운가
7. 현재 사용하지 않을 특화 기능 때문에 학습비용이 커지지 않는가

| Provider | V1에서 얻는 점 | 감수할 점 |
| --- | --- | --- |
| AWS | 서울 Region의 EC2/S3/ECR, 매우 많은 문서·커뮤니티, IAM 통합, CI/CD 사례 풍부 | 서비스 종류가 많아 선택 복잡, NAT/ALB/Public IP/Data Transfer 등 비용 실수 가능, Lock-in |
| GCP | 서울 Region, Compute Engine/Cloud Storage/Artifact Registry, Cloud Native/AI/Data 강점 | V1에서는 GKE/Cloud Run/Vertex AI 강점 활용도 낮음, 새로운 IAM/Network/Billing 학습 |
| Azure | 한국 Region, VM/Blob/ACR, Microsoft Enterprise 통합 | Spring+Linux V1에서는 Microsoft 특화 장점 활용도 낮음, Azure Resource 모델 학습 |
| NAVER Cloud | 한국어 문서·국내 지원, 국내 서비스 친화적, 기본 Resource 제공 | 글로벌 커뮤니티와 검색 가능한 사례가 적은 편 |
| kt cloud | 국내 IDC/네트워크, 기업·공공 친화성, 기본 VM/Storage 구성 | 공개 개발자 자료와 Cloud Native 사례가 적은 편, 현재 KT 특화 요구 없음 |

현재 V1에서는 AI, Kubernetes, Microsoft Enterprise 통합, 국내 공공 규제 같은 특정 Provider 특화 요구가 없다. 대신 **소수 사용자 + Cloud 운영 1명 + VM/Object Storage/Registry 중심 + 이후 CI/CD 단계**라는 조건에서 운영 실패 가능성을 줄이는 것이 중요한 포인트이다

따라서 AWS를 우선 선택하는 근거는 다음과 같다.

- 서울 Region에서 필요한 Primitive를 사용할 수 있음
- EC2/S3/ECR/IAM을 하나의 Provider 안에서 통합 가능
- 공식 문서와 국내외 운영 사례가 매우 풍부함
- Stage 2 CI / Stage 3 CD까지 이어질 때 자료를 확보하기 쉬움

GCP와 Azure도 되지 않나? **맞다**. AWS는 절대적으로 우월해서가 아니라 현재 V1에서 GCP의 AI/Cloud Native, Azure의 Microsoft 통합, NCP/kt cloud의 국내 지원 특화 장점을 적극 활용하지 않는 상황에서 **운영 리스크를 낮추는 쪽에 더 높은 가치를 둬서 이와 같이 선택**했다.

Trade-off:

```text
얻는 것
→ 방대한 자료와 사례
→ EC2/S3/ECR/IAM 통합
→ 서울 Region
→ CI/CD 조사·운영 용이성

감수하는 것
→ 복잡한 서비스 카탈로그
→ 비용 항목이 많아 Cost Monitoring 필요
→ AWS IAM/ECR/S3 등에 대한 Provider Lock-in
```

---

# 컨테이너 구성 명세

**왜 Docker인가?**

Spring Boot JAR를 VM에 직접 복사해서 실행해도 되는데 왜 Docker를 통한 컨테이너인가?


| 방식 | 장점 | 단점 |
| --- | --- | --- |
| JAR 직접 배포 + systemd | 구성요소가 적고 작은 서비스에서 단순 | Host Java 버전·설정 의존, 실행환경과 Artifact가 분리됨 |
| Docker | Application + Runtime을 Image로 묶음, 개발/CI/운영에서 동일 Image, Rollback 용이 | Docker Engine/Network/Image 관리 필요 |
| Managed Container Service | 서버 운영 부담 감소, 배포 자동화 | Provider 종속·비용·학습 증가 |
| Kubernetes | Multi-Host Scheduling, Self-healing, Scaling | Peak 5 RPS·1인 운영에는 과도한 복잡도 |

현재 프로젝트는 V1 배포에서 끝나는 것이 아니라 이후 CI와 CD 단계가 이어진다.

```text
Source Code
→ Docker Image Build
→ Registry
→ 같은 Image를 Server에서 Pull
→ Run
```

Docker를 선택하면 CI에서 검증한 동일 Image를 운영에서 실행할 수 있고, Commit/Release Tag로 Rollback할 수 있으며, Server에 Build 환경을 매번 맞출 필요가 줄어든다.

Trade-off:

```text
얻는 것
→ 환경 일관성
→ Immutable Artifact
→ CI/CD 연결성
→ Rollback 단순화

감수하는 것
→ Docker Engine 운영
→ Container Network/Log/Image 정리 학습
→ 직접 JAR 배포보다 관리 계층 증가
```

**컨테이너 후보**

| 구성요소 | Container 여부 | 이유 |
| --- | --- | --- |
| Nginx | O | Reverse Proxy / HTTPS 역할을 App과 분리 |
| Spring App | O | Runtime을 Image로 표준화 |
| Frontend | X | 정적 Build 결과를 Object Storage에 배치 |
| Database | X | App과 Failure Domain/Lifecycle 분리 |
| Redis | X | 병목/Hot Data 미확인 |
| AI Server | X | V1 범위 제외 |

---

# Docker Compose 운영 전략

**왜 Docker Compose인가?**

Docker를 선택했다고 Compose가 필수는 아니다. `docker run`, systemd 기반 Container 관리, Docker Compose, Kubernetes, Managed Orchestrator 등 여러가지 대안이 있다.

현재 Application Host에는 Nginx와 Spring App 정도의 소수 Container만 있다. `docker run`을 사용하면 각 Container의 Port, Network, Environment, Restart 옵션을 명령어로 따로 관리해야 한다. Compose는 이를 하나의 YAML로 선언한다.

Docker 공식 문서에서도 Compose를 Multi-container Application의 Service, Network, Volume을 단일 YAML로 정의하고 Lifecycle을 관리하는 도구로 설명한다.

```text
Container 수 적음
+
Host 1대
+
Cloud 운영 1명
        ↓
Docker Compose
```

Trade-off:

```text
얻는 것
→ 한 파일에서 Container 구성 관리
→ 재현 가능한 실행 명세
→ 명령 단순화

감수하는 것
→ Host 장애 해결 불가
→ Multi-Host Scheduling 없음
→ Auto Scaling 없음
```

**배포 전략**

무중단 Blue-Green 대신 Maintenance Window를 사용한다.

```text
1. Maintenance Mode
2. 신규 핵심 WRITE 차단
3. 기존 Request 종료 확인
4. App Container 교체
5. 새 Image Pull
6. DB Migration
7. docker compose up
8. Health Check
9. Maintenance 해제
```

**Cache 전략**

Redis는 현재 두지 않는다. Peak 5 RPS, DB 병목 확인 전, Hot Data 미확인 상태에서 Cache를 넣으면 Cache Invalidation과 운영 복잡도만 추가될 수 있다.

```text
Query/Index 최적화
→ 실제 Latency 측정
→ Hot Data 파악
→ 필요 시 Cache
```

정적 이미지에는 Application Cache보다 HTTP Cache-Control 같은 Browser Cache를 우선 적용할 수 있다.

---

# 이미지 빌드 / 저장 / Tag 전략

**Docker Image Registry는 무엇으로 할 것인가?**

CI에서 만든 Image를 중앙 Registry에 Version별로 저장해 다음 흐름을 만든다.

```text
Git Commit
→ Image Build
→ Registry Push
→ Server Pull
```

| 후보 | 장점 | 단점 |
| --- | --- | --- |
| Docker Hub | 보편적이고 시작이 간단 | 외부 SaaS 의존, Private/Rate 정책 고려 |
| GitHub Container Registry | GitHub Repository/Actions와 자연스러운 통합 | Runtime Cloud 권한과 GitHub 권한이 분리됨 |
| Amazon ECR | EC2/IAM 통합, 서울 Region, Private Registry, Tag Immutability | AWS 종속, IAM 학습 필요 |

AWS를 Provider로 확정한다는 전제에서는 **Amazon ECR**을 사용한다.

이유:

- EC2와 같은 IAM 체계로 Pull 권한 관리
- 별도 Registry 계정/Password를 장기간 Server에 둘 필요를 줄일 수 있음
- 서울 Region Repository 가능
- Image Tag Immutability 지원
- AWS 기반 CI/CD와 연결하기 쉬움

Trade-off:

```text
얻는 것
→ AWS IAM 통합
→ Runtime과 Registry Provider 통일
→ Private Registry 직접 운영 불필요

감수하는 것
→ AWS Lock-in
→ GHCR의 GitHub 중심 단순성을 포기
→ Storage / Data Transfer 비용 관리 필요
```

**Tag 전략**

`latest`만 쓰면 어느 Code가 배포됐는지 추적하기 어렵다. 최소한 Commit SHA 기반 Tag를 사용한다.

```text
app:a81d20f
```

배포 실패 시 이전 SHA Image를 다시 실행할 수 있다.

---

# Secret / 환경변수 관리 전략

V1에서 보안은 후순위 기능이 아니라 기본 요구사항이다.

보호 대상:

```text
DB_USERNAME
DB_PASSWORD
JWT_SECRET
외부 API KEY
```

최소 원칙:

- Git Repository에 Secret Commit 금지
- DB는 Public Internet에 직접 노출하지 않음
- Application에 필요한 최소 권한만 부여
- HTTPS 적용
- 운영 Secret과 개발 Secret 분리
- OS / Docker Patch 관리

| 방식 | 장점 | 단점 |
| --- | --- | --- |
| EC2 `.env` | 가장 단순 | Server 파일 보호/교체를 직접 관리 |
| GitHub Actions Secrets | CI Secret 관리에 적합 | Runtime Secret 저장소로만 쓰기에는 역할이 다름 |
| AWS SSM Parameter Store | IAM 통합, 중앙 관리 | AWS 종속, 초기 설정 증가 |
| AWS Secrets Manager | Rotation 등 Secret 전용 기능 | 작은 V1에서 비용/기능이 과할 수 있음 |

V1에서는 `.env + 엄격한 파일 권한`과 Parameter Store를 비용·운영 복잡도로 비교한 뒤 결정한다. 핵심은 Managed Secret 서비스를 쓰는 것 자체가 아니라 **Secret이 Repository와 Image에 포함되지 않도록 하는 것**이다.

---

# 현재 구조의 장점과 한계

**지금까지의 의사결정 흐름**

```text
초기 사용자 약 250명
→ 실제 DAU 불명
→ 10~30% Scenario
→ 평균보다 Burst 중요
→ Peak 5 RPS 부하테스트 목표
→ App Scale-out 불필요
→ Application Compute 1대
```

```text
Gift / Stock / History
Stateful Data 존재
→ App과 DB Failure Domain 분리
→ Standalone DB
```

```text
Frontend / Product Image
Static Object
→ App VM에 둘 이유가 약함
→ Object Storage
```

```text
Spring Boot + Nginx + Linux Container
→ Windows/macOS 전용 기능 없음
→ Ubuntu Server LTS
```

```text
동일 실행 Artifact를 CI → 운영까지 사용
→ Docker Image
→ Single Host에 소수 Container
→ Docker Compose
```

```text
AWS 선택
→ EC2 + S3 + ECR + IAM 통합
→ Registry = ECR
```

**현재 구조에서 얻는 것**

- 현재 트래픽에 맞는 낮은 Compute 복잡도
- Application과 Stateful DB의 Failure Domain 분리
- 정적 파일과 Application Lifecycle 분리
- Docker Image 기반 실행환경 일관성
- Compose를 통한 단일 Host 운영 단순화
- AWS 내 EC2/S3/ECR/IAM 통합
- V1에 필요하지 않은 HA/Auto Scaling/Kubernetes/Redis 제거

**현재 구조에서 감수하는 한계**

- Application VM은 Single Point of Failure
- DB VM도 단일 Standalone이면 자체 SPOF
- 계획된 배포 동안 서비스 중단
- DB OS/Patch/Backup을 직접 운영
- Redis가 없어 향후 Read 병목 발생 시 재설계 필요
- Auto Scaling이 없어 예상보다 큰 Traffic은 수동 대응
- AWS/ECR/S3/IAM 사용에 따른 Provider Lock-in
- Docker 도입으로 직접 JAR 배포보다 관리 계층 증가
- Ubuntu 선택으로 Amazon Linux/Windows/RHEL의 특화 장점 포기

**최종 의사결정 요약**

| 항목 | V1 결정 | 핵심 근거 | 감수하는 Trade-off |
| --- | --- | --- | --- |
| 초기 사용자 | 약 250명 | 실제 접근 가능한 집단 기준 | 실제 가입률 미확정 |
| DAU | 25~75명 Scenario | 운영 데이터가 없어 범위로 가정 | 정확한 예측 불가 |
| 높은 DAU 시나리오 | 75명 | 30%를 Stress-side Scenario로 사용 | 실측값 아님 |
| Peak Target | 5 RPS | Burst/오차 포함 부하테스트 목표 | 정밀 예측값 아님 |
| Workload | Read-heavy, 약 90:10 가정 | 상품 탐색 READ 반복 | 실측 후 수정 필요 |
| V1 Must-have | 신뢰성·정합성 / 핵심 흐름 / 응답속도 / 보안 | 사용자 핵심 가치 | 고급 HA/보안은 후순위 |
| 가용성 | 기본 운영 수준 | Restart/Health/Monitoring/수동 복구 | Host 장애 시 중단 |
| 배포 | Maintenance Window | Blue-Green 복잡도가 큼 | 배포 시간 중단 |
| Application Compute | VM 1대 | Peak 5 RPS, 1인 운영 | SPOF |
| 총 VM | 2대 예정 | App 1 + Standalone DB 1 | 비용/OS 관리 증가 |
| OS | Ubuntu Server LTS | Docker/Nginx/Java, 범용성, 자료, 비용 | OS 특화 장점 포기 |
| Backend | Spring App Container | Runtime 표준화 | Docker 관리 필요 |
| Reverse Proxy | Nginx Container | HTTPS/Reverse Proxy | 별도 Component 관리 |
| Database | Standalone VM | Stateful Data와 App Failure Domain 분리 | DB 자체 HA 없음, 직접 운영 |
| Frontend | Object Storage | 정적 파일 분리 | Hosting/HTTPS 방식 별도 설계 |
| Product Image | Object Storage | Binary Object 특성 | Storage 정책 관리 |
| Redis | 제외 | 병목/Hot Data 미확인 | 향후 병목 시 추가 |
| CDN | 기본 제외 | 초기 Traffic 작음 | 전송 최적화 없음 |
| Docker | 사용 | 동일 Image를 CI/CD/운영에 사용 | 관리 계층 추가 |
| Docker Compose | 사용 | Single Host 소수 Container 관리 | Multi-Host/Auto Scaling 없음 |
| Cloud Provider | AWS 우선 선택 | 서울 Region + EC2/S3/ECR + 자료/운영 리스크 | 비용 복잡성, Lock-in |
| Registry | ECR | EC2/IAM 통합, Private Registry, 서울 Region | AWS 종속 |
| 확장성 | 적극적 구성 제외 | 존재하지 않는 Scale 문제를 미리 해결하지 않음 | 성장 시 재검토 |

**참고 자료**

- Mixpanel, 2024 Benchmarks Report / State of Digital Analytics 2026
- Amplitude, Making Users Stick
- Docker Docs, Docker Compose
- AWS EC2 FAQ / EC2 Region & Instance documentation
- AWS ECR documentation / Pricing / Tag Immutability
- Google Cloud Compute Engine / Artifact Registry Seoul Region documentation
- NAVER Cloud Container Registry documentation
