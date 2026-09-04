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
- [7. 사용자 데이터 보존과 복구](#7-사용자-데이터-보존과-복구)
- [8. 컨테이너 이미지와 버전 관리](#8-컨테이너-이미지와-버전-관리)
- [9. Secret과 환경변수 관리](#9-secret과-환경변수-관리)
- [10. 운영과 롤백](#10-운영과-롤백)
- [11. 선택 이유와 수용한 한계](#11-선택-이유와-수용한-한계)

---

## 1. 설계 결론

> **선잘알 V1은 AWS 단일 Public Subnet의 EC2 1대에서 Nginx·Backend·MySQL을 Docker Compose로 실행한다.**  
> 빠른 출시와 운영 단순성을 우선하되, HTTPS와 별도 백업으로 사용자 정보와 운영 데이터를 보호한다.

### 최종 구성

| 구분 | 선택 | 역할 |
|---|---|---|
| 사용자 진입 | `peter-ktb4.cloud` → Route 53 → Elastic IP → Nginx | 화면과 API의 외부 진입점을 하나로 통일한다. |
| 서버 실행 | EC2 1대 + Docker Compose | Nginx, Backend, MySQL을 단일 서버에서 실행한다. |
| 요청 처리 | Nginx | Frontend 정적 파일을 제공하고, `/api` 요청을 Backend로 전달한다. |
| 외부 공개 | 80, 443 Port만 공개 | Backend와 MySQL의 직접 접근을 차단한다. |
| 통신 보호 | Nginx + Let's Encrypt + Certbot | 로그인 Token과 사용자 정보가 HTTPS로 전송되도록 한다. |
| 운영 데이터 | MySQL + EBS 기반 Docker Volume | 컨테이너를 다시 생성해도 운영 데이터를 유지한다. |
| 상품 이미지 | S3 상품 이미지 Bucket | 이미지 파일을 EC2·Database와 분리해 저장한다. |
| Database 백업 | 비공개 S3 Backup Bucket | EC2·EBS 장애와 잘못된 데이터 변경에 대비한다. |
| 배포 | GitHub Actions + Docker Compose | 반복 배포와 수동 롤백 절차를 일관되게 유지한다. |

### 데이터 보호와 복구

- MySQL에는 회원, 친구 관계, 비선호 정보, 선물 이력을 저장한다.
- 상품 이미지는 S3에 저장하고, MySQL에는 해당 이미지의 Object Key만 저장한다.
- MySQL 데이터는 매일 Database Dump로 생성하여 별도의 비공개 S3 Bucket에 보관한다.
- 컨테이너 장애 시에는 Docker Volume의 데이터를 사용해 다시 실행한다.
- EC2·EBS 장애 또는 잘못된 데이터 변경 시에는 S3의 Database Backup으로 복구한다.

### V1에서 수용하는 한계

이 구조는 무중단 배포와 자동 확장을 제공하지 않는다. V1에서는 해당 한계를 수용하고, **핵심 사용자 흐름을 빠르게 공개해 실제 사용자에게 검증받는 것**을 우선한다.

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

V1의 예상 요청량은 초기 사용자 수와 핵심 기능 흐름을 기준으로 다음과 같이 가정했다.

| 항목 | 가정값 |
|---|---:|
| 일일 활성 사용자(DAU) | 약 35명 |
| 사용자 1명당 일일 Backend 요청 수 | 평균 18회 |
| 일일 예상 요청 수 | 약 630회 |
| 평균 요청량 | 약 0.007 RPS |

```text
35명 × 18회 = 하루 약 630회
630회 ÷ 86,400초 ≈ 평균 0.007 RPS
```
실제 요청은 특정 시간대에 집중될 수 있다. 다만 현재는 피크 시간대, 동시 사용자 수, 순간 요청량을 판단할 운영 데이터가 없다.

따라서 이 수치는 EC2 사양이나 Peak RPS를 확정하기 위한 기준으로 사용하지 않는다. V1의 예상 트래픽 규모에서는 Load Balancer와 Auto Scaling을 우선 구성할 필요가 낮다는 판단 근거로 사용한다.

---

## 3. 전체 아키텍처

<img width="1136" height="564" alt="image" src="https://github.com/user-attachments/assets/27dfc472-b5eb-48ba-9644-ae55af90a19c" />

### 브라우저 요청 처리 흐름

사용자는 `peter-ktb4.cloud`로 접속하며, 모든 요청은 Elastic IP를 거쳐 Nginx에 도달한다.

```text
사용자
→ peter-ktb4.cloud
→ Elastic IP
→ Nginx
```

Nginx는 요청 종류에 따라 다음과 같이 처리한다.

| 요청 종류 | 처리 방식 |
|---|---|
| 화면 요청 | Nginx에 포함된 Frontend 정적 파일을 반환한다. |
| `/api` 요청 | Backend 컨테이너로 전달한다. |

Backend와 MySQL은 외부에 직접 공개하지 않는다.

### 사용자 데이터 저장 흐름

```text
회원·친구·비선호·선물 이력
→ MySQL
→ Docker Volume
→ EC2의 Root EBS
```

| 데이터 | 저장 위치 | 저장 방식 |
|---|---|---|
| 회원, 친구, 비선호 정보, 선물 이력 | MySQL | Docker Volume을 통해 EBS에 영속화한다. |
| 상품 이미지 | S3 상품 이미지 Bucket | MySQL에는 이미지 파일 대신 S3 Object Key를 저장한다. |
| Database 백업 | 비공개 S3 Backup Bucket | 상품 이미지 Bucket과 분리하고 외부 접근을 차단한다. |

상품 이미지 조회는 사용자에게 공개한다. 이미지 등록·수정·삭제는 EC2 Instance Role을 사용하는 Backend만 수행한다.

### 장애 후 복구 흐름

```text
컨테이너 장애
→ Docker Volume의 데이터를 사용하여 재실행

EC2·EBS 장애 또는 잘못된 데이터 변경
→ S3의 Database Backup으로 복구
```

---

## 4. 사용자 요청의 진입과 보호

### 4.1 하나의 진입점을 사용하는 이유

| 구분 | 내용 |
|---|---|
| 분리 시 증가하는 항목 | 배포 대상, Domain, 인증서, 오류 확인 위치 |
| 현재 운영 조건 | 운영 담당자 1명 |
| V1 설계 결정 | Nginx를 화면과 API 요청의 단일 진입점으로 사용 |

#### 사용자 요청 처리 흐름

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

#### HTTP 사용 시 위험

| 구분 | 내용 |
|---|---|
| 전송 구간의 위험 | 통신 내용이 노출되거나 중간에서 변경될 수 있다. |
| 서비스에 미치는 영향 | 인증 Token이나 개인정보가 노출되면 사용자 수와 관계없이 서비스의 신뢰가 훼손된다. |
| V1 설계 결정 | Load Balancer와 CloudFront는 제외하지만, 사용자 정보를 보호하기 위한 HTTPS는 적용한다. |

#### HTTPS 처리 방식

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

EC2와 함께 구성해야 하는 저장 공간과 고정 IP는 다음과 같다.

| 항목 | 구성 방식 | 관리 시 주의사항 |
|---|---|---|
| Root EBS | EC2 생성 과정에서 함께 생성한다. | `Delete on termination`을 해제한다. |
| Docker Volume | Root EBS 위에 생성하고 MySQL 데이터를 저장한다. | 컨테이너를 재생성해도 데이터를 유지한다. |
| Elastic IP | EC2 생성 후 별도로 할당하여 연결한다. | EC2 Stop·Start 이후에도 Domain이 가리키는 IP를 유지한다. |

#### MySQL 데이터 저장 방식

V1에서는 별도의 Database용 EBS를 추가하지 않는다.

```text
EC2
└─ Root EBS
   └─ Docker Volume
      └─ MySQL 데이터
```

Root EBS의 `Delete on termination`을 해제하여 EC2 종료 시 데이터가 함께 삭제되는 것을 방지한다. 다만 EC2 삭제 후 남겨진 EBS에서도 비용이 발생하므로, EC2와 EBS의 삭제 여부를 함께 관리한다.

#### Elastic IP 연결 방식

EC2에 자동으로 할당되는 일반 Public IP는 Stop·Start 이후 변경될 수 있다. Domain이 가리키는 주소를 유지하기 위해 Elastic IP를 별도로 할당하여 EC2에 연결한다.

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

V1에서는 인프라 담당자 1명이 AWS를 운영한다.

| 구분 | V1 적용 방식 |
|---|---|
| AWS 운영자 | 인프라 담당자 1명 |
| AWS Console 관리 | Root 계정으로 수행한다. |
| 팀원의 AWS 접근 | 초기에는 팀원별 IAM 계정을 생성하지 않는다. |
| Application의 AWS 접근 | EC2 Instance Role을 사용한다. |

#### Root 계정을 사용하는 이유

| 현재 제약 | 설계에 반영한 내용 |
|---|---|
| AWS 운영 인력은 인프라 담당자 1명이다. | 별도의 사용자별 권한 관리가 필요하지 않다. |
| V1을 빠르게 배포해야 한다. | 팀원별 IAM 계정과 정책을 미리 구성하지 않는다. |
| 운영 대상을 최소화해야 한다. | 인프라 담당자가 Root 계정으로 AWS를 직접 관리한다. |

Root 계정 사용은 일반적인 운영 방식으로 선택한 것이 아니다. **인프라 담당자 1명이 빠르게 V1을 배포해야 하는 현재 제약에서 한시적으로 사용하는 방식**이다.

Root 계정은 권한 범위를 제한할 수 없다. 따라서 오조작이나 인증정보 노출이 AWS 계정 전체의 사고로 이어질 수 있다는 한계를 수용한다.

#### Application의 AWS 접근

사람의 AWS 접근과 Application의 AWS 접근은 분리한다.

Backend의 상품 이미지 관리와 Database 백업 작업은 S3에 자동으로 접근해야 한다. 이를 위해 EC2에는 다음 Bucket에 필요한 권한만 가진 Instance Role을 부여한다.

- 상품 이미지 Bucket
- Database Backup Bucket

Instance Role은 팀원의 AWS 계정이 아니다. Root Access Key를 EC2에 저장하지 않고 S3에 접근하기 위한 서버용 권한이다.

#### 운영 규칙

| 운영 규칙 | V1 적용 방식 |
|---|---|
| AWS Console 관리 | 인프라 담당자가 Root 계정으로 수행한다. |
| Root 인증 보호 | MFA를 적용하고 인증정보를 팀원과 공유하지 않는다. |
| Root Access Key | 생성하지 않는다. |
| 인증정보 저장 | EC2·GitHub Actions·Source Code에 Root 인증정보를 저장하지 않는다. |
| EC2의 S3 접근 | 상품 이미지와 Backup Bucket에만 접근하는 Instance Role을 사용한다. |
| 팀원의 AWS 접근 | 초기에는 제공하지 않고, 실제 운영 필요가 생기면 재검토한다. |

---

## 6. Docker Compose 구성

### 6.1 Docker Compose를 사용하는 이유

Nginx·Backend·MySQL을 각각 다른 방식으로 관리하면 배포와 복구 절차가 복잡해진다.

| 관리 대상 | Docker Compose 적용 방식 |
|---|---|
| 컨테이너 실행 순서 | 서비스 간 의존관계를 하나의 파일에서 관리한다. |
| 환경변수 | 컨테이너별 환경변수 설정을 함께 관리한다. |
| Network | 컨테이너 간 통신 환경을 동일하게 구성한다. |
| Volume | MySQL 데이터와 인증서 등의 저장 위치를 관리한다. |
| 실행 및 복구 | 동일한 명령으로 전체 서비스를 실행한다. |

> Docker Compose의 목적은 컨테이너 수를 늘리는 것이 아니라, **누가 작업하더라도 동일한 구성과 명령으로 서비스를 다시 실행할 수 있게 하는 것**이다.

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

## 7. 사용자 데이터 보존과 복구

### 7.1 세 가지 저장 수단의 역할

사용자 데이터는 단순히 저장하는 것에서 끝나지 않는다. 장애 범위에 따라 다른 복구 수단이 필요하다.

| 저장 수단 | 보호하는 상황 | 보호하지 못하는 상황 |
|---|---|---|
| Docker Volume | MySQL 컨테이너 재시작·재생성 | Volume 삭제, EBS 장애, 잘못된 데이터 변경 |
| Root EBS | EC2 Stop·Start, 컨테이너 장애 | EBS 삭제·손상, 잘못된 데이터 변경 |
| MySQL Dump + S3 | EC2·EBS 장애, 과거 데이터 복원 | 백업 이후 새로 생성된 데이터 |

MySQL 데이터는 Root EBS 기반 Docker Volume에 영속화한다. Root EBS 손실에 대비한 Database Backup은 별도의 S3 Bucket에 보관한다.

```text
MySQL의 /var/lib/mysql
→ Docker Volume의 db-data
→ EC2 Linux 파일시스템
→ Root EBS
```

### 7.2 Database Dump가 필요한 이유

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

### 7.3 백업 정책

- 매일 1회 MySQL Dump를 생성한다.
- 파일명에 생성 날짜와 시간을 포함한다.
- Backup Bucket은 외부에 공개하지 않는다.
- 최근 7일의 백업을 보관한다.
- 백업 실패 여부를 확인할 수 있도록 실행 결과를 기록한다.
- 출시 전 최소 1회 실제 복원 테스트를 수행한다.

백업은 파일이 존재하는 것으로 완료되지 않는다. 새 MySQL 컨테이너에 복원하여 회원·친구·선물 이력이 정상적으로 조회되는 것을 확인해야 한다.

### 7.4 복구 순서

1. 컨테이너·EC2·EBS 중 어느 범위에서 장애가 발생했는지 확인한다.
2. Docker Volume이 남아 있으면 같은 Volume을 연결하여 MySQL을 재실행한다.
3. 기존 EBS를 사용할 수 있으면 새 EC2에 연결하여 데이터를 확인한다.
4. EBS를 사용할 수 없으면 새 MySQL 환경을 생성한다.
5. S3에서 가장 최근의 정상 Dump를 내려받아 복원한다.
6. 회원·친구·선물 이력과 핵심 사용자 흐름을 확인한다.

---

## 8. 컨테이너 이미지와 버전 관리

### 8.1 Docker Hub를 선택한 이유

> V1의 Frontend와 Backend Image는 Docker Hub Public Repository에 보관한다.

#### 저장소 비교

| 선택지 | 장점 | V1에서의 판단 |
|---|---|---|
| Docker Hub Public Repository | 별도의 Pull 인증 없이 이미지를 가져올 수 있다. | 선택 |
| Docker Hub Private Repository | 배포 이미지의 열람을 제한할 수 있다. | EC2의 Access Token과 로그인 상태를 추가로 관리해야 하므로 제외 |
| Amazon ECR | AWS 권한과 Container Image 권한을 통합할 수 있다. | Repository와 배포 인증 절차가 추가되므로 제외 |

#### 선택 기준

| 현재 조건 | 설계에 반영한 내용 |
|---|---|
| 배포 이미지의 수와 용량이 작다. | 별도의 AWS 이미지 저장소를 구성하지 않는다. |
| 배포와 Image Pull 횟수가 많지 않다. | Docker Hub의 현재 사용 범위로 운영한다. |
| 팀이 Docker Hub 사용 방법에 익숙하다. | 새로운 저장소 운영 방식을 추가하지 않는다. |
| 배포 이미지를 비공개로 보호해야 할 요구가 없다. | Public Repository를 사용한다. |
| Cloud 담당자 1명이 인프라를 운영한다. | Pull 인증정보와 권한 관리 대상을 최소화한다. |

Docker Hub Public Repository는 보안상 더 우수해서 선택한 것이 아니다. **현재 서비스에 필요하지 않은 인증과 권한 관리를 줄여 V1 배포를 단순화하기 위한 선택**이다.

#### 공개 범위 구분

Docker Hub Repository의 공개 여부와 실행 중인 서비스의 접근 범위는 서로 다른 문제다.

| 구분 | 공개 범위 |
|---|---|
| Frontend·Backend Image | Docker Hub Public Repository에서 조회 가능 |
| Nginx | 80·443 Port를 통해 외부에 공개 |
| Backend·MySQL | Docker 내부 Network에서만 접근 가능 |
| 운영 데이터 | Docker Hub Image에 포함하지 않음 |

### 8.2 버전 규칙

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

### 8.3 이미지와 Source Code 연결

제품 버전만으로는 이미지를 생성한 정확한 Source Code를 확인하기 어렵다. 따라서 하나의 이미지에 제품 버전과 Git Commit Hash를 각각 Tag로 부여한다.

```text
seonjalal-frontend:1.1.0
seonjalal-frontend:git-a1b2c3d

seonjalal-backend:1.1.0
seonjalal-backend:git-e4f5g6h
```

| 규칙 | 적용 방식 |
|---|---|
| 제품 버전 기록 | `1.1.0` 형식의 Tag를 부여한다. |
| Source Code 기록 | 이미지 생성에 사용한 Git Commit Hash를 Tag에 포함한다. |
| Tag 변경 방지 | 이미 발행한 Tag는 덮어쓰지 않는다. |
| 운영 배포 기준 | `latest` Tag를 사용하지 않는다. |

이 규칙을 통해 배포 장애가 발생했을 때 문제가 생긴 코드와 직전 정상 이미지를 확인하고, 롤백할 이미지를 선택할 수 있다.

---

## 9. Secret과 환경변수 관리

### 9.1 보호 대상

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

## 10. 운영과 롤백

### 10.1 최소 확인 항목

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

### 10.2 배포 실패 시 롤백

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

### 10.3 배포 중단에 대한 결정

V1은 Frontend와 Backend를 각각 하나의 컨테이너로 실행하므로 재배포 중 짧은 서비스 중단이 발생할 수 있다.

현재는 사용자가 거의 없고 24시간 무중단 운영을 약속하지 않는다. 따라서 Blue-Green이나 Canary 환경을 추가하는 대신, 배포 전 검증과 직전 이미지로의 수동 롤백을 준비한다.

---

## 11. 선택 이유와 수용한 한계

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

