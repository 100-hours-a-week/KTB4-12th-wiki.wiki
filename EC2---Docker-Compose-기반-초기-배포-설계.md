# 선잘알 V1 초기 인프라 설계

> 이 문서는 선잘알 V1을 실제 사용자에게 제공하기 위해 필요한 인프라와 배포 방법을 설명한다.  
> 기술을 많이 사용하는 것보다 **제한된 인력과 비용으로 빠르게 출시하고, 핵심 기능과 사용자 데이터를 지킬 수 있는 구조**를 선택하는 데 목적이 있다.

## 목차

- [1. 설계 결론](#1-설계-결론)
- [2. 배포 목표와 제약조건](#2-배포-목표와-제약조건)
- [3. 전체 아키텍처](#3-전체-아키텍처)
- [4. 사용자 요청의 진입과 보호](#4-사용자-요청의-진입과-보호)
- [5. AWS 리소스 구성](#5-aws-리소스-구성)
- [6. Docker Compose 구성](#6-docker-compose-구성)
- [7. 배포 절차](#7-배포-절차)
- [8. 사용자 데이터 보존과 복구](#8-사용자-데이터-보존과-복구)
- [9. 컨테이너 이미지와 버전 관리](#9-컨테이너-이미지와-버전-관리)
- [10. Secret과 환경변수 관리](#10-secret과-환경변수-관리)
- [11. 운영과 롤백](#11-운영과-롤백)
- [12. 선택 이유와 수용한 한계](#12-선택-이유와-수용한-한계)

---

## 1. 설계 결론

선잘알 V1은 AWS의 단일 Public Subnet에 EC2 1대를 배치하고, EC2 내부에서 Nginx·Backend·MySQL을 Docker Compose로 실행한다.

사용자는 `peter-ktb4.cloud`로 접속한다. 모든 화면 요청과 API 요청은 Nginx가 먼저 받고, Nginx는 Frontend 정적 파일을 제공하거나 `/api` 요청을 Backend로 전달한다. 외부에 공개하는 Port는 80·443으로 제한한다.

선잘알은 로그인 Token과 이메일·친구 관계·비선호 정보·선물 이력을 다룬다. 사용자 수가 적더라도 전송 중 정보가 노출되거나 변경되면 서비스의 신뢰가 훼손되므로 HTTPS를 적용한다. Nginx가 HTTPS를 처리하고, Let's Encrypt 인증서는 필요할 때 Certbot 컨테이너를 실행하여 발급·갱신한다.

상품 이미지 파일은 S3에 저장하고 MySQL에는 상품과 이미지를 연결하는 Object Key만 저장한다. MySQL의 운영 데이터는 EBS 위의 Docker Volume에 저장하며, EC2·EBS 장애나 잘못된 데이터 변경에도 복구할 수 있도록 매일 Database Dump를 생성해 별도의 비공개 S3 Bucket에 보관한다.

이 구조는 무중단 운영과 자동 확장을 제공하지 않는다. 현재 단계에서는 그 한계를 수용하고, **V1의 핵심 흐름을 빠르게 공개하여 실제 사용자에게 검증받는 것**을 우선한다.

### 최종 구성

| 영역 | 선택 | 해결하려는 문제 |
|---|---|---|
| Cloud | AWS | 담당자의 기존 경험과 Credit을 활용해 출시 준비 시간을 줄인다. |
| Network | 단일 AZ·단일 Public Subnet | 현재 규모에서 불필요한 Network 비용과 구성을 줄인다. |
| Domain | `peter-ktb4.cloud` | 사용자가 기억하고 다시 접속할 수 있는 고정 주소를 제공한다. |
| 진입점 | Route 53 → Elastic IP → Nginx | 화면과 API의 외부 진입점을 하나로 통일한다. |
| Compute | EC2 1대 | 현재 예상 요청량을 단순한 구조로 처리한다. |
| Frontend | Nginx에서 정적 파일 제공 | 별도 Frontend Hosting 구성을 추가하지 않는다. |
| HTTPS | Nginx + Let's Encrypt + Certbot | 사용자 정보와 인증 Token의 전송 구간을 보호한다. |
| Application | Backend 컨테이너 | 핵심 비즈니스 기능을 실행한다. |
| Database | MySQL 컨테이너 | 회원·친구·선물 등 관계형 데이터를 저장한다. |
| 운영 데이터 | EBS 기반 Docker Volume | 컨테이너 재생성과 데이터 수명을 분리한다. |
| 상품 이미지 | S3 상품 이미지 Bucket | 이미지 파일을 Database·EC2와 분리한다. |
| Database 백업 | 별도의 비공개 S3 Backup Bucket | EC2·EBS와 다른 위치에 복구 수단을 보관한다. |
| Container Image 저장소 | Docker Hub Public Repository | EC2의 Image Pull 인증을 제거하고 팀이 익숙한 방식으로 빠르게 배포한다. |
| AWS 사람 접근 | Root 계정 1개 | V1에서는 Cloud 담당자 1명만 AWS를 운영한다. |
| AWS 서버 접근 | EC2 Instance Role | Root 인증정보를 서버에 저장하지 않고 S3에 접근한다. |
| 배포 | GitHub Actions + Docker Compose | 반복 배포와 롤백 절차를 일정하게 유지한다. |

---

## 2. 배포 목표와 제약조건

### 2.1 배포 목표

V1의 목표는 다음 핵심 흐름을 외부 사용자가 실제 환경에서 이용할 수 있도록 제공하는 것이다.

```text
회원가입
→ 비선호 카테고리 설정
→ 친구 검색 및 추가
→ 선물할 사용자 선택
→ 상품 탐색
→ 선물 보내기
→ 선물 이력 생성 및 조회
```

이를 위해 다음 네 가지를 우선한다.

1. 핵심 사용자 흐름이 실제 환경에서 끝까지 동작해야 한다.
2. 로그인 정보와 사용자 데이터가 통신 과정에서 보호되어야 한다.
3. 컨테이너나 인스턴스 장애 후에도 사용자 데이터를 보존하거나 복구할 수 있어야 한다.
4. 클라우드 담당자 1명이 배포와 장애 대응을 수행할 수 있어야 한다.

### 2.2 현재 제약조건

| 조건 | 현재 상황 | 설계에 반영한 내용 |
|---|---|---|
| 출시 단계 | 실제 운영 전인 V1 | 핵심 기능 검증에 필요하지 않은 확장 구조를 제외한다. |
| 초기 사용자 | 접근 가능 사용자 상한 약 250명 | 단일 EC2로 시작한다. |
| 예상 요청량 | 하루 약 630회로 추정 | Load Balancer와 Auto Scaling을 구성하지 않는다. |
| 운영 인력 | 클라우드 담당자 1명 | Docker Compose로 실행과 복구 방식을 통일한다. |
| AWS 접근 | 현재는 Cloud 담당자만 접근 | V1에서는 Root 계정으로 직접 관리하고 팀원별 인간용 IAM 계정은 생성하지 않는다. |
| 비용 | 월 30만 원과 Cloud Credit | 현재 문제를 해결하는 리소스만 사용한다. |
| 사용자 데이터 | 회원·친구·비선호·선물 이력 저장 | 영속화와 별도 백업을 구성한다. |
| 가용성 | 24시간 무중단 운영이 필수는 아님 | 단일 인스턴스 장애 위험과 배포 중단을 수용한다. |

### 2.3 예상 요청량을 판단에 사용한 방법

V1의 DAU를 약 35명, 사용자 1명이 하루에 발생시키는 Backend 요청을 평균 18회로 가정하면 하루 약 630개의 요청이 발생한다.

현재는 특정 시간대에 요청이 집중된다는 운영 데이터가 없으므로 이를 하루 전체로 나누면 평균 요청량은 약 `0.007 RPS`이다.

```text
35명 × 18회 = 하루 약 630회
630회 ÷ 86,400초 ≈ 평균 0.007 RPS
```

실제 순간 RPS는 평균보다 높을 수 있지만, 현재는 피크 시간대와 동시 사용자 수를 산정할 근거가 없다. 따라서 임의의 Peak RPS를 설정하여 확장 구조를 미리 구성하지 않는다.

이 수치는 EC2 사양을 확정하기 위한 성능 기준이 아니라, **현재 V1에서 트래픽 규모가 우선적으로 해결해야 할 문제가 아니라는 판단 근거**로 사용한다. 배포 이후 실제 요청량과 응답시간을 측정하고, 필요할 때 부하 테스트를 통해 다시 검토한다.

---

## 3. 전체 아키텍처

```mermaid
flowchart TD
    U["사용자 브라우저"]
    DNS["Route 53<br/>peter-ktb4.cloud"]
    EIP["Elastic IP"]

    subgraph VPC["AWS VPC"]
        subgraph PUB["Public Subnet · Single AZ"]
            subgraph EC2["EC2 · Docker Compose"]
                NG["Nginx<br/>Frontend · HTTPS · Reverse Proxy"]
                API["Backend"]
                DB["MySQL"]
                CERT["Certbot<br/>필요할 때 실행"]
            end
            EBS["Root EBS<br/>Docker Volume"]
        end
    end

    IMG["S3<br/>상품 이미지"]
    BK["S3<br/>Database Backup"]

    U --> DNS
    DNS --> EIP
    EIP --> NG
    NG -->|"Frontend 정적 파일"| U
    NG -->|"/api"| API
    API --> DB
    DB --> EBS
    DB -->|"이미지 Object Key"| API
    API -->|"이미지 주소"| U
    U -->|"HTTPS 이미지 조회"| IMG
    API -->|"이미지 등록 · 삭제"| IMG
    DB -. "매일 백업 파일 생성" .-> BK
    CERT -. "인증서 발급 · 갱신" .-> NG
```

### 사용자가 서비스를 이용하는 경로

```text
사용자
→ peter-ktb4.cloud
→ Elastic IP
→ Nginx
→ Frontend 또는 Backend
```

사용자는 하나의 Domain으로 화면과 API에 접근한다. Backend와 MySQL은 외부에 직접 공개하지 않는다.

### 사용자 데이터가 저장되는 경로

```text
회원·친구·비선호·선물 이력
→ MySQL
→ Docker Volume
→ EC2의 Root EBS
```

상품 이미지 파일은 크기가 크고 상품 데이터와 수명이 다르므로 S3에 저장한다. MySQL에는 이미지 파일 대신 S3 Object Key를 저장하여 상품과 이미지의 관계만 관리한다.

상품 이미지는 사용자에게 공개되는 정보이므로 상품 이미지 Bucket에는 객체 조회 권한만 허용한다. 이미지 등록·수정·삭제는 사용자가 S3에 직접 수행하지 않고, EC2 IAM Role을 사용하는 Backend만 수행한다. Database Backup Bucket은 상품 이미지 Bucket과 분리하고 외부 접근을 모두 차단한다.

### 장애 후 복구하는 경로

```text
컨테이너 장애
→ Docker Volume의 데이터를 사용하여 재실행

EC2·EBS 장애 또는 잘못된 데이터 변경
→ S3의 Database Backup으로 복구
```

---

## 4. 사용자 요청의 진입과 보호

### 4.1 하나의 진입점을 사용하는 이유

화면과 API를 서로 다른 서비스에 나누면 배포 대상, Domain, 인증서와 오류 확인 위치가 늘어난다. 현재 운영 담당자는 1명이므로 V1에서는 Nginx를 하나의 진입점으로 사용한다.

1. 사용자가 `peter-ktb4.cloud`에 접속한다.
2. Route 53이 Domain을 EC2의 Elastic IP로 연결한다.
3. Nginx가 모든 외부 요청을 받는다.
4. 화면 요청에는 Frontend 정적 파일을 반환한다.
5. `/api` 요청은 Backend 컨테이너로 전달한다.

### 4.2 HTTPS가 필요한 이유

선잘알은 다음 정보를 브라우저와 서버 사이에서 주고받는다.

- 로그인 정보와 인증 Token
- 이메일과 친구 관계
- 비선호 카테고리
- 보낸 선물과 받은 선물 이력

HTTP에서는 통신 내용이 노출되거나 중간에서 변경될 수 있다. 사용자 수가 적더라도 한 사용자의 인증 Token이나 개인정보가 노출되면 서비스의 핵심 신뢰가 훼손된다.

따라서 확장 기술인 Load Balancer와 CloudFront는 제외하지만, 사용자 정보를 보호하기 위한 HTTPS는 적용한다.

```text
Nginx
→ 실제 HTTPS 요청 처리

Certbot
→ Let's Encrypt 인증서 발급·갱신
→ 필요할 때만 일회성 컨테이너로 실행
```

Certbot은 사용자 요청 경로에 포함되지 않으며 상시 실행하지 않는다.

### 4.3 외부 공개 범위

| Port | 용도 | 허용 대상 |
|---:|---|---|
| 80 | 인증서 검증 및 HTTPS 전환 | 전체 인터넷 |
| 443 | HTTPS 화면 및 API 요청 | 전체 인터넷 |
| 22 | 초기 설정과 장애 대응 | 관리자 IP만 허용 |

Backend와 MySQL Port는 Docker 내부 Network에서만 사용하고 외부에 공개하지 않는다.

---

## 5. AWS 리소스 구성

### 5.1 사용하는 리소스

| 서비스에서 필요한 것 | 선택 | 선택 이유 |
|---|---|---|
| 사용자가 접속할 고정 주소 | Route 53·Elastic IP | Domain과 EC2의 주소를 안정적으로 연결한다. |
| 핵심 기능을 실행할 공간 | EC2 1대 | 현재 규모에서 여러 인스턴스를 운영할 이유가 없다. |
| 서비스 데이터 유지 | Root EBS·Docker Volume | 컨테이너를 재생성해도 MySQL 데이터를 이어서 사용한다. |
| 상품 이미지 보관 | S3 상품 이미지 Bucket | 이미지 파일을 MySQL과 EC2에서 분리한다. |
| 장애 후 데이터 복구 | S3 Backup Bucket | 운영 데이터와 다른 위치에 복구 수단을 보관한다. |
| 배포 이미지 보관 | Docker Hub Public Repository | 별도의 Pull 권한과 인증정보 관리 없이 EC2가 배포 이미지를 가져오게 한다. |
| 최소 상태 확인 | CloudWatch | 장애 원인을 확인하는 데 필요한 지표만 본다. |

S3는 용도가 다른 두 Bucket으로 분리한다.

| Bucket | 공개 범위 | 이유 |
|---|---|---|
| 상품 이미지 Bucket | 상품 이미지 조회만 허용 | 사용자가 상품 화면에서 이미지를 볼 수 있어야 한다. |
| Database Backup Bucket | 외부 공개 차단 | 사용자 데이터가 포함된 복구 파일을 보호해야 한다. |

### 5.2 EC2 생성 시 함께 결정할 항목

EC2를 생성하면 운영체제를 담은 Root EBS는 함께 생성된다. 이 설계에서는 별도의 Database용 EBS를 추가하지 않고, Root EBS 위에 Docker Volume을 만들어 MySQL 데이터를 저장한다.

EC2를 종료할 때 Root EBS가 함께 삭제되면 복구 시간이 길어질 수 있으므로 `Delete on termination`을 해제한다. 실수로 남겨진 EBS가 계속 비용을 발생시키지 않도록 리소스 목록과 삭제 여부를 함께 관리한다.

Elastic IP는 EC2 생성 시 자동으로 할당되는 일반 Public IP와 다르다. Domain이 가리키는 주소가 EC2 Stop·Start 이후 변경되지 않도록 Elastic IP를 별도로 할당하고 EC2에 연결한다.

```text
EC2 생성
├─ Root EBS: 생성 과정에서 함께 설정
└─ Elastic IP: 생성 후 별도로 할당·연결
```

### 5.3 V1에서 제외하는 리소스

| 제외 항목 | 현재 제외하는 이유 |
|---|---|
| Application Load Balancer | 연결할 EC2가 1대뿐이며 Nginx가 진입점을 담당한다. |
| Auto Scaling Group | 자동 확장이 필요하다는 운영 데이터가 없다. |
| RDS | Database 가용성보다 낮은 비용과 단순한 복구 절차를 우선한다. |
| ElastiCache | Cache로 해결해야 할 병목이 확인되지 않았다. |
| NAT Gateway·Private Subnet | 현재 규모에서는 비용과 Network 구성이 늘어난다. |
| CloudFront | 사용자·이미지 요청량이 적어 CDN 성능보다 관리 대상 증가의 영향이 크다. |
| ACM | Nginx에서 Let's Encrypt 인증서를 사용한다. |
| 무중단 배포 구조 | 짧은 배포 중단보다 빠른 출시와 단순한 롤백을 우선한다. |

제외는 해당 기술이 필요 없다는 뜻이 아니라, **현재 해결해야 할 문제보다 도입 비용과 운영 복잡도가 크다는 판단**이다.

### 5.4 AWS 접근 방식

V1에서는 AWS를 실제로 운영하는 사람이 Cloud 담당자 1명이다. 사용하지 않는 팀원의 IAM 계정을 미리 만들면 배포에 직접 도움이 되지 않으면서 관리 대상만 늘어난다. 따라서 초기에는 팀원별 인간용 IAM 계정을 생성하지 않고, Cloud 담당자가 Root 계정으로 AWS를 직접 관리한다.

이는 Root 계정 사용이 일반적인 운영에 적합해서가 아니라, **한 명이 빠르게 V1을 배포해야 하는 현재 제약에서 한시적으로 선택한 방식**이다. Root 계정은 권한 범위를 제한할 수 없으므로 오조작과 인증정보 노출이 계정 전체의 사고로 이어질 수 있는 한계를 수용한다.

인간의 AWS 접근과 Application의 AWS 접근은 분리한다. Backend의 상품 이미지 관리와 Database 백업은 자동으로 S3에 접근해야 하므로, EC2에는 해당 Bucket에 필요한 권한만 가진 Instance Role을 부여한다. 이 Role은 팀원의 AWS 계정이 아니며, Root Access Key를 EC2에 저장하지 않기 위한 서버용 권한이다.

| 운영 규칙 | V1 적용 방식 |
|---|---|
| AWS Console 관리 | Cloud 담당자가 Root 계정으로 수행한다. |
| Root 인증 보호 | MFA를 적용하고 인증정보를 팀원과 공유하지 않는다. |
| Root Access Key | 생성하지 않고 EC2·GitHub Actions·Source Code에 저장하지 않는다. |
| EC2의 S3 접근 | 상품 이미지와 백업 Bucket에만 접근하는 Instance Role을 사용한다. |
| 팀원의 AWS 접근 | 초기에는 제공하지 않고, 실제 운영 필요가 생기면 재검토한다. |

---

## 6. Docker Compose 구성

### 6.1 Docker Compose를 사용하는 이유

Cloud 담당자 1명이 Nginx·Backend·MySQL을 서로 다른 방식으로 설치하고 관리하면 배포와 복구 과정이 달라진다. Docker Compose를 사용하면 실행 순서와 환경변수, Network와 Volume을 하나의 파일에서 관리할 수 있다.

즉, Docker Compose의 목적은 많은 컨테이너를 사용하는 것이 아니라 **누가 작업하더라도 동일한 명령으로 서비스를 다시 실행할 수 있게 하는 것**이다.

### 6.2 컨테이너 명세

| 컨테이너 | 서비스에서 맡는 역할 | 실행 방식 |
|---|---|---|
| `nginx` | Frontend 제공, HTTPS 처리, API 전달 | 상시 실행 |
| `backend` | 인증·친구·상품·선물 기능 제공 | 상시 실행 |
| `database` | 사용자와 선물 관련 상태 저장 | 상시 실행 |
| `certbot` | HTTPS 인증서 발급·갱신 | 필요할 때 일회성 실행 |

Frontend 빌드 결과물은 Nginx 이미지에 포함한다. 상품 이미지는 서비스 배포와 관계없이 유지되어야 하므로 Nginx 이미지에 포함하지 않고 S3에 저장한다.

### 6.3 Compose 파일

```yaml
services:
  nginx:
    image: ${FRONTEND_IMAGE}
    container_name: seonjalal-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./certbot/conf:/etc/letsencrypt:ro
      - ./certbot/www:/var/www/certbot:ro
    depends_on:
      backend:
        condition: service_healthy
    networks:
      - service-network

  backend:
    image: ${BACKEND_IMAGE}
    container_name: seonjalal-backend
    restart: unless-stopped
    env_file:
      - .env
    expose:
      - "${BACKEND_PORT}"
    depends_on:
      database:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:${BACKEND_PORT}/actuator/health"]
      interval: 30s
      timeout: 5s
      retries: 5
    networks:
      - service-network

  database:
    image: mysql:8.4
    container_name: seonjalal-database
    restart: unless-stopped
    environment:
      MYSQL_DATABASE: ${DB_NAME}
      MYSQL_USER: ${DB_USER}
      MYSQL_PASSWORD: ${DB_PASSWORD}
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
    volumes:
      - db-data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-p${DB_ROOT_PASSWORD}"]
      interval: 10s
      timeout: 5s
      retries: 10
    networks:
      - service-network

  certbot:
    image: ${CERTBOT_IMAGE}
    volumes:
      - ./certbot/conf:/etc/letsencrypt
      - ./certbot/www:/var/www/certbot

networks:
  service-network:
    driver: bridge

volumes:
  db-data:
```

코드 안에는 설정을 읽는 데 필요한 내용만 남기고, 선택 이유는 다음 표에서 설명한다.

| 설정 | 서비스 운영에서의 의미 |
|---|---|
| Nginx의 `80:80`, `443:443` | 사용자 요청이 들어오는 Port만 공개한다. |
| Backend의 `expose` | Backend에 직접 접근하지 못하게 하고 Nginx를 통해서만 호출한다. |
| `service-network` | 외부에 Port를 공개하지 않고 컨테이너끼리 통신한다. |
| `db-data` | MySQL 컨테이너를 재생성해도 데이터를 이어서 사용한다. |
| 인증서 경로의 `:ro` | Nginx가 인증서를 읽기만 하고 변경하지 못하게 한다. |
| `healthcheck` | 배포 후 서비스가 실제 요청을 받을 준비가 됐는지 확인한다. |
| `restart: unless-stopped` | 관리자가 중지하지 않은 비정상 종료에서 자동으로 재시작한다. |

---

## 7. 배포 절차

### 7.1 최초 배포

1. VPC와 Public Subnet을 생성하고 Internet Gateway를 연결한다.
2. 80·443과 관리자 IP의 22번만 허용하는 Security Group을 생성한다.
3. EC2와 Root EBS를 생성하고 `Delete on termination`을 해제한다.
4. Elastic IP를 할당하여 EC2에 연결한다.
5. Route 53에서 `peter-ktb4.cloud`의 A Record를 Elastic IP에 연결한다.
6. EC2에 Docker와 Docker Compose Plugin을 설치한다.
7. EC2가 상품 이미지와 Database 백업 Bucket에 접근할 수 있도록 필요한 권한의 Instance Role을 연결한다.
8. 상품 이미지용 S3 Bucket과 Database 백업용 비공개 S3 Bucket을 분리하여 생성한다.
9. Docker Hub에 Frontend·Backend용 Public Repository를 생성한다.
10. Frontend와 Backend 이미지를 빌드하여 버전 Tag와 함께 Docker Hub에 저장한다.
11. Nginx를 HTTP 설정으로 먼저 실행하고 Certbot으로 인증서를 발급한다.
12. Nginx에 HTTPS와 HTTP→HTTPS 전환을 적용한다.
13. MySQL·Backend·Nginx를 실행한다.
14. 핵심 사용자 흐름과 데이터 저장을 확인한다.

### 7.2 인증서 최초 발급과 갱신

인증서가 없는 상태에서 Nginx가 HTTPS 인증서를 참조하면 실행에 실패할 수 있다. 최초 1회는 HTTP 설정으로 Nginx를 실행한 뒤 Certbot으로 인증서를 발급하고 HTTPS 설정을 적용한다.

```bash
docker compose run --rm certbot certonly \
  --webroot \
  --webroot-path /var/www/certbot \
  --email <관리자 이메일> \
  --agree-tos \
  --no-eff-email \
  -d peter-ktb4.cloud

docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Certbot은 상시 실행하지 않는다. 일정한 주기로 갱신 여부를 확인하고, 인증서가 갱신된 경우 Nginx를 Reload한다.

```bash
docker compose run --rm certbot renew
docker compose exec nginx nginx -s reload
```

### 7.3 반복 배포

```text
코드 변경
→ 테스트
→ Frontend·Backend 이미지 빌드
→ 버전과 Git Commit 기록
→ Docker Hub Push
→ EC2에서 새 이미지 Pull
→ Docker Compose 재실행
→ Health Check
→ 핵심 사용자 흐름 확인
```

EC2에서는 다음 순서로 배포한다.

```bash
docker compose config
docker compose pull
docker compose up -d
docker compose ps
docker compose logs --tail=100 backend
```

### 7.4 배포 완료 기준

- `peter-ktb4.cloud`에서 Frontend 화면이 열린다.
- HTTP 접속이 HTTPS로 전환된다.
- 회원가입과 로그인이 정상적으로 완료된다.
- 친구 검색과 추가가 정상적으로 동작한다.
- 비선호 카테고리가 상품 탐색 결과에 반영된다.
- 상품 이미지가 S3에서 정상적으로 표시된다.
- 선물하기 이후 선물 이력이 생성된다.
- 컨테이너 재시작 후에도 MySQL 데이터가 유지된다.
- Database Backup 파일이 S3에 생성되고 복원된다.

---

## 8. 사용자 데이터 보존과 복구

### 8.1 세 가지 저장 수단의 역할

사용자 데이터는 단순히 저장하는 것에서 끝나지 않는다. 장애 범위에 따라 다른 복구 수단이 필요하다.

| 저장 수단 | 보호하는 상황 | 보호하지 못하는 상황 |
|---|---|---|
| Docker Volume | MySQL 컨테이너 재시작·재생성 | Volume 삭제, EBS 장애, 잘못된 데이터 변경 |
| Root EBS | EC2 Stop·Start, 컨테이너 장애 | EBS 삭제·손상, 잘못된 데이터 변경 |
| MySQL Dump + S3 | EC2·EBS 장애, 과거 데이터 복원 | 백업 이후 새로 생성된 데이터 |

Docker Volume은 백업이 아니라 컨테이너와 데이터의 수명을 분리하는 영속화 수단이다. Volume의 실제 파일은 EC2의 Root EBS에 저장된다.

```text
MySQL의 /var/lib/mysql
→ Docker Volume의 db-data
→ EC2 Linux 파일시스템
→ Root EBS
```

### 8.2 Database Dump가 필요한 이유

Database Dump는 MySQL의 Table 구조와 데이터를 다시 생성할 수 있는 파일로 추출하는 작업이다.

```text
MySQL 운영 데이터
→ 매일 Dump 생성
→ gzip 압축
→ 비공개 S3 Backup Bucket에 업로드
```

EBS에 운영 데이터와 백업을 함께 두면 EBS가 삭제되었을 때 둘을 동시에 잃는다. 따라서 Backup 파일은 EC2·EBS와 다른 장애 범위인 S3에 보관한다.

```text
Root EBS
└─ 현재 운영 중인 MySQL 데이터

S3 Backup Bucket
└─ 날짜별 MySQL Dump 파일
```

또한 사용자가 실수로 데이터를 삭제하면 EBS에는 삭제된 최신 상태가 저장된다. 이 경우 삭제 이전 시점의 Dump가 있어야 복구할 수 있다.

### 8.3 백업 정책

- 매일 1회 MySQL Dump를 생성한다.
- 파일명에 생성 날짜와 시간을 포함한다.
- Backup Bucket은 외부에 공개하지 않는다.
- 최근 7일의 백업을 보관한다.
- 백업 실패 여부를 확인할 수 있도록 실행 결과를 기록한다.
- 출시 전 최소 1회 실제 복원 테스트를 수행한다.

백업은 파일이 존재하는 것으로 완료되지 않는다. 새 MySQL 컨테이너에 복원하여 회원·친구·선물 이력이 정상적으로 조회되는 것을 확인해야 한다.

### 8.4 복구 순서

1. 컨테이너·EC2·EBS 중 어느 범위에서 장애가 발생했는지 확인한다.
2. Docker Volume이 남아 있으면 같은 Volume을 연결하여 MySQL을 재실행한다.
3. 기존 EBS를 사용할 수 있으면 새 EC2에 연결하여 데이터를 확인한다.
4. EBS를 사용할 수 없으면 새 MySQL 환경을 생성한다.
5. S3에서 가장 최근의 정상 Dump를 내려받아 복원한다.
6. 회원·친구·선물 이력과 핵심 사용자 흐름을 확인한다.

---

## 9. 컨테이너 이미지와 버전 관리

### 9.1 Docker Hub를 선택한 이유

V1에서는 Frontend와 Backend Image를 Docker Hub Public Repository에 보관한다.

ECR을 사용하면 AWS 권한과 Container Image 권한을 통합할 수 있지만, 현재는 Cloud 담당자 1명이 전체 인프라를 운영하고 다른 팀원이 AWS에 접근할 일이 거의 없다. 따라서 권한 통합으로 얻는 이점보다 팀이 이미 알고 있는 Docker Hub를 이어서 사용하는 편이 더 빠르다고 판단했다.

Repository를 Private으로 운영하면 배포 이미지의 열람을 제한할 수 있지만, 현재는 Source Code와 배포 결과물을 반드시 비공개로 관리해야 하는 사업·계약상 요구가 없다. 반면 Private Repository를 사용하면 EC2의 Pull용 Access Token과 로그인 상태를 추가로 관리해야 한다.

따라서 초기에는 Public Repository를 사용하여 EC2가 별도의 Pull 인증 절차 없이 버전이 명시된 Image를 가져오게 한다. 이 선택은 Repository 공개가 보안상 더 우수해서가 아니라, **현재 서비스에 필요하지 않은 인증과 권한 관리를 제거하여 V1 배포를 단순화하기 위한 결정**이다.

Docker Hub Public Repository 사용은 다음과 같은 현재 조건을 기준으로 한다.

- 배포 이미지의 수와 용량이 작다.
- 배포 빈도와 EC2의 Image Pull 횟수가 많지 않다.
- 팀이 Docker Hub 사용 방법에 익숙하다.
- AWS에 별도의 ECR Repository와 배포 인증 절차를 추가하지 않는다.
- 배포 이미지를 비공개로 보호해야 할 명확한 요구가 없다.

Public Repository를 사용하더라도 실행 중인 Backend와 MySQL이 외부에 공개되는 것은 아니다. 실제 서비스에서는 Nginx만 외부 진입점으로 허용하고 Backend·MySQL은 Docker 내부 Network로 제한한다. Repository의 공개 여부와 운영 데이터의 접근 제어는 서로 다른 문제로 구분한다.

### 9.2 버전 규칙

Container Image Tag는 다음 형식을 사용한다.

```text
MAJOR.MINOR.PATCH
```

| 구분 | 선잘알의 증가 기준 | 예시 |
|---|---|---|
| MAJOR | V1·V2·V3 제품 출시 단계 변경 | `1.3.2 → 2.0.0` |
| MINOR | 해당 단계 안에서 새로운 기능 추가 | `1.2.3 → 1.3.0` |
| PATCH | 기존 기능의 오류 수정 | `1.3.0 → 1.3.1` |

예시는 다음과 같다.

```text
1.0.0  V1 최초 출시
1.0.1  로그인 오류 수정
1.1.0  V1에 알림 기능 추가
1.1.1  알림 오류 수정

2.0.0  V2 최초 출시
2.1.0  V2에 새로운 추천 필터 추가
2.1.1  추천 결과 오류 수정
```

이 정책은 API 호환성만을 기준으로 하는 엄격한 Semantic Versioning보다 팀의 제품 출시 단계를 우선한 규칙이다. 팀원이 같은 기준으로 버전을 올릴 수 있도록 이 차이를 명시한다.

### 9.3 Git Commit 추적

버전만으로는 어떤 Source Code로 이미지를 만들었는지 정확히 찾기 어렵다. 따라서 제품 버전과 Git Commit Hash를 함께 기록한다.

```text
seonjalal-frontend:1.1.0
seonjalal-frontend:git-a1b2c3d

seonjalal-backend:1.1.0
seonjalal-backend:git-e4f5g6h
```

같은 이미지에 제품 버전과 Commit Tag를 함께 부여하고, 이미 발행한 Tag는 덮어쓰지 않는다. `latest`는 운영 배포 기준으로 사용하지 않는다.

이 기록을 통해 배포 장애가 발생했을 때 문제가 생긴 코드와 직전 정상 이미지를 빠르게 찾을 수 있다.

---

## 10. Secret과 환경변수 관리

### 10.1 보호 대상

다음 값이 Source Code나 공개 문서에 포함되면 외부 사용자가 Database나 사용자 권한에 접근할 수 있다.

- Database 사용자와 비밀번호
- JWT Secret
- OAuth Client Secret
- 외부 API Key
- HTTPS 인증서 개인 키

따라서 일반 설정과 Secret을 분리한다.

| 구분 | 예시 | 저장 위치 |
|---|---|---|
| 공개 가능한 설정 | 실행 환경, Backend Port, S3 이미지 Base URL | Compose 또는 일반 환경변수 |
| 배포 Secret | Docker Hub Push용 Access Token·EC2 SSH Key | GitHub Actions Secret |
| Application Secret | JWT Secret, OAuth Client Secret | EC2의 `.env` |
| Database Secret | DB 사용자·비밀번호 | EC2의 `.env` |
| AWS 사람 권한 | AWS 리소스 생성·변경 | Root 계정·MFA |
| AWS 서버 권한 | S3 상품 이미지·백업 접근 | EC2 Instance Role |
| HTTPS 인증서 | 인증서와 개인 키 | EC2의 Certbot Volume |

운영 `.env`는 Git의 추적 대상에서 제외하고, EC2에서 소유자만 읽을 수 있도록 제한한다.

```bash
chmod 600 .env
```

Let's Encrypt 인증서와 개인 키도 Source Code나 Container Image에 포함하지 않는다.

### 10.2 Public Image와 Secret을 분리하는 방법

Public Repository를 사용한다는 것은 Secret을 공개한다는 뜻이 아니다. Container Image에는 Application 실행에 필요한 파일만 포함하고, Secret은 배포·실행 시점에 별도로 제공한다.

- `.env`를 Git에 Commit하지 않는다.
- `.dockerignore`에 `.env`를 추가하여 Image Build 대상에서 제외한다.
- Dockerfile에서 `.env`를 `COPY`하지 않는다.
- Database·JWT·OAuth Secret은 EC2의 `.env`를 통해 Container 실행 시 주입한다.
- Docker Hub Token은 GitHub Actions가 Image를 Push하는 데만 사용한다.
- AWS Access Key를 Image나 `.env`에 넣지 않고 EC2 Instance Role을 사용한다.
- Frontend 빌드 결과는 사용자 Browser에 전달되므로 Frontend 환경변수에는 Secret을 넣지 않는다.

---

## 11. 운영과 롤백

### 11.1 최소 확인 항목

V1에서는 많은 지표를 수집하는 것보다, 사용자 불편과 데이터 소실로 이어질 수 있는 상태를 먼저 확인한다.

| 확인 항목 | 서비스에서 확인하려는 문제 |
|---|---|
| Frontend 접속과 HTTPS | 사용자가 안전하게 화면에 진입할 수 있는가 |
| Backend Health Check | 핵심 기능이 요청을 받을 수 있는가 |
| Nginx 4xx·5xx | 사용자 요청이 반복적으로 실패하고 있는가 |
| EC2 CPU·Memory | 단일 인스턴스의 자원이 부족한가 |
| EBS 사용률 | 저장 공간 부족으로 DB가 중단될 위험이 있는가 |
| Container 상태 | 비정상 종료와 반복 재시작이 발생하는가 |
| 인증서 만료일 | HTTPS 자동 갱신이 실패했는가 |
| S3 상품 이미지 | 사용자가 상품 이미지를 정상적으로 볼 수 있는가 |
| Database Backup | 복구 가능한 최신 백업이 존재하는가 |

CloudWatch에는 이 판단에 필요한 최소 지표만 수집한다. 실제 장애 대응에 사용하지 않는 로그를 장기간 보관하지 않는다.

### 11.2 배포 실패 시 롤백

1. Health Check와 핵심 사용자 흐름에서 문제가 발생한 대상을 확인한다.
2. Frontend 또는 Backend Image Tag를 직전 정상 버전으로 변경한다.
3. Docker Compose로 이전 이미지를 실행한다.
4. HTTPS·로그인·상품 탐색·선물 이력을 다시 확인한다.

```bash
docker compose pull
docker compose up -d
docker compose ps
```

Database Schema가 변경된 배포는 Image만 되돌려도 복구되지 않을 수 있다. 되돌리기 어려운 Migration 전에는 Database Dump를 생성하고, 기존 버전과 호환되는 순서로 변경한다.

### 11.3 배포 중단에 대한 결정

V1은 Frontend와 Backend를 각각 하나의 컨테이너로 실행하므로 재배포 중 짧은 서비스 중단이 발생할 수 있다.

현재는 사용자가 거의 없고 24시간 무중단 운영을 약속하지 않는다. 따라서 Blue-Green이나 Canary 환경을 추가하는 대신, 배포 전 검증과 직전 이미지로의 수동 롤백을 준비한다.

---

## 12. 선택 이유와 수용한 한계

| 서비스 관점의 결정 | 현재 선택 | 수용한 한계 |
|---|---|---|
| 빠르게 외부에 공개한다. | 단일 Public Subnet과 EC2 1대 | EC2 장애 시 전체 서비스가 중단된다. |
| 한 명이 운영할 수 있게 한다. | Docker Compose로 실행 방식을 통일 | 독립적인 확장과 장애 격리에 한계가 있다. |
| 사용자 요청을 단순하게 관리한다. | Nginx가 Frontend와 API의 단일 진입점 담당 | Nginx 장애 시 화면과 API에 모두 접근할 수 없다. |
| 사용자 정보를 전송 중 보호한다. | Let's Encrypt 기반 HTTPS 적용 | 인증서 갱신 상태를 직접 관리해야 한다. |
| 상품 이미지를 서비스 배포와 분리한다. | 이미지 파일은 S3, Object Key는 MySQL에 저장 | S3 객체와 MySQL 정보의 정합성을 관리해야 한다. |
| 컨테이너 장애 후 데이터를 유지한다. | EBS 기반 Docker Volume 사용 | EBS 장애와 잘못된 데이터 변경은 막지 못한다. |
| 인스턴스 장애 후 데이터를 복구한다. | MySQL Dump를 별도의 S3에 보관 | 마지막 백업 이후의 데이터는 복구하지 못할 수 있다. |
| 익숙한 방식으로 배포 준비 시간을 줄인다. | Docker Hub Public Repository 사용 | 배포 Image와 내부 구조를 외부에서 다운로드해 확인할 수 있다. |
| 현재 운영 인력에 맞게 AWS 접근 구조를 단순화한다. | Cloud 담당자가 Root 계정으로 직접 관리 | 권한 제한이 불가능하여 오조작·탈취 시 AWS 계정 전체에 피해가 발생할 수 있다. |
| 출시를 늦추지 않는다. | CloudFront·ALB·RDS·Auto Scaling 제외 | 높은 가용성과 자동 확장을 제공하지 않는다. |
| 문제가 생기면 빠르게 정상 버전으로 돌아간다. | 버전 Tag와 Commit Hash 기반 수동 롤백 | 장애 탐지와 복구가 자동화되지 않는다. |

이 설계는 장애가 발생하지 않는 구조가 아니다. 현재 서비스가 감당해야 할 위험과 아직 해결하지 않아도 되는 문제를 구분하고, **구조를 단순하게 유지하면서 사용자 정보 보호와 데이터 복구 수단을 확보한 V1 배포 구조**이다.
