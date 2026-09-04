# 선잘알 V1 CI 파이프라인 설계

> 이 문서는 여러 팀원이 개발한 변경 사항 중 검증을 통과한 코드만 Main Branch와 Docker Image로 진행시키기 위한 CI 파이프라인을 설명한다.  
> 많은 도구와 검사를 추가하는 것보다 **제한된 인력과 비용으로 V1을 빠르게 출시하면서, 핵심 사용자 흐름과 배포 Artifact가 깨지는 변경을 먼저 차단하는 것**을 목적으로 한다.

## 목차

- [1. 설계 결론](#1-설계-결론)
- [2. CI 목표와 제약조건](#2-ci-목표와-제약조건)
- [3. 선잘알에 CI가 필요한 이유](#3-선잘알에-ci가-필요한-이유)
- [4. CI 도구 선택](#4-ci-도구-선택)
- [5. Branch와 CI Trigger 정책](#5-branch와-ci-trigger-정책)
- [6. CI Pipeline](#6-ci-pipeline)
- [7. 단계별 검증 명세](#7-단계별-검증-명세)
- [8. Docker Image 관리](#8-docker-image-관리)
- [9. 실패 처리 정책](#9-실패-처리-정책)
- [10. Secret과 실행 권한](#10-secret과-실행-권한)
- [11. 선택 이유와 수용한 한계](#11-선택-이유와-수용한-한계)
- [12. 참고 자료](#12-참고-자료)

---

## 1. 설계 결론

> **선잘알 V1은 GitHub Actions를 사용하여 기능 Branch에서 Dev, Dev에서 Main으로 변경 사항이 진행되기 전에 Test와 Build를 수행한다.**  
> 운영 반영 직전에는 Docker Image와 Nginx·Backend·MySQL의 연결까지 확인하고, Main에 반영된 Commit으로 만든 Image만 Docker Hub Public Repository에 저장한다.

### 최종 구성

| 구분 | 선택 | 역할 |
|---|---|---|
| Source Code 관리 | GitHub | Branch, Pull Request, Review를 관리한다. |
| CI 도구 | GitHub Actions | Test·Build·Image Build를 같은 저장소 흐름에서 실행한다. |
| Branch | `feature/*` → `dev` → `main` | 개별 개발, 기능 통합, 운영 후보를 구분한다. |
| 첫 번째 품질 Gate | `feature/*` → `dev` Pull Request | 변경한 기능의 Test와 Application Build를 확인한다. |
| 통합 확인 | `dev` Push | 여러 기능이 합쳐진 상태의 Test와 Build를 확인한다. |
| 운영 전 품질 Gate | `dev` → `main` Pull Request | 전체 Test, Docker Image Build, Compose 통합 Test를 수행한다. |
| Image 발행 | `main` Push | Main Commit으로 만든 Image만 Docker Hub에 Push한다. |
| 출시 Version | Git Tag `vMAJOR.MINOR.PATCH` | 검증된 SHA Image에 사람이 이해할 수 있는 제품 Version을 연결한다. |
| Registry | Docker Hub Public Repository | 별도의 Pull 인증 없이 EC2가 Version이 명시된 Image를 가져온다. |
| 실패 알림 | GitHub Actions 결과·인프라 담당자 알림 | 실패를 확인하고 원인에 따라 담당자에게 전달한다. |

### CI가 제공하는 결과

```text
Source Code
→ Test
→ Application Build
→ Docker Image Build
→ Container 통합 확인
→ Version이 식별되는 Docker Image
```

CI의 완료 기준은 EC2 배포가 아니다. **검증을 통과하고 Source Commit을 식별할 수 있는 Docker Image를 만드는 것**까지를 CI의 책임으로 본다.

### V1에서 수용하는 한계

- CI가 통과해도 Test로 정의하지 않은 모든 오류를 발견할 수 있는 것은 아니다.
- 실제 Domain·HTTPS·S3 권한·EC2 환경은 CI에서 완전히 재현하지 않는다.
- 초기에는 모든 화면을 대상으로 하는 브라우저 E2E Test를 필수 Gate로 두지 않는다.
- Format 통일과 새로운 정적 분석 도구 도입보다 핵심 기능 Test와 배포 가능성 검증을 우선한다.
- 운영환경 배포와 배포 후 Health Check·Rollback은 이후 CD 설계에서 다룬다.

---

## 2. CI 목표와 제약조건

### 2.1 CI 목표

선잘알의 CI는 다음 상태를 유지하는 데 목적이 있다.

1. Test와 Build에 실패한 변경이 Dev와 Main에 반영되지 않아야 한다.
2. 여러 기능을 통합한 뒤에도 핵심 사용자 흐름이 유지되어야 한다.
3. 운영에 사용할 Frontend·Backend Image를 Dockerfile로 생성할 수 있어야 한다.
4. Image를 만든 Source Commit과 제품 Version을 확인할 수 있어야 한다.
5. 클라우드 담당자 1명이 CI 서버를 별도로 운영하지 않고 Pipeline을 관리할 수 있어야 한다.

### 2.2 현재 제약조건

| 조건 | 현재 상황 | CI 설계에 반영한 내용 |
|---|---|---|
| 출시 단계 | 실제 사용자 검증 전인 V1 | 핵심 기능과 배포 Artifact 검증에 필요한 단계부터 적용한다. |
| 팀 규모 | 6명이 동시에 개발 | Pull Request를 통합 지점으로 사용한다. |
| 운영 인력 | 클라우드 담당자 1명 | 별도 CI 서버가 필요 없는 GitHub-hosted Runner를 사용한다. |
| 일정 | 빠른 V1 출시가 우선 | 새로운 도구 도입과 복잡한 Test 환경을 최소화한다. |
| 비용 | 월 30만 원과 Cloud Credit | GitHub Actions 제공량을 우선 사용하고 실행 횟수와 Cache를 관리한다. |
| 배포 구조 | 단일 EC2·Docker Compose | 운영 전 Docker Image와 Compose 연결을 확인한다. |
| 배포 Artifact | Frontend·Backend Docker Image | Main Commit과 Image Tag를 연결한다. |
| Registry | Docker Hub Public Repository | EC2 Pull 인증은 추가하지 않고 Push Token만 관리한다. |
| 서비스 특성 | 사용자·친구·비선호·상품·선물 이력이 연결됨 | 단순 Compile보다 데이터 관계와 핵심 흐름 Test를 우선한다. |

---

## 3. 선잘알에 CI가 필요한 이유

### 3.1 여러 변경을 합친 결과는 개별 개발환경과 다를 수 있다

각 기능이 개발자의 환경에서 정상적으로 동작해도 여러 변경을 합친 뒤에는 다음 문제가 발생할 수 있다.

- Frontend가 기대하는 API와 Backend 응답이 달라진다.
- Backend의 Entity와 MySQL Table 구조가 일치하지 않는다.
- 비선호 기능 변경이 상품 탐색 결과에 영향을 준다.
- 받는 사람 선택과 선물 이력의 사용자 ID가 다르게 전달된다.
- Application Build는 성공하지만 Dockerfile에서 실행 파일을 찾지 못한다.
- Nginx의 `/api` 경로와 Backend Port가 일치하지 않는다.

따라서 개인의 로컬 확인을 통합 성공 기준으로 사용하지 않고, GitHub Actions의 공통 환경에서 같은 절차로 검증한다.

### 3.2 선잘알에서 우선 차단할 문제

| 우선순위 | 문제 | 사용자에게 미치는 영향 |
|---:|---|---|
| 1 | 다른 사용자의 정보에 접근함 | 친구·비선호·선물 이력이 노출될 수 있다. |
| 2 | 선택한 대상과 다른 수신자에게 선물이 기록됨 | 핵심 기능의 결과가 잘못된다. |
| 3 | 선물 이력이 누락·중복·부분 저장됨 | 화면의 완료 결과와 실제 데이터가 달라진다. |
| 4 | 수신자의 비선호 정보가 반영되지 않음 | 서비스의 핵심 차별 기능이 동작하지 않는다. |
| 5 | Frontend와 Backend의 API 규격이 다름 | 개별 Build가 성공해도 사용자 흐름이 중단된다. |
| 6 | Backend와 MySQL의 구조가 다름 | 데이터 저장·조회 또는 Application 실행이 실패한다. |
| 7 | Nginx Routing이 잘못됨 | 화면은 열려도 API 기능을 사용할 수 없다. |

CI 도구가 이 문제를 스스로 발견하는 것은 아니다. 기능 개발자가 작성한 Test를 CI가 반복 실행하고, 실패 결과를 Merge 조건에 연결하여 문제가 다음 단계로 진행되는 것을 막는다.

### 3.3 CI와 Container 통합의 구분

CI의 Integration은 여러 개발자의 변경을 공유 Branch에 지속적으로 합치는 것을 의미한다. Nginx·Backend·MySQL을 함께 실행하는 것은 CI 안에서 수행하는 Container 통합 Test이다.

```text
코드 통합
→ 기능 Branch의 변경을 Dev와 Main에 합칠 수 있는지 확인

Container 통합 Test
→ Build한 Image들이 실제 배포 구조에서 연결되는지 확인
```

Certbot은 인증서 발급·갱신 시 실행하는 일회성 Container이므로 일반 CI의 Container 통합 Test에서는 제외한다.

---

## 4. CI 도구 선택

### 4.1 GitHub Actions를 선택한 이유

> 선잘알 V1의 CI 도구로 GitHub Actions를 사용한다.

현재 Source Code와 Pull Request를 GitHub에서 관리한다. GitHub Actions를 사용하면 별도의 CI 서비스 연결 없이 Pull Request와 Branch Push를 기준으로 Test·Build를 실행하고, 그 결과를 Merge 조건으로 사용할 수 있다.

#### 선택 기준

| 현재 조건 | GitHub Actions 적용 방식 |
|---|---|
| GitHub에서 Source Code를 관리한다. | Repository Event를 CI Trigger로 직접 사용한다. |
| Pull Request로 변경을 통합한다. | 실행 결과를 Pull Request Check로 표시한다. |
| 문제가 있는 변경을 차단해야 한다. | Required Status Check를 Dev와 Main의 Merge 조건으로 사용한다. |
| 클라우드 담당자가 1명이다. | GitHub-hosted Runner를 사용해 별도 CI 서버 운영을 제외한다. |
| 빠르게 V1을 출시해야 한다. | 팀이 사용해 본 도구를 선택하여 학습과 구축 시간을 줄인다. |
| Docker Hub를 Registry로 사용한다. | 검증 후 Docker Hub Push까지 하나의 Workflow로 연결한다. |
| 실행 비용을 줄여야 한다. | 필요한 Trigger만 사용하고 npm·Gradle·Docker Cache를 적용한다. |

### 4.2 대안 도구를 사용하지 않는 이유

| 도구 | 장점 | V1에서 제외하는 이유 |
|---|---|---|
| Jenkins | 다양한 Build 환경과 Plugin을 세밀하게 구성할 수 있다. | Controller·Agent·Plugin·Backup·Upgrade를 직접 운영해야 하며 현재 요구보다 관리 부담이 크다. |
| GitLab CI | GitLab Repository와 Pipeline을 한 플랫폼에서 관리할 수 있다. | Source Code는 GitHub에 있으므로 외부 Repository 연결과 권한 관리가 추가된다. |

**현재 협업 방식과 Docker Image 배포 흐름에 가장 자연스럽게 연결되고, 클라우드 담당자 1명이 추가 서버 없이 관리할 수 있기 때문에 선택한다.**

### 4.3 비용 관리

- 표준 GitHub-hosted Runner의 현재 Plan 제공량을 우선 사용한다.
- 모든 기능 Branch Push에서 전체 CI를 실행하지 않고 Pull Request 중심으로 실행한다.
- PR 단계에서는 Docker Hub에 Image를 Push하지 않는다.
- 같은 Branch에 새로운 Commit이 Push되면 이전의 불필요한 실행을 취소한다.
- npm·Gradle·Docker Layer Cache로 의존성 다운로드와 Build 시간을 줄인다.
- Actions 사용량과 비용 알림을 확인한다.

---

## 5. Branch와 CI Trigger 정책

### 5.1 Branch 역할

| Branch | 역할 | 운영 배포 여부 |
|---|---|---:|
| `feature/*` | 개별 기능 개발 | 배포하지 않음 |
| `dev` | 여러 기능을 먼저 통합하고 기능 간 영향을 확인 | 운영에 배포하지 않음 |
| `main` | 운영에 배포할 수 있는 코드 관리 | 배포 후보 |

Dev는 Git 충돌만 해결하는 Branch가 아니다. 사용자·친구·비선호·상품·선물처럼 서로 연결된 기능을 Main에 반영하기 전에 먼저 결합하고 전체 동작을 확인하는 통합 지점으로 사용한다.

### 5.2 Trigger 정책

| Trigger | 실행 내용 | Docker Hub Push | 필요한 이유 |
|---|---|---:|---|
| `feature/*` → `dev` Pull Request | 기능 Test·Application Build | 하지 않음 | 개별 기능이 Dev에 통합 가능한지 확인한다. |
| `dev` Push | 합쳐진 코드의 전체 Test·Application Build | 하지 않음 | 여러 기능을 합친 뒤 발생한 문제를 확인한다. |
| `dev` → `main` Pull Request | 전체 Test·Image Build·Container·Compose 통합 Test | 하지 않음 | 운영 Branch에 반영하기 전 최종 품질 Gate로 사용한다. |
| `main` Push | 최종 Commit 검증·Image Build·SHA Tag Push | 수행 | Main에 확정된 코드만 배포 Artifact로 발행한다. |
| `v*.*.*` Tag 생성 | Version 형식과 SHA Image 확인·제품 Version Tag 부여 | 수행 | 검증된 Image와 제품 출시 Version을 연결한다. |

### 5.3 Pull Request와 Push의 역할

```text
Pull Request Trigger
→ 이 변경을 다음 Branch에 합쳐도 되는가

Main Push Trigger
→ Main에 확정된 Commit으로 어떤 Image를 만들었는가
```

CI를 Main Merge 이후에만 실행하면 문제가 있는 코드가 이미 Main에 반영된 뒤 실패한다. 따라서 `dev`와 `main` 대상 Pull Request에 Required Status Check를 설정하고, 검증 성공을 Merge 조건으로 사용한다.

### 5.4 직접 Push 제한

- `dev`와 `main`에 직접 Push하지 않는다.
- 변경은 Pull Request를 통해서만 반영한다.
- 필수 CI Check가 성공하기 전에는 Merge하지 않는다.
- 실패한 Check를 관리자 권한으로 우회하지 않는다.
- 긴급 수정도 별도의 `hotfix/*` Branch와 Pull Request를 사용한다.

---

## 6. CI Pipeline

### 6.1 전체 흐름

```mermaid
flowchart TD
    A["기능 Branch"] --> B["Dev PR: Test·Build"]
    B -->|성공| C["Dev 통합"]
    B -->|실패| X["수정 후 재검증"]
    C --> D["Main PR: 전체 검증"]
    D -->|실패| X
    D -->|성공| E["Main Merge"]
    E --> F["SHA Image Build·Push"]
    F --> G["Version Tag 연결"]
```

### 6.2 품질 Gate

| Gate | 통과 조건 | 실패 시 결과 |
|---|---|---|
| Dev 통합 Gate | 기능 Test와 Application Build 성공 | Dev Merge 차단 |
| Main 반영 Gate | 전체 Test·Image Build·Compose 통합 Test 성공 | Main Merge 차단 |
| Image 발행 Gate | Main Commit Image Build·실행 확인 성공 | Docker Hub Push 중단 |
| Version Gate | Git Tag 형식·Main Commit·SHA Image 존재 확인 | 제품 Version Tag 발행 중단 |

### 6.3 `feature/*` → `dev` Pipeline

```text
Source Checkout
→ 실행환경 설정
→ 의존성 설치
→ 기능 Test
→ Application Build
→ 결과 보고
```

이 단계에서는 Docker Image를 만들지 않는다. 운영 반영까지 남은 단계가 있고, 기능 Branch마다 Docker Build를 반복하는 것보다 기능과 Application의 통합 가능성을 빠르게 확인하는 것이 우선이기 때문이다.

### 6.4 `dev` → `main` Pipeline

```text
Source Checkout
→ 실행환경 설정
→ 의존성 설치
→ 전체 Test
→ Application Build
→ Docker Image Build
→ Container 실행 Test
→ Docker Compose 통합 Test
→ 결과 보고
```

이 단계에서는 Dockerfile로 실제 Image를 만들 수 있는지와 Nginx·Backend·MySQL이 연결되는지를 확인한다. 검증용 Image는 Docker Hub에 Push하지 않는다.

### 6.5 `main` Pipeline

```text
Main Commit Checkout
→ 최종 Test·Build
→ Docker Image Build
→ 최소 실행 확인
→ Commit SHA Tag 생성
→ Docker Hub Push
→ 발행 결과 기록
```

Pull Request에서 확인한 상태와 실제 Main Commit이 다를 수 있으므로 배포 Artifact는 Main에 확정된 Commit으로 다시 만든다. Docker Build Cache를 사용하여 중복 Build 시간을 줄인다.

---

## 7. 단계별 검증 명세

### 7.1 공통 준비 단계

| 단계 | Frontend | Backend | 목적 |
|---|---|---|---|
| Checkout | 검증 대상 Commit 가져오기 | 검증 대상 Commit 가져오기 | 결과와 Source Commit을 연결한다. |
| 실행환경 | Node.js·npm Version 고정 | JDK·Gradle Wrapper 사용 | 팀원 환경 차이를 줄인다. |
| Cache | npm Cache | Gradle Cache | 실행 시간과 비용을 줄인다. |
| 의존성 설치 | `npm ci` | Gradle 의존성 해석 | Lock File과 의존성 문제를 확인한다. |

### 7.2 V1에서 수행하는 코드 검증

| 검증 | 적용 방식 | 확인할 문제 |
|---|---|---|
| Frontend Type Check | TypeScript 사용 시 별도 실행 | API·Component 자료형 불일치 |
| 기존 오류 중심 Lint | 프로젝트에 이미 설정된 경우에만 실행 | React Hook 등 실제 동작에 영향을 줄 수 있는 오류 |
| Frontend Unit Test | 핵심 Component와 상태 처리 중심 | 품절 상태·수신자 선택·완료와 오류 메시지 |
| Backend Unit Test | Service의 핵심 규칙 중심 | 권한·비선호 반영·선물 완료·중복 처리 |
| Backend–MySQL 통합 Test | 테스트용 MySQL 사용 | Query·관계·Transaction·저장·조회 |
| Application Build | Frontend Production Build·Backend JAR 생성 | 실행 결과물을 만들 수 있는지 확인 |

### 7.3 선잘알 핵심 Test

| 기능 | 최소 확인 조건 |
|---|---|
| 인증·권한 | 인증되지 않은 요청과 다른 사용자의 정보 접근을 차단한다. |
| 친구 검색 | 이름·이메일 부분 검색과 사용자 식별이 정상적으로 동작한다. |
| 받는 사람 선택 | Frontend에서 선택한 사용자와 Backend에 전달된 수신자가 일치한다. |
| 비선호 반영 | 발신자가 아니라 수신자의 최신 비선호 정보가 상품 결과에 반영된다. |
| 품절 처리 | 품절되거나 존재하지 않는 상품은 선물 완료 대상으로 처리하지 않는다. |
| 선물 완료 | 발신자·수신자·상품이 일치하는 이력을 정확히 한 건 저장한다. |
| 중복 방지 | 같은 요청이 반복되어도 의도하지 않은 중복 이력을 만들지 않는다. |
| Transaction | 처리 중 실패하면 일부 데이터만 저장된 상태를 남기지 않는다. |
| 선물 이력 | 보낸 선물과 받은 선물을 정해진 사용자만 조회할 수 있다. |

선물 완료는 HTTP 성공 응답만으로 정상이라고 판단하지 않는다.

```text
성공 응답
+ 발신자·수신자·상품 일치
+ 선물 이력 저장
+ 중복 이력 없음
= 선물 완료 Test 성공
```

### 7.4 Docker Image Build

직접 만드는 Image는 Frontend 결과물이 포함된 Nginx Image와 Backend Image 두 개이다. MySQL과 Certbot은 Version이 고정된 공식 Image를 사용한다.

| Image | Build 과정 | 확인 항목 |
|---|---|---|
| Frontend·Nginx | Node.js에서 Frontend Build 후 결과물을 Nginx Image에 복사 | `dist` 경로·Nginx 설정·정적 파일 포함 |
| Backend | Spring Boot JAR를 Java Runtime Image에 복사 | JAR 경로·실행 명령·Runtime Version |

공통으로 다음을 확인한다.

- Base Image Version이 명시되어 있는가
- `.dockerignore`가 필요한 파일을 제외하지 않았는가
- `.env`와 Secret이 Build Context와 Image에 포함되지 않았는가
- EC2에서 실행할 수 있는 Architecture로 생성되는가
- Application 실행 파일과 설정 경로가 맞는가

### 7.5 Container와 Compose 통합 Test

```mermaid
flowchart LR
    A["HTTP 요청"] --> B["Nginx"]
    B -->|"/api"| C["Backend"]
    C --> D["MySQL"]
```

| 확인 항목 | 성공 기준 |
|---|---|
| MySQL | Health Check가 성공하고 Test Schema를 준비한다. |
| Backend | MySQL 연결 후 Health Check가 성공한다. |
| Nginx | Frontend 파일을 반환하고 `/api`를 Backend로 전달한다. |
| Network | Service 이름을 사용해 Container끼리 통신한다. |
| 실행 순서 | 의존 서비스가 정상 상태가 된 뒤 다음 서비스를 시작한다. |
| API Smoke | Health Check와 최소 핵심 API 요청에 정상 응답한다. |

### 7.6 V1에서 제외하거나 보류하는 검사

| 항목 | 결정 | 이유 |
|---|---|---|
| Format 검사 | 제외 | 실행 결과에 직접 영향을 주지 않으며 팀 규칙이 확정되지 않았다. |
| Style 중심 Lint | 제외 | 기능상 문제가 없는 변경을 형식 규칙으로 차단하지 않는다. |
| 새로운 Backend 정적 분석 도구 | 보류 | 규칙 선정과 기존 코드 수정 비용이 현재 이점보다 크다. |
| 전체 화면 E2E Test | 보류 | 작성·실행·유지 비용이 커 핵심 흐름부터 검증한다. |
| 실제 OAuth·S3 Test | CI에서 제외 | 실제 권한과 외부 환경은 배포 후 확인 대상이다. |
| 실제 Certbot 발급 Test | CI에서 제외 | Domain과 외부 인증기관에 의존하며 일반 요청 경로에 포함되지 않는다. |
| 대규모 부하 Test | 제외 | 트래픽 데이터가 없고 현재 CI의 목적과 다르다. |

제외는 해당 검사가 중요하지 않다는 뜻이 아니다. **V1에서는 사용자 결과와 배포 실패에 직접 연결되는 검증을 먼저 적용한다는 의미**이다.

### 7.7 Test Code가 부족한 경우

기능 Test가 작성되지 않았다면 CI는 해당 기능의 정상 동작을 자동으로 판단할 수 없다. 초기에는 다음 순서로 최소 검증을 확보한다.

1. Application Context와 Health Check를 확인한다.
2. 테스트용 MySQL 연결과 기본 저장·조회를 확인한다.
3. `curl` 또는 API Test Script로 핵심 흐름을 확인한다.
4. 기능 개발자가 변경한 핵심 규칙의 Test를 추가한다.
5. 자동화되지 않은 부분은 Main Merge 전 수동 확인 결과를 기록한다.

기능 개발자는 기능 Test를 작성하고, 클라우드 담당자는 해당 Test가 CI에서 빠지지 않고 실행되도록 한다.

---

## 8. Docker Image 관리

### 8.1 Docker Hub Public Repository

> Frontend와 Backend Image는 Docker Hub Public Repository에 분리하여 저장한다.

| Repository | 저장 대상 |
|---|---|
| `<namespace>/seonjalal-frontend` | Frontend 정적 파일이 포함된 Nginx Image |
| `<namespace>/seonjalal-backend` | Spring Boot Backend Image |

Public Repository는 별도의 Pull 인증 없이 EC2가 Image를 가져올 수 있어 운영 절차가 단순하다. Public Image에도 운영 데이터와 Secret은 포함하지 않는다.

### 8.2 Tag 정책

하나의 Image에 제품 Version과 Git Commit SHA를 각각 표시한다.

```text
seonjalal-frontend:git-a1b2c3d
seonjalal-frontend:1.1.0

seonjalal-backend:git-e4f5g6h
seonjalal-backend:1.1.0
```

| Tag | 역할 | 생성 방식 |
|---|---|---|
| `git-<short-sha>` | 정확한 Source Commit 식별 | Main Workflow가 자동 생성 |
| `MAJOR.MINOR.PATCH` | 제품 출시 Version 식별 | Version Tag 생성 시 연결 |
| `latest` | 사용하지 않음 | 생성하지 않음 |

### 8.3 제품 Version 규칙

```text
MAJOR.MINOR.PATCH
```

| 구분 | 선잘알의 증가 기준 | 예시 |
|---|---|---|
| MAJOR | V1·V2·V3 제품 출시 단계 변경 | `1.3.2 → 2.0.0` |
| MINOR | 현재 제품 단계에 새로운 기능 추가 | `1.2.3 → 1.3.0` |
| PATCH | 기존 기능의 오류 수정 | `1.3.0 → 1.3.1` |

엄격한 Semantic Versioning의 API 호환성 기준을 그대로 적용하는 것이 아니라, `MAJOR.MINOR.PATCH` 형식을 제품 출시 단계에 맞게 단순화하여 사용한다.

### 8.4 Image 발행 흐름

```text
Main Merge
→ Main Commit으로 Image Build·검증
→ git-<short-sha> Tag로 Push
→ v1.1.0 Git Tag 생성
→ 같은 SHA Image에 1.1.0 제품 Tag 연결
```

제품 Version을 부여할 때 Image를 다시 Build하지 않는다. Test한 Image와 출시한 Image가 달라지는 것을 방지하기 위해 검증한 SHA Image에 추가 Tag만 부여한다.

### 8.5 Tag 변경 방지

- 이미 발행한 제품 Version과 Commit SHA Tag는 덮어쓰지 않는다.
- Push 전에 동일한 Tag가 존재하는지 확인한다.
- 동일한 Tag가 존재하면 Workflow를 실패 처리한다.
- Docker Hub Push는 GitHub Actions만 수행한다.
- 운영 배포에 `latest`를 사용하지 않는다.

### 8.6 오래된 Image 관리

새 Image를 만들었다는 이유로 기존 Image를 즉시 삭제하지 않는다. 이전 정상 Image는 배포 실패 시 롤백에 필요하다.

- 현재 운영 Version을 보관한다.
- 직전 정상 Version을 반드시 보관한다.
- 최근 제품 Version 5개를 우선 보관한다.
- 제품 Version과 연결되지 않은 오래된 SHA Image를 정리 대상으로 삼는다.
- 실패한 Build와 PR 검증용 Image는 Docker Hub에 Push하지 않는다.
- 초기에는 월 1회 수동으로 확인하고, Image가 실제로 누적되면 정리 자동화를 검토한다.
- Image 삭제는 Build·Push Workflow와 분리한다.

---

## 9. 실패 처리 정책

### 9.1 공통 원칙

> 어느 단계에서든 필수 검증이 실패하면 이후 단계를 실행하지 않는다.

```text
Test 실패
→ Build·Image 단계 중단

Application Build 실패
→ Image Build 중단

Docker Image Build·실행 실패
→ Docker Hub Push 중단

Docker Hub Push 실패
→ 배포 가능한 Version으로 기록하지 않음
```

- 실패한 변경은 Dev와 Main에 Merge하지 않는다.
- 실패한 Image는 운영 배포 대상으로 사용하지 않는다.
- 실패를 숨기기 위해 Test를 임의로 제외하거나 Check를 우회하지 않는다.
- 실패 로그와 Test 결과를 확인할 수 있게 남긴다.
- 코드 수정 후 새로운 Commit으로 다시 검증한다.
- 일시적인 외부 장애로 확인된 경우에만 같은 Commit의 Workflow를 재실행한다.

### 9.2 Test 실패

| 실패 구분 | 예시 | 처리 |
|---|---|---|
| 기능 Test 실패 | 비선호 미반영·수신자 불일치·중복 이력 | Merge를 차단하고 기능 작성자가 수정한다. |
| 권한 Test 실패 | 다른 사용자의 정보 접근 | 보안 영향이 크므로 다른 단계로 진행하지 않는다. |
| Database 통합 실패 | Query·관계·Transaction 오류 | Backend와 Schema를 확인한 뒤 다시 Test한다. |
| API 계약 실패 | Request·Response 형식 불일치 | Frontend·Backend 담당자가 규격을 맞춘다. |
| Compose Test 실패 | Nginx·Backend·MySQL 연결 실패 | Image·Network·환경변수 설정을 확인한다. |
| Test 환경 실패 | Runner·MySQL Container·의존성 다운로드 오류 | 인프라 담당자가 코드 실패와 구분하여 확인한다. |
| Flaky Test | 같은 Commit이 불규칙하게 성공·실패 | 성공할 때까지 재실행하지 않고 Test 원인을 수정한다. |

### 9.3 Application Build 실패

| 대상 | 실패 예시 | 처리 |
|---|---|---|
| Frontend | 의존성·Type·Import·Vite Build 오류 | Image Build를 중단하고 Frontend 변경 작성자가 수정한다. |
| Backend | Java Compile·Gradle·JAR 생성 오류 | Image Build를 중단하고 Backend 변경 작성자가 수정한다. |
| 공통 | JDK·Node.js Version 또는 Runner 자원 문제 | 인프라 담당자가 Workflow 환경을 확인한다. |

### 9.4 Docker Image Build·실행 실패

| 실패 예시 | 처리 |
|---|---|
| Dockerfile 문법 오류 | Image Build를 중단하고 Dockerfile을 수정한다. |
| Frontend `dist` 또는 Backend JAR 경로 오류 | Application Build 결과와 `COPY` 경로를 맞춘다. |
| Base Image Pull 실패 | Tag 존재 여부와 Docker Hub 상태를 확인한다. |
| Secret이 Build 대상에 포함됨 | Push하지 않고 `.dockerignore`와 Dockerfile을 수정한다. |
| Architecture 불일치 | EC2가 실행할 Platform으로 다시 Build한다. |
| Container 즉시 종료 | `ENTRYPOINT`·환경변수·실행 파일을 확인한다. |
| Health Check 실패 | Port·경로·Application 준비 상태를 확인한다. |
| Nginx Routing 실패 | Nginx 설정과 Backend Service 이름·Port를 확인한다. |

### 9.5 Docker Hub Push·Version 실패

| 실패 예시 | 처리 |
|---|---|
| Docker Hub 로그인 실패 | GitHub Actions Secret과 Token 만료·권한을 확인한다. |
| Repository 이름 오류 | Namespace와 Repository 이름을 수정한다. |
| 기존 Tag와 충돌 | 기존 Tag를 덮어쓰지 않고 새로운 Version을 결정한다. |
| Frontend만 Push 성공 | 제품 Release를 완료로 처리하지 않고 Backend 문제를 해결한다. |
| SHA Image가 없음 | 제품 Version Tag 발행을 중단하고 Main Workflow를 확인한다. |
| Git Tag와 Image Tag 불일치 | Main Commit과 SHA Image의 연결을 다시 확인한다. |

기존에 운영 중인 Image는 삭제하거나 변경하지 않는다. 새 Image 발행 실패가 현재 서비스의 중단으로 이어지지 않게 한다.

### 9.6 실패 알림과 담당자

별도의 외부 실패 알림은 초기에는 인프라 담당자 1명이 받는다. 다만 GitHub Actions 결과와 Pull Request Check는 Repository에서 팀원이 확인할 수 있게 유지한다.

```text
실패 발생
→ 인프라 담당자가 1차 확인
→ 코드·Test 문제와 Pipeline 문제 구분
→ 변경 작성자에게 원인과 로그 전달
→ 수정 후 다시 검증
```

| 실패 영역 | 1차 확인 | 수정 책임 |
|---|---|---|
| 기능·Test Code | 인프라 담당자 | 해당 기능 개발자 |
| Frontend·Backend Build | 인프라 담당자 | 해당 변경 개발자 |
| Dockerfile | 인프라 담당자 | Application 개발자와 인프라 담당자 공동 |
| Workflow·Runner·Cache | 인프라 담당자 | 인프라 담당자 |
| Docker Hub 인증·Tag | 인프라 담당자 | 인프라 담당자 |

초기에는 GitHub Actions의 실패 결과와 GitHub Notification을 사용한다. 실패 누락이 반복될 때 Discord·Slack 등의 별도 알림 연동을 검토한다.

---

## 10. Secret과 실행 권한

### 10.1 CI에서 사용하는 Secret

| Secret | 사용 시점 | 사용하지 않는 시점 |
|---|---|---|
| Docker Hub 사용자 이름 | Main Image Push | 일반 Test |
| Docker Hub Push Token | Main Image Push | Pull Request Test |
| Test용 Application 값 | Backend 통합 Test | 운영 실행 |

운영 Database·JWT·OAuth Secret과 EC2 SSH Key는 CI Test에 제공하지 않는다. 이후 CD Workflow가 필요할 때 배포 권한을 별도로 정의한다.

### 10.2 Public Image와 Secret 분리

- `.env`를 Git에 Commit하지 않는다.
- `.env`를 `.dockerignore`에 추가한다.
- Dockerfile에서 Secret 파일을 `COPY`하지 않는다.
- Frontend Build 환경변수에 Secret을 넣지 않는다.
- Docker Hub Token은 GitHub Actions Secret으로만 제공한다.
- Test에는 운영정보가 아닌 테스트용 값을 사용한다.

### 10.3 최소 권한

- Pull Request Workflow에는 Docker Hub Push Token을 제공하지 않는다.
- Docker Hub Token은 Image Push에 필요한 권한만 사용한다.
- Workflow 기본 권한은 Source Code 읽기를 기준으로 한다.
- 외부 Action은 필요한 것만 사용하고 Version을 명시한다.

---

## 11. 선택 이유와 수용한 한계

| 서비스 관점의 결정 | 현재 선택 | 수용한 한계 |
|---|---|---|
| 빠르게 CI를 구축한다. | GitHub Actions와 GitHub-hosted Runner 사용 | GitHub 서비스와 Actions 제공량에 영향을 받는다. |
| 문제가 있는 변경을 조기에 차단한다. | Dev·Main 대상 PR에 품질 Gate 적용 | Test로 정의하지 않은 오류는 발견하지 못한다. |
| 여러 기능을 운영 전 통합한다. | `feature/*` → `dev` → `main` Branch 사용 | Merge 단계와 동일 검증이 일부 반복된다. |
| 기능 개발 중 빠른 피드백을 받는다. | 기능 Test와 Application Build 우선 | 기능 Branch에서는 Docker Image까지 확인하지 않는다. |
| 운영 반영 전 배포 구조를 확인한다. | Main PR에서 Image·Compose 통합 Test | 실제 EC2·HTTPS·S3 환경을 완전히 재현하지 않는다. |
| 코드 형식보다 사용자 결과를 우선한다. | Format과 Style 중심 Lint 제외 | 코드 형식이 팀원마다 달라질 수 있다. |
| 새로운 분석 도구 학습을 줄인다. | 기존 오류 중심 Lint만 조건부 사용 | 일부 잠재적 오류를 자동으로 발견하지 못한다. |
| Image 발행 실수를 줄인다. | Main Commit SHA 기반 자동 Tag | Main Workflow가 실패하면 새로운 Image를 발행하지 못한다. |
| EC2 Pull 절차를 단순화한다. | Docker Hub Public Repository 사용 | Image와 내부 구조를 외부에서 내려받아 확인할 수 있다. |
| 정확한 Version으로 배포한다. | 제품 Version과 Commit SHA Tag 사용 | Version 증가 판단은 팀의 합의가 필요하다. |
| Rollback 수단을 유지한다. | 현재·직전 정상 Image 보관 | Docker Hub Image가 일정 기간 누적된다. |
| 알림 구성을 단순하게 유지한다. | 인프라 담당자가 1차 실패 알림 수신 | 담당자가 실패 분류의 병목이 될 수 있다. |

이 설계는 모든 오류를 자동으로 발견하는 Pipeline이 아니다. 현재 선잘알이 감당하기 어려운 실패를 먼저 구분하고, **핵심 기능과 배포 Artifact를 검증한 코드만 Main과 Docker Hub로 진행시키기 위한 V1 품질 Gate**이다.

---

## 12. 참고 자료

- [GitHub Actions 이해하기](https://docs.github.com/en/actions/get-started/understand-github-actions)
- [GitHub Status Checks](https://docs.github.com/en/pull-requests/reference/status-checks)
- [GitHub Actions 요금과 사용량](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [GitHub Actions Dependency Cache](https://docs.github.com/en/actions/concepts/workflows-and-actions/dependency-caching)
- [Docker: GitHub Actions에서 Image Test 후 Push](https://docs.docker.com/build/ci/github-actions/test-before-push/)
- [Docker Hub Tag 관리](https://docs.docker.com/docker-hub/repos/manage/hub-images/tags/)
- [Docker Compose 실행 순서와 Health Check](https://docs.docker.com/compose/how-tos/startup-order/)
- [Jenkins 운영과 확장 고려사항](https://www.jenkins.io/doc/book/scaling/architecting-for-scale/)
- [GitHub Repository에서 GitLab CI/CD 사용](https://docs.gitlab.com/ci/ci_cd_for_external_repos/github_integration/)