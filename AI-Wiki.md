# 선잘알 AI Wiki

### 바로가기

- [AI Repository](https://github.com/100-hours-a-week/KTB4-12th-AI)
- [상품 검색 데모](https://wjo-ai-search-demo.hf.space/) — 접속 토큰은 Discord에서 별도 공유
- [검색기 실행·연동 안내](상품-검색기-실행-안내) — Docker 실행, API 호출, 데이터 준비

<br />

## 목차
> - [설계](#설계)
> - [연동 명세](#연동-명세)
> - [주간 공유](#주간-공유)
> - [PL 미팅](#pl-미팅)
> - [담당](#담당)
> - [주요 기능](#주요-기능)
> - [개발 우선순위](#개발-우선순위)

<br />

## 설계
각 설계 문서로 향하는 링크
- [[모델 API 설계]]
- [[모델 추론 성능 최적화]]
- [[서비스 아키텍처 모듈화]]
- [[멀티스텝 파이프라인 설계]]
- [[데이터 컨텍스트 보강 설계]]
- [[표준화된 도구 통합 및 외부 API 활용 설계]]
- [[서비스 인프라 확장성과 모니터링 설계]]
- [[최종 통합 설계 및 회고]]

<br />

## 연동 명세
- [[풀스택 AI 기능 연동 명세 v1]] — FE·BE 역할, 프로필 GET 전환, 상품 동기화·현재 구현 상태
- [[모델 API 설계]] — 프로파일링 POST·프로필 GET·상품 전체 export의 상세 계약
- [[AI 백엔드 채팅 API 명세서]] — 차기 v1.6 계약과 현재 v1.5 호환 범위

현재 HF 채팅은 v1.5다. AI가 프로필 GET으로 원본을 조회하는 v1.6은 구현·배포 전이며, 요청에서 recipientContext를 생략하는 것만으로 자동 조회가 켜지지 않는다.
- [[풀스택_BE_요청_제안서_202609008]] — 과거 요청 기록. 현재 계약은 위 두 문서를 따른다.

<br />

## 주간 공유

- [9월 15일 타운홀: 상품 DB 수집과 상품 탐색 트러블슈팅](AI-타운홀-2026-09-15) — 도표 4장 · [발표용 PDF](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/ai-townhall-2026-09-15/results-v10/slides.pdf)

<br />

## PL 미팅

- [2026년 09월 23일 (수)](AI-PL-미팅-2026-09-23) — Dylan, Emet
- [2026년 10월 02일 (금)](AI-PL-미팅-2026-10-02) — Dylan, Emet
- [2026년 10월 07일 (수)](AI-PL-미팅-2026-10-07) — Dylan, Emet
- [2026년 10월 13일 (화)](AI-PL-미팅-2026-10-13) — Dylan, Emet

<br />

## 담당
- Emet, Dylan

<br />

## 주요 기능
- 상황 맞춤 선물 추천 (자연어)
- 예산 맞춤 선물 조합
- 선물 메시지 카드 생성
- 수령 이력 기반 개인화 추천
- 단체 선물 후보 추천

<br />

## 개발 우선순위

MVP의 비선호 카테고리 우선순위 정렬(PB4)은 Backend에서 처리하며, 별도 AI 모델·API 구현은 필요하지 않다. AI팀은 MVP 개발 기간에 v2 기능을 선행 개발한다.

1. **v2 선행 개발**: 상품 검색과 AI 채팅 기반 상황 맞춤 추천
2. **v3**: 취향·리뷰 분석 기반 개인화 추천

<br />

## 기술 스택

통합 AI 서비스 설계(2026-09-14)의 기준은 **Python·FastAPI·Uvicorn + AI 전용 PostgreSQL·pgvector**다. DB 연동은 SQLAlchemy·psycopg, 마이그레이션은 Alembic, 외부 HTTP는 HTTPX를 사용한다. [선정 이유](서비스-아키텍처-모듈화#5-기술-선정) · [DB 설계](서비스-아키텍처-구현-상세#16-postgresql-저장-설계)

현재 공유한 검색기는 **독립 FastAPI HTTP 서비스**로, Kiwi·BM25F와 Jina nano 임베딩 검색을 사용한다. 상품·벡터는 파일 snapshot으로 관리하며 실행에 PostgreSQL·pgvector나 MCP가 필요하지 않다. HF 채팅에서 독립 검색 API 호출은 검증했다. 실제 BE의 상품 ID·프로필 GET과 선택적 프로파일러의 연동은 별도 검증 대상이다. [구현·실행 기준](상품-검색기-실행-안내)

<br />

## 조사
> - [[선호도 정보]]
> - [[논문 분석]]
<br />


## 테스트 및 검증


<br />

## 아키텍처 제안

- [AI 메시지 큐 통신 아키텍처 제안](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/AI-%EB%A9%94%EC%8B%9C%EC%A7%80-%ED%81%90-%ED%86%B5%EC%8B%A0-%EC%95%84%ED%82%A4%ED%85%8D%EC%B2%98-%EC%A0%9C%EC%95%88) — 검토용 제안, 구조·처리 순서 도표와 도입 근거

- [2026년 10월 2일 Alex PL 미팅 — 추천 갱신과 MQ 도입 기준](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/AI-PL-%EB%AF%B8%ED%8C%85-2026-10-02-%EC%B6%94%EC%B2%9C-%EA%B0%B1%EC%8B%A0%EA%B3%BC-MQ-%EB%8F%84%EC%9E%85-%EA%B8%B0%EC%A4%80) — DB 영속 대기·HTTP 재시도와 RabbitMQ 비교
