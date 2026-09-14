# 6단계: 표준화된 도구 통합 및 외부 API 활용 설계

`v2.0.0` · 2026-09-14 · **연동 경계 정리 · 하네스·도구 파이프라인 미확정**

하네스가 안정화되지 않아 모델의 도구 선택 방식·호출 순서·루프·프레임워크는 아직 확정하지 않는다. 이 페이지는 확정된 저장소와 기존 API 계약, 3단계의 책임 경계를 정리한다. 표의 호출 주체는 모듈 책임이며 실행 순서나 LLM tool 스키마를 확정한 것이 아니다. 전체 구조는 [3단계](서비스-아키텍처-모듈화), 검색 규격은 [5단계](데이터-컨텍스트-보강-설계)를 따른다.

## 1. 호출 주체와 계약

| 호출 주체 | 대상 | 방식·책임 |
|---|---|---|
| Chat·Profile | Search | 내부 함수. 조건·Catalog 버전을 전달하고 실제 상품 ID·근거 반환 |
| Search | AI PostgreSQL + pgvector | psycopg 기반 DB adapter. 명시 조건 + exact search |
| Catalog | Backend 상품 export | `GET /internal/v1/ai/products/export` (§7.9). 전체 자료 검증·버전 build |
| Catalog·Search | Embedding adapter | 문서/질의 변환. 같은 snapshot의 revision·차원·전처리 일치 |
| Chat·Profile | Model adapter | 동일 전역 생성 모델 설정·용량 공유, 스트리밍/구조화 출력 계약 분리 |
| Backend | Profile | §7.6 접수. 결과를 기다리지 않고 저장·실행 소유 확인 후 202 |
| Profile | Backend 프로필 저장 | `POST /api/internal/v1/recipients/{recipientUserId}/profile` (§7.7) |
| Chat | Backend 프로필 조회 | 같은 경로의 GET (§7.8). Turn에서 필요 시 1회 조회 |

SQL 호출은 내부 함수 호출 뒤에 있어도 DB 네트워크 I/O가 발생할 수 있다. PostgreSQL 사용을 “서버 메모리만 읽으므로 왕복 없음”으로 설명하지 않는다. 검색 지연은 측정값으로 기록한다.

## 2. 하네스 안정화 후 결정할 항목

MCP 도입 여부, LangChain·LangGraph 등 프레임워크, 모델이 호출할 도구 스키마, 호출 횟수·순서와 재검색 조건은 하네스 검증 후 결정한다. 같은 애플리케이션 안의 함수 호출과 외부 프로토콜의 비용을 비교하되, 닫힌 상품 도메인이라는 이유만으로 MCP의 필요 여부를 단정하지 않는다.

3단계의 Search·Model·Embedding adapter 경계는 유지한다. 구현은 모델이 제안한 ID·형식·범위·호출 수를 검증해야 하며 임의 URL·SQL을 그대로 실행하지 않는다. 상품 접근·현재 정보·최종 거래 검증의 Backend 책임을 하네스로 옮기지 않는다.

## 3. 실패와 재시도

| 상황 | 처리 |
|---|---|
| 모델·embedding timeout/429/5xx | 재시도 정책은 미확정. 설계 시 전체 deadline·호출 예산과 SDK 재시도를 합산 |
| 답변 일부 공개 후 모델 실패 | 저장된 부분 답변을 보존하고 FAILED. 처음부터 생성한 답변을 이어 붙이지 않음 |
| DB commit 응답 유실 | 같은 UUID·mutation으로 저장 여부 재확인. 새 실행을 만들지 않음 |
| SSE 연결 단절 | 생성은 계속. `afterEventId` 이후 커밋된 이벤트 재생 |
| Profile 결과 전달 일시 실패 | 저장한 동일 payload·sourceVersion으로 최초 1회 + 최대 3회 재시도 |
| Profile 콜백 409 | SUPERSEDED 기록 후 전달 종료 |
| 프로세스 재시작 | 미완료 Turn·RUNNING 분석은 실패 마감. RESULT_READY는 동일 결과 재전송 가능 상태로 보존 |

DB Queue·Chat Worker·DLQ를 기본 구성에 두지 않는다. Profile 분석의 전체 재시도 총량과 Backend의 중복·실패 판정은 [구현 상세 §10.5](서비스-아키텍처-구현-상세#105-활성화-전-backend와-확정할-사항)를 합의한 뒤 활성화한다. backoff 중 모델 슬롯·DB transaction·HTTP 연결을 점유하지 않는다.

## 4. 모델 공급자와 자체 서빙

공급자·생성 모델·embedding 모델은 미정이다. 상용 API 우선이나 특정 GPU 전환을 이번 DB 결정에 포함하지 않는다. 비교는 실제 입력·출력 토큰, 동시성, TTFT·전체 지연, 품질, 운영 인력·가용성 비용을 기준으로 한다. 월 비용 한 숫자만으로 전환 시점을 고정하지 않는다.

adapter는 SDK 변경 범위를 줄이지만 base URL 교체만으로 호환성을 보장하지 않는다. 도구 인자·스트리밍·출력 형식·취소·오류·품질을 다시 검증한다. embedding 교체는 새 catalog version의 문서 벡터와 질의 encoder를 함께 준비해 전환한다. 전체 재색인을 하나의 장기 트랜잭션에서 수행하지 않는다.

## 5. 연동 확인

계약 fixture로 인증·경로·camelCase·ID 범위와 오류를 확인한다. 실제 Backend callback 응답 유실·중복 전송·409, 실제 모델 timeout·부분 스트림 종료, PostgreSQL commit 유실을 별도로 시험한다. mock 성공을 운영 연동 완료로 보고하지 않는다. 미확정 외부 계약은 [모델 API 설계](모델-API-설계)를 기준으로 담당자와 합의한다.
