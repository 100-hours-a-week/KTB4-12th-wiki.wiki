# 선잘알 V1 CD 파이프라인 설계

> 선잘알 V1은 각 애플리케이션의 CI가 테스트를 통과한 소스 코드로 Docker Image를 빌드하고 Docker Hub에 저장한다. 인프라 담당자는 배포할 Frontend·Backend Image 버전과 배포 시점을 확인한 뒤 운영 배포를 실행한다. 이후 Image Pull, Container 교체, Health Check, Smoke Test와 실패 시 Rollback은 정해진 스크립트로 수행한다.
>
> 운영 배포 방식은 **인프라 담당자의 승인을 포함한 Continuous Delivery**이며, CD 도구는 기존 CI와 같은 **GitHub Actions**를 사용한다.

## 목차

- [1. 설계 결론](#1-설계-결론)
- [2. CD 선정 이유 및 목표](#2-cd-선정-이유-및-목표)
- [3. CD 실행 범위와 승인 정책](#3-cd-실행-범위와-승인-정책)
- [4. 전체 CI/CD Pipeline](#4-전체-cicd-pipeline)
- [5. EC2 + Docker Compose 배포 흐름](#5-ec2--docker-compose-배포-흐름)
- [6. 배포 전략](#6-배포-전략)
- [7. Health Check와 배포 검증](#7-health-check와-배포-검증)
- [8. Rollback](#8-rollback)
- [9. Secret과 배포 권한 관리](#9-secret과-배포-권한-관리)
- [10. Monitoring과 실패 대응](#10-monitoring과-실패-대응)
- [11. 현재 구조의 한계와 확장 시점](#11-현재-구조의-한계와-확장-시점)
- [12. 참고 자료](#12-참고-자료)

---

## 1. 설계 결론

### 1.1 최종 구성

| 구분 | V1 설계 | 적용 내용 |
|---|---|---|
| CD 방식 | Continuous Delivery | 인프라 담당자가 배포 버전과 시점을 확인하고 운영 배포를 실행한다. |
| CD 도구 | GitHub Actions | 기존 CI와 같은 플랫폼에서 배포 후보 입력, 검증, 실행 기록을 관리한다. |
| Workflow 위치 | 인프라 Repository | 운영 Compose, 배포·검증·Rollback Script와 Release 버전 조합을 관리한다. |
| 실행 방식 | GitHub Actions 수동 실행 | `workflow_dispatch`로 Frontend·Backend 버전을 입력하고 배포를 시작한다. |
| 배포 대상 | 운영 EC2 1대 | Nginx·Frontend·Backend·MySQL을 Docker Compose로 운영한다. |
| 명령 전달 | SSH | GitHub Actions가 SSH로 EC2의 배포 Script를 실행한다. |
| 배포 전략 | Recreate | Image를 미리 Pull한 뒤 기존 Application Container를 신규 Container로 교체한다. |
| 성공 기준 | Health Check + Routing + Smoke Test | 실제 사용자 요청 경로에서 서비스가 동작하는지 확인한다. |
| 실패 처리 | 직전 정상 Release로 Rollback | 이전 Frontend·Backend Image 조합을 다시 실행하고 동일한 검증을 수행한다. |
| 운영 Secret | EC2의 `.env` | 최초 구성과 Secret 변경 시 인프라 담당자가 SSH/SCP로 반영하며 일반 배포에서는 유지한다. |

V1에는 AI 기능이 포함되지 않으므로 현재 배포 대상은 Frontend와 Backend다. 향후 AI 기능을 출시하면 AI Repository의 CI가 만든 Image를 Release 조합과 통합 검증 대상에 추가한다.

### 1.2 GitHub Actions를 CD 도구로 선정한 이유

| 도구 | 장점 | 선잘알 V1에서의 부담 | 판단 |
|---|---|---|---|
| [GitHub Actions](https://docs.github.com/en/actions) | Repository·Pull Request·기존 CI와 직접 연결되며 수동 실행과 실행 이력을 제공한다. | GitHub Actions 사용량과 기능에 의존한다. | 선택 |
| [Jenkins](https://www.jenkins.io/doc/book/pipeline/) | Plugin과 Agent를 이용해 자유롭게 Pipeline을 구성할 수 있다. | Controller, Plugin, Upgrade, Backup과 보안을 직접 운영해야 한다. | 제외 |
| [AWS CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html)·[CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/welcome.html) | AWS 안에서 단계와 EC2 배포 대상을 관리할 수 있다. | IAM, Agent, Deployment Group 등 관리 대상이 늘어난다. | V1 제외 |
| [GitLab CI/CD](https://docs.gitlab.com/ci/) | Build·Test·Deploy를 하나의 플랫폼에서 구성할 수 있다. | 현재 GitHub 중심 협업과 별도의 연결·권한 관리가 필요하다. | 제외 |

선잘알은 다음 조건을 기준으로 GitHub Actions를 선택한다.

- Source Code, Pull Request와 CI가 GitHub에 있다.
- 팀이 사용 중인 Workflow 문법과 화면을 CD에서도 그대로 활용할 수 있다.
- 인프라 담당자 1명이 별도의 CI/CD 서버를 운영하지 않아도 된다.
- 배포 버전, 실행자, 실행 시점과 결과를 하나의 Workflow 기록으로 남길 수 있다.
- 단일 EC2 배포에 필요한 자동화 수준을 낮은 도입 비용으로 구현할 수 있다.

현재 팀과 시스템 규모에서는 GitHub Actions가 가장 적은 추가 도구로 CI와 운영 배포를 연결한다.

### 1.3 Application Repository와 인프라 Repository의 관계

| 위치 | 보관 내용 | 책임 |
|---|---|---|
| Frontend Repository | React·Vite Source, Dockerfile, CI Workflow | Type Check·Build·Image 실행 검증 후 Frontend Image 생성·Push |
| Backend Repository | Spring Boot Source, Dockerfile, CI Workflow | Test·JAR Build·Image 실행 검증 후 Backend Image 생성·Push |
| 인프라 Repository | `compose.yaml`, `compose-production.yaml`, CD Workflow, 배포 Script | Image 버전 조합 관리, 운영 배포, 검증과 Rollback |

인프라 Repository는 애플리케이션 소스를 다시 빌드하지 않는다. 각 CI가 만든 Image를 배포 단위로 묶고 운영 구성을 관리한다.

```mermaid
flowchart TD
    A["Frontend·Backend 변경"] --> B["각 Repository CI"]
    B --> C["테스트 통과 Image 빌드·Push"]
    C --> D["인프라 Repository에서 버전 조합 선택"]
    D --> E["인프라 담당자 실행"]
    E --> F["EC2 배포·검증·Rollback"]
```

운영 Compose에는 `build` 대신 정확한 Image Tag를 지정한다.

```yaml
services:
  frontend:
    image: seonjalal/frontend:${FRONTEND_VERSION}
  backend:
    image: seonjalal/backend:${BACKEND_VERSION}
```

#### 인프라 Repository가 없는 경우

CD Workflow와 운영 Compose는 어떤 Repository에서든 관리할 수 있다.

| 대안 | 장점 | Trade-off |
|---|---|---|
| 별도 인프라 Repository | 배포 책임과 운영 파일이 명확하다. | Repository 하나를 추가로 관리한다. |
| Backend Repository에서 통합 CD 관리 | 시작이 빠르고 Repository 수가 늘지 않는다. | 전체 서비스 배포가 Backend 변경 이력과 섞인다. |
| 각 Application Repository에서 개별 배포 | 각 팀이 자신의 서비스를 독립적으로 배포한다. | Frontend·Backend 호환 버전과 순서를 통제하기 어렵다. |
| EC2에서 수동 실행 | 초기 설정이 가장 적다. | 검증 절차, 실행 기록과 Rollback이 담당자 판단에 의존한다. |

선잘알 V1은 운영 구성을 가볍게 분리한 인프라 Repository를 사용한다. 애플리케이션이 늘어날 때도 Release 조합과 배포 순서를 한곳에서 관리할 수 있기 때문이다.

---

## 2. CD 선정 이유 및 목표

### 2.1 Continuous Delivery 선택 이유

선잘알은 인프라 담당자가 운영 배포를 실행하는 Continuous Delivery를 적용한다.

| 기준 | 선잘알의 상황 | 설계 판단 |
|---|---|---|
| 출시 속도 | 6명의 초기 스타트업이며 V1을 빠르게 출시해야 한다. | 승인 후 반복 작업을 Script로 수행하여 빠르게 배포한다. |
| 운영 인력 | 인프라 담당자가 1명이다. | 승인자를 명확히 하고 동일한 실행·검증 절차를 사용한다. |
| 서비스 성격 | 선물 탐색과 선물하기 흐름을 제공하는 커머스 서비스다. | 고객이 사용하는 버전과 배포 시간을 한 번 확인한 뒤 반영한다. |
| 데이터 영향 | 선물 이력과 비선호 카테고리 등 사용자별 데이터가 연결된다. | Schema·API 호환성과 데이터 변경 위험을 확인한다. |
| 기술 상태 | V1은 단일 EC2·Docker Compose이며 자동 판정 지표가 충분하지 않다. | 운영 배포의 최종 판단을 자동화하지 않고 담당자가 맡는다. |
| 장애 대응 | Recreate 배포 중 오류가 나면 전체 사용자에게 영향을 줄 수 있다. | 사용자가 적은 시간대를 선택하고 직전 Release를 확보한다. |

`로그인 → 취향·비선호 설정 → 상품 탐색 → 선물하기 → 선물 이력 조회`는 같은 사용자와 저장 데이터를 사용하는 하나의 서비스 흐름이다. Backend API나 Database Schema의 호환 문제가 생기면 로그인만 성공하고 선물 이력이 보이지 않거나, 선물 생성은 되었지만 결과 화면이 실패하는 부분 장애가 생길 수 있다. 따라서 배포 승인에서는 변경된 기능과 데이터 호환 범위를 함께 확인한다.

### 2.2 현재 상황, 결정과 Trade-off

- 현재 상황
  - 팀은 빠른 출시와 낮은 인프라 비용을 우선한다.
  - 운영환경은 EC2 1대이며 별도의 상시 Staging EC2가 없다.
  - 개발자가 만든 Image와 운영 Compose의 결합은 배포 전에 확인되어야 한다.
  - 자동 배포의 성공 여부를 Error Rate와 Business Metric으로 판단할 수준의 운영 데이터가 아직 부족하다.

- 결정
  - 각 Application CI는 테스트를 통과한 Commit으로 버전이 고정된 Docker Image를 만든다.
  - 인프라 담당자는 배포할 Frontend·Backend 버전, 변경 범위와 배포 시간을 확인한다.
  - 담당자가 GitHub Actions의 수동 실행 버튼을 누르는 행위를 운영 승인으로 사용한다.
  - 배포·Health Check·Smoke Test·Rollback은 Script로 일관되게 수행한다.

- 얻는 효과
  - V1의 배포 속도를 유지하면서 운영 반영 시점을 통제할 수 있다.
  - 반복 명령과 검증 순서가 코드로 고정된다.
  - 어떤 버전을 누가 언제 배포했는지 확인할 수 있다.
  - 장애 발생 시 직전 정상 버전으로 돌아가는 시간이 짧아진다.

- 감수하는 Trade-off
  - 담당자가 승인할 수 없는 시간에는 운영 배포가 대기한다.
  - 완전 자동 배포보다 한 단계의 대기 시간이 추가된다.
  - 승인 판단이 인프라 담당자 1명에게 집중된다.
  - 승인 품질을 유지하려면 변경 요약과 배포 체크리스트가 필요하다.

### 2.3 CD 목표

1. **빠른 배포**: 승인 이후 사람이 여러 명령을 반복 입력하지 않고 하나의 절차로 배포한다.
2. **정확한 버전**: `latest` 대신 CI가 만든 명시적 버전 Tag를 배포한다.
3. **일관된 검증**: 모든 배포가 같은 Health Check와 Smoke Test를 통과한다.
4. **빠른 복구**: 직전 정상 Release 조합을 항상 보관하고 실패 시 다시 실행한다.
5. **낮은 비용**: 상시 Staging EC2, Load Balancer와 별도 CD 서버를 추가하지 않는다.
6. **추적 가능성**: 실행자, 배포 버전, 결과와 Rollback 여부를 기록한다.

---

## 3. CD 실행 범위와 승인 정책

### 3.1 환경 범위

| 환경 | 역할 | V1 운영 방식 |
|---|---|---|
| CI의 Release 통합 검증 | 배포 후보 Frontend·Backend Image 조합과 Compose 설정 확인 | 필요할 때 GitHub Actions Runner에서 일시적으로 실행하고 종료한다. |
| 운영환경 | 실제 사용자 트래픽 처리 | 단일 EC2에서 Docker Compose로 상시 운영한다. |

별도의 상시 Staging EC2는 운영하지 않는다. CI 단계에서 이미 동일한 후보 Image 조합을 통합 검증했다면 CD에서 같은 검증을 반복하지 않는다. 배포 전에는 Image Tag 존재, Pull 가능 여부와 운영 Compose 설정만 빠르게 다시 확인한다.

### 3.2 Trigger와 승인 정책

운영 배포는 GitHub Actions의 `workflow_dispatch`로 시작한다. 이는 GitHub Actions 화면의 **Run workflow** 버튼, GitHub CLI 또는 API로 Workflow를 사람이 실행할 수 있게 하는 Event다. 실행 화면에서 Frontend·Backend 버전과 변경 사유를 입력한다. [GitHub 공식 문서](https://docs.github.com/actions/managing-workflow-runs/manually-running-a-workflow)는 `workflow_dispatch`가 설정된 Workflow를 Actions 화면, CLI 또는 REST API로 실행할 수 있다고 설명한다.

```yaml
on:
  workflow_dispatch:
    inputs:
      frontend_version:
        description: Frontend image version
        required: true
      backend_version:
        description: Backend image version
        required: true
      change_summary:
        description: Release summary
        required: true
```

V1에서는 인프라 담당자가 `Run workflow`를 누르고 버전을 입력하는 행위를 최종 승인으로 간주한다. 별도의 GitHub `production` Environment 승인 단계는 두지 않는다. 승인자가 1명인 상황에서 동일한 사람이 수동 실행 후 다시 승인하는 중복 절차를 줄이기 위해서다.

배포 실행 전 다음 항목을 확인한다.

- 각 Image Tag가 각 Application CI에서 성공한 Commit으로 생성되었는가
- Frontend와 Backend의 API 계약이 호환되는가
- Database Migration이 이전 Application과 함께 동작하는가
- 점검 배포가 가능한 시간인가
- 직전 정상 Release 버전과 Rollback Image가 준비되어 있는가

### 3.3 동시 배포 방지

동일한 운영 EC2에 두 배포가 동시에 실행되면 Compose 상태와 현재·이전 Release 기록이 서로 덮어써질 수 있다. GitHub Actions의 `concurrency`로 운영 배포를 한 번에 하나만 실행한다.

```yaml
concurrency:
  group: seonjalal-production
  cancel-in-progress: false
```

`group`은 같은 운영 배포끼리 묶는 이름이다. `cancel-in-progress: false`는 새 요청이 들어와도 이미 Container를 교체 중인 배포를 강제로 취소하지 않도록 한다. [GitHub 공식 문서](https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency)에 따라 같은 Group의 실행은 동시에 진행되지 않도록 제한한다.

### 3.4 SSH 적용 조건

V1의 원격 명령은 SSH로 전달한다. GitHub Actions에서 자동으로 EC2에 접속하려면 배포용 Private Key를 GitHub Actions Secret에 저장하고 EC2 Security Group이 Runner의 접속 출발지를 허용해야 한다.

[GitHub-hosted Runner 공식 문서](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#ip-addresses)에 따르면 Runner의 외부 IP 범위는 넓고 목록도 주기적으로 변경된다. GitHub도 이 IP 범위를 내부 자원의 Allowlist로 사용하는 방식을 권장하지 않는다. 따라서 다음 두 요구를 동시에 그대로 유지할 수 없다.

- Security Group의 22번 포트를 인프라 담당자의 고정 IP에만 허용한다.
- GitHub-hosted Runner가 SSH로 운영 EC2에 자동 접속한다.

| 방식 | 자동화 | 비용·관리 | 판단 |
|---|---|---|---|
| GitHub-hosted Runner IP를 22번 포트에 허용 | 가능 | IP 범위와 보안 규칙 관리 부담이 크다. | 권장하지 않음 |
| 고정 출발지 IP를 가진 Runner 사용 | 가능 | Runner 비용 또는 직접 관리가 추가된다. | 필요 시 검토 |
| 인프라 담당자가 로컬 터미널에서 SSH Script 실행 | 일부 수동 | 추가 인프라가 없고 관리자 IP 제한을 유지한다. | 자동 접속 전까지의 임시안 |

본 Pipeline은 SSH 자동 실행을 목표 상태로 표현한다. 실제 구현 전에는 배포용 접속 경로를 확정해야 하며, 관리자 IP만 허용한 상태라면 운영 실행 단계는 인프라 담당자의 로컬 터미널에서 수행한다.

---

## 4. 전체 CI/CD Pipeline

```mermaid
flowchart TD
    A["Feature Branch·PR"] --> B["CI: Test·Build"]
    B --> C["main 병합"]
    C --> D["CI: Docker Image 빌드·실행 검증·Push"]
    D --> E["Release 버전 조합 선택"]
    E --> F["인프라 담당자 수동 실행"]
    F --> G["EC2: Pull·Recreate"]
    G --> H["Health·Routing·Smoke Test"]
    H -->|성공| I["정상 Release 기록"]
    H -->|실패| J["직전 Release Rollback"]
```

| 단계 | 책임 | 산출물 또는 판단 |
|---|---|---|
| Pull Request CI | 각 Application Repository | Test·Build 성공 여부 |
| Main Image 발행 | 각 Application Repository | Commit과 연결된 버전 Docker Image |
| Release 조합 | 인프라 Repository | Frontend·Backend Image 버전 묶음 |
| 배포 승인 | 인프라 담당자 | 변경 범위·시간·Rollback 가능 여부 확인 |
| 운영 배포 | CD Workflow·EC2 Script | 신규 Application Container |
| 배포 검증 | 검증 Script | Health·Routing·Smoke Test 결과 |
| 실패 복구 | Rollback Script | 직전 정상 Release 재실행 |

Docker Image를 CI에서 만드는 이유는 Image가 선잘알의 배포 산출물이기 때문이다. 동일 Image를 검증·배포·Rollback에 사용하면 운영 EC2에서 다시 Build할 때 생기는 환경 차이를 줄이고 Commit과 실행 버전을 연결할 수 있다.

---

## 5. EC2 + Docker Compose 배포 흐름

설계 단계에서는 파일의 책임과 핵심 동작을 정한다. 실제 경로와 세부 Script 구조는 구현 단계에서 조정할 수 있다.

| 파일 | 역할 |
|---|---|
| `compose.yaml` | 서비스, Network와 Volume의 공통 구성 |
| `compose-production.yaml` | 운영 Image·환경변수·Restart·Health 설정 |
| 배포 Script | 사전 확인, Pull, Container 교체와 성공 Release 기록 |
| 검증 Script | Health Check, Routing과 Smoke Test |
| Rollback Script | 직전 정상 Release 조합 재실행 |

[Docker의 운영환경 Compose 문서](https://docs.docker.com/compose/how-tos/production/)와 같이 기본 파일과 운영 Override 파일을 함께 적용한다.

```bash
docker compose \
  -f compose.yaml \
  -f compose-production.yaml \
  --env-file release.candidate.env \
  config
```

### 5.1 배포 전 준비

1. 입력받은 Frontend·Backend 버전 형식을 검증한다.
2. `docker manifest inspect` 또는 `docker pull`로 Image 존재 여부를 확인한다.
3. `docker compose config`로 최종 운영 설정을 검증한다.
4. 현재 정상 Release를 `release.previous.env`로 보관한다.
5. 후보 Image를 기존 서비스가 동작하는 동안 미리 Pull한다.
6. EC2의 Disk·Memory와 MySQL 상태를 확인한다.

사전 확인이 실패하면 기존 Container를 변경하지 않고 배포를 종료한다.

### 5.2 Container 교체와 완료

```bash
docker compose \
  -f compose.yaml \
  -f compose-production.yaml \
  --env-file release.candidate.env \
  pull frontend backend

docker compose \
  -f compose.yaml \
  -f compose-production.yaml \
  --env-file release.candidate.env \
  up -d --no-deps backend

docker compose \
  -f compose.yaml \
  -f compose-production.yaml \
  --env-file release.candidate.env \
  up -d --no-deps frontend
```

Backend를 먼저 교체하고 Health Check를 통과한 뒤 Frontend·Nginx를 교체한다. MySQL Container와 데이터 Volume은 Application 배포에서 재생성하지 않는다.

모든 검증이 성공한 뒤에만 후보 Release를 현재 정상 Release로 확정한다.

```text
release.candidate.env → 검증 성공 → release.current.env
release.previous.env  → 다음 Rollback 대상으로 유지
```

---

## 6. 배포 전략

### 6.1 전략 비교

| 전략 | 동작 | 장점 | V1 Trade-off | 결정 |
|---|---|---|---|---|
| Recreate | 기존 Application Container를 신규 Image Container로 교체 | 단순하고 추가 서버 비용이 없다. | 짧은 Downtime이 발생한다. | 선택 |
| 다중 Instance Rolling | 여러 Instance를 순서대로 교체 | 일부 Instance가 트래픽을 계속 처리한다. | EC2·Load Balancer·운영 관리가 늘어난다. | 제외 |
| Blue-Green | 구·신 환경을 함께 띄운 뒤 트래픽을 전환 | 전환과 복귀가 빠르다. | 환경 2세트와 Traffic Switching이 필요하다. | 제외 |
| Canary | 일부 트래픽에 신규 버전을 먼저 제공 | 장애 영향을 일부 사용자로 제한한다. | 트래픽 분리와 자동 판정 지표가 필요하다. | 제외 |
| 단일 EC2 이중 Container | 한 EC2에서 구·신 버전을 띄우고 Nginx를 전환 | 추가 EC2 없이 전환할 수 있다. | Memory, Port, Nginx 설정과 DB 호환 관리가 복잡해진다. | 보류 |

### 6.2 Recreate 선택 이유와 Downtime

V1은 사용자 수가 적은 시간에 점검 배포를 수행하고 짧은 Downtime을 허용한다. Image Pull은 기존 Container가 동작할 때 완료하여 실제 중단 시간을 줄인다.

- 얻는 효과
  - 추가 EC2와 Load Balancer 비용이 없다.
  - 배포·복구 절차가 단순하다.
  - 인프라 담당자 1명이 운영하기 쉽다.

- 감수하는 Trade-off
  - Container 교체와 준비 시간 동안 요청 실패가 발생할 수 있다.
  - 신규 버전 실패가 전체 사용자에게 영향을 준다.
  - 한 EC2 장애가 전체 서비스 장애로 이어진다.

허용 가능한 Downtime은 실제 Image 크기와 Backend 시작 시간을 측정한 뒤 수치로 확정한다. 측정 전에는 “짧은 점검 시간”을 목표로 하고, 제한 시간을 넘으면 즉시 Rollback한다.

---

## 7. Health Check와 배포 검증

### 7.1 성공 기준

```text
배포 명령 성공
+ Container Health 성공
+ 외부 HTTPS 응답 성공
+ Nginx → Backend Routing 성공
+ 읽기 전용 Smoke Test 성공
= 배포 성공
```

`docker compose up -d`가 성공해도 Application 준비, Database 연결 또는 Reverse Proxy Routing은 실패할 수 있다. 따라서 실제 운영 경로에 요청을 보내 결과를 확인한다.

### 7.2 단계별 검증

| 단계 | 검증 | 성공 기준 | 실패 처리 |
|---|---|---|---|
| Image | 후보 Tag | 모든 Image Pull 성공 | 운영 변경 전 종료 |
| Compose | 운영 설정 | `docker compose config` 성공 | 운영 변경 전 종료 |
| MySQL | 기존 Database | Healthy·기존 Volume 유지 | 배포 중단, DB 재생성 금지 |
| Backend | Application·DB 연결 | 제한 시간 안에 Health 성공 | 전체 Release Rollback |
| Frontend·Nginx | 정적 파일·HTTPS | 외부 `GET /` 정상 | 전체 Release Rollback |
| Routing | Nginx → Backend | 외부 `/api/health` 정상 | 전체 Release Rollback |
| 핵심 조회 | 응답 구조 | 읽기 전용 API의 Status와 필수 Field 정상 | 전체 Release Rollback |

### 7.3 Health Check와 Smoke Test 범위

Health Check는 Process가 실행 중인지와 의존 서비스 연결 상태를 짧은 주기로 확인한다. Backend에는 시작 유예 시간, 재시도 간격과 최대 횟수를 둔다. Endpoint는 상태만 반환하고 민감한 환경정보는 노출하지 않는다.

Smoke Test는 배포 직후 핵심 기능의 최소 동작을 빠르게 확인하는 검사다.

| 요청 | 확인 내용 |
|---|---|
| `GET /` | Frontend 정적 파일과 HTTPS |
| `GET /api/health` | Nginx에서 Backend까지의 Routing |
| 공개 상품 조회 | Backend·Database 연결, JSON 필수 Field |
| 인증이 필요한 API의 무인증 요청 | 인증 차단 동작 |
| 대표 상품 이미지 조회 | S3 또는 이미지 경로 접근 |

선물 완료와 비선호 변경은 운영 데이터를 수정하므로 일반 자동 Smoke Test에서는 제외한다. Test 전용 계정, Test 데이터와 정리 절차가 마련되면 추가한다. 관련 변경이 포함된 Release는 점검 시간에 담당자가 제한된 수동 확인을 수행한다.

V1에서는 Error Rate를 자동 배포 판정 기준으로 사용하지 않는다. 트래픽과 지표가 충분히 쌓이면 5xx 비율, 응답시간과 핵심 기능 실패율을 추가한다.

---

## 8. Rollback

### 8.1 대상과 자동 흐름

Rollback 단위는 개별 Container가 아닌 직전 정상 Frontend·Backend 버전 조합이다. API 호환 관계를 함께 복구하기 위해서다.

```mermaid
flowchart TD
    A["후보 Release 배포"] --> B["Health·Smoke Test"]
    B -->|성공| C["정상 Release 기록"]
    B -->|실패| D["실패 Log 저장"]
    D --> E["직전 Release 재실행"]
    E --> F["Rollback 검증"]
    F -->|성공| G["운영 복구"]
    F -->|실패| H["점검 유지·수동 대응"]
```

1. 신규 Release의 실패 단계와 Container Log를 저장한다.
2. `release.previous.env`에서 직전 정상 버전을 불러온다.
3. 직전 Image를 Pull하거나 EC2의 로컬 Image를 확인한다.
4. 이전 Backend와 Frontend Container를 실행한다.
5. 동일한 Health Check, Routing과 Smoke Test를 수행한다.
6. 성공하면 운영을 이전 Release로 유지하고 신규 배포를 실패로 기록한다.
7. Rollback도 실패하면 자동 재시도를 멈추고 점검 상태에서 수동 대응한다.

### 8.2 Database 처리

자동 Rollback 범위는 Application Image와 Release 설정이다. Database Backup 자동 복원은 배포 이후 생성된 정상 사용자 데이터까지 되돌릴 수 있으므로 수행하지 않는다.

- Migration은 가능한 한 이전·신규 Application과 함께 동작하는 하위 호환 방식으로 작성한다.
- 하위 호환 Migration이면 Schema를 유지하고 Application만 Rollback한다.
- 데이터 손상 또는 비호환 Migration이면 신규 요청을 중단하고 영향 범위를 확인한 뒤 복구 방법을 결정한다.
- 최근 정상 Image와 현재·이전 Release 기록을 삭제하지 않는다.

---

## 9. Secret과 배포 권한 관리

| Secret | 저장 위치 | 사용 주체 | 정책 |
|---|---|---|---|
| SSH Private Key | GitHub Actions Secret | 운영 배포 Job | 배포 전용 계정과 최소 권한을 사용하고 Log에 출력하지 않는다. |
| Docker Hub Push Token | 각 Application CI Secret | Image 발행 Job | Push에만 사용하며 운영 EC2에 전달하지 않는다. |
| 운영 `.env` | 운영 EC2 | Docker Compose·Application | Git과 Image에 포함하지 않고 운영 계정만 읽는다. |
| Database·JWT·OAuth Secret | 운영 EC2의 `.env` | Backend | Workflow 입력과 Log에 노출하지 않는다. |

### 9.1 SSH와 운영 `.env`

- SSH Private Key는 Repository에 Commit하지 않는다.
- GitHub Actions Secret은 배포 Workflow에서만 참조한다.
- EC2에는 일반 관리 계정과 분리된 배포 계정을 두고 실행 가능한 명령과 디렉터리 권한을 제한한다.
- Security Group 22번 포트의 접속 출발지는 3.4의 방식 결정에 맞춰 제한한다.
- 개인용 긴급 접속 Key와 자동 배포용 Key를 분리하고 주기적으로 교체한다.

운영 `.env`는 최초 서버 설정 또는 Secret 변경 시 인프라 담당자가 관리자 IP에서 `scp`로 전송하거나 SSH 접속 후 작성한다.

```bash
scp -i seonjalal.pem .env ec2-user@SERVER:/opt/seonjalal/.env
ssh -i seonjalal.pem ec2-user@SERVER \
  'chmod 600 /opt/seonjalal/.env'
```

일반 배포 Workflow는 `.env`를 업로드하거나 덮어쓰지 않는다. Secret Rotation과 접근 감사가 중요해지면 AWS Secrets Manager 또는 Parameter Store를 검토한다.

### 9.2 Registry Credential

운영 Image가 Public Repository라면 EC2 Pull Credential은 필요하지 않다. Private Repository로 전환하면 Read-only Token을 EC2에 제공하고 Push Token과 분리한다.

Docker Image에는 운영 `.env`, Database Password, JWT Secret, OAuth Secret, AWS Credential과 사용자 데이터를 포함하지 않는다.

---

## 10. Monitoring과 실패 대응

### 10.1 확인 정보와 알림

| 정보 | 확인 위치 | 목적 |
|---|---|---|
| 실행자·입력 버전·단계 결과 | GitHub Actions | 배포 이력과 실패 지점 확인 |
| SSH·배포 Script 결과 | GitHub Actions Log·EC2 배포 Log | 원격 실행 실패 확인 |
| Container 상태 | `docker compose ps` | Health와 재시작 상태 확인 |
| Application Log | `docker compose logs` | 시작·연결·Runtime 오류 확인 |
| CPU·Disk·Network | CloudWatch 기본 지표 | Host 자원 문제 확인 |

배포 또는 Rollback이 실패하면 GitHub Actions 실패 알림을 인프라 담당자가 확인한다. 초기에는 GitHub 알림과 CloudWatch 기본 지표를 사용하며, 장애 인지가 늦어지면 Slack·Discord 알림과 Application Metric을 추가한다.

### 10.2 단계별 대응

| 실패 단계 | 운영 영향 | 대응 |
|---|---|---|
| 버전·Image·Compose 사전 확인 | 없음 | 입력 수정 후 새 Workflow 실행 |
| SSH 연결 | 기존 버전 유지 | Key·Security Group·EC2 상태 확인 |
| Image Pull | 기존 버전 유지 | Tag·Registry·Disk 확인 |
| Backend Health | API 중단 가능 | 직전 Release Rollback |
| Frontend·Routing·Smoke Test | 진입 또는 기능 오류 가능 | 직전 Release Rollback |
| Rollback 검증 | 점검 지속 | 자동 재시도 중지, 인프라 담당자 수동 대응 |

기능 오류는 해당 변경 개발자가 수정한다. 수정된 코드는 기존 Pull Request와 CI를 다시 통과한 뒤 새 버전으로 배포한다.

---

## 11. 현재 구조의 한계와 확장 시점

| 현재 한계 | 영향 | 전환 검토 신호 |
|---|---|---|
| 단일 EC2 | Host 장애가 전체 서비스에 영향을 준다. | 복구 시간과 장애 비용이 허용 범위를 넘는다. |
| Recreate | 배포 때 짧은 Downtime이 발생한다. | 배포 빈도·사용자 수가 늘어 점검 시간이 어렵다. |
| 수동 승인자 1명 | 담당자가 없으면 배포가 대기한다. | 배포 횟수가 늘고 승인 병목이 반복된다. |
| SSH 기반 배포 | Key·22번 포트·Runner 출발지 관리가 필요하다. | 접근 주체가 늘거나 자동 접속 보안이 복잡해진다. |
| EC2 `.env` | Rotation과 접근 감사가 약하다. | Secret 수와 운영 인력이 늘어난다. |
| 최소 Monitoring | Error Rate와 Business Metric 자동 판정이 어렵다. | 장애 탐지 지연 또는 트래픽 증가가 발생한다. |
| Application과 MySQL 동거 | 자원 경합과 장애 범위가 커진다. | DB 부하·Disk·Backup 복구 요구가 증가한다. |
| V1 Release 조합 | Frontend·Backend만 관리한다. | AI 기능 출시 시 AI Image와 API 호환 검증이 추가된다. |

가장 먼저 도달할 한계는 **단일 EC2와 Recreate가 만드는 가용성 한계**다. 사용자와 배포 횟수가 늘면 짧은 점검 시간도 매출과 신뢰에 영향을 준다. 이 시점에는 Application·Database 분리, Load Balancer와 다중 Instance, Blue-Green 또는 Rolling 배포를 순서대로 검토한다.

SSH 자동화의 네트워크 조건도 구현 전에 해결해야 한다. 관리자 IP만 허용하면서 표준 GitHub-hosted Runner의 자동 SSH까지 요구하면 서로 충돌한다. 고정 출발지 Runner 또는 제한된 수동 SSH 중 하나를 선택해야 한다.

---

## 12. 참고 자료

- [GitHub Actions 공식 문서](https://docs.github.com/en/actions)
- [GitHub Actions Workflow 수동 실행](https://docs.github.com/actions/managing-workflow-runs/manually-running-a-workflow)
- [GitHub Actions Workflow 문법: workflow_dispatch](https://docs.github.com/actions/using-workflows/workflow-syntax-for-github-actions#onworkflow_dispatch)
- [GitHub Actions 동시 실행 제어](https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency)
- [GitHub-hosted Runner의 IP 주소](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#ip-addresses)
- [Docker Compose 운영환경 사용](https://docs.docker.com/compose/how-tos/production/)
- [Docker Compose 다중 파일 병합](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/)
- [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/)
- [AWS CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html)
- [AWS CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/welcome.html)
- [GitLab CI/CD](https://docs.gitlab.com/ci/)