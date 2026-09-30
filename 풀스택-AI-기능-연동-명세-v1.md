# 풀스택 AI 연동 안내

> 2026-09-30 · 담당 Dylan
> FE·BE의 구현 순서와 연결 조건을 정리한다. **요청·응답 필드와 SSE 계약은 [AI 채팅 API 명세서](AI-백엔드-채팅-API-명세서) 한 곳에서 관리한다.** 기존 공유 링크를 유지하기 위해 페이지 URL은 바꾸지 않는다.

## 1. 무엇을 연결하는가

```mermaid
flowchart LR
    FE[제품 FE] <-->|로그인 API · SSE| BE[서비스 BE]
    BE <-->|서비스 인증 · 채팅 API| AI[AI 채팅 서버]
    BE <--> USERS[회원 · 수신자 · 취향 DB]
    AI --> SEARCH[상품 검색기]
    AI --> LLM[LLM API]
    AI <--> STORE[대화 · 이벤트 · QA DB]
```

| 담당 | 구현 책임 |
|---|---|
| FE | 수신자 선택, 질문 입력, 답변·카드 렌더링, 진행·실패·취소 표시, 커서 기반 복구 |
| BE | 로그인·대화 소유권·수신자 접근 권한 검증, 취향 원본 구성, AI API 호출, SSE 중계, 상품 상세 제공 |
| AI | 턴 입력 저장, 맥락 해석·검색·답변 생성, 이벤트 저장·재생·취소, 팀 테스트 화면·관리자 QA |

제품 FE에는 AI 서비스 토큰과 LLM 키를 넣지 않는다. AI의 `/demo/*`는 팀 테스트 화면용이므로 제품 FE·BE에서 사용하지 않는다. 팀용 화면·관리자는 HF 전용 기능이 아니라 이후 AI 서비스에서도 유지할 도구다.

## 2. 구현 순서

1. **Mock부터 연결한다.** `https://wjo-ai-chat-mock.hf.space`에서 네 API·SSE·재연결·취소를 확인한다. `/healthz`의 `mode`가 `mock`인지 확인한다.
2. **BE 권한과 binding을 구현한다.** 대화 UUID를 로그인 사용자·수신자 ID에 연결하고, 이후 모든 요청에서 권한을 다시 검증한다.
3. **BE가 새 턴의 취향 입력을 구성한다.** 자기 DB의 원본을 일관되게 읽어 `recipientContext`를 붙인다. 재전송에는 최초 입력을 그대로 사용한다.
4. **FE 화면과 SSE 프록시를 검증한다.** 진행 → 텍스트 → 카드 → 종료, 연결 끊김 후 복구, 실패·취소의 부분 답변을 확인한다.
5. **실제 모델 origin으로 전환한다.** `https://wjo-ai-chat-demo.hf.space`에서 실제 검색·답변과 수신자 취향 반영을 확인한다.
6. **상품 ID를 대조한다.** AI `productId`가 서비스 BE 상품 ID와 일치하는지 확인한 뒤 실제 상세 화면과 연결한다.

두 서버의 `/guide`에 연결 안내, `/guide/backend-client.py`에 독립 클라이언트가 있다. 인증이 필요하며 토큰은 팀 내부로 별도 전달한다. Mock의 `900000001..900000003`은 가상 상품 ID이므로 실제 BE 상품으로 조회하지 않는다.

## 3. BE 공개 경로와 권한

