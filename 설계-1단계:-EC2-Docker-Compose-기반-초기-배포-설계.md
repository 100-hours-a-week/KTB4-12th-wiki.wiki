# 설계 1단계: EC2 + Docker Compose 기반 초기 배포 (V1)

> **한 줄 요약**
> 초기 스타트업 조건(적은 사용자 · 적은 비용 · 빠른 출시)에 맞춘 **EC2 1대 + Docker Compose** 구조. 무중단·자동 확장은 포기하고, 사용자 정보 보호와 데이터 복구 수단은 확보.

| 항목 | 내용 |
|---|---|
| 범위 | V1 서버 구조 · 요청 흐름 · 데이터 보호 · 이미지 버전 · Secret · 운영/롤백 |
| 범위 밖 | CI → [설계 2단계](설계-2단계:-CI(지속적-통합)-파이프라인-설계), CD → [설계 3단계](설계-3단계:-CD(지속적-배포)-파이프라인-설계) |
| 읽는 순서 | 1장(결론) → 3장(구조도)만으로 전체 파악 가능. 나머지는 선택의 근거 |

## 목차
1. [설계 결론](#1-설계-결론)
2. [배포 목표와 제약 조건](#2-배포-목표와-제약-조건)
3. [아키텍처](#3-아키텍처)
4. [사용자 요청의 진입과 보호](#4-사용자-요청의-진입과-보호)
5. [AWS 리소스 구성](#5-aws-리소스-구성)
6. [Docker Compose 구성](#6-docker-compose-구성)
7. [사용자 데이터 보존과 복구](#7-사용자-데이터-보존과-복구)
8. [컨테이너 이미지와 버전 관리](#8-컨테이너-이미지와-버전-관리)
9. [Secret과 환경변수 관리](#9-secret과-환경변수-관리)
10. [운영과 롤백](#10-운영과-롤백)
11. [V1의 한계](#11-v1의-한계)
- [부록. 처음 설계 대비 변경 사항](#부록-처음-설계-대비-변경-사항)

---

## 1. 설계 결론

> **EC2 1대 + Docker Compose(frontend · backend · database) + Host Nginx(HTTPS)**

| 요소 | 선택 | 이유 |
|---|---|---|
| 클라우드 | AWS | 운영자에게 가장 익숙한 플랫폼(낮은 학습 곡선), 스타트업 크레딧 1,000달러, 다음 버전 확장 경로 → [5.1](#51-왜-aws인가) |
| 서버 | EC2 `t3.medium` 1대 | JVM + MySQL을 한 서버에 올릴 최소 메모리(4GiB), 크레딧 안에서 감당 가능한 비용 → [5.3](#53-ec2-사양-선택) |
| 실행 방식 | Docker Compose | 누가 실행해도 같은 구성 · 같은 명령 → [6.1](#61-왜-docker-compose인가) |
| 입구와 HTTPS | Host Nginx + Let's Encrypt | 로그인 토큰 · 개인정보 암호화, 인증서 비용 0원 → [4.2](#42-https) |
| 화면 · API 분기 | frontend 컨테이너 안 Nginx | 화면 파일은 직접 응답, `/api`만 backend로 전달 → [3.2](#32-nginx가-두-개인-이유) |
| 사용자 데이터 | MySQL 컨테이너 + Docker Volume(EBS) | 컨테이너를 다시 만들어도 데이터 유지, RDS 대비 비용 절감 → [7](#7-사용자-데이터-보존과-복구) |
| 상품 이미지 | S3 (DB에는 위치만) | 이미지를 서버 · DB와 분리 → [5.2](#52-사용한-서비스) |
| 배포 | GitHub Actions → OIDC → SSM | SSH 포트 미개방, 장기 키 없음 → [4.3](#43-외부-공개-범위) |

### 트레이드오프

| 포기한 것 | 이유 |
|---|---|
| 무중단 배포 | 사용자가 적은 단계, 짧은 중단보다 출시 속도 우선 |
| 자동 확장 · 장애 조치 | 서버 1대 장애 = 서비스 전체 중단. 확장이 필요하다는 데이터 부재 |
| 서버 · DB 분리 | 앱과 DB가 같은 CPU · 메모리 공유. 비용 · 단순함 우선 |
| 자동 백업 | 배포 전 수동 백업으로 대체 (V1 남은 과제) |

---

## 2. 배포 목표와 제약 조건

### 2.1 전제: 초기 스타트업

선잘알 V1의 컨셉은 **막 출시하는 초기 스타트업**. 초기 스타트업의 현실은 세 가지.

- **사용자가 적음**: 접근 가능 인원 약 250명, 하루 요청 약 630건(추정)
- **돈이 적음**: 크레딧과 소규모 예산 안에서 운영
- **빨리 내보내야 함**: 기능이 실제 사용자에게 통하는지 먼저 검증

그래서 V1의 질문은 "얼마나 많이 버티나"가 아니라 **"얼마나 싸고 빠르게, 그러면서도 사용자 정보는 안전하게 내보낼 수 있나"**.

### 2.2 목표

출시해야 할 핵심 흐름.

```mermaid
flowchart LR
    A[회원가입] --> B[비선호 카테고리 설정] --> C[친구 검색·추가] --> D[상품 탐색] --> E[선물 보내기] --> F[선물 이력 조회]
```

| 우선순위 | 목표 | 초기 스타트업 전제와의 연결 |
|---:|---|---|
| 1 | 빠른 출시 | 검증 전 기능에 시간 투자 최소화 → 구조는 가장 단순하게 |
| 2 | 비용 최소화 | 크레딧 안에서 운영 → 지금 문제를 푸는 리소스만 사용 |
| 3 | 1인 운영 가능 | 클라우드 담당 1명 → 배포 · 복구 방식 하나로 통일 |
| 4 | 사용자 정보 · 데이터 보호 | 사용자 수와 무관하게 유출 시 신뢰 상실 → 비용을 줄여도 HTTPS · 복구 수단은 유지 |

### 2.3 제약 조건

| 조건 | 상황 | 설계 반영 |
|---|---|---|
| 출시 단계 | 첫 출시(V1) | 검증에 불필요한 확장 구조 제외 |
| 사용자 | 접근 가능 인원 약 250명 | 서버 1대로 시작 |
| 요청량 | 하루 약 630건(추정) | 로드밸런서 · 자동 확장 미사용 |
| 운영 인력 | 클라우드 1명 | Compose로 실행 · 복구 방식 통일 |
| 비용 | 월 30만 원 예산 + **AWS 스타트업 크레딧(Activate Founders) 1,000달러** | 크레딧 안에서 감당 가능한 리소스만 |
| 가용성 | 24시간 무중단 약속 없음 | 서버 1대 장애 · 배포 중 짧은 중단 수용 |

### 2.4 요청량 추정

```text
일일 사용자 35명 × 1인당 하루 18회 = 하루 약 630회
630회 ÷ 86,400초 ≈ 평균 0.007 RPS
```

- 용도: "서버가 여러 대 필요한가" 판단에만 사용
- 한계: 피크 시간대 미반영 평균값 → 서버 사양 · 최대 처리량의 근거로는 미사용
- 실제 한계: V1 부하테스트로 확인 → [11장](#11-v1의-한계)

---

## 3. 아키텍처

<img width="100%" alt="v1-architecture" src="https://github.com/user-attachments/assets/3db7db5a-aed3-41f8-8151-9e49bd87af8e" />

### 3.1 전체 구조

왼쪽 사용자에서 시작해 번호 순서대로 따라가는 구조.

| 요소 | 실행 위치 | 역할 |
|---|---|---|
| Route 53 | AWS | `www.seonjalal.com` → EC2 공인 IP 연결 |
| Internet Gateway | AWS(VPC) | 인터넷 ↔ VPC 출입구 |
| Host Nginx | EC2 운영체제(systemd) | 80 · 443 수신, HTTPS 해제, frontend로 전달 |
| frontend | 컨테이너 | 화면 파일 응답, `/api` → backend 전달 |
| backend | 컨테이너 | 인증 · 친구 · 상품 · 선물 API (Spring Boot :8080) |
| database | 컨테이너 | 회원 · 친구 · 비선호 · 선물 이력 저장 (MySQL 8.4) |
| Docker Volume | EC2 디스크(EBS) | MySQL 데이터 파일 보관 |
| S3 | AWS | 상품 이미지 (backend가 IAM Role로 읽기) |
| Systems Manager | AWS | 배포 명령 전달 (SSH 대체) |
| CloudWatch → SNS → Lambda | AWS | 경보 3개 → Discord 알림 |

### 3.2 Nginx가 두 개인 이유

| 구분 | Host Nginx | frontend 안의 Nginx |
|---|---|---|
| 위치 | EC2에 직접 설치 | frontend 이미지 안 |
| 역할 | 바깥 문지기: 인증서 · HTTPS | 안내 데스크: 화면 파일 · `/api` 분기 |
| `docker ps` 표시 | 미표시 | 표시 |

**선택 이유.** frontend 이미지에 이미 Nginx 포함. 여기에 HTTPS까지 넣으면 인증서를 이미지나 볼륨으로 관리해야 하고, frontend를 바꿀 때마다 HTTPS 설정도 함께 흔들림. 인증서는 서버(Host)에, 화면 · API 분기는 frontend 이미지에 두는 쪽이 더 단순.

**트레이드오프.** Nginx 설정이 두 곳으로 나뉨. 장애 시 어느 Nginx 문제인지 구분 필요(Host 로그 · 컨테이너 로그 각각 확인).

---

## 4. 사용자 요청의 진입과 보호

### 4.1 요청 흐름

```mermaid
sequenceDiagram
    participant U as 사용자 브라우저
    participant R as Route 53
    participant H as Host Nginx (443)
    participant F as frontend Nginx (8081)
    participant B as backend (8080)
    participant D as MySQL
    U->>R: www.seonjalal.com 주소 조회
    R-->>U: EC2 공인 IP
    U->>H: HTTPS 요청
    H->>F: HTTPS 해제 후 127.0.0.1:8081로 전달
    alt 화면 요청 (/ , /products ...)
        F-->>U: 화면 파일(HTML·JS)
    else API 요청 (/api/...)
        F->>B: /api 제거 후 전달 (/api/products → /products)
        B->>D: 조회·저장
        D-->>B: 결과
        B-->>U: JSON 응답
    end
```

`/api`를 떼는 이유: backend API 경로가 `/products`, `/auth`처럼 `/api` 없이 정의됨. 운영 배포 직후 `502 Bad Gateway`의 원인 중 하나가 이 경로 차이.

### 4.2 HTTPS

선잘알이 주고받는 정보는 로그인 토큰 · 이메일 · 친구 관계 · 비선호 카테고리 · 선물 이력. HTTP로 보내면 중간에서 노출 · 변조 가능, 그리고 사용자 수와 무관하게 한 번의 유출로 서비스 신뢰 상실. 그래서 로드밸런서 · CloudFront는 빼더라도 HTTPS는 처음부터 적용.

| 선택지 | 판단 |
|---|---|
| **Let's Encrypt + Certbot** | ✅ 무료, 자동 갱신 가능, Nginx에서 직접 사용 |
| ACM(AWS 인증서) | ✕ 무료지만 ALB · CloudFront에만 연결 가능 → V1엔 둘 다 없음 |
| 유료 인증서 | ✕ 비용 발생, 갱신 수동 |

트레이드오프: 인증서 만료 · 갱신 실패를 직접 감시해야 함.

### 4.3 외부 공개 범위

| 포트 | 용도 | 허용 대상 |
|---:|---|---|
| 80 | 인증서 검증, HTTPS 전환 | 전체 인터넷 |
| 443 | 화면 · API | 전체 인터넷 |
| 22 (SSH) | 초기 설정 | 관리자 IP만 · 운영 관리는 SSM으로 대체 |
| 8081 | Host Nginx → frontend | EC2 내부(`127.0.0.1`)만 |
| 8080 · 3306 | backend · MySQL | 컨테이너 네트워크 안에서만 |

**SSH 대신 SSM을 쓴 이유.** GitHub Actions 실행 서버는 IP가 매번 바뀌어, 관리자 IP만 허용한 SSH로 접속 불가. 22번을 전체 인터넷에 여는 것은 공격 표면 확대. SSM은 AWS API로 EC2 안의 에이전트에게 명령을 전달하므로 인바운드 포트 불필요, GitHub OIDC와 묶으면 장기 키도 불필요.

**트레이드오프.** SSM 에이전트 · IAM 권한 설정이 추가로 필요. 명령 전달 과정(따옴표 이스케이프 등)의 디버깅이 SSH보다 까다로움.

---

## 5. AWS 리소스 구성

### 5.1 왜 AWS인가

| 기준 | AWS | GCP | Azure | NCP |
|---|---|---|---|---|
| 운영자 숙련도(학습 곡선) | **주로 다뤄 온 플랫폼 → 즉시 운영 가능** | 추가 학습 필요 | 추가 학습 필요 | 추가 학습 필요 |
| 확보한 크레딧 | **Activate Founders 1,000달러** | 신규 계정 무료 체험(300달러) | 신규 계정 무료 체험(200달러, 30일) | 프로젝트용 확보분 없음 |
| 서울 리전 | ✅ | ✅ | ✅ (Korea Central) | ✅ |
| 다음 버전 확장 경로 | RDS · ECS · EKS · CloudFront · DMS가 한 플랫폼 | 대응 서비스 존재 | 대응 서비스 존재 | 일부 존재 |
| 공식 문서 · 사례 | 가장 많음 | 많음 | 많음 | 상대적으로 적음 |

**선택 이유.**
- **학습 곡선**: 운영자(클라우드 담당 1명)가 주로 다뤄 온 플랫폼이 AWS. 빠른 출시가 1순위인 상황에서 새 플랫폼 학습에 쓸 시간을 출시에 사용. 익숙한 도구는 장애 대응 속도에도 직결
- **비용**: 실제 확보한 크레딧이 가장 큼. 초기 스타트업 전제(비용 최소화)에 직결
- **확장 경로**: V2(ECS · RDS · CloudFront · DMS), V3(EKS)까지 같은 계정 · 같은 네트워크에서 확장. 실제로 V2 · V3 모두 V1 계정 위에서 진행
- **1인 운영**: 막혔을 때 참고할 공식 문서 · 사례가 가장 많음

**트레이드오프.**
- **특정 클라우드 종속**: IAM · 관리형 서비스에 익숙해질수록 이전 비용 증가
- **익숙함 편향**: 다른 플랫폼이 더 저렴하거나 적합한 경우를 충분히 비교하지 않았을 가능성
- **크레딧 소진 후 비용**: 크레딧이 끝나면 다른 클라우드 무료 등급 대비 비쌀 수 있음
- **복잡한 요금 · 권한 체계**: 서비스가 많은 만큼 비용 · 권한 실수 가능성

### 5.2 사용한 서비스

| 요소 | 선택 | 이유 |
|---|---|---|
| DNS | Route 53 (`seonjalal.com` 호스팅 영역) | 도메인을 EC2 공인 IP에 연결 |
| 서버 | EC2 `t3.medium` · Amazon Linux 2023 · gp3 30GiB | → [5.3](#53-ec2-사양-선택) |
| 데이터 저장 | Root EBS 위 Docker Volume | 별도 DB 디스크 없이 단순하게 |
| 상품 이미지 | S3 버킷 | 이미지를 서버 · DB와 분리, 공개 읽기 |
| 서버의 AWS 권한 | EC2 IAM Role (S3 읽기 · SSM) | 서버에 Access Key 미보관 |
| 배포 권한 | GitHub OIDC + 배포 전용 IAM Role | 지정 EC2에 SSM 명령만 허용, 실행마다 단기 권한 |
| 명령 전달 | Systems Manager (Run Command · Session Manager) | SSH 포트 미개방 |
| 감시 | CloudWatch 경보 3개 → SNS → Lambda → Discord | 사용자 신고 전에 인지 (2026-10-07 실경보 시험) |
| 이미지 저장소 | Docker Hub 공개 저장소 | → [8.1](#81-저장소-선택) |

### 5.3 EC2 사양 선택

서울 리전 온디맨드 Linux 요금 (AWS 공식 요금 데이터, 2026-11-24 게시본 기준).

| 인스턴스 | vCPU | 메모리 | 시간당 | 월(730시간) | 판단 |
|---|---:|---:|---:|---:|---|
| t3.micro | 2 | 1 GiB | $0.013 | 약 $9.5 | ✕ JVM + MySQL을 올리기에 메모리 부족 |
| t3.small | 2 | 2 GiB | $0.026 | 약 $19.0 | ✕ JVM + MySQL + Nginx + OS로 여유 없음, 메모리 부족 시 컨테이너 강제 종료 위험 |
| **t3.medium** | **2** | **4 GiB** | **$0.052** | **약 $38.0** | ✅ 세 프로세스를 함께 올릴 여유, 크레딧 1,000달러로 2년 넘게 감당 |
| t3.large | 2 | 8 GiB | $0.104 | 약 $75.9 | ✕ 현재 요청량 대비 과함, 비용 2배 |
| t4g.medium (ARM) | 2 | 4 GiB | $0.0416 | 약 $30.4 | ✕ 20% 저렴하지만 ARM용 이미지 별도 빌드 필요(CI는 x86 이미지) |

**선택 이유.**
- **메모리가 기준**: 한 서버에 Spring Boot(JVM) · MySQL · Nginx를 함께 실행 → CPU보다 메모리가 먼저 부족해지는 구조
- **비용**: 월 약 38달러, 크레딧 범위 안
- **T3(버스트형)**: 평소에는 기준 성능(vCPU당 20%)으로 동작하다 요청이 몰릴 때 크레딧으로 순간 성능 사용. 요청이 적은 초기 서비스에 맞는 과금 구조

**트레이드오프.**
- **CPU 공유**: backend와 MySQL이 vCPU 2개를 나눠 씀 → V1 부하테스트에서 실제 첫 병목([11장](#11-v1의-한계))
- **버스트 의존**: 고부하가 오래 지속되면 크레딧 소진 → 추가 요금(T3 기본값 unlimited 모드) 또는 성능 저하
- **ARM 절감 포기**: t4g의 20% 절감 대신 기존 x86 이미지 · CI를 그대로 사용

### 5.4 제외한 리소스

제외 = 불필요가 아니라 **"지금은 도입 비용 · 운영 부담이 해결할 문제보다 큼"**.

| 제외 | 이유 | 실제 도입 시점 |
|---|---|---|
| Elastic IP | 약 3주 운영 전제. EC2를 껐다 켜서 IP가 바뀌면 Route 53 A 레코드 수동 갱신 | — |
| ALB | 연결할 서버가 1대 | V2 |
| Auto Scaling | 확장 필요성 데이터 부재 | — (부하테스트 후 판단) |
| RDS | DB 가용성보다 비용 · 단순함 우선 | V2 |
| 캐시(ElastiCache) | 캐시로 풀 병목 미확인 | V3 (Redis) |
| NAT · Private Subnet | 비용 · 네트워크 구성 증가 | V2 |
| CloudFront | 요청이 적어 CDN 이점보다 관리 부담이 큼 | V2 |
| 무중단 배포 구조 | 짧은 중단보다 빠른 출시 · 단순 롤백 우선 | V2 (블루그린) |

### 5.5 AWS 접근 방식

사람의 접근과 서버의 접근을 분리.

| 주체 | 방식 | 비고 |
|---|---|---|
| 클라우드 담당(사람) | Root 계정 + MFA | 1인 운영 · 빠른 출시를 위한 한시적 선택. Root Access Key 미생성 |
| 팀원 | V1에서는 접근 없음 | V2에서 팀원별 콘솔 계정 · SSM 접근으로 확장 |
| backend(서버) | EC2 IAM Role | 필요한 S3 권한만 |
| 배포(GitHub Actions) | OIDC 단기 자격 증명 | GitHub에 장기 키 미저장 |

**트레이드오프.** Root 계정은 권한 축소 불가 → 실수 · 유출 시 계정 전체 사고. 알고 수용한 위험이며 일반 운영 방식으로는 비권장.

---

## 6. Docker Compose 구성

### 6.1 왜 Docker Compose인가

| 선택지 | 판단 |
|---|---|
| **Docker Compose** | ✅ 파일 하나로 실행 순서 · 환경변수 · 네트워크 · 볼륨 관리, 서버 1대에 적합 |
| 컨테이너 없이 직접 설치 | ✕ 서버마다 설치 방식이 달라져 재현 · 롤백이 어려움 |
| ECS · Kubernetes | ✕ 서버 1대 · 요청 소량 단계에서는 학습 · 운영 부담이 이점보다 큼 (V2 ECS, V3 EKS로 단계적 도입) |

목적은 컨테이너 수를 늘리는 것이 아니라 **누가 해도 같은 구성 · 같은 명령으로 다시 띄우는 것**.

트레이드오프: 서버 1대에 묶임. 서비스별 독립 확장 · 장애 격리 불가.

### 6.2 컨테이너 구성

| 컨테이너 | 역할 | 이미지 |
|---|---|---|
| `frontend` | 화면 파일 응답 + `/api` → backend | Docker Hub FE 이미지(Nginx 포함) |
| `backend` | 핵심 기능 API | Docker Hub BE 이미지 |
| `database` | 데이터 저장 | `mysql:8.4` |

### 6.3 Compose 파일 (핵심)

위치: Cloud 저장소 `compose.yaml` + 운영용 `compose.production.yaml`

```yaml
services:
  frontend:
    image: ${FE_IMAGE}:${FE_VERSION}          # 버전 고정 (latest 금지)
    ports:
      - "${HTTP_BIND_ADDRESS:-0.0.0.0}:${HTTP_PORT:-8081}:80"   # 운영은 127.0.0.1:8081
    volumes:
      - ./nginx/conf.d/default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      backend: { condition: service_healthy }  # backend 준비 후 시작

  backend:
    image: ${BE_IMAGE}:${BE_VERSION}
    environment:                               # 필수값이 비면 시작 실패(:?)
      DB_URL: jdbc:mysql://database:3306/${DB_NAME}?...
      JWT_SECRET_BASE64: "${JWT_SECRET_BASE64:?JWT_SECRET_BASE64 is required}"
      PRODUCT_IMAGE_BUCKET: "${PRODUCT_IMAGE_BUCKET:?...}"
      SCHEDULING_ENABLED: "${SCHEDULING_ENABLED:-false}"   # AI 미배포
      # ... (총 13개)
    expose: ["8080"]                           # 외부 미공개
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://localhost:8080/actuator/health || exit 1"]
      interval: 10s
      start_period: 30s

  database:
    image: ${MYSQL_IMAGE:-mysql:8.4}
    volumes:
      - db-data:/var/lib/mysql
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h localhost -u root -p$$MYSQL_ROOT_PASSWORD --silent"]

volumes:
  db-data:
```

운영용 `compose.production.yaml`: 세 컨테이너에 `restart: unless-stopped`만 추가.

| 설정 | 의미 |
|---|---|
| `127.0.0.1:8081:80` | frontend는 EC2 내부에서만 접근 → 외부 요청은 반드시 Host Nginx 경유 |
| `expose` (backend) | 컨테이너끼리만 접근, 인터넷 미공개 |
| `depends_on` + `service_healthy` | DB 준비 → backend → frontend 순서 보장 |
| `${변수:?메시지}` | 필수값 누락 시 조용히 잘못 뜨지 않고 즉시 실패 |
| `db-data` | MySQL 컨테이너 재생성에도 데이터 유지 |
| `restart: unless-stopped` | 관리자가 멈춘 경우 외 비정상 종료 시 자동 재시작 |

---

## 7. 사용자 데이터 보존과 복구

<img width="100%" alt="v1-data-protection" src="https://github.com/user-attachments/assets/380330ea-f598-4ee3-affd-382ea43d5bc3" />

그림의 요점: Volume · EBS는 "지금의 데이터"를 계속 이어 쓰게 해 주는 수단이고, 과거 시점으로 되돌리는 수단이 아님. 디스크 자체를 잃거나(③) 사람이 데이터를 잘못 지우면(④) Volume · EBS에도 그 결과가 그대로 남음. 이 두 경우를 살릴 수 있는 것은 다른 장소에 둔 dump 백업뿐.

### 7.1 저장 위치

```text
MySQL 컨테이너 /var/lib/mysql → Docker Volume(db-data) → EC2 파일시스템 → Root EBS
```

- Root EBS `Delete on termination` 해제: EC2 삭제 시 디스크 동반 삭제 방지 (남은 디스크 비용은 별도 관리)
- 상품 이미지: S3 저장, DB에는 위치(Object Key)만

**RDS 대신 컨테이너 MySQL을 쓴 이유.** RDS는 자동 백업 · 장애 조치가 강점이지만 별도 요금 발생. 하루 630건 규모에서는 DB 가용성보다 비용 절감 · 단순한 구조가 우선.

**트레이드오프.** 자동 백업 · 장애 조치 부재, 앱과 DB의 자원 경쟁.

### 7.2 백업

| 구분 | 처음 설계 | V1 실제 |
|---|---|---|
| 방식 | 매일 MySQL dump → gzip → 비공개 S3 | backend 교체 · 스키마 변경(Flyway) 직전 수동 dump |
| 보관 | 최근 7일 | 날짜 · 시각 기준 파일, `gzip -t`로 무결성 확인 |
| 상태 | — | 자동 백업 · 정기 복구 훈련은 남은 과제 → V2에서 RDS 자동 백업으로 해결 |

별도 백업이 필요한 이유: 실수로 지운 데이터는 디스크(EBS)에 "지워진 최신 상태"로 그대로 저장. 지우기 전 시점의 dump가 있어야 복원 가능. 디스크와 백업을 같은 곳에 두면 디스크 손실 시 함께 손실.

### 7.3 복구 순서

```mermaid
flowchart TD
    S[장애 발생] --> Q1{컨테이너만 문제?}
    Q1 -- 예 --> A1[같은 Volume으로 MySQL 재시작]
    Q1 -- 아니오 --> Q2{EBS 정상?}
    Q2 -- 예 --> A2[새 EC2에 기존 EBS 연결]
    Q2 -- 아니오 --> A3[새 MySQL 생성 → 최근 정상 dump 복원]
    A1 --> V[회원·친구·선물 이력 + 핵심 흐름 확인]
    A2 --> V
    A3 --> V
```

---

## 8. 컨테이너 이미지와 버전 관리

### 8.1 저장소 선택

| 선택지 | 판단 |
|---|---|
| **Docker Hub 공개** | ✅ 서버가 로그인 없이 Pull → 관리할 인증 정보 최소 |
| Docker Hub 비공개 | ✕ EC2에 토큰 · 로그인 상태 추가 관리 |
| Amazon ECR | ✕ V1 시점엔 저장소 · 배포 인증 절차 추가 → V2 운영 릴리스부터 전환(2026-10-19) |

트레이드오프: 누구나 이미지를 받아 내부 구조 확인 가능 → **이미지 안에 Secret · 운영 데이터 절대 미포함**.

### 8.2 버전 규칙: `MAJOR.MINOR.PATCH`

| 자리 | 올리는 시점 | 예 |
|---|---|---|
| MAJOR | 제품 단계 변경 (V1→V2→V3) | `1.3.2 → 2.0.0` |
| MINOR | 같은 단계 안 기능 추가 | `1.2.3 → 1.3.0` |
| PATCH | 오류 수정 | `1.3.0 → 1.3.1` |

API 호환성 기준의 엄격한 Semantic Versioning 대신 팀의 제품 단계 기준. V1 운영 최종: FE `1.3.2` / BE `1.3.0`.

### 8.3 이미지와 소스 연결

| 규칙 | 방식 |
|---|---|
| 같은 버전 덮어쓰기 금지 | 발행 전 Docker Hub에 같은 버전 존재 시 실패 |
| `latest` 금지 | Compose에서 항상 버전 명시 |
| 버전 ↔ 커밋 연결 | 이미지 발행 성공 후 같은 커밋에 Git 태그 `v{버전}` |

발행 성공 후 태그를 만드는 이유: 발행 실패인데 태그만 남는 불일치 방지. (상세: [설계 2단계](설계-2단계:-CI(지속적-통합)-파이프라인-설계))

---

## 9. Secret과 환경변수 관리

### 9.1 보관 위치

| 구분 | 예 | 위치 |
|---|---|---|
| 공개 가능 설정 | 실행 환경, 포트, 버킷 이름 | Compose · 일반 환경변수 |
| 앱 Secret | JWT 서명 키, 로그인 제한 HMAC 키, AI 연동 토큰 | EC2 `.env` (`chmod 600`) |
| DB Secret | DB 사용자 · 비밀번호 | EC2 `.env` |
| 배포 Secret | Docker Hub 발행 토큰 | GitHub Actions Secret |
| 서버의 AWS 권한 | S3 읽기, SSM | EC2 IAM Role (키 파일 없음) |
| 배포의 AWS 권한 | SSM 명령 전송 | GitHub OIDC 단기 자격 증명 (키 파일 없음) |
| HTTPS 인증서 | 인증서 · 개인 키 | EC2 Certbot 경로 |

**AWS Secrets Manager 대신 `.env`를 쓴 이유.** 서버 1대 · Secret 수 소량 단계에서는 파일 권한(600)으로 충분하고 추가 비용 · 연동 코드 불필요.

**트레이드오프.** Secret 변경 이력 · 접근 감사 부재, 서버 디스크에 평문 보관 → V2에서 Secrets Manager로 전환.

### 9.2 공개 이미지와 Secret 분리 규칙

- `.env`: Git 미커밋, `.dockerignore`로 이미지 빌드 대상 제외
- Dockerfile에서 `.env` `COPY` 금지 → 컨테이너 실행 시점에 주입
- frontend 환경변수에 Secret 금지 (빌드 결과가 사용자 브라우저로 그대로 전달)
- 구축 중 공유된 정적 AWS 키: 운영 `.env`에서 삭제, IAM Role로 대체

---

## 10. 운영과 롤백

### 10.1 최소 확인 항목

| 항목 | 확인 목적 | 확인 위치 |
|---|---|---|
| 화면 접속 · HTTPS | 안전한 진입 가능 여부 | `https://www.seonjalal.com/` 200 |
| backend 상태 | 요청 수신 가능 여부 | `/api/health` 200 |
| Nginx 4xx · 5xx | 반복 실패 여부 | Host Nginx 로그 |
| CPU · 메모리 · 디스크 | 서버 1대 자원 부족 여부 | CloudWatch 경보 → Discord |
| 컨테이너 상태 | 비정상 종료 · 재시작 반복 | `docker compose ps` |
| 인증서 만료일 | 자동 갱신 실패 여부 | `certbot certificates` |
| 백업 | 복구 가능한 최신 백업 존재 여부 | 배포 전 백업 기록 |

Health 200 = 전체 기능 정상이 아님. 로그인 · 상품 · 선물 이력 같은 핵심 흐름은 별도 확인.

### 10.2 배포 실패 시 롤백

```mermaid
flowchart LR
    A[Health·핵심 흐름 이상 발견] --> B[FE 또는 BE를 직전 정상 버전으로 변경]
    B --> C[docker compose pull / up -d]
    C --> D[HTTPS·로그인·상품·선물 이력 재확인]
```

주의: DB 스키마가 바뀐 배포는 이미지 롤백만으로 복구 불가 가능성. 되돌리기 어려운 마이그레이션 전 dump 생성, 이전 버전과 호환되는 순서로 변경.

### 10.3 배포 중 중단 수용

컨테이너가 하나씩이라 재배포 중 짧은 중단 발생. 블루그린 · 카나리 대신 **배포 전 검증 + 직전 버전으로의 빠른 수동 롤백**을 선택. 이유: 사용자가 적고 무중단을 약속하지 않은 단계에서는 별도 환경 운영 비용이 이점보다 큼.

---

## 11. V1의 한계

### 11.1 설계에서 수용한 한계

| 결정 | 선택 | 수용한 한계 |
|---|---|---|
| 빠른 공개 | Public Subnet + EC2 1대 | EC2 정지 = 서비스 전체 정지 |
| 1인 운영 | Compose로 실행 방식 통일 | 서비스별 독립 확장 · 격리 불가 |
| 단순한 입구 | Host Nginx 하나로 진입 | Nginx 장애 시 화면 · API 모두 불가 |
| 전송 구간 보호 | Let's Encrypt HTTPS | 인증서 갱신 직접 관리 |
| 이미지 분리 | 파일은 S3, 위치는 DB | S3 · DB 정합성 관리 필요 |
| 컨테이너 장애 대비 | EBS 위 Docker Volume | 디스크 장애 · 잘못된 삭제 미대응 |
| 서버 장애 대비 | 배포 전 수동 dump | 마지막 백업 이후 데이터 손실 가능 |
| 배포 준비 단축 | Docker Hub 공개 저장소 | 이미지 공개로 내부 구조 노출 |
| 계정 구조 단순화 | Root 계정 + MFA | 권한 축소 불가, 사고 범위 = 계정 전체 |
| 출시 일정 우선 | ALB · RDS · CloudFront · Auto Scaling 제외 | 고가용성 · 자동 확장 부재 |
| 빠른 복귀 | 버전 태그 기반 수동 롤백 | 장애 감지 · 복구 비자동 |

### 11.2 부하테스트로 확인한 실제 한계

| 시험 | 결과 |
|---|---|
| 핵심 API 9개 Smoke · API별 5 RPS | 통과 |
| 혼합 30 RPS, 20분 | 오류 없이 처리 |
| 5 → 60 → 5 RPS 급증 | 통과 후 자동 회복 |
| 단계적 증가(Stress) | **약 189 RPS부터 실패**, 약 204 RPS에서 안전 중단 |
| 첫 병목 | backend · MySQL의 **같은 EC2 CPU 공유** |

설계에서 수용한 "서버 1대 = 자원 공유"가 실제 첫 병목으로 확인. 상세: [V1 부하테스트(Cloud 위키)](https://github.com/100-hours-a-week/KTB4-12th-Cloud/wiki/V1-Load-Test)

### 11.3 V2에서 해결할 과제

| V1 한계 | V2에서 해결할 방향 |
|---|---|
| 서버 · DB 한 몸 (CPU 경쟁, 동반 장애) | ECS(앱) + RDS(DB) 분리 |
| 수동 백업 | RDS 자동 백업 |
| 배포 중 중단 | ALB + 블루그린 배포 |
| Root 계정 · 팀원 접근 부재 | 팀원별 계정 + SSM 접근 |
| `.env` Secret | Secrets Manager |
| Docker Hub 공개 저장소 | ECR |
| 가정 변화: 하루 630건 → MAU 10만 · 평상시 30 RPS · 이벤트 600 RPS | 위 가정으로 V2 재설계 |

---

## 부록. 처음 설계 대비 변경 사항

<img width="100%" alt="v1-design-vs-actual" src="https://github.com/user-attachments/assets/dc7fd396-ad67-4d01-a751-a4f5a59d753a" />

| 항목 | 처음 설계 | 실제 (2026-09-23) | 변경 이유 |
|---|---|---|---|
| 진입점 | Nginx 컨테이너 1개 | Host Nginx + frontend Nginx | frontend 이미지에 Nginx 포함, 인증서는 이미지 밖 |
| Certbot | 일회성 컨테이너 | EC2에서 직접 실행 | 인증서를 Host Nginx가 사용 |
| 고정 IP | Elastic IP | 미사용 | 약 3주 운영 전제, IP 변경 시 Route 53 갱신 |
| 관리 접속 | SSH 22(관리자 IP) | SSM Session Manager | 포트 미개방 |
| 배포 경로 | GitHub Actions → SSH | GitHub OIDC → SSM | Actions IP 가변으로 SSH 차단, 22번 전체 공개는 위험 |
| 배포 Secret | GitHub에 SSH 키 | 불필요 | OIDC 단기 권한 |
| S3 권한 | 이미지 쓰기 · 삭제 + 백업 버킷 | 상품 이미지 읽기 | V1 기능 범위 |
| 백업 | 매일 S3 dump, 7일 | 배포 · 스키마 변경 전 수동 dump | 출시 일정 우선 |
| 이미지 추적 | 이미지에 `git-해시` 태그 | Git 저장소에 `v{버전}` 태그 | 저장소 쪽에서 버전 ↔ 커밋 관리 |
| 감시 | CloudWatch 최소 지표 | 경보 3개 → Discord | 사용자 신고 전 인지 |
| 환경 | 운영만 | 운영 + Develop(별도 EC2 · DB · Secret) | 통합 · 부하 검증을 운영과 분리 |
| AI | 언급 없음 | 미배포, `SCHEDULING_ENABLED=false` | AI 배포 전까지 일반 기능만 운영 |

---

## 참고 자료 (공식 문서)

| 주제 | 링크 |
|---|---|
| AWS Activate (스타트업 크레딧) | https://aws.amazon.com/startups/credits |
| GCP 무료 체험 | https://cloud.google.com/free/docs/free-cloud-features |
| Azure 무료 계정 | https://azure.microsoft.com/free/ |
| EC2 온디맨드 요금 | https://aws.amazon.com/ec2/pricing/on-demand/ |
| T3 인스턴스 (기준 성능) | https://aws.amazon.com/ec2/instance-types/t3/ |
| 버스트 인스턴스 unlimited 모드 | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-unlimited-mode.html |
| ACM 연동 서비스 | https://docs.aws.amazon.com/acm/latest/userguide/acm-services.html |
| Let's Encrypt 동작 방식 | https://letsencrypt.org/how-it-works/ |
| SSM Run Command | https://docs.aws.amazon.com/systems-manager/latest/userguide/run-command.html |
| GitHub Actions OIDC → AWS | https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services |
| EC2 IAM Role | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html |
| EBS 종료 시 보존 | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/terminating-instances.html#preserving-volumes-on-termination |
| Elastic IP | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html |
| Compose 시작 순서 · healthcheck | https://docs.docker.com/compose/how-tos/startup-order/ |
| Compose 변수 필수값 | https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/ |
| Root 계정 모범 사례 | https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html |

## 변경 이력

| 변경일 | 변경 사항 |
|---|---|
| 2026-09 | 최초 설계 |
| 2026-11-28 | 실제 운영 구성(2026-09-23 배포) 기준 반영, 선택 이유 · 트레이드오프 보강, 구조도 교체 |