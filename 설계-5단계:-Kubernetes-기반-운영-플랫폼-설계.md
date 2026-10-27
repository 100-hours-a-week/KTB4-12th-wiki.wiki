# 선잘알 V3 Kubernetes 기반 MSA 설계

> 이 문서는 선잘알이 성장하여 MSA로 운영해야 하는 상황을 가정하고, 서비스의 배포·확장·복구를 Kubernetes에서 어떻게 관리할지 설명한다.  
> 현재까지 논의한 구조와 선택 이유를 먼저 정리하고, 노드 수와 Pod 자원량 등 아직 정하지 않은 값은 다음 의사결정으로 남긴다.

## 목차

- [1. 설계 결론](#1-설계-결론)
- [2. 성장 상황과 설계 목표](#2-성장-상황과-설계-목표)
- [3. 전체 아키텍처](#3-전체-아키텍처)
- [4. Backend 서비스 분리](#4-backend-서비스-분리)
- [5. Kubernetes 운영 방식](#5-kubernetes-운영-방식)
- [6. Worker Node와 Pod 구성](#6-worker-node와-pod-구성)
- [7. Pod 네트워크와 CNI](#7-pod-네트워크와-cni)
- [8. 사용자 요청과 서비스 간 통신](#8-사용자-요청과-서비스-간-통신)
- [9. 데이터와 긴 연결의 처리](#9-데이터와-긴-연결의-처리)
- [10. 배포와 장애 대응](#10-배포와-장애-대응)
- [11. 선택 이유와 수용할 한계](#11-선택-이유와-수용할-한계)
- [12. 다음 의사결정](#12-다음-의사결정)

---

## 1. 설계 결론

> **선잘알 V3는 Main Backend의 12개 도메인을 5개 서비스로 묶고, Kubernetes에서 독립적으로 배포·확장하는 구조를 설계한다.**  
> 기존 Payment Server는 별도로 구분한다. Kubernetes 운영은 EKS, Worker 관리는 Managed Node Group, Pod 네트워크는 Amazon VPC CNI를 현재 선택안으로 둔다.

### 현재 구성안

| 구분 | 현재 선택안 | 역할 |
|---|---|---|
| Backend 분리 | Main Backend → 5개 서비스 | 회원·상품·거래·추천·알림을 독립 실행 단위로 나눈다. |
| 결제 실행 | 기존 Payment Server | 거래 서비스의 요청을 받아 결제 승인·조회·취소를 처리한다. |
| 클러스터 관리 | Amazon EKS | Kubernetes Control Plane의 가용성과 복구를 AWS가 관리한다. |
| 서버 관리 | EC2 Managed Node Group | Pod를 실행할 EC2의 생성·등록·교체 절차를 지원한다. |
| Pod 네트워크 | Amazon VPC CNI | Pod에 VPC 사설 IP를 할당하고 네트워크를 연결한다. |
| Node·Pod 수 | 다음 단계에서 산정 | 부하·자원량·장애 시 필요한 여유를 기준으로 정한다. |

Kubernetes 사용과 MSA 운영은 이번 설계의 전제다. EKS·Managed Node Group·VPC CNI는 지금까지 비교한 내용을 반영한 **잠정 선택**이며, 구현이나 성능 검증이 완료되었다는 의미는 아니다.

### 이번 문서에서 구분하는 것

- Main Backend를 나눈 서비스는 5개다.
- Payment까지 같은 클러스터에 배포하면 Backend 애플리케이션은 6개다.
- 서비스마다 여러 Pod를 실행할 수 있으므로 **서비스 수와 Pod 수는 다르다.**
- 여러 서비스의 Pod를 같은 Worker Node에서 실행할 수 있으므로 **서비스 수와 서버 수도 다르다.**

---

## 2. 성장 상황과 설계 목표

### 2.1 MSA로 운영해야 하는 상황

V3에서는 상품 조회, 선물 거래, AI 추천이 성장하면서 서로 다른 운영 요구를 갖게 되었다고 가정한다.

| 서비스의 변화 | 필요한 운영 방식 |
|---|---|
| 상품 조회·검색 요청이 집중된다. | 상품 서비스만 확장할 수 있어야 한다. |
| AI 추천은 응답이 오래 걸리고 SSE 연결을 유지한다. | 일반 API와 다른 자원·종료 정책을 적용해야 한다. |
| 기능별 배포 빈도가 달라진다. | 한 서비스의 변경 때문에 전체 Backend를 배포하지 않아야 한다. |
| 일부 기능이 지연되거나 실패한다. | 영향이 거래 등 핵심 기능으로 전파되지 않도록 해야 한다. |
| 실행 서비스가 늘어난다. | 배포·복제본·네트워크·복구 방식을 일관되게 관리해야 한다. |

위 상황은 설계 가정이다. 현재 발생한 장애나 측정된 병목으로 표현하지 않는다.

### 2.2 기존 구조에서 달라져야 하는 부분

V2 문서는 ECS on EC2로 Task 복제·배포·확장을 관리한다. 다만 Main Backend 안의 기능은 같은 애플리케이션으로 실행된다.

| 기존 Main Backend | V3에서 필요한 상태 |
|---|---|
| 상품·추천 요청이 늘면 전체 애플리케이션을 확장한다. | 필요한 서비스의 복제본만 늘린다. |
| 기능을 수정해도 Main Backend 전체를 배포한다. | 변경한 서비스를 독립 배포한다. |
| Process 내부 Method와 Event로 연결한다. | 서비스 간 API·Event와 실패 처리 계약을 정의한다. |
| 같은 DB Transaction과 Repository를 사용한다. | 데이터 소유권과 서비스 간 정합성 처리 방식을 정한다. |

ECS도 MSA의 독립 배포와 확장을 지원한다. V3는 ECS가 이를 할 수 없어서가 아니라, **Kubernetes 사용이 정해진 조건에서 서비스별 운영 구조를 설계하는 단계**다.

### 2.3 판단 기준

1. 거래·재고·크레딧의 데이터 규칙을 유지한다.
2. 서비스를 독립적으로 배포하고 확장한다.
3. 장애 범위와 복구 방법을 설명할 수 있어야 한다.
4. 네트워크·권한·Secret의 접근 범위를 제한한다.
5. 필요한 보호 수준과 비용을 함께 비교한다.

V2의 30·300·600 RPS는 기존 시험 입력으로 참고한다. V3의 서비스별 부하·동시 SSE 연결·예산은 별도로 정하며, V2의 월 30만 원을 자동으로 승계하지 않는다.

---

## 3. 전체 아키텍처

### 현재 정리한 실행 구조

```text
Kubernetes / EKS [현재 선택안]
│
├─ Control Plane                     AWS가 관리
│
└─ Worker Node / Managed Node Group   Application Pod 실행
   ├─ member-service
   ├─ catalog-service
   ├─ gifting-service ──→ 기존 payment-server
   ├─ recommendation-service ──→ AI API
   └─ notification-service

Pod 네트워크: Amazon VPC CNI
```

각 서비스의 복제본은 Worker Node에 나누어 배치한다. 그림은 논리 구조이며 Node·Pod 개수나 실제 서버 배치를 나타내지 않는다.

### 아직 정하지 않은 구조

| 구분 | 다음에 정할 내용 |
|---|---|
| 사용자 진입 | Load Balancer·Routing·Domain·TLS |
| Worker 배치 | Node 수·사양·AZ·Subnet |
| Payment | 같은 클러스터로 옮길지 기존 환경에서 유지할지 |
| 데이터 | RDS·Redis·Vector DB 유지 여부와 서비스별 소유권 |
| Frontend·AI | Kubernetes 전환에 포함할 범위 |
| 운영 | 배포·관측·자동 확장·복구 방식 |

---

## 4. Backend 서비스 분리

### 4.1 Main Backend를 5개로 묶는 방법

| 서비스 | 기존 도메인 | 서비스에서 맡는 역할 |
|---|---|---|
| `member-service` | auth·user·friend·preference | 인증, 회원 정보, 친구 관계, 사용자가 입력한 취향을 관리한다. |
| `catalog-service` | product | 상품 조회·검색·카테고리·재고·조회수를 관리한다. |
| `gifting-service` | gift·order·credit·review | 선물 전달·수락, 주문·결제 흐름, 크레딧과 리뷰를 관리한다. |
| `recommendation-service` | recommendation | AI 추천 대화와 수신자 Profile을 관리한다. |
| `notification-service` | notification·bugreport | 알림·읽음·실시간 전달과 버그 신고를 처리한다. |

### 4.2 이렇게 묶는 이유

| 묶는 기준 | 설계에 반영한 내용 |
|---|---|
| 사용자의 정보와 관계 | 인증·회원·친구·입력 취향을 Member에 둔다. |
| 기존 Transaction 결합 | 선물·주문·크레딧을 Gifting에 함께 둔다. |
| 독립적인 부하 특성 | 상품 조회와 AI 추천을 각각 분리한다. |
| 기능의 현재 규모 | 작은 버그 신고 기능은 별도 서비스로 만들지 않고 Notification에 둔다. |

버그 신고와 알림은 동일한 업무가 아니다. 서비스 수를 제한한 현재 구성안이며, 신고 기능이 성장하면 분리를 다시 검토한다.

### 4.3 Gifting과 Payment의 차이

```text
사용자의 선물·결제 요청
→ gifting-service: 주문과 선물·크레딧 흐름 관리
→ payment-server: 결제 승인·조회·취소 실행
```

Gifting은 기존 Payment Server에 들어 있던 도메인이 아니다. **Main Backend의 gift·order·credit·review를 묶어 새로 제안한 서비스**다.

---

## 5. Kubernetes 운영 방식

### 5.1 EKS를 현재 선택안으로 둔 이유

> Kubernetes 자체의 Control Plane 운영 부담을 줄이고, 서비스의 배포·확장·통신·복구 설계에 집중하기 위해 EKS를 선택안으로 둔다.

| 선택지 | 얻는 것 | 직접 책임질 부분 |
|---|---|---|
| kubeadm | Control Plane을 직접 구성하고 세부 설정을 통제한다. | HA·etcd·인증서·Backup·업그레이드·장애 복구 |
| **EKS** | AWS가 Control Plane의 가용성과 장애 복구를 관리한다. | Worker·Application·권한·버전 계획·관리 요금 |

서비스가 많다는 사실만으로 EKS를 선택하는 것은 아니다. **직접 운영할 범위를 Application과 Worker 중심으로 정한다는 판단**이다.

### 5.2 EKS와 팀의 역할

| 대상 | 관리 주체 |
|---|---|
| API Server·Scheduler·Controller Manager·etcd | AWS |
| 서비스 Image·설정·복제본·배포 | 팀 |
| Worker 용량·AMI 업데이트 계획 | 팀, Managed Node Group의 관리 기능 활용 |
| 데이터 정합성·DB 복구·Application 오류 | 팀 |

EKS Control Plane이 정상이어도 서비스가 잘못 배포되거나 DB가 중단되면 사용자 요청은 실패할 수 있다.

---

## 6. Worker Node와 Pod 구성

### 6.1 Managed Node Group을 사용하는 이유

Managed Node Group은 Pod를 실행할 EC2를 그룹으로 관리하는 EKS 기능이다. EC2를 생성하고 클러스터에 등록하며, Node 교체와 업데이트 절차를 지원한다.

```text
Managed Node Group
→ Worker EC2 생성·클러스터 등록
→ Worker에서 여러 서비스의 Pod 실행
```

| 관리할 내용 | 적용 방식 |
|---|---|
| 서버 수 | 최소·희망·최대 Node 수를 정한다. |
| 서버 종류 | CPU·Memory·Architecture·OS를 정한다. |
| 배치 위치 | 사용할 AZ와 Subnet을 정한다. |
| 업데이트 | 새 AMI 적용과 Pod 이동·Node 교체를 계획한다. |

Node Group 생성만으로 부하 기반 자동 확장이 완성되지는 않는다. 확장 도구와 정책은 별도로 선택한다. 패치 AMI가 제공되어도 실제 적용은 팀에서 관리한다.

### 6.2 Pod 수와 Node 수를 정하는 방법

| 구분 | 결정 기준 |
|---|---|
| 서비스별 Pod 복제본 | 처리량·SSE 연결·배포·장애 시 유지할 기능 |
| Pod CPU·Memory | 실제 사용량과 JVM 등 실행 환경 |
| Worker 사양·개수 | 전체 Pod 자원량·시스템 Pod·배포 여유·장애 시 잔여 용량 |
| AZ 배치 | 허용할 장애 범위와 비용 |

예를 들어 애플리케이션 6개를 각 2개 복제본으로 실행하면 App Pod는 12개다. 여기에 CNI·DNS·Controller·관측 Pod가 추가된다. **이는 계산 예시이며, 현재 복제본 결정은 아니다.**

Node 수는 아래 순서로 산정한다.

```text
서비스별 자원·복제본
→ 시스템 Pod와 배포 중 추가 용량 포함
→ Node·AZ 장애 시 필요한 여유 포함
→ Worker 사양·개수 결정
→ 부하·장애 시험으로 확인
```

이전 논의의 Worker 3대·3개 AZ도 검토 후보로만 남긴다. Node별 Pod·IP 한도와 실제 배치 가능 여부까지 확인한 뒤 확정한다.

---

## 7. Pod 네트워크와 CNI

### 7.1 Amazon VPC CNI를 현재 선택안으로 둔 이유

> Pod를 AWS VPC에 연결하고, EKS의 공식 지원 범위 안에서 네트워크를 운영하기 위해 Amazon VPC CNI를 선택안으로 둔다.

| 선택 기준 | 설계에 반영한 내용 |
|---|---|
| 기존 AWS 리소스와 연결 | VPC 사설 IP를 사용하는 Pod에서 DB·Payment 등으로 접근하는 경로를 구성한다. |
| 운영과 지원 | EKS EC2에서 AWS가 공식 지원하는 CNI를 사용한다. |
| 통신 제한 | 지원 조건에 맞춰 NetworkPolicy를 활성화하고 필요한 통신만 허용한다. |
| 추가 요구 | 고급 관측·정책 요구가 생기면 Cilium·Calico 등을 다시 비교한다. |

다른 CNI로도 AWS 리소스와 통신할 수 있다. VPC 연결이 VPC CNI만 가능한 기능이어서 선택한 것은 아니다.

### 7.2 ENI와의 관계

| 구분 | 의미 |
|---|---|
| ENI | AWS의 네트워크 인터페이스 Resource |
| VPC CNI | ENI와 IP를 활용해 Pod 네트워크를 구성하는 Software |

ECS의 `awsvpc`가 Task마다 ENI를 할당하는 것과 달리, EC2 기반 EKS의 일반적인 VPC CNI 구성에서는 Node ENI의 여러 IP를 Pod에 할당한다. `Pod 1개 = ENI 1개`로 계산하지 않는다.

### 7.3 비용과 한계

| 항목 | 고려할 내용 |
|---|---|
| CNI 사용료 | VPC CNI 자체의 별도 사용료는 없다. |
| 사설 IP | 주소당 요금보다 Subnet의 IP 여유가 중요하다. |
| Network 비용 | NAT·Load Balancer·데이터 전송 비용은 별도다. |
| 확장 한도 | Node별 Pod·IP 한도와 최대 확장 시 Subnet 용량을 확인한다. |
| 정책 적용 | NetworkPolicy 활성화·호환성과 실제 차단 동작을 검증한다. |

Prefix Delegation과 IP 사전 확보량은 Node 사양·최대 Pod 수·Subnet 설계를 정할 때 함께 결정한다.

---

## 8. 사용자 요청과 서비스 간 통신

### 8.1 요청 경로에서 정할 것

```text
사용자
→ Domain·HTTPS·외부 진입 계층 [미정]
→ 요청 경로에 맞는 서비스
→ Pod
```

| 구분 | 필요한 결정 |
|---|---|
| 외부 요청 | ALB·NLB, Ingress·Gateway API, Controller |
| 내부 요청 | Kubernetes Service·DNS·Port |
| HTTPS | 인증서·TLS 종료 위치·갱신 |
| Routing | API별 도착 서비스와 공개 범위 |
| Payment·AI Callback | 내부 접근·서비스 인증·허용 대상 |

ALB와 AWS Load Balancer Controller는 검토 후보이며 아직 확정하지 않는다.

### 8.2 통신이 연결되는 것과 안전한 것은 다르다

CNI가 Pod를 연결해도 인증과 실패 처리는 별도로 필요하다.

| 보호할 문제 | 필요한 설계 |
|---|---|
| 불필요한 서비스 접근 | NetworkPolicy·Security Group |
| 권한 없는 요청 | 사용자 JWT·서비스 인증 |
| 상대 서비스 지연 | Timeout·제한된 Retry·실패 응답 |
| 재시도로 인한 중복 거래 | 멱등성·처리 상태 확인 |
| Secret 노출 | 저장·주입·교체·로그 제외 |

Service Mesh와 보안 Sidecar는 현재 선택하지 않았다. mTLS·통신 관측 등 요구를 확인한 뒤 도입 여부를 판단한다.

---

## 9. 데이터와 긴 연결의 처리

### 9.1 데이터를 나누기 전에 정할 것

> Kubernetes는 실패한 Pod를 다시 실행할 수 있지만, 서비스 사이의 부분 성공과 잘못된 데이터 변경을 복구해 주지는 않는다.

| 대상 | 결정해야 하는 이유 |
|---|---|
| DB 소유권 | 서비스가 나뉘어도 같은 테이블을 직접 수정하면 변경이 계속 결합된다. |
| 거래·재고 | Catalog와 Gifting 분리 후 기존 단일 Transaction을 그대로 유지할 수 없다. |
| 크레딧 지급 | 회원가입·친구·취향 기능의 지급 요청이 중복되어도 안전해야 한다. |
| DB 연결 수 | Pod가 늘면 Connection Pool도 함께 증가한다. |
| Backup·복구 | Pod 복구와 원본 데이터 복구는 별개다. |

기존 결제 완료 코드는 주문·재고·크레딧·선물·원장 기록을 하나의 Transaction에서 처리한다. V3에서는 재고 예약·확정·해제 또는 다른 방식을 비교해 **부분 실패 처리 계약을 먼저 정해야 한다.**

V2의 RDS Multi-AZ·Redis EC2·Vector DB EC2는 유지 여부를 검토할 기준이다. Kubernetes 전환을 이유로 DB와 Cache까지 반드시 클러스터에 넣지는 않는다.

### 9.2 SSE와 작업의 실행 위치

| 대상 | 다중 Pod에서 확인할 문제 |
|---|---|
| 알림 SSE | Event가 생성된 Pod와 사용자 연결 Pod가 다를 수 있다. |
| 추천 SSE | 배포·축소 중 연결 종료와 재접속이 필요하다. |
| Scheduler·Batch | 복제본마다 실행해 중복 작업이 생길 수 있다. |
| Process 내부 Event | 서비스 분리 후 전달·유실·재시도 계약이 필요하다. |

Broker·Redis Pub/Sub·Worker·CronJob은 위 문제를 확인한 다음 선택한다. 서비스 분리만으로 특정 도구가 필수라고 가정하지 않는다.

---

## 10. 배포와 장애 대응

### 10.1 배포에서 유지해야 할 흐름

```text
변경 서비스 검증
→ Image 생성·Digest 기록
→ 운영 승인
→ 필요한 DB Migration
→ 새 Pod 실행·준비 상태 확인
→ 요청 전달·기존 Pod 종료
→ 핵심 기능 확인 또는 Rollback
```

CI/CD 도구와 실행 방식은 아직 결정하지 않았다. V2의 GitHub Actions·OIDC·ECR은 유지 후보로 검토한다.

### 10.2 실행과 복구를 위해 정할 설정

| 설정 | 확인하려는 문제 |
|---|---|
| Startup·Readiness·Liveness | 기동 중인지, 요청을 받을 수 있는지, 재시작이 필요한지 구분한다. |
| Graceful Shutdown | 진행 중 요청과 SSE 연결을 정리한다. |
| Rolling 설정 | 새 Version이 준비되기 전에 기존 Capacity가 줄어들지 않게 한다. |
| Node·AZ 분산 | 같은 서비스의 복제본이 한 장애 범위에 몰리지 않게 한다. |
| PDB | Node 정비 등 자발적 중단의 동시 영향을 제한한다. |
| HPA·Node Autoscaler | Pod 수와 서버 용량을 각각 조정한다. |

PDB가 갑작스러운 Node·AZ 장애를 막아 주지는 않는다. 장애 후 남은 용량과 재배치 가능 여부도 함께 시험한다.

### 10.3 운영에서 확인할 것

- 사용자의 오류율·응답시간·SSE 연결 상태
- Pod의 Ready·재시작·OOM·Pending 상태
- Node 자원·IP 여유·자동 확장 결과
- DB 연결·거래 상태·외부 API 실패
- 배포 Version·Image Digest·실패·Rollback 결과

관측 도구·경보 기준·Backup·업그레이드·전환 원복 절차는 다음 단계에서 구체화한다.

---

## 11. 선택 이유와 수용할 한계

| 서비스 관점의 결정 | 현재 선택안 | 감수하거나 해결할 부분 |
|---|---|---|
| 필요한 기능만 배포·확장한다. | Main Backend를 5개 서비스로 분리 | 통신·데이터 소유권·계약 관리가 추가된다. |
| 거래의 강한 결합을 일부 유지한다. | 선물·주문·크레딧·리뷰를 Gifting으로 묶음 | 서비스 내부 책임이 커진다. |
| 상품 조회를 독립 확장한다. | Catalog 분리 | 거래와 재고의 부분 실패 처리가 필요하다. |
| Control Plane 직접 운영을 줄인다. | EKS | 관리 요금과 AWS 연계, Worker 운영 책임이 남는다. |
| Worker 생성·교체를 일관되게 관리한다. | Managed Node Group | 용량·AMI 적용·업데이트 계획은 팀 책임이다. |
| AWS 지원 범위에서 Pod를 연결한다. | VPC CNI | Subnet IP와 Node별 Pod 한도를 관리해야 한다. |

Node·AZ·Replica·DB 보호 수준·자동 확장 상한은 아직 정하지 않았다. 따라서 현재 초안만으로 처리량·비용·장애 복구시간을 보장하지 않는다.

---

## 12. 다음 의사결정

### 12.1 결정할 순서

다음 항목은 각 절에 선택 근거와 설정을 추가해 나갈 작업 순서다.

| 순서 | 주제 | 다음에 답할 질문 |
|---|---|---|
| 1 | 목표·범위·예산 | Payment·Frontend·AI를 어디까지 옮기며, 어떤 부하와 장애를 감당할 것인가? |
| 2 | 서비스·데이터 계약 | 어떤 서비스가 어떤 API와 데이터를 소유하며, 부분 실패를 어떻게 처리할 것인가? |
| 3 | Pod 구성 | 서비스마다 몇 개를 실행하고 CPU·Memory를 얼마나 줄 것인가? |
| 4 | Worker 구성 | 어떤 사양을 몇 대 두고, Node·AZ 장애 시 얼마의 용량을 남길 것인가? |
| 5 | VPC·IP | AZ·Subnet·CIDR·NAT·Endpoint·최대 Pod IP를 어떻게 구성할 것인가? |
| 6 | 진입·내부 통신 | Load Balancer·Service·Routing·TLS·Timeout을 어떻게 구성할 것인가? |
| 7 | 보안·설정 | IAM·RBAC·NetworkPolicy·Secret·서비스 인증을 어떻게 제한할 것인가? |
| 8 | SSE·Event·Batch | 다중 Pod 전달·종료·중복 실행·재처리를 어떻게 처리할 것인가? |
| 9 | 고가용성·확장 | 복제본 분산·PDB·HPA·Node 확장에 어떤 정책을 적용할 것인가? |
| 10 | DB·Storage·복구 | RDS·Redis·Vector DB·파일을 어디에 두고 어떻게 복구할 것인가? |
| 11 | 배포·인프라 관리 | CI/CD·IaC·Image·Migration·Rollback을 어떻게 재현할 것인가? |
| 12 | 관측·운영 | 로그·지표·Trace·경보·업그레이드를 어떻게 운영할 것인가? |
| 13 | 전환·검증·비용 | 기존 환경에서 어떻게 옮기고, 무엇을 시험하며, 비용이 상한 안에 드는가? |

### 12.2 결정 내용을 추가하는 방식

각 주제는 다음 네 가지를 중심으로 본문의 해당 절을 갱신한다.

| 기록할 내용 | 작성 기준 |
|---|---|
| 필요한 것 | 선잘알에서 해결할 문제를 설명한다. |
| 선택과 이유 | 대안을 비교하고 현재 조건에 맞는 선택을 적는다. |
| 구성과 검증 | 초기 설정값의 근거와 시험 방법을 적는다. |
| 한계 | 해결하지 못하는 범위와 재검토 조건을 적는다. |

세부 점검 항목은 [V3 Kubernetes 상세 검토 목록](V3_Kubernetes_상세_검토_목록.md)에 따로 보관한다. 이 문서는 선택과 서비스 동작을 읽는 본문으로 사용한다.

### 설계 근거

- 문서 형식: [선잘알 V1 초기 배포 설계](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/설계-1단계:-EC2-Docker-Compose-기반-초기-배포-설계)
- 기존 구조: 사용자 첨부 V2 설계 문서와 앞선 Backend 코드 조사. 현재 AWS 배포 상태를 재조사한 문서는 아니다.
- [EKS Managed Node Group](https://docs.aws.amazon.com/eks/latest/userguide/managed-node-groups.html): Node 관리와 AMI 책임.
- [Amazon VPC CNI](https://docs.aws.amazon.com/en_us/eks/latest/userguide/managing-vpc-cni.html), [대체 CNI 지원 범위](https://docs.aws.amazon.com/eks/latest/userguide/alternate-cni-plugins.html): Pod 네트워크와 EKS 지원.
- [EKS 네트워크 보안](https://docs.aws.amazon.com/eks/latest/best-practices/network-security.html), [IP 용량 설계](https://docs.aws.amazon.com/eks/latest/best-practices/ip-opt.html): NetworkPolicy와 IP 제약.