아래는 **AI 측 연동 제안 경로**이며 BE의 구현·배포 완료를 뜻하지 않는다. BE의 기존 라우팅 정책에 맞춰 최종 공개 경로를 정한다. AI origin의 경로는 [채팅 API 명세](AI-백엔드-채팅-API-명세서#3-api-네-개)로 고정한다.

| FE → BE 제안 경로 | BE → AI |
|---|---|
| `PUT /api/v1/recommendations/conversations/{cid}` | `PUT /v1/chat/conversations/{cid}` |
| `PUT …/{cid}/turns/{tid}` | `PUT /v1/chat/conversations/{cid}/turns/{tid}` |
| `GET …/{cid}/turns/{tid}/events` | `GET /v1/chat/conversations/{cid}/turns/{tid}/events` |
| `PUT …/{cid}/turns/{tid}/cancellation` | `PUT /v1/chat/conversations/{cid}/turns/{tid}/cancellation` |

- FE는 대화 생성 시 `recipientUserId`를 보내고, BE가 인증된 `senderUserId`를 붙인다. 친구 관계 ID를 수신자 사용자 ID로 보내지 않는다.
- FE는 턴 요청에 질문을 보낸다. `recipientContext`는 BE가 구성하며 FE 입력을 그대로 신뢰하지 않는다. 제품에서 모델 선택을 노출할지는 별도 제품 결정이다.
- 소유하지 않은 대화의 복구·턴 접수·SSE·취소를 모두 차단한다. AI 서비스 토큰만으로 사용자 권한이 확인됐다고 보지 않는다.
- 성공 응답은 봉투를 중복으로 감싸지 않고, SSE `id`·`event`·`data`와 순서를 보존한다.

### BE에 남길 정보

대화 binding에는 `conversationId`, `senderUserId`, `recipientUserId`, 생성 시각이 필요하다. DBMS·테이블명·인덱스는 BE가 결정한다. 동일 UUID로 사용자나 수신자가 바뀌면 기존 binding을 덮어쓰지 않는다. AI 호출 전에 binding을 확정하고, AI 응답 유실 시에도 같은 binding으로 복구한다.

**응답 유실에 대비한 요청 기록도 필요하다.** 최소한 원래 `turnId`, 정규화된 질문, 모델 지정 여부·값, `recipientContext`를 재전송할 수 있어야 한다. 취향 DB를 다시 읽어 새 값으로 같은 턴을 재시도하면 `409`가 된다. BE는 기존 서비스 DB의 내구성 있는 요청 기록으로 이를 보장한다. 재전송을 지원하는 기간 동안 최초 입력을 복원할 수 있어야 한다. 테이블·만료 기간은 BE가 정하고 AI의 턴 복구 가능 기간과 맞춘다. 기록이 만료됐다고 같은 턴에 최신 취향을 새로 넣어 보내지는 않는다. AI의 답변 블록·SSE 전체 이력을 BE에 중복 저장하라는 뜻은 아니다.

## 4. 수신자 취향과 AI 분석 결과

| 데이터 | 소유·전달 |
|---|---|
| 사용자 취향 문장·비선호 카테고리 | BE 원본. 매 새 턴의 `recipientContext`로 전달 |
| AI가 분석한 선호·비선호 태그와 근거 | AI 저장. 원본 버전이 맞는 결과만 보조 자료로 사용 |
| 해당 턴이 사용한 입력 | AI가 접수 시 고정하고 관리자·QA 기록으로 보존 |

`AVAILABLE`은 등록 데이터 있음, `NONE`은 조회 성공했지만 등록 데이터 없음, `UNAVAILABLE`은 조회 실패다. 객체 생략은 기존 클라이언트 호환용 미제공 상태다. 필드와 제한은 [채팅 API §4](AI-백엔드-채팅-API-명세서#4-수신자-취향-전달)를 따른다.

BE는 버전과 취향 원본을 같은 시점 기준으로 읽는다. 새 메시지에는 최신 원본을 사용하고, 같은 턴의 재시도에는 원래 입력을 사용한다. SSE 재연결·상태 복구·취소 때는 취향을 새로 읽거나 AI 입력을 변경하지 않는다.

**`GET /api/internal/v1/recipients/{recipientUserId}/profile`을 추천풀 캐시 조회로 추가한다.** [요청·응답과 실패 처리](모델-API-설계#78-수신자-프로필-캐시-조회)는 모델 API §7.8에서 관리한다. BE는 §7.7로 저장한 추천 상품 ID·상태·버전을 서비스 인증으로 제공하고, AI는 턴 원본 버전과 일치하는 결과만 선택적으로 사용한다. 원본 전달·AI 태그 보관은 유지한다. BE GET 구현, AI 조회·실행 기록 저장, 실제 분석 DB 연결은 아직 연동 완료가 아니다. 기본 채팅은 캐시 없이도 원본과 대화로 진행한다.

### 4.1 확정한 운영 정책과 구현 책임

2026-09-30 AI 측 적용 방침을 아래처럼 확정했다. BE 구현·팀 문서의 정합성 확인까지 완료됐다는 뜻은 아니다.

| 항목 | 확정 방향 | 구현·연동 책임 |
|---|---|---|
| 수신자 취향 공개 | 추천에는 사용하되 저장 원문·비선호 목록은 발신자에게 직접 공개하지 않음 | AI는 답변 생성 입력과 중간 출력의 정보 경계 구현·검증. BE는 도메인 문서의 공개 범위와 정합성 확인 |
| 취향 조회 실패 | `UNAVAILABLE`로 일반 상담을 계속하고 개인화됐다고 설명하지 않음. 권한 없음은 차단 | BE는 장애와 권한 오류 구분. AI의 UNAVAILABLE 입력 처리는 구현됨 |
| QA 보존·삭제 | 현재 테스트 QA는 보존. 실제 서비스 전 보존 기간과 탈퇴·삭제 요청의 AI 반영 범위·전달 경로 확정 | BE·AI가 요청 기록, 대화, 입력 스냅샷, 분석 결과, 백업까지 범위를 정함. 이번 결정으로 일괄 삭제하거나 무기한 보존을 확정하지 않음 |
| 동일 요청 재전송 | BE의 기존 DB에 원래 요청을 기록하고 재전송 지원 기간 동안 보존 | BE 구현. 구체적인 보존 기간은 AI 복구 기간과 함께 확정 |
| 상품·카테고리 인증 | AI 전용 서비스 인증으로 읽기 허용. 사용자 JWT 재사용 안 함 | BE는 허용 경로·범위·토큰 검증 구현, AI는 해당 URL·토큰 연결 |

채팅의 취향 비공개 정책은 [채팅 API §4.1](AI-백엔드-채팅-API-명세서#41-취향-공개-정책--2026-09-30-확정)을 따른다. BE 요구사항의 비선호 직접 반환 금지와 선물 API의 구체적 비선호 반환 규격 간 차이는 BE 담당 확인 항목으로 남긴다. BE 문서는 이 작업에서 변경하지 않는다.

## 5. SSE 프록시와 화면

- BE는 AI 스트림을 버퍼링하거나 압축해 모아서 보내지 않는다. `Content-Type: text/event-stream`, `Cache-Control: no-store, no-transform`을 유지하고 프록시 버퍼링을 끈다.
- AI heartbeat는 약 10초다. 프록시 idle timeout은 30초보다 길게, 전체 timeout은 최대 생성 기한 180초에 여유를 둔다.
- Authorization 헤더가 필요한 FE는 `fetch` 스트림 등으로 구독한다. 서비스 토큰을 URL Query로 전달하지 않는다.
- FE는 네트워크 chunk를 그대로 하나의 SSE 이벤트라고 가정하지 않는다. UTF-8·줄 경계·이벤트 경계를 누적 파싱한다.
- 완료 여부는 `turn.finished`와 최종 상태로 판단한다. EOF만으로 성공 처리하지 않는다. 복구·중복 제거의 정확한 규칙은 [채팅 API §5](AI-백엔드-채팅-API-명세서#5-응답-모델과-sse)를 따른다.
- 브라우저 연결 종료와 생성 취소는 별개다. 사용자가 중지한 경우 취소 API를 호출한다.
- AI 카드에는 `productId`, `reason`만 있다. 이미지·현재 가격·재고·상품명은 BE 상품 API에서 보완한다. 상품 삭제·조회 실패 시 빈 화면이나 다른 상품으로 대체하지 말고 조회 불가 상태를 표시한다.
- 검색 snapshot의 ID가 BE와 다르면 실상품 연동을 완료했다고 보지 않는다. `KAKAO_GIFT:*` 같은 원본 ID에서 숫자를 추출해 BE ID를 만들지 않는다.

## 6. 상품 전체 동기화

```mermaid
sequenceDiagram
    title 상품 전체 export 흐름
    autonumber
    participant AI
    participant BE as Backend
    participant DB as 상품 DB

    AI->>BE: 전체 상품 요청
    BE->>DB: 현재 상품 조회
    DB-->>BE: 상품 목록
    BE-->>AI: {message, data: {generatedAt, products}}
```

### 6.1 Backend 제공 · 상품 전체 export

AI가 상품 데이터를 갱신하고 싶을 때 호출합니다. Backend에 별도 호출 주기나 scheduler는 두지 않습니다.

#### 요청

```http
GET /internal/v1/ai/products/export
Authorization: Bearer <service_token>
Accept: application/json
```

Body와 Query는 없습니다. `data.products`에는 삭제되지 않고 카테고리가 유효한 전체 상품을 `productId` 오름차순으로 담습니다. 재고가 없는 상품도 `available: false`로 포함합니다.

#### 성공 응답 · 200 OK

```json
{
  "message": "상품 목록을 조회했습니다.",
  "data": {
    "generatedAt": "2026-09-04T09:00:00Z",
    "products": [
      {
        "productId": 1203,
        "name": "데일리 텀블러",
        "brand": "브랜드명",
        "description": "가볍게 들고 다니기 좋은 텀블러",
        "categoryId": 12,
        "categoryName": "리빙",
        "price": 79000,
        "available": true,
        "updatedAt": "2026-09-04T08:30:00Z"
      }
    ]
  }
}
```

JSON 예시는 원소 1개만 표시합니다. 실제 응답에는 조건에 맞는 전체 상품이 들어갑니다.

#### 응답 필드

export의 아래 필드는 키를 모두 포함합니다. `description`은 값이 없으면 `null`이며 키를 생략하지 않습니다. `brand`는 현행 문자열 계약을 따르고, 원본 값이 없는 상품의 처리 정책은 Backend 확인 대상입니다.

| 응답 필드 | 타입 | 원본·계산 | 설명 |
|---|---|---|---|
| `data.generatedAt` | UTC ISO 8601 | Backend 생성 시각 | 목록을 만든 시각 |
| `data.products` | array | 동일 스냅샷의 일관 읽기 결과 | 동기화 대상 전체 상품 |
| `data.products[].productId` | 안전한 양의 정수 | `products.id` | 상품 ID |
| `data.products[].name` | 문자열 | `products.name` | 상품명 |
| `data.products[].brand` | 문자열 | `products.brand` | 브랜드명 |
| `data.products[].description` | 문자열 또는 `null` | `products.description` | 상품 설명 |
| `data.products[].categoryId` | 안전한 양의 정수 | `products.category_id` | 카테고리 ID |
| `data.products[].categoryName` | 문자열 | `categories.name` | 카테고리명 |
| `data.products[].price` | 0 이상 정수 | `products.price` | 현재 가격 |
| `data.products[].available` | boolean | Backend의 판매 가능 판정 | 현재 판매·추천 가능 여부. 별도 상태 정책이 없는 현재 ERD에서는 `quantity > 0` |
| `data.products[].updatedAt` | UTC ISO 8601 | 상품과 카테고리 DB 컬럼 `updated_at` 중 늦은 값 | 이름·브랜드·설명·카테고리·가격·재고가 마지막으로 바뀐 시각 |

| 처리 | 기준 |
|---|---|
| 조회 일관성 | 단일 일관 읽기 또는 동일 스냅샷을 유지하는 트랜잭션; read-only만으로는 불충분 |
| 제외 대상 | `products.deleted_at` 또는 `categories.deleted_at`이 있는 행 |
| 재고 0 | 목록에는 포함하고 `available: false` 반환 |
| 정렬 | `productId` 오름차순 |
| 호출 시점 | AI가 결정 |

| HTTP | 의미 |
|---:|---|
| `200` | 전체 목록 반환. 상품이 없으면 `data.products: []` |
| `401` | 서비스 토큰 오류 |
| `403` | 서비스 접근 권한 없음 |
| `5xx` | Backend 또는 DB 오류 |

상품 vector 검색은 export 이후 AI 내부에서 수행합니다. Backend 범위는 전체 상품을 일관되게 반환하는 곳까지입니다.

### 6.2 카테고리 계층과 실제 갱신 절차

현재 검색 갱신 도구는 **상품 export와 카테고리 계층을 함께 입력**받습니다. 카테고리는 BE `develop`의 `GET /products/categories` 응답인 `{message, data: {categories: [{categoryId, name, children: [{categoryId, name}]}]}}`를 기준으로 합니다. 각 상품의 `categoryId`·`categoryName`은 하위 카테고리와 일치해야 하며, 두 자료가 불일치하면 갱신을 거부합니다. 평면 목록·페이지네이션 응답을 가정하지 않습니다.

**인증 방향은 AI 전용 서비스 인증으로 확정했습니다.** 상품 export·카테고리 읽기에 필요한 범위만 허용하며 사용자 JWT를 동기화 작업에 재사용하지 않습니다. 현재 도구는 두 URL에 동일한 `BACKEND_SERVICE_TOKEN`을 보내지만 BE 카테고리 API는 사용자 JWT 인증을 사용하므로, 이 방침의 실제 구현·접속 검증은 남아 있습니다. 기존 경로에 별도 서비스 인증을 허용할지 동일 응답의 내부 경로를 제공할지는 BE가 정하고 허용 URL·인증 범위를 AI에 전달합니다. 새 경로가 이미 배포됐다고 가정하지 않습니다.

| 갱신 항목 | 현재 구현 |
|---|---|
| 호출 시점 | AI 측에서 동기화 명령 실행. 채팅 메시지마다 Backend 전체 상품을 조회하지 않음. 자동 스케줄러 없음 |
| 적용 | 기본은 검증·변경량 확인. `--apply` 시 임베딩·인덱스 검증 후 활성 snapshot 교체, 실패 시 기존 자료 유지 |
| 연결 | export·categories는 동일 origin. 리다이렉트 금지, HTTPS 기본. 신뢰하는 사설망 HTTP는 명시적 설정 필요 |
| 상품 카드 | export에 이미지가 없으므로 생성하지 않음. 제품 화면은 Backend 상품 상세로 보완 |

실행 명령·배포 설정은 [상품 검색기 실행 안내](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/상품-검색기-실행-안내)를 따릅니다. export와 카테고리의 실제 접속·인증·ID 대조를 통과하기 전에는 실데이터 동기화 완료로 보지 않습니다.


## 7. 확인표와 현재 범위

| 확인 항목 | 완료 기준 |
|---|---|
| 접근 권한 | 다른 사용자의 대화 복구·턴·SSE·취소가 모두 차단됨 |
| 비공개 취향 | 원문·목록·요약 요구와 다중 턴 유도에 저장 취향이 답변으로 노출되지 않는지 확인. 현재 미구현·미검증 |
| 재시도 | 응답 유실 후 동일 UUID·원래 취향 입력으로 중복 생성 없이 복구됨 |
| 취향 변경 | 새 턴은 새 버전, 기존 턴과 재시도는 원래 버전을 유지함 |
| 상태 구분 | NONE·UNAVAILABLE·생략이 혼동되지 않고 수신자 ID 불일치는 거부됨 |
| 스트리밍 | 답변이 점진적으로 도착하고 재연결 시 중복·누락 없이 복구됨 |
| 종료 | 완료·실패·취소가 구분되고 부분 답변 보존, 연결 종료만으로 취소되지 않음 |
| 상품 | 실제 BE 상품 ID 일치, 삭제·품절·상세 조회 실패 처리 |
| 동기화 | 상품 export·카테고리 인증·스냅샷 검증과 실제 갱신 확인 |

AI 직접 호출 검증과 제품 FE → BE → AI 통합 완료는 구분한다. 9월 30일 기존 검토에서 원격 `develop` FE `b8dc80a`, BE `d3f0f2c`의 채팅 화면·컨트롤러·SSE 중계·상품 export 경로를 찾지 못했으며, 다른 브랜치·배포까지 부재를 확인한 것은 아니다. BE 도메인 API 문서는 이 AI 측 정리로 수정하거나 합의 완료로 간주하지 않는다.

현재 시험 서비스는 HF + NUC PostgreSQL이며 EC2는 향후 계획이다. HF의 간헐적 HTML 502/503 관측 이력이 있고 운영 고가용성·부하 검증은 별도다. 최신 변경의 실제 배포·검증 결과는 이 절에 기록한다.

**2026-09-30 배포 확인:** 실제 모델·Mock 모두 revision `03f7941daf34ae89`. 실제 모델 1턴·Mock 2턴의 접수→SSE 완료, 관리자 입력 기록, 수신자 불일치·같은 턴의 취향 변경 409, 종료 커서 재생을 확인했다. 로컬 119개 검사와 별도 PostgreSQL 저장 검사를 통과했다. 실제 BE의 취향 공급·제품 FE 프록시 검증은 포함하지 않는다.
