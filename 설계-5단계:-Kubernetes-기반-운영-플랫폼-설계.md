> 선잘알이 성장하여 MSA로 운영해야 하는 상황을 가정하고, V3에서 Kubernetes 기반 운영 구조와 핵심 근거·트레이드오프를 기록한다. 현재까지 논의한 선택과 미결정 항목을 구분하며, 상세 학습 과정과 구현 후 측정 결과는 별도 문서로 관리한다.

---

## 목차

- [1. V3 설계 결론](#1-v3-설계-결론)
- [2. 성장 시나리오와 설계 가정](#2-성장-시나리오와-설계-가정)
- [3. V2 구조와 MSA 성장 시 발생하는 문제](#3-v2-구조와-msa-성장-시-발생하는-문제)
- [4. V3 설계 목표와 판단 기준](#4-v3-설계-목표와-판단-기준)
- [5. Application과 MSA 서비스 경계](#5-application과-msa-서비스-경계)
- [6. Kubernetes 운영 방식](#6-kubernetes-운영-방식)
- [7. Worker Node와 Managed Node Group](#7-worker-node와-managed-node-group)
- [8. Pod와 Workload](#8-pod와-workload)
- [9. VPC와 CNI](#9-vpc와-cni)
- [10. Service와 외부 트래픽 진입](#10-service와-외부-트래픽-진입)
- [11. 서비스 간 통신과 보안](#11-서비스-간-통신과-보안)
- [12. 배치·고가용성과 Auto Scaling](#12-배치고가용성과-auto-scaling)
- [13. DB·Cache·Storage와 데이터 정합성](#13-dbcachestorage와-데이터-정합성)
- [14. AI·SSE·이벤트와 비동기 작업](#14-aisse이벤트와-비동기-작업)
- [15. 설정·Secret과 접근 권한](#15-설정secret과-접근-권한)
- [16. CI/CD와 인프라 관리](#16-cicd와-인프라-관리)
- [17. 관측·장애 복구와 업그레이드](#17-관측장애-복구와-업그레이드)
- [18. V3 인프라 아키텍처](#18-v3-인프라-아키텍처)
- [19. 전환·검증 계획](#19-전환검증-계획)
- [20. 비용과 트레이드오프](#20-비용과-트레이드오프)
- [21. 의사결정 현황과 다음 순서](#21-의사결정-현황과-다음-순서)
- [22. 참고 자료](#22-참고-자료)

---

## 1. V3 설계 결론

### 1.1 현재까지의 결론

| 영역 | 현재 결론 | 상태 | 핵심 이유 |
|---|---|---|---|
| 설계 전제 | 성장한 선잘알을 MSA로 운영하며 Kubernetes를 사용 | 설계 전제 | 이번 단계에서 서비스별 배포·확장·복구 구조를 설계 |
| Main Backend | 12개 기존 도메인을 5개 서비스로 묶음 | 현재 분리안 | 관심사와 기존 트랜잭션 결합을 함께 고려 |
| Payment Server | Main Backend 분리와 별도인 기존 서비스로 구분 | 현재 분리안 | 기존 결제 실행 서버와 거래 흐름을 관리하는 서비스를 구별 |
| Backend 배포 단위 | Main Backend에서 분리한 5개 + 기존 Payment 1개 | 범위 가정 | Payment까지 Kubernetes로 옮기면 Backend 애플리케이션 6개 |
| Kubernetes 운영 | Amazon EKS | 잠정 선택 | 컨트롤 플레인 HA·복구 운영을 AWS에 위임하고 MSA 운영 설계에 집중 |
| Worker 관리 | EC2 Managed Node Group | 잠정 선택 | 노드 생성·등록·교체·업데이트 절차 지원 |
| Pod Network | Amazon VPC CNI | 잠정 선택 | AWS VPC 연결과 EKS 공식 지원 범위, 현재 통신 제어 요구 고려 |
| Node 수·사양·AZ | 미정 | 미결정 | 서비스별 자원량·복제본·장애 시 잔여 용량으로 산정 |
| Pod 복제본·자원량 | 미정 | 미결정 | 서비스 개수와 Pod 개수는 다르며 측정 근거 필요 |
| Service·외부 진입 | 내부 Service·외부 Routing 구체화 필요 | 미결정 | 경로별 소유권, TLS, SSE와 기존 서버 연결을 함께 검토 |
| DB·Cache·AI DB | V2 선택을 비교 기준으로 사용 | 미결정 | Kubernetes 전환이 DB·Cache 이전을 의미하지는 않음 |
| CI/CD·관측·예산 | V3 요구에 맞춰 재설계 | 미결정 | V2 도구·예산을 자동 승계하지 않음 |

`잠정 선택`은 지금까지 논의한 권장안을 설계 초안에 반영한 상태다. 실제 인프라 생성·구현 완료 또는 부하 시험 통과를 의미하지 않는다.

### 1.2 현재까지의 핵심 원칙

- Kubernetes 사용은 이번 설계의 전제다. ECS가 MSA를 지원하지 못한다는 이유로 설명하지 않는다.
- 도메인·서비스·Deployment·Pod·Worker Node의 개수를 구분한다.
- 거래·재고·크레딧의 정합성을 Pod 자동 복구로 해결한다고 가정하지 않는다.
- 컨트롤 플레인의 HA와 애플리케이션·DB의 HA를 구분한다.
- 기존 코드에 없는 서비스 간 API·이벤트·보상 흐름은 구현된 사실이 아니라 설계 과제로 기록한다.
- 노드 수·처리량·복구시간은 가정·목표·실측값을 구분해 관리한다.

---

## 2. 성장 시나리오와 설계 가정

### 2.1 MSA 운영이 필요한 성장 상황

V3는 다음 상황이 발생했다고 가정한다. 현재 실제 장애나 측정 결과로 확인된 사실은 아니다.

- 상품 조회·검색은 요청량이 증가하고, 거래 API는 데이터 정합성과 짧은 실패 복구가 중요해진다.
- AI 추천과 알림은 긴 SSE 연결을 유지하며 일반 조회 API와 다른 자원·종료 특성을 가진다.
- 기능별 변경 빈도가 달라져 전체 Backend를 함께 배포하는 방식의 영향 범위가 커진다.
- 일부 서비스의 지연·배포·확장이 다른 서비스에 주는 영향을 줄여야 한다.
- 여러 서비스의 배치·복제본·배포·네트워크 정책을 일관되게 운영할 필요가 생긴다.

이 가정하에서 Main Backend를 5개 서비스로 나누고 Kubernetes로 운영한다. 실제 운영상 MSA 도입 타당성을 검증할 때에는 트래픽·배포 이력·장애 이력으로 가정을 보완해야 한다.

### 2.2 V2 부하 가정의 사용 범위

| V2 입력값 | V3에서의 취급 |
|---|---|
| 일상 Peak 30 RPS | 비교를 위한 기존 기준. V3 목표 부하로 재확정 필요 |
| Stress 300 RPS | 기존 시험 입력. 서비스별 API 비율로 분해 필요 |
| Burst 600 RPS | 기존 과부하 시험 입력. V3 처리 보장값으로 사용하지 않음 |
| 월 예산 30만 원·약 3주 운영 | V2 조건. V3 기간·예산은 별도 결정 |
| Task당 안전 처리량 60 RPS | V2의 시험 가정. 분리 서비스의 처리량 계산에 재사용하지 않음 |

### 2.3 추가로 정할 Workload

- 서비스·API별 요청 비율, 평시·Peak·Burst 부하
- 추천·알림의 동시 SSE 연결 수와 평균 유지시간
- AI 첫 Event 지연·전체 처리시간과 외부 API 제한
- 데이터 규모·상품 수·조회 분포·DB Query 특성
- 배치·조회수 집계·프로파일링 실행 주기와 처리량
- 목표 p95·p99·오류율·가용성·복구시간
- 단일 노드·AZ 장애 시 유지할 기능과 부하 수준

### 2.4 수치 분류 원칙

| 구분 | 의미 |
|---|---|
| Workload 가정 | 설계와 시험에 넣는 입력값 |
| 초기 통과 기준 | 구현 후 성공·실패를 판단할 목표 |
| 구현 후 실측값 | 실제 환경에서 반복 측정한 결과 |

---

## 3. V2 구조와 MSA 성장 시 발생하는 문제

### 3.1 V2 문서상의 구조

```text
Frontend: S3 + CloudFront + ACM

Client → ALB → ECS on EC2 / Multi-AZ
                    ├─ Main Backend
                    └─ Payment Server（기존 별도 애플리케이션）

Data: RDS MySQL Multi-AZ
Cache: 전용 EC2 Redis / Single-AZ
AI Data: 전용 EC2 PostgreSQL + pgvector / Single-AZ
AI Model: 외부 API 가정
CI/CD: GitHub Actions + OIDC + ECR + 승인형 ECS Rolling
```

위 내용은 첨부 V2 설계와 기존 Backend 코드의 비교 기준이다. 실제 배포 상태를 새로 조사한 결과는 아니다. Payment의 구체적인 네트워크·실행 위치는 V3 전환 범위에서 다시 확인한다.

### 3.2 문제 정의

| 기존 상태·성장 가정 | 발생할 수 있는 문제 | V3에서 필요한 상태 |
|---|---|---|
| Main Backend 안에 12개 도메인 | 상품·추천 부하 때문에 관련 없는 기능까지 함께 확장 | 관심사별 독립 실행·확장 |
| Main Backend 전체 배포 | 작은 기능 변경도 다른 기능의 배포·검증에 영향 | 서비스별 배포와 호환성 관리 |
| Process 내부 Method·Event 호출 | 서비스 분리 후 네트워크 지연·부분 실패가 추가 | 명시적인 API·Event·실패 처리 계약 |
| 공유 DB Transaction·Repository | 서비스를 나눠도 데이터 변경·배포는 계속 결합 | 데이터 소유권과 정합성 경계 |
| Process 내부 SSE 연결 상태 | Event 생성 Pod와 연결 Pod가 달라질 수 있음 | 다중 Pod 전달·재연결·재전송 설계 |
| 각 복제본에서 실행되는 Scheduler | 중복 작업·경합 가능 | 작업 선점·멱등성 또는 실행 단위 분리 |
| 서비스 수 증가 | 배포·주소·자원·권한 설정의 불일치 가능 | 선언적인 설정과 공통 운영 기준 |

ECS도 서비스별 배포·복구·확장을 지원한다. 위 문제는 ECS 자체의 한계와 동일하지 않다. V3에서는 Kubernetes 사용이 정해져 있으며, 그 위에서 독립 서비스 운영을 구현하는 것이 과제다.

---

## 4. V3 설계 목표와 판단 기준

### 4.1 설계 목표

1. 5개 Main Backend 서비스와 기존 Payment의 책임·호출·데이터 소유권을 정의한다.
2. 서비스별 배포·복제본·자원·확장 정책을 분리한다.
3. 노드·AZ·배포 중 중단의 영향 범위와 복구 경로를 정의한다.
4. 긴 SSE 연결과 배치 작업을 다중 Pod 환경에서 안전하게 처리한다.
5. 거래·재고·크레딧의 부분 실패·중복 요청을 처리한다.
6. 네트워크·권한·Secret·관측을 반복 가능한 구성으로 관리한다.
7. 비용·운영 범위와 감수하는 제한을 설명한다.

### 4.2 판단 순서

```text
성장 시 문제 또는 설계 요구
→ 가장 중요한 판단 기준
→ 대안
→ 선잘알 조건에 따른 선택
→ 설정과 검증 방법
→ 트레이드오프
```

| 기준 | 판단 질문 |
|---|---|
| 정합성 | 중복·부분 실패에서도 거래·재고·크레딧 규칙이 유지되는가 |
| 성능·확장성 | API와 SSE 특성에 맞춰 독립 확장할 수 있는가 |
| 가용성·복구 | 어떤 장애까지 어느 부하로 동작하는가 |
| 보안성 | 외부 노출·내부 통신·AWS 권한·Secret을 제한하는가 |
| 운영성 | 배포·복구·업그레이드를 재현하고 관측할 수 있는가 |
| 비용 | 정상·최대 확장·장애 대응 비용을 감당할 수 있는가 |

---

## 5. Application과 MSA 서비스 경계

### 5.1 현재 분리안

| 서비스 | 포함하는 기존 도메인 | 책임 |
|---|---|---|
| `member-service` | `auth`, `user`, `friend`, `preference` | 인증·회원·친구·사용자 입력 취향 |
| `catalog-service` | `product` | 상품 조회·검색·카테고리·재고·조회수 |
| `gifting-service` | `gift`, `order`, `credit`, `review` | 선물·주문·결제 진행 상태·크레딧·리뷰 |
| `recommendation-service` | `recommendation` | 추천 대화·SSE·수신자 프로파일링 |
| `notification-service` | `notification`, `bugreport` | 알림·읽음·알림 SSE·운영 신고 접수 |

### 5.2 묶는 이유와 트레이드오프

- 회원·관계·입력 취향은 사용자 설정과 관계라는 관심사로 묶는다. AI가 생성하는 Profile은 Recommendation 책임으로 구분한다.
- 선물·주문·크레딧은 기존 코드의 강한 Transaction 결합을 고려해 함께 둔다. Review도 받은 선물에 종속되는 기능으로 묶는다.
- Catalog는 조회·검색의 독립 확장 대상이다. 재고를 소유하므로 Gifting과의 정합성 계약이 추가로 필요하다.
- Recommendation은 외부 AI·SSE 특성과 장애 영향을 분리한다.
- Bugreport는 작은 기능을 별도 서비스로 만들지 않기 위해 Notification에 함께 둔다. 알림과 동일한 업무는 아니므로, 신고 기능이 성장하면 경계를 재검토한다.

### 5.3 Payment와의 경계

| 구분 | 책임 |
|---|---|
| `gifting-service`의 `order` | 주문과 결제 진행 상태, 선물 생성·크레딧·취소 흐름 |
| 기존 `payment-server` | 결제 승인·조회·취소 실행 |

```text
Main Backend → 5개 서비스로 분리
gifting-service → 기존 payment-server 호출

Payment도 같은 클러스터로 전환할 경우:
Backend 애플리케이션 배포 단위 = 5 + 1 = 6
```

이는 실행 단위의 수다. 독립적인 Business Domain이 반드시 6개라는 의미는 아니다. 기존 서버를 별도 유지할지 같은 클러스터에 배포할지는 미결정이다.

### 5.4 추가 결정 항목

- 서비스별 공개·내부 API 목록과 Version 호환성
- 인증·친구·취향·크레딧 지급의 서비스 간 계약
- 서비스별 데이터 소유권·DB 접근 권한
- Review·취향 변경에 따른 Profile 갱신 흐름
- Frontend·외부 AI·Vector DB·Cache의 전환 포함 여부
- 서비스별 Build Module·Image·배포 Artifact 구조

---

## 6. Kubernetes 운영 방식

### 6.1 잠정 결론: EKS

| 대안 | 얻는 것 | 팀의 책임·트레이드오프 |
|---|---|---|
| kubeadm 직접 구축 | 컨트롤 플레인 세부 제어·직접 구축 경험 | HA·etcd·인증서·백업·장애 복구·서버 운영 |
| **Amazon EKS** | AWS가 컨트롤 플레인 HA·상태 관리·장애 복구 수행 | 관리 요금, AWS 연계, Worker·App·권한·버전 계획은 팀 책임 |

EKS를 잠정 선택한 이유는 MSA 배포·확장·통신·장애 대응을 검증 대상으로 삼고, 클러스터 컨트롤 플레인의 직접 운영 범위는 줄이기 위해서다. 단순히 서비스가 6개이기 때문이 아니다.

### 6.2 역할 구분

- Control Plane: API Server·Scheduler·Controller Manager·etcd로 클러스터 상태를 관리한다.
- Worker Node: 실제 Application Pod와 노드 단위 Agent를 실행한다.
- EKS가 컨트롤 플레인을 관리해도 App·DB 장애, 잘못된 배포, 자원 부족은 별도 대응이 필요하다.
- EKS Auto Mode는 추가 관리 범위를 제공하는 별도 선택이다. 현재 초안은 EKS + EC2 Managed Node Group 기준이며 혼용하지 않는다.

### 6.3 추가 결정 항목

- AWS 계정·Region·환경별 클러스터 수
- Kubernetes Version과 지원 기간
- API Endpoint의 Public·Private 접근 방식과 운영자·CI 접근 경로
- Namespace 분리, 환경별 격리 수준
- 애드온 Version 호환성과 업그레이드 순서

---

## 7. Worker Node와 Managed Node Group

### 7.1 잠정 결론: EC2 Managed Node Group

Managed Node Group은 EKS에서 Worker EC2의 생성·클러스터 등록·교체·업데이트 절차를 지원하는 기능이다. 내부적으로 EC2 Auto Scaling Group을 사용한다.

Node Group의 `min / desired / max`를 설정하는 것만으로 부하 기반 Node Auto Scaling이 완성되지는 않는다. 자동 확장 도구와 정책을 별도로 결정해야 한다. AWS가 패치 AMI를 제공해도 적용 계획과 실행은 팀 책임이다.

### 7.2 Node 개수 산정 원칙

```text
서비스별 최소·최대 복제본과 Pod 자원량
+ 시스템·관측 Pod 자원량
+ Rolling·Node 교체에 필요한 여유
+ 허용할 Node·AZ 장애의 잔여 Capacity
→ Node 사양과 개수 산정
→ 부하·장애 시험으로 검증
```

CPU·Memory뿐 아니라 Pod 수·IP·Disk·볼륨 연결 한도와 배치 제약도 함께 확인한다. 서비스마다 Node 1대를 할당하는 방식으로 계산하지 않는다.

### 7.3 미결정 설정

| 항목 | 결정할 내용 |
|---|---|
| Instance | vCPU·Memory·Network·지속 부하·Credit 특성 |
| Architecture | x86_64·ARM64와 Image·Library 호환성 |
| OS·AMI | EKS 지원 OS, Patch·교체 방식 |
| Node 수 | 최소·희망·최대, 장애 시 필요한 잔여 용량 |
| AZ | 2개·3개 등 후보, AZ별 용량·장애 정책 |
| Node Group | 공용 App Pool로 시작할지 System·App 또는 특수 작업 분리 여부 |
| 구매 방식 | 기본 On-Demand와 중단 허용 작업의 Spot 여부 |
| Storage | Root Volume 크기·유형·암호화·Image와 Log 여유 |
| Node 복구 | Auto Repair 활성화·감지 범위·교체 절차 |

이전 논의의 `3개 AZ·Worker 3대`는 검토 후보이며 확정값이 아니다. AZ 수를 정해도 Node Group이 항상 AZ별 한 대를 보장한다고 가정하지 않고 실제 배치·복구를 확인한다.

---

## 8. Pod와 Workload

### 8.1 개수 구분

| 개념 | 의미 |
|---|---|
| Business Domain | 기능과 규칙의 경계 |
| 애플리케이션 서비스 | 독립 실행·배포할 애플리케이션 |
| Deployment | Stateless Pod의 복제본·배포 상태를 관리하는 Resource |
| Kubernetes Service | Pod 집합에 안정적인 접근 경로를 제공하는 Resource |
| Pod | 하나 이상의 Container가 함께 실행되는 단위 |
| Worker Node | 여러 Pod를 실행하는 서버 |

6개 애플리케이션을 각 2개 복제본으로 실행하면 App Pod는 12개다. 이는 계산 예시이며 초기 복제본 결정이 아니다. 시스템·Controller·관측 Pod, 배포 중 추가 Pod는 별도다.

### 8.2 Workload 선택 과제

| 대상 | 검토할 실행 방식 |
|---|---|
| Stateless API·SSE | 서비스별 Deployment |
| 주기적 독립 Batch | CronJob 또는 기존 Scheduler 유지 |
| DB Migration | 배포 단계의 일회성 Job |
| Node별 Agent | DaemonSet |
| 클러스터 내부 Stateful Component | 필요할 경우 StatefulSet·PVC·복구 절차 |

모든 Component를 클러스터로 이전하거나 모든 API 서비스가 하나의 Deployment만 가져야 한다고 가정하지 않는다.

### 8.3 서비스별 실행 설정표

- Image Repository·Digest·Port·ServiceAccount
- 최소 복제본·정상 복제본·최대 복제본
- CPU·Memory requests/limits와 JVM Heap·Native Memory
- 임시 파일·Ephemeral Storage·Log 사용량
- Startup·Readiness·Liveness Probe
- Graceful Shutdown·종료 유예시간·SSE 연결 정리
- Rolling의 추가 Pod·동시 중단 허용 수
- Node·AZ 배치 제약과 PDB

외부 DB·AI 장애를 Liveness 실패로 연결해 모든 Pod가 반복 재시작하지 않도록 Probe 책임을 구분한다.

---

## 9. VPC와 CNI

### 9.1 잠정 결론: Amazon VPC CNI

VPC CNI는 Pod 네트워크와 IP 할당을 관리하는 Software다. ENI는 AWS 네트워크 인터페이스 Resource이므로 둘은 같은 개념이 아니다.

| 비교 | ECS `awsvpc` | EKS EC2의 일반적인 VPC CNI 구성 |
|---|---|---|
| 실행 단위 | Task | Pod |
| Network | Task마다 전용 ENI·IP | Node ENI의 IP를 여러 Pod에 할당 가능 |
| 주의점 | Task·ENI 한도 | Pod 수·Node IP 한도·Subnet 용량 |

`Pod 1개 = ENI 1개`로 산정하지 않는다. Pod별 Security Group 등 추가 모드는 별도로 검토한다.

### 9.2 대안과 선택 근거

| 대안 | 특징 | 현재 판단 |
|---|---|---|
| **Amazon VPC CNI** | VPC 사설 IP, EKS EC2 공식 지원, NetworkPolicy 지원 조건 제공 | 잠정 선택 |
| Calico | 네트워크·접근 제어와 다양한 구성 방식 | 특정 정책 요구·운영 근거가 생기면 재검토 |
| Cilium | eBPF 기반 네트워크·정책·Hubble 관측 | 고급 관측·정책이 핵심 요구가 되면 재검토 |
| Flannel | 기본 Pod 네트워크 구성 중심 | 운영 보안 요구·추가 구성까지 비교 필요 |
| Antrea | Open vSwitch 기반 네트워크·보안 | 현재 선택을 정당화할 고유 요구 없음 |

- 기존 AWS VPC의 DB·Payment·AI 연결을 설계하기에 자연스럽다.
- EKS EC2에서 AWS 공식 지원 범위를 활용한다.
- 현재 요구하는 Pod 간 통신 제한은 지원 조건을 맞춘 NetworkPolicy로 검토할 수 있다.
- EKS 선택은 Control Plane 관리 결정이고, CNI 선택은 Pod Network 결정이다. 서로 다른 판단이다.
- 다른 CNI도 AWS 리소스와 통신할 수 있다. VPC 연결을 VPC CNI만의 독점 기능으로 설명하지 않는다.

### 9.3 비용과 트레이드오프

- VPC CNI 자체의 별도 사용 요금과 Pod 사설 IP의 주소당 요금은 없다.
- Node 자원, NAT, Load Balancer와 데이터 전송은 별도로 과금될 수 있다.
- Pod 확장과 IP 사전 확보가 Subnet 주소를 소비한다.
- Prefix Delegation은 Pod 밀도를 높이는 선택이며 Subnet 전체 주소 부족을 해결하지는 않는다.

### 9.4 추가 결정 항목

- VPC·Subnet·Kubernetes Service CIDR와 기존 네트워크 중복
- IPv4·IPv6, AZ별 Public·Private Subnet 구성
- 최대 Pod·Rolling·Node 교체·CNI 여유 IP를 포함한 주소 계산
- Prefix Delegation·Warm Pool·Node별 최대 Pod 수
- CNI Version·EKS Add-on 관리 방식·호환성
- NetworkPolicy 기능 활성화와 실제 허용·차단 시험
- NAT Gateway·VPC Endpoint·외부 AI 접근·ECR Image Pull 경로

---

## 10. Service와 외부 트래픽 진입

### 10.1 결정할 구조

| 영역 | 결정할 내용 |
|---|---|
| 내부 접근 | 서비스별 ClusterIP·Port·DNS·Selector |
| 외부 진입 | ALB·NLB, Ingress·Gateway API와 구현 Controller |
| AWS 연동 | AWS Load Balancer Controller 등 설치·권한·Version |
| Target | IP·Instance 모드, Health Check·등록 해제 |
| DNS·TLS | 도메인·인증서·TLS 종료·갱신·내부 TLS 범위 |
| Routing | Host·Path·우선순위·서비스별 Target Group |
| SSE | Idle Timeout·Heartbeat·재접속·종료 시 유예 |
| 보호 | 요청 크기·Rate Limit·필요 시 WAF |

EKS + AWS Load Balancer Controller + ALB는 검토 후보이며 아직 최종 선택이 아니다. API Gateway·추가 Proxy 도입은 인증·Routing·Rate Limit 요구를 확인한 뒤 결정한다.

### 10.2 기존 API 경로 주의점

- `/auth/signup`·약관은 기존 `user` 패키지 기능이지만 V3에서는 Member로 함께 묶인다.
- `/gifts/{giftId}/review`는 Review 기능이며 Gifting에 포함한다.
- 공개 `/payments/**`와 내부 Payment Server API는 공개 범위·도착 서비스를 구별한다.
- AI Profile Callback은 공개 사용자 API와 별도 인증·접근 정책을 정한다.
- 기존 URL 유지·변경·호환 기간은 API 목록을 기준으로 결정한다.

---

## 11. 서비스 간 통신과 보안

### 11.1 통신 계약

- 호출 방향·API·Port·응답·오류·Timeout
- Retry 대상·횟수·Backoff·최대 요청 시간
- 멱등성 Key·중복·응답 유실 처리
- 동기 응답이 필요한 처리와 Event로 전달할 처리
- 장애 시 핵심 기능 유지·Fallback·제한 정책
- Contract Test와 구·신 Version 호환성

### 11.2 통신·인증 경계

- JWT 발급·검증·Key 배포·변경·사용자 상태 확인
- 외부 요청과 내부 서비스 요청의 신뢰 범위
- Payment·AI Callback의 서비스 인증·Secret 교체
- NetworkPolicy 기본 정책과 DNS·DB·외부 API 예외
- Security Group·NetworkPolicy·애플리케이션 인증의 역할 분담

### 11.3 Service Mesh·Sidecar

Service Mesh는 현재 채택하지 않은 검토 항목이다. mTLS·서비스 Identity·통신 정책·관측 요구와 기존 대안의 차이를 확인한 뒤 도입 여부를 판단한다.

Sidecar는 같은 Pod에서 함께 실행하는 보조 Container 패턴이다. 보안 기능을 가진 특정 Pod의 고유 명칭이 아니다. VPC CNI를 사용한다고 보안 Sidecar가 반드시 필요한 것은 아니다.

---

## 12. 배치·고가용성과 Auto Scaling

### 12.1 장애 범위 결정

- Container·Pod·Node·AZ 중 어떤 장애를 허용할 것인가
- 단일 Node 또는 AZ 장애 시 유지할 서비스·부하 수준
- 평시 여유 용량과 장애 후 추가 Node 확보에 허용할 시간
- DB·Cache·AI 장애가 있을 때의 축소 운영

### 12.2 배치·중단 정책

- Topology Spread·Pod Anti-Affinity로 Node·AZ 분산
- Node Affinity·Taint/Toleration이 필요한 작업 구분
- 자발적 중단을 제한하는 PDB
- Rolling·Drain·Node 교체의 추가 용량과 동시 중단 수

PDB는 갑작스러운 Node·AZ 장애를 방지하거나 서비스 가용성을 보장하지 않는다. EKS Control Plane HA도 App Pod·Node·DB의 HA를 대신하지 않는다.

### 12.3 Pod와 Node 확장 구분

```text
서비스별 Metric 증가
→ HPA가 Pod 복제본 조정
→ 기존 Node에 배치할 자원이 부족
→ 선택한 Node Autoscaler가 Compute 확장
→ Node 등록·Pod 실행·Readiness·Target Health 통과
→ 신규 요청 수신
```

| 대상 | 미결정 항목 |
|---|---|
| HPA | CPU·Memory·RPS·SSE 연결·지연·대기량 중 지표, min/max, 안정화 시간 |
| Metric | Metrics Server·Custom Metric 수집·Adapter |
| Node | Cluster Autoscaler·Karpenter 등 운영 모델과 선택 근거 |
| Scale-in | 긴 연결·진행 중 거래·유휴 노드 정리·재확장 진동 |
| 용량 제한 | EC2 Quota·Subnet IP·DB Connection·외부 API 한도·예산 |

Managed Node Group 기반 확장과 Karpenter 기반 Node 관리는 구체적인 역할을 구분한다. 두 도구가 같은 용량을 중복 관리하도록 설계하지 않는다.

---

## 13. DB·Cache·Storage와 데이터 정합성

### 13.1 V2 선택과 V3 검토 범위

| Component | V2 문서상 선택 | V3에서 결정할 내용 |
|---|---|---|
| 원본 DB | RDS MySQL Multi-AZ | 유지 여부, 서비스별 소유권·계정·Schema |
| Cache | EC2 Redis Single-AZ | 유지·변경 여부, 장애 정책·Key 소유권 |
| AI DB | EC2 PostgreSQL + pgvector Single-AZ | 유지·변경 여부, 접근·복구 경로 |
| 사용자 첨부파일 | 구체 구현 재확인 필요 | Object Storage·권한·수명 주기 |
| 내부 영속 Storage | 필요 여부 미정 | EBS/EFS·CSI·PVC·AZ 제약·Backup |

Stateful Component를 Kubernetes에 넣는 것 자체를 목표로 삼지 않는다. V2의 원본·재생성 Data 구분과 장애 허용 정책을 검토 기준으로 사용한다.

### 13.2 MSA 데이터 경계

- 서비스별 테이블·Schema 소유권과 읽기·쓰기 권한
- 같은 RDS Instance를 공유할지 별도 DB로 나눌지
- 타 서비스 Repository·Entity·테이블 직접 접근 제거 범위
- Member Profile 조회 등에 필요한 집계·데이터 복제 계약
- 서비스별 최대 Pod 수 × Connection Pool 합계와 DB 한도
- Transaction Timeout·Lock·Retry·Migration 호환성

### 13.3 거래·재고 핵심 과제

기존 결제 완료 코드는 주문 완료·재고 차감·크레딧 차감·선물 생성·원장 기록을 같은 Transaction에서 처리한다. Catalog와 Gifting을 분리하면 이 경계를 그대로 유지할 수 없다.

```text
미결정: 재고 예약·확정·해제 또는 다른 정합성 방식
미결정: 결제 승인·거래 확정 순서
미결정: Timeout·응답 유실·부분 성공의 상태 조회와 보상
미결정: 크레딧 지급·차감 요청의 멱등성
```

특정 Saga·Broker·Outbox를 이미 선택했다고 기록하지 않는다. 실패 시나리오와 필요한 보장을 먼저 정의한 후 대안을 비교한다.

---

## 14. AI·SSE·이벤트와 비동기 작업

### 14.1 AI 경계

- Recommendation Service와 외부 AI API·AI Runtime의 역할 구분
- 외부 AI·Vector DB를 클러스터로 옮길지 여부
- 사용자 입력 취향·Review·상품 Data의 전달·갱신 계약
- Profile Callback 인증·Version·중복·역순 처리
- AI Timeout·Quota·추천 Fallback과 핵심 거래 격리

V2의 외부 AI API·Queue 미도입은 비교 기준이다. MSA 전환 후에도 자동으로 유효하다고 가정하지 않는다. GPU·Model Serving을 포함할지도 명시적으로 결정한다.

### 14.2 다중 Pod SSE

- Client가 연결된 Pod와 Event를 생성·수신한 Pod가 다른 경우의 전달 경로
- 연결 상태의 위치·재연결·Event Cursor·재전송·중복 허용
- 연결 수·Memory·Thread·File Descriptor·외부 연결 한도
- 배포·Scale-in의 Graceful 종료와 Client 복구
- ALB Timeout·Heartbeat·연결 유휴시간

기존 구현의 Node별 연결 관리·DB 전달 구조 등 실제 동작을 재확인하고 확장한다. 메모리에 연결이 있다는 이유만으로 Redis Pub/Sub가 필수라고 단정하지 않는다.

### 14.3 Event·Scheduler·Batch

- Process 내부 Event를 서비스 간에 전달하는 방식
- 알림 생성·전달·ACK·중복 방지·실패 복구
- 조회수 집계·만료·결제 정합성·검색 동기화·Profile 작업의 실행 주체
- 앱 내부 Scheduler·전용 Worker·CronJob의 대안 비교
- 다중 복제본의 선점·Lease·동시 실행·재시작 시 재처리
- 필요한 작업 내구성·Queue·DLQ·운영 재처리 도입 여부

---

## 15. 설정·Secret과 접근 권한

| 영역 | 결정할 내용 |
|---|---|
| 일반 설정 | ConfigMap·환경별 값·변경 반영·재배포 |
| Secret | Secrets Manager·Parameter Store·Kubernetes Secret 등 저장·주입·회전 |
| AWS 권한 | 서비스별 ServiceAccount와 Pod Identity·IRSA 등 연동 |
| 운영 접근 | IAM·EKS Access·RBAC·비상 접근·감사 |
| CI/CD | OIDC 신뢰 조건·Role 분리·배포 권한 |
| Container | Non-root·Privilege·Capability·Filesystem·이미지 검사 |
| Namespace | 환경·팀·서비스 격리, ResourceQuota·LimitRange 필요 여부 |
| 정책 강제 | Admission·Pod Security·정책 엔진 필요 범위 |

Node Role 하나에 모든 서비스의 AWS 권한을 모으지 않는다. Kubernetes Secret의 Base64 인코딩을 암호화라고 설명하지 않는다. 로그·이미지·Manifest에 인증정보를 남기지 않는다.

---

## 16. CI/CD와 인프라 관리

### 16.1 V2에서 변경할 지점

| 영역 | V2 문서 | V3 결정 과제 |
|---|---|---|
| CI | GitHub Actions | 유지 여부, 서비스별 변경 감지·Test·Build |
| AWS 인증 | OIDC | 유지 여부, EKS·ECR 접근 Role |
| Registry | ECR Private | 서비스별 Repository·Digest·Scan·보관 |
| 배포 | ECS Task Definition | Manifest·Helm·Kustomize 등 Artifact |
| CD 실행 | 승인 후 ECS Update | 직접 배포·GitOps·승인 경로 |
| 실패 처리 | ECS Circuit Breaker | 배포 실패 판정·제한시간·Rollback 절차 |
| Migration | One-off Task | 일회성 Job·중복 방지·실패·호환성 |
| IaC | 기존 구성 재확인 | Terraform 등 도구·State·권한·환경 분리 |

ECS Circuit Breaker가 Kubernetes로 자동 이전된다고 가정하지 않는다. Deployment 상태 감시와 자동·수동 Rollback의 책임을 명시한다.

### 16.2 검토할 배포 흐름

```text
변경 서비스 식별
→ 단위·계약·통합 Test
→ Image 1회 Build·Scan·ECR Push·Digest 기록
→ 환경 승인
→ 하위 호환 Migration
→ 선택한 배포 방식으로 새 Version 반영
→ Probe·Target Health·오류율·거래·SSE Smoke Test
→ 성공 확정 또는 Rollback·원인 기록
```

- 구·신 Version 공존을 고려한 Expand–Migrate–Contract
- 서비스별 독립 배포와 공통 Library 변경 영향
- Frontend의 V2 S3·CloudFront 경로 유지 여부
- 이전 Image뿐 아니라 설정·Schema·Event 계약까지 포함한 복구 가능 범위

---

## 17. 관측·장애 복구와 업그레이드

### 17.1 관측 대상

| 대상 | 확인할 내용 |
|---|---|
| 외부 요청 | RPS·p95/p99·4xx/5xx·Target 상태·SSE 연결 |
| App | API별 오류·외부 호출·DB Pool·JVM·거래 상태 |
| Pod | Ready·Restart·OOMKilled·Pending·CPU·Memory |
| Node | Allocatable·자원 압박·Disk·Network·장애·확장 |
| Network | IP 여유·CNI 오류·DNS·정책 차단·연결 실패 |
| Data | DB 지연·Lock·Connection·Cache 실패·Backup |
| Batch·Event | 실행 지연·중복·재시도·실패 보관·미처리량 |
| 배포 | Commit·Digest·승인·Revision·성공·Rollback |

CloudWatch 중심 유지와 Prometheus·Grafana·OpenTelemetry 도입은 요구·비용·운영 범위로 비교한다. Service Mesh나 모니터링 Sidecar를 관측의 필수 조건으로 가정하지 않는다.

### 17.2 복구·운영 과제

- 서비스별 경보 기준·담당·대응 Runbook
- 요청 ID·Trace ID와 서비스 간 로그 연결
- Log 보관·개인정보 제거·수집 비용
- RPO·RTO·Backup 복원 시험·Region 장애 범위
- EKS·Node·CNI·CoreDNS 등 업그레이드 순서·호환성
- Node Drain·PDB·여유 용량과 업데이트 실패 대응
- IaC·설정·Secret·데이터로 클러스터를 재구성하는 절차

EKS가 etcd를 운영한다는 사실이 애플리케이션 DB·파일·설정의 전체 복구를 대신하지 않는다.

---

## 18. V3 인프라 아키텍처

### 18.1 현재 논리 구조

```text
Client
  → 외부 진입 계층 [방식 미정]
     → Kubernetes Service / API Routing
        ├─ member-service
        ├─ catalog-service
        ├─ gifting-service → payment-server [배치 위치 미정]
        ├─ recommendation-service → AI API·Vector DB [위치 미정]
        └─ notification-service

EKS Control Plane [잠정 선택]
  → EC2 Managed Node Group [잠정 선택, Node·AZ·사양 미정]
     → 서비스별 Pod 복제본 [개수·자원 미정]
     → Amazon VPC CNI [잠정 선택]

Data: 원본 DB·Cache·Object Storage [소유권·배치·접근 미정]
Delivery: CI/CD·IaC [도구·권한·승인·복구 미정]
Operations: Log·Metric·Trace·Alarm [도구·기준 미정]
```

### 18.2 최종 도식에 포함할 항목

- AWS 계정·Region·AZ·VPC·Public/Private Subnet 경계
- 사용자 트래픽과 Kubernetes API 접근 경로 구분
- ALB·TLS·DNS와 내부 Service 경로
- Node Group·Node·Pod 분산과 Replica 수
- Payment·AI·DB·Redis·Storage의 실제 배치
- Internet·NAT·Endpoint·Image Pull 경로
- IAM·Security Group·NetworkPolicy 경계
- CI/CD·관측·Backup·장애 복구 흐름

---

## 19. 전환·검증 계획

### 19.1 전환 결정 과제

- 서비스별 점진 전환 또는 일괄 전환
- 기존 ECS와 Kubernetes 병행 운영 기간·연결
- 테이블 변경·데이터 이관·단일 쓰기 주체 유지
- API Routing·DNS·트래픽 전환 순서
- 성공 조건·중단 조건·원복 범위
- SSE 연결·진행 중 주문·Batch를 포함한 전환 시점 처리

### 19.2 시험 항목

| 구분 | 검증할 내용 |
|---|---|
| 기능·계약 | 기존 API 동등성·서비스 간 오류·Version 호환 |
| 성능 | API 비율·데이터 규모·SSE 연결을 반영한 평시·Stress·Burst |
| 확장 | HPA·Node 확장 시간·Pending·IP·DB 한도 |
| Pod·Node 장애 | 요청 실패 범위·재배치·복구시간·정합성 |
| AZ 장애 | 남은 Capacity·종속 서비스·축소 운영 |
| 배포 | 구·신 Version 공존·실패 Rollback·SSE 재연결 |
| 거래 | 중복·Timeout·부분 성공·재고·크레딧·보상 |
| Network | DNS·허용/차단 정책·외부 접근·Subnet 여유 |
| Data 장애 | DB Failover·Cache·AI 장애 격리·Backup 복원 |
| 운영 | Secret 교체·Node 업데이트·클러스터 재구성 |

통과 기준은 구현 전에 수치로 정한다. 구현 후 결과는 별도 측정 문서에 기록하고 설계의 가정과 비교한다.

---

## 20. 비용과 트레이드오프

### 20.1 비용 산정 범위

- EKS 클러스터·지원 기간·환경별 클러스터 수
- Node EC2·Root EBS·최소·최대·배포 중 추가 Capacity
- ALB/NLB·NAT·Public IPv4·VPC Endpoint
- AZ 간·Internet 전송·Image Pull
- RDS·Redis·AI DB·Object Storage·Backup
- Log·Metric·Trace·관측 Agent·데이터 보관
- 기존 ECS와 신규 EKS 병행 비용

VPC CNI 사용료가 없다는 사실을 네트워크 비용이 없다는 의미로 사용하지 않는다. V3 예산은 미결정이며 V2의 월 30만 원을 충족한다고 주장하지 않는다. 가격은 구현 시점의 Region·사용량을 넣어 공식 계산기로 산정한다.

### 20.2 현재 예상 트레이드오프

| 선택 | 얻는 것 | 감수하는 것 |
|---|---|---|
| 5개 Main 서비스 | 기능별 배포·확장 경계 | 통신·데이터 정합성·계약 관리 |
| 거래 기능 묶음 | 강한 Transaction 결합 일부 유지 | 서비스 내부 책임·규모 증가 |
| Catalog 분리 | 조회·검색 독립 확장 | 재고와 거래의 부분 실패 처리 |
| EKS | Control Plane 관리 부담 감소 | 관리 요금·AWS 연계·Worker 책임 유지 |
| Managed Node Group | Node 수명 주기 관리 지원 | AMI 적용·용량·업데이트 계획 |
| VPC CNI | AWS 통합·지원 범위 | IP 용량·Node 한도·구성 검증 |
| 다중 Replica·AZ | 장애 범위 분산 가능 | 여유 Compute·전송비·시험 복잡도 |

---

## 21. 의사결정 현황과 다음 순서

### 21.1 현황

| ID | 주제 | 현재 상태 |
|---|---|---|
| D-01 | MSA + Kubernetes 전제 | 전제 반영 |
| D-02 | Main Backend 5개 서비스 | 현재 분리안 반영 |
| D-03 | Payment와 Gifting 구분 | 경계 반영, 배치 위치 미정 |
| D-04 | kubeadm vs EKS | EKS 잠정 선택·근거 작성 |
| D-05 | Worker 관리 | Managed Node Group 잠정 선택 |
| D-06 | CNI | VPC CNI 잠정 선택·근거 작성 |
| D-07 | Workload·SLO·예산·전환 범위 | 다음 결정 |
| D-08 | 데이터 소유권·거래 실패 계약 | 다음 결정 |
| D-09 | 서비스별 Pod 설정·Replica·Capacity | 미결정 |
| D-10 | AZ·Node 사양·개수·Subnet IP | 미결정 |
| D-11 | 외부 진입·내부 Service·보안 | 미결정 |
| D-12 | SSE·Event·Batch | 미결정 |
| D-13 | Auto Scaling·배포·관측·복구 | 미결정 |

### 21.2 다음 진행 순서

1. **범위·목표 확정:** Payment·AI·DB·Frontend 포함 범위, 부하·가용성·예산.
2. **서비스 계약:** API·데이터 소유권·호출·거래 부분 실패·SSE·Batch 요구.
3. **실행 단위 산정:** 서비스별 Pod 복제본·자원 가정, 시스템 Pod와 배포 여유.
4. **인프라 산정:** Node 사양·수·AZ와 Network·IP 용량을 함께 비교.
5. **통신·접근 설계:** 외부 진입·내부 Service·TLS·인증·NetworkPolicy·권한.
6. **운영 설계:** 확장·배포·Migration·관측·Backup·업그레이드.
7. **비용·전환 검증:** 예산 적합성·실행 계획·통과 기준 확정.
8. **구현·실측:** 검증 환경 시험 후 초기값과 설계 근거 갱신.

### 21.3 각 결정의 기록 형식

```text
해결할 문제
→ 요구사항·판단 기준
→ 대안 비교
→ 선택과 근거
→ 초기 설정·수치의 근거
→ 검증 시나리오·통과 기준
→ 트레이드오프·재검토 조건
```

---

## 22. 참고 자료

### 프로젝트 근거

- 사용자 첨부: GitHub Wiki V2 설계 4단계 문서. V2 구조·부하·예산·서술 형식의 기준.
- 기존 코드 조사: `KTB4-12th-BE/main-backend/src/main/java/com/gift/gift/domain`의 12개 최상위 도메인.
- 기존 코드 조사: `KTB4-12th-BE/settings.gradle`의 `main-backend`·`payment-server` 모듈.
- 기존 코드 조사: `domain/order/service/PaymentCompletionService.java`의 결제 완료 Transaction.
- 이 문서는 기존 조사와 대화의 설계 초안이며, 최신 원격 코드·현재 AWS 배포를 재감사한 문서가 아니다.

### 공식 문서

- [EKS Architecture](https://docs.aws.amazon.com/en_en/eks/latest/userguide/eks-architecture.html): Control Plane 구성·관리 범위.
- [EKS Managed Node Groups](https://docs.aws.amazon.com/eks/latest/userguide/managed-node-groups.html): Node 수명 주기·AMI 책임·제약.
- [kubeadm HA Topology](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/ha-topology/): 직접 구축 대안의 HA 구성.
- [Amazon VPC CNI](https://docs.aws.amazon.com/en_us/eks/latest/userguide/managing-vpc-cni.html): Pod IP·ENI 동작.
- [EKS Alternate CNI](https://docs.aws.amazon.com/eks/latest/userguide/alternate-cni-plugins.html): 대체 CNI·지원 범위.
- [EKS IP Optimization](https://docs.aws.amazon.com/eks/latest/best-practices/ip-opt.html): IP 용량·Prefix Delegation.
- [EKS Network Security](https://docs.aws.amazon.com/eks/latest/best-practices/network-security.html): NetworkPolicy·네트워크 보안.
- [EKS Load Balancing](https://docs.aws.amazon.com/eks/latest/best-practices/load-balancing.html): ALB·Controller 검토.
- [Kubernetes HPA](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/): Pod 자동 확장.
- [Kubernetes Disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/): PDB·중단의 범위.
- [EKS Pricing](https://aws.amazon.com/eks/pricing/), [VPC Pricing](https://aws.amazon.com/vpc/pricing/): 구현 시점 비용 산정.
