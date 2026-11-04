# 선잘알 V3 Kubernetes 기반 MSA 설계

> 서비스 성장에 따른 MSA 운영 구조를 가정하고, V3의 배치·네트워크·배포·확장 구조와 선택 근거를 정리한다. 구현은 기존 Main 이미지를 도메인별 Deployment로 나누는 모방 MSA 방식으로 진행한다.

## 목차

1. [설계 결론](#1-설계-결론)
2. [V2의 한계와 V3 목표](#2-v2의-한계와-v3-목표)
3. [전체 아키텍처](#3-전체-아키텍처)
4. [서비스 구성](#4-서비스-구성)
5. [운영·스테이징 분리](#5-운영스테이징-분리)
6. [노드 구성과 비용 관리](#6-노드-구성과-비용-관리)
7. [네트워크와 접근 제어](#7-네트워크와-접근-제어)
8. [외부 요청과 내부 통신](#8-외부-요청과-내부-통신)
9. [데이터 서비스와 AI](#9-데이터-서비스와-ai)
10. [확장·배포·모니터링](#10-확장배포모니터링)
11. [주요 선택과 트레이드오프](#11-주요-선택과-트레이드오프)
12. [남은 결정과 테스트](#12-남은-결정과-테스트)

## 1. 설계 결론

**운영과 스테이징을 하나의 EKS 클러스터에서 관리하되, 실행 서버와 접속 경로는 분리한다.** Main은 도메인별 Deployment·Service로 구분하고, 이벤트 전 필요한 서버와 파드를 미리 늘린다. 배포는 Cloud 레포의 설정을 기준으로 Argo CD가 수행한다.

| 설계 항목 | 구성 | 선택 이유 |
|---|---|---|
| 클러스터 | AWS가 관리 영역을 운영하는 EKS 1개 | Control Plane 운영 부담 감소 |
| 백엔드 실행 | Main 이미지의 도메인별 Deployment 5개 + Payment | 라우팅·파드 배치·확장을 도메인별로 구성 |
| 장애 대응 | 운영을 3개 AZ에 분산, 백엔드는 서비스당 파드 2개 | 서버나 AZ 장애 시 남은 파드로 서비스 유지 |
| 환경 분리 | 운영·스테이징의 노드, ALB, 데이터 분리 | 테스트가 운영에 미치는 영향 제한 |
| 서버 관리 | 시스템용 MNG + 업무용 Karpenter | 관리 기능을 유지하면서 필요한 EC2 생성·정리 자동화 |
| 네트워크 | Calico VXLAN + NetworkPolicy | 파드 주소를 VPC IP 할당과 분리하고 필요한 연결만 허용 |
| 배포 | GitHub Actions·ECR·Helm·Argo CD | 이미지 빌드와 배포를 나누고 Git에 배포 버전 기록 |
| 모니터링 | Prometheus·Grafana, 로그는 CloudWatch | 응답시간·오류·자원 사용량과 장애 로그 확인 |

**CNI는 Calico VXLAN, 진입 설정은 Ingress를 사용한다.** Hubble과 Service Mesh는 초기 구성에 포함하지 않는다.

## 2. V2의 한계와 V3 목표

### 2.1 V2의 한계와 개선 방향

V2는 ECS 기반으로 운영했다. V3에서는 서비스별 배포·확장이 필요한 규모로 성장했다고 가정하고 Kubernetes로 전환한다. 기존 장애 경험은 전환 과정에서 반복하지 않아야 할 조건으로 반영한다.

| V2의 경험 또는 성장 가정 | V3의 개선 방향 |
|---|---|
| 백엔드 기능이 한 애플리케이션에 결합 | MSA를 가정한 도메인별 배포·확장 구성. 구현에서는 Main 이미지 공유 |
| ECS awsvpc에서 ENI 부족으로 배포 실패, 이후 bridge로 해결 | 파드 증가가 ENI 기반 주소 할당에 직접 묶이지 않는 네트워크 구성 |
| 부하 테스트 중 DB 연결 풀 고갈과 Health 실패·태스크 교체 | DB 연결 수 모니터링, 요청 처리 가능 여부와 재시작 조건 분리 |
| 운영·스테이징 ALB 공유 | 환경별 ALB와 실행 노드 분리 |

### 2.2 설계 목표

우선순위는 **사용자 영향 최소화 → 운영 복잡도 감소 → 비용 절감**이다. 가용성을 위해 필요한 용량을 먼저 확보하고, 그 안에서 반복 작업과 유휴 비용을 줄인다.

| 상황 | 목표 |
|---|---|
| 평상시 | 최대 30 RPS 처리 |
| 예측 가능한 이벤트 | 전날부터 당일까지 확장 상태 유지, 최대 600 RPS 대응 |
| 요청 비율 | 상품 조회 중심, 읽기:쓰기 8:2 |
| AZ 하나 장애 | 장애 전환 후 남은 AZ에서 30 RPS 회복·유지 |
| 이벤트 중 AZ 장애 | 600 RPS 유지보다 핵심 서비스의 평상시 처리량 회복 우선 |
| AI Chat 장애 | 추천·관리자 기능의 중단 수용, 일반 조회·거래로 영향 전파 제한 |

600 RPS는 이벤트의 최대 부하 기준이며, 사전 부하 테스트로 처리량과 확장 완료 여부를 확인한다.

## 3. 전체 아키텍처

```mermaid
flowchart TB
    User[일반 사용자] --> CF[CloudFront]
    CF --> FE[S3 프론트엔드]
    CF --> PALB[운영 ALB]
    Team[팀원] --> VPN[VPN / Tailscale]
    VPN --> SALB[스테이징 Internal ALB]

    subgraph EKS["EKS 클러스터 1개"]
        CP["AWS 관리 Control Plane"]
        subgraph System["시스템 노드 · MNG · 2개 AZ"]
            KP[Karpenter Controller]
            Argo[Argo CD]
            Controllers[DNS 및 공통 Controller]
        end
        subgraph Prod["운영 전용 노드 · Karpenter · 3개 AZ"]
            Entry["NodePort / Kubernetes Service"]
            BE["Main 이미지의 Deployment 5개 + Payment · 각각 파드 2개"]
            Data["Redis / Sentinel / RabbitMQ / Elasticsearch"]
            AI["AI Chat · 파드 1개 · Spot"]
            Monitor[Prometheus / Grafana]
            Entry --> BE
            Entry --> AI
            BE --> Data
            BE --> AI
        end
        subgraph Stage["스테이징 전용 노드 · 필요할 때 실행"]
            SEntry["NodePort / Kubernetes Service"]
            SApps["테스트 앱 및 별도 데이터 서비스"]
            SEntry --> SApps
        end
    end

    PALB --> Entry
    SALB --> SEntry
    KP -. EC2 생성 및 정리 .-> Prod
    KP -. EC2 생성 및 정리 .-> Stage
    BE --> RDS[기존 RDS]
    AI --> RDS
    AI --> LLM[외부 AI 추론 서버]
    Data --> EBS[AZ별 EBS 영속 볼륨]
    AI --> EBS
    Git[Cloud 레포 Helm 설정] --> Argo
    Argo -. 배포 설정 적용 .-> BE
    Argo -. 배포 설정 적용 .-> AI
    Argo -. 배포 설정 적용 .-> SApps
```

운영 ALB의 공개 API와 AI 관리자 경로를 CloudFront에서 연결한다. FE는 S3에 유지한다. 데이터 서비스와 모니터링 관리 화면은 인터넷에 공개하지 않는다. 노드 구매 방식과 파드 배치는 6절을 따른다.

## 4. 서비스 구성

**기존 Main 이미지를 5개 Deployment에서 실행하고, 도메인별 라벨·Service·Ingress 경로로 요청을 분배한다.** Payment는 기존 별도 이미지를 유지한다. Main 코드를 5개 애플리케이션으로 분리하는 작업은 이번 구현 범위에 포함하지 않는다.

| Deployment·Service | 연결할 업무 요청 | 기본 파드 수 |
|---|---|---:|
| member-service | 인증·회원·친구·취향 | 2 |
| catalog-service | 상품 조회·관리 | 2 |
| gifting-service | 선물·주문·크레딧·리뷰 | 2 |
| recommendation-service | 추천·AI Chat 연동 | 2 |
| notification-service | 알림·버그 신고 | 2 |
| payment-server | 결제 승인·조회·취소 | 2 |
| AI Chat | 대화·관리자 QA·모델 설정 | 1 |

기본 앱 파드는 **백엔드 12개 + Chat 1개 = 13개**다. 백엔드의 같은 서비스에 속한 두 파드는 서로 다른 노드·AZ에 배치한다.

Main 기반 5개 Deployment는 같은 이미지 Digest를 사용하되 `app=member`, `app=catalog` 등 서로 다른 라벨을 부여한다. 각 Service는 해당 라벨의 파드만 선택하고, Ingress는 실제 API 경로를 해당 Service로 연결한다. 라벨과 라우팅은 코드 실행 범위를 제한하지 않으므로 각 파드는 Main 전체 기능을 포함한다.

이 구성으로 도메인별 라우팅·Replica·HPA·장애 대응을 테스트한다. 내부 메서드 호출과 DB 접근 구조는 기존 Main을 유지하며, 서비스 간 API 통신·데이터 소유권 분리를 구현한 것으로 보지 않는다.

## 5. 운영·스테이징 분리

| 구분 | 운영 | 스테이징 |
|---|---|---|
| Namespace | production | staging |
| 실행 서버 | 운영 전용 노드 | 스테이징 전용 노드 |
| 접속 | 공개 ALB, HTTPS | Internal ALB, VPN 사설 접속 |
| 데이터·Secret | 운영 전용 | 테스트 전용 |
| 실행 기간 | 상시 | QA·부하 테스트 등 필요할 때 |

노드의 라벨·Taint와 파드의 배치 조건을 함께 사용해 환경이 섞이지 않게 한다. NetworkPolicy로 환경 간 연결도 제한한다. 다만 Control Plane과 CNI 같은 공통 구성은 공유하므로, 공통 구성 변경의 장애 범위까지 분리되지는 않는다.

## 6. 노드 구성과 비용 관리

### 6.1 MNG와 Karpenter의 역할

**MNG는 시스템 파드가 실행될 EC2를 유지하고, Karpenter는 업무 파드에 필요한 EC2를 생성·정리한다.** Karpenter Controller는 시스템 MNG에서 실행해 자신이 관리하는 업무 노드에 의존하지 않게 한다.

| 노드 영역 | 관리 방식 | 구매 방식·초기 구성 |
|---|---|---|
| 시스템 | Managed Node Group | On-Demand, 2개 AZ에 총 2대 |
| 운영 기본 | Karpenter | On-Demand, 3개 AZ에 총 3대 기준 |
| AI·이벤트 추가 | Karpenter | AI는 Spot 전용, 상품 추가 용량은 Spot 우선 |
| 스테이징 | Karpenter | 기본 On-Demand, 미사용 시 0대. Chat 테스트는 Spot 추가 |

초기 서버는 **시스템 2대 + 운영 기본 3대 + AI용 Spot 최소 1대**, 약 6대부터 산정한다. Karpenter의 실제 공급 대수는 파드 자원과 배치 조건에 따라 달라진다. 운영 기본은 8 vCPU·32 GiB급을 시작점으로 잡고, 시스템 서버는 Argo CD 등 공통 구성의 자원을 합산해 사양을 확인한다.

MNG + Cluster Autoscaler도 대안이다. 사전에 정의한 서버 그룹의 대수를 조정하는 대신, 이번에는 Karpenter가 파드의 자원·AZ·볼륨 조건에 맞는 EC2를 선택하는 방식을 채택한다. 그만큼 Controller·권한·교체 정책 관리가 추가된다.

### 6.2 On-Demand와 Spot 배치

| 대상 | 구매 방식 | 판단 |
|---|---|---|
| 시스템·백엔드 기본 파드·데이터 서비스 | On-Demand | 기본 처리 용량과 데이터 복제 유지 |
| 상품 서비스의 이벤트 추가 파드 | Spot 우선, 부족하면 On-Demand | 기본 파드는 보호하면서 추가 용량 비용 절감 |
| AI Chat | Spot 전용 | 추천·관리자 기능의 중단을 수용하고 비용 절감 |

상품 서비스는 기본 파드와 이벤트 추가 파드를 별도 Deployment로 관리하되 같은 Service로 요청을 받는다. AI Chat은 Spot을 확보하지 못하면 대기하며 On-Demand로 대체하지 않는다.

실행 중인 데이터 파드가 비용 최적화 때문에 자주 이동하지 않도록 초기에는 **빈 노드만 자동 정리**한다. 노드 업데이트는 대체 용량과 데이터 복제 상태를 확인하며 한 대씩 진행한다. Spot 강제 회수나 실제 AZ 장애는 이 정비 정책으로 막을 수 없다.

## 7. 네트워크와 접근 제어

### 7.1 Overlay와 NetworkPolicy

| 구성 | 적용 목적 |
|---|---|
| Overlay | 파드 주소를 VPC IP 할당과 분리 |
| NetworkPolicy | 운영·스테이징 및 서비스 간 접근 제한 |
| Service·DNS | 고정된 서비스 이름으로 내부 호출 |

접근 정책은 기본 차단 후 DNS·서비스·DB·외부 API 등 필요한 연결만 허용한다. 내부 통신 암호화와 서비스 인증서 관리는 초기 범위에서 제외한다.

### 7.2 CNI 비교와 선택 근거

**Calico Open Source + Calico IPAM + VXLAN CrossSubnet + 기본 NetworkPolicy를 사용하고 kube-proxy를 유지한다.** VPC IP와 분리된 파드 주소와 접근 제한을 함께 구성하며, Hubble·L7 정책·eBPF 모드는 초기 범위에서 제외한다.

| 비교 항목 | Flannel | Calico | Cilium |
|---|---|---|---|
| Overlay | 지원 | 지원 | 지원 |
| 기본 접근 제한 | 별도 정책 Controller 결합 | 자체 NetworkPolicy 구현 | 자체 NetworkPolicy 구현 |
| 초기 구성안 | Flannel + 정책 Controller | Calico CNI·IPAM + VXLAN + NetworkPolicy | Cilium Cluster Pool + VXLAN + NetworkPolicy |
| 이번 판단 | 가능하지만 연결·정책 구현을 조합해 관리 | **연결·접근 제한을 함께 구성하므로 채택** | 유효한 대안. 추가 기능을 선택할 요구는 현재 없음 |

Flannel은 공식 Helm Chart의 정책 Controller 옵션으로 접근 제한을 추가할 수 있다. 연결과 정책을 Calico로 통일하고 kube-proxy를 유지하는 구성이다. Cilium도 기본 요구를 충족하며, 제품별 비용·운영 부담의 우열을 전제로 선택하지 않는다.

**Calico가 파드 IP 할당과 네트워크를 모두 담당**한다. AWS VPC CNI에 정책만 추가하는 구성과 구분한다. VXLAN을 사용하고 BGP·eBPF 모드·추가 흐름 모니터링은 초기 범위에서 제외한다. 같은 서브넷의 노드 간에는 캡슐화를 생략하고 다른 서브넷 간에는 VXLAN을 사용한다. EC2 Source/Destination Check 해제 등 비캡슐화 통신에 필요한 설정을 MNG와 Karpenter 신규 노드에 적용한다. 감수할 부분은 CNI 설치·업그레이드·장애 대응, 서브넷 간 터널의 MTU·성능 부담이다. EKS의 기본 관리형 VPC CNI와 지원 범위도 다르다.

근거: [Flannel의 정책 구성](https://github.com/flannel-io/flannel#network-policy), [Calico의 EKS Overlay 구성](https://docs.tigera.io/calico/latest/getting-started/kubernetes/managed-public-cloud/eks), [EKS 대체 CNI 지원 범위](https://docs.aws.amazon.com/eks/latest/userguide/alternate-cni-plugins.html).

### 7.3 네트워크 기술 대안

| 비교 | 기준안 | 선택 이유·트레이드오프 |
|---|---|---|
| VPC IP / 별도 Pod CIDR | 별도 Pod CIDR | ENI 기반 주소 할당 분리. 외부 통신의 SNAT·반환 경로 관리 필요 |
| 비캡슐화 / VXLAN·IP-in-IP | VXLAN | VPC의 Pod CIDR 직접 라우팅 구성 대신 터널·MTU 부담 수용 |
| 전체 캡슐화 / CrossSubnet | VXLAN CrossSubnet | 같은 서브넷은 캡슐화 생략, 다른 서브넷은 VXLAN 사용. AWS 네트워크 설정 관리 필요 |
| 일반 데이터 처리 / eBPF | Calico 일반 모드·kube-proxy 유지 | 현재 요구는 기본 연결·정책. CNI 전환과 Service 처리 교체 범위 제한 |

Calico도 VXLAN 모드에서는 캡슐화 비용이 발생한다. 제품 선택을 비캡슐화·무오버헤드 선택과 동일하게 보지 않는다. [기술별 비교·선택 근거](V3_네트워크_의사결정.md)에 전달 방식·데이터 처리·지원 범위와 테스트 항목을 정리한다.

### 7.4 Service Mesh와 Hubble

내부 mTLS·서비스 인증서·공통 HTTP 정책이 필수 요구가 아니므로 Service Mesh는 도입하지 않는다. 내부 API의 인증·권한과 요청 시간 제한·재시도는 앱에서 관리한다.

Hubble도 초기에는 제외한다. 먼저 앱·CNI 지표, 로그와 연결 테스트를 갖춘다. 이후 네트워크 흐름이나 정책 차단을 수동으로 진단하는 부담이 커지면 추가 도입을 검토한다.

## 8. 외부 요청과 내부 통신

외부 요청은 **ALB → 노드의 NodePort → 준비된 앱 파드**로 전달한다. Overlay 파드 IP를 ALB에 직접 등록하지 않고 노드를 진입점으로 사용한다. 요청 경로는 Kubernetes Ingress에 작성하고 AWS Load Balancer Controller가 ALB 설정에 반영한다.

내부 서비스끼리는 ClusterIP Service와 DNS로 통신한다. 서비스마다 별도 ALB를 만들지 않는다. 초기에는 별도 Ingress Gateway를 추가하지 않는다. ALB의 경로 분기·HTTPS 기능으로 현재 요구를 처리할 수 있기 때문이다.

| 항목 | 구성 |
|---|---|
| HTTPS | ALB에서 ACM 인증서로 처리, 내부 HTTP 사용 |
| 운영·스테이징 | 별도 ALB·인증서·접근 규칙 |
| 외부 공개 | 필요한 API와 지정한 AI 관리자 경로만 등록 |
| AI 관리자 QA | `/admin/*`와 지정 정적 파일만 Chat으로 전달, 로그인 정보 전달·캐시 제외 |

추가 노드를 거쳐 다른 AZ의 파드로 전달될 수 있어 지연·전송 비용을 확인한다. 공통 인가나 세밀한 HTTP 정책이 필요해지면 ALB와 Gateway 조합을 재검토한다.

### 8.1 Ingress와 Gateway API

둘 다 외부 요청의 라우팅을 작성하는 API이며, 실제 요청은 Controller가 구성한 ALB·Proxy에서 처리한다.

| 항목 | Ingress | Gateway API |
|---|---|---|
| 설정 구조 | Host·Path·TLS·Backend 규칙 | GatewayClass·Gateway·HTTPRoute 등으로 분리 |
| 설정 책임 | 공통 진입 설정과 앱 규칙이 묶이기 쉬움 | 진입점과 서비스별 Route의 관리 권한 분리 |
| 확장 | 고급 기능은 구현별 annotation 등 사용 | 풍부한 표준 API. 실제 지원은 구현체별 확인 |
| 운영 부담 | 현재 요구를 적은 리소스로 표현 | CRD·정책·Controller 호환 관리 추가 |
| 발전 방향 | 안정 API, 기능 개발 동결 | Kubernetes 권장 방향 |

AWS Load Balancer Controller는 Gateway API로도 ALB를 구성할 수 있다. 따라서 **Gateway API를 선택해도 별도 Gateway Proxy나 Service Mesh를 추가할 필요는 없다.** ALB → NodePort 경로와 설정 API 선택은 별개의 결정이다.

**현재는 Ingress를 채택한다.** 필요한 Host·Path·HTTPS 분기를 표현할 수 있고 추가 Gateway API CRD·리소스 관리를 줄일 수 있기 때문이다. 대신 Gateway API의 진입점·서비스별 Route 권한 분리와 확장성을 초기에는 활용하지 않는다. [Ingress·Gateway API 심층 비교](V3_네트워크_의사결정.md#5-ingress와-gateway-api)에 권한·구현체·대안별 장단점을 정리한다.

## 9. 데이터 서비스와 AI

### 9.1 데이터 서비스 구성

Redis·RabbitMQ·Elasticsearch는 EKS 내부에서 운영하고, 원본 DB는 기존 RDS를 유지한다. 요청 제품과 접속 방식을 유지하며 배포 경로를 통일하는 선택이다. 데이터 복제·백업·복구는 직접 관리해야 한다.

| 대상 | 운영 구성 | 장애 대응 |
|---|---|---|
| 인증 Redis | Primary 1 + Replica 1 | 서로 다른 AZ 배치 |
| 상품 Redis | Primary 1 + Replica 1 | 서로 다른 AZ 배치 |
| 공유 Sentinel | 3개 | AZ별 1개, 두 Redis 그룹의 장애 전환 감시 |
| RabbitMQ | 3개 | AZ별 1개, 중요 메시지는 Quorum Queue 사용 |
| Elasticsearch | 3개 | AZ별 1개, 검색 인덱스 복제 |

이들 데이터 서비스는 총 13개 파드다. 앱 13개와 합하면 **업무 파드 기본 26개**이며 시스템·모니터링 파드는 별도다. RabbitMQ와 Elasticsearch는 각각 공식 Operator와 ECK로 관리한다.

데이터는 EBS gp3에 저장하고 AZ 장애는 서비스별 복제로 대응한다. 백업은 S3에 별도로 보관한다. PVC 용량·성능·백업 주기는 데이터량과 복구 요구에 맞춰 조정할 초기 가정으로 상세 문서에 둔다.

### 9.2 AI 실행 범위

AI 팀 확인에 따라 **추론 서버만 외부에서 운영하고, Chat은 Cloud가 EKS에 배포한다.** GPU는 필요 없다. Chat은 설정 JSON을 영속 볼륨에 저장하며 파드 1개·앱 Worker 1개로 실행한다.

단일 실행과 Spot 전용 정책에 따라 배포·서버 회수 중 추천·관리자 기능이 중단될 수 있다. 같은 AZ의 Spot과 볼륨 재연결을 기다리며, 장기 AZ 장애는 백업 복원 절차로 처리한다. Chat 배포 전 DB Migration Job을 실행하고 SQL 정의·권한을 확인한 뒤 새 버전을 배포한다.

## 10. 확장·배포·모니터링

### 10.1 이벤트 사전 확장

예측 가능한 이벤트이므로 요청이 몰린 뒤 서버가 준비되기를 기다리지 않는다. 부하 테스트로 필요한 서비스별 파드 수를 정하고, 이벤트 전에 파드·노드·ALB 연결·DB 용량을 확인한다. HPA는 이벤트 중 추가 변동을 보완한다. 이벤트 종료 후 기본 파드 수로 복귀하고 빈 노드를 정리한다.

### 10.2 CI/CD

**서비스 레포에서 이미지를 만들고, Cloud 레포의 Helm 설정을 Argo CD가 배포한다.**

| 단계 | 담당 | 작업 |
|---|---|---|
| CI | 서비스 레포 GitHub Actions | 테스트·이미지 빌드·ECR 업로드 |
| 배포 버전 변경 | Cloud 담당자 | 환경별 Helm values에 이미지 Digest 기록, PR 검토·Merge |
| CD | Argo CD | Git 변경 감지·Helm 템플릿 생성·자동 Sync |
| 배포 확인 | 배포 담당자·자동 테스트 | 사용자 경로·응답시간·오류·데이터 상태 확인 |

스테이징에서 확인한 이미지와 같은 Digest를 운영에 반영한다. 운영 승인은 values 변경 PR에서 수행한다. 초기에는 이미지 버전을 직접 수정하며 Image Updater는 추가하지 않는다. Main 이미지는 한 번 빌드하고 5개 Deployment의 values에 같은 Digest를 반영한다. 도메인별 배포 단위는 나누되 최종 버전은 함께 관리한다. FE의 S3·CloudFront 배포와 외부 추론 서버는 이 흐름에서 제외한다.

일반 백엔드는 Rolling Update로 배포한다. Chat은 단일 실행 제약에 맞춰 교체한다. Migration이 필요한 앱은 PreSync Job의 검증 성공 후 배포한다. 실패 시 다음 배포를 멈추고 Git의 정상 이미지·설정을 복원해 다시 Sync한다. DB 변경과 이미 처리한 결제·메시지는 앱 버전 원복으로 취소되지 않는다.

### 10.3 모니터링과 관리 도구

| 구성 | 확인 대상 |
|---|---|
| Prometheus·Grafana·Alertmanager | API 응답시간·오류율·자원·DB 연결 풀·데이터 복제·메시지 적체와 알림 |
| Fluent Bit·CloudWatch | 앱·시스템 로그 수집·검색 |
| Argo CD | Git 설정과 실제 배포의 차이, 동기화·리소스 상태 |

배포 완료는 Argo CD 상태와 API 테스트·지표를 함께 확인한다. 관리 화면과 EKS API는 사설 관리 경로로 접근하고, Secret은 Secrets Manager와 External Secrets Operator로 환경별 주입한다.

### 10.4 스테이징 종료

스테이징은 필요할 때 전용 노드·Internal ALB·앱을 실행한다. 기능 QA는 최소 구성으로, 가용성·부하 테스트는 운영에 맞춘 복제·AZ 구성으로 실행한다.

종료할 때는 로그·백업을 보존하고 **Git의 목표 상태부터 중지 상태로 변경**한다. 앱·ALB 종료와 필요한 리소스 삭제를 확인한 뒤 노드를 0으로 만든다. PVC는 별도 보존·삭제 정책으로 관리해 남는 비용을 확인한다.

## 11. 주요 선택과 트레이드오프

| 선택 | 얻는 것 | 감수하는 것 |
|---|---|---|
| 운영·스테이징의 EKS 공유 | 클러스터 비용·관리 대상 감소 | 공통 Control Plane·CNI 변경의 장애 범위 공유 |
| MNG + Karpenter | 안정적인 시스템 실행 기반과 유연한 서버 공급 | 시스템 노드 비용, Karpenter 설정·업그레이드 관리 |
| 기본 On-Demand + 추가 Spot | 기본 서비스 유지와 일부 컴퓨팅 비용 절감 | 회수 대응·대체 용량 관리, AI 중단 가능성 |
| Overlay | Pod 주소의 VPC IP 할당 의존성 분리 | 터널·MTU·반환 경로와 CNI 직접 관리 |
| 데이터 서비스의 EKS 운영 | 제품 유지·배포 경로 통일 | 데이터 복제·백업·복구와 클러스터 장애 영향 |
| Helm + Argo CD | Git 기준 배포 이력·서비스별 상태 관리 | CD 시스템의 자원·권한·정비·복구 관리 |
| Main 이미지 공유 | 코드 분리 없이 도메인별 Kubernetes 운영 구조 구현 | 코드·DB 결합 유지, Main 전체 프로세스의 중복 자원 사용 |

## 12. 남은 결정과 테스트

| 항목 | 다음 작업 |
|---|---|
| 용량·비용 | Main 전체 프로세스를 복제하는 메모리·DB 연결 수를 반영해 자원·비용 재산정 |
| Main 복제 동작 | 각 도메인의 API 경로, 배치·스케줄러·메시지 Consumer 중복 실행 여부 확인 |
| 버전·주소·권한 | EKS·Add-on 버전, Pod CIDR, 배포 승인자·접근 역할 확정 |
| 백엔드·AI 연동 | 내부 API 권한, 메시지 재처리, 데이터 복구 요구, 외부 추론 주소 확인 |

구현 후에는 **환경 간 접근 차단 → 30 RPS 기준선 → 배포·원복 → 사전 확장 후 600 RPS → AZ 하나 장애 → 백업 복구·스테이징 종료** 순서로 테스트한다. AZ 장애 시에는 30 RPS 회복과 데이터 서비스의 정상 전환을 함께 확인한다.
