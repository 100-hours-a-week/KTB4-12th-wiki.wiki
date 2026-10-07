# 모델 API 설계

> 2026-09-30 정리 · 로컬 정합성 수정 2026-10-06 · AI 외부 계약의 안내와 선택적 프로파일링 설계.
> 이 문서의 프로필 GET·상품 export는 연결을 위한 제안 명세이며 구현·배포 완료를 뜻하지 않는다. 모델·공급자·추론 설정은 AI 서버가 관리한다.
> 채팅의 요청·응답·SSE는 [AI 채팅 API 명세서](AI-백엔드-채팅-API-명세서)에서만 관리한다. 프로파일링·캐시 조회·상품 export의 요청·응답은 이 문서에서 관리한다. FE·BE 구현 순서와 동기화 절차는 [풀스택 AI 연동 안내](풀스택-AI-기능-연동-명세-v1)를 따른다. 문서에 API가 있다는 것과 상대 팀 구현·배포 완료는 구분한다.

## 1. 역할과 데이터 소유

| 데이터·기능 | 책임 |
|---|---|
| 회원·수신자 접근 권한, 사용자 취향 원본, 비선호 카테고리, 리뷰 | BE |
| 매 새 채팅 턴의 취향 입력 | AI가 §7.8 GET으로 조회하고 턴에 고정 |
| 분석된 태그·근거 | AI에 저장. 원본 버전이 일치하는 경우 보조 자료로 사용 |
| 대화·턴·SSE·실행 기록 | AI. 조회 결과를 생성 전에 턴에 고정하며 공개 응답에는 원본 필드를 반환하지 않음 |
| 상품 원본 | BE export → AI 검색 snapshot. 카드 현재 정보는 BE 조회 |

기본 채팅은 비동기 프로파일링 완료를 기다리지 않는다. 실제 데모의 분석 태그 DB 결합은 별도 작업이다. §7.6·§7.7은 선택적 프로파일링, §7.8은 차기 채팅의 원본 조회 계약이다. 모두 BE의 구현·연동 확인이 필요하다.

### 1.1 채팅·운영 적용 기준

- BE는 질문만 전송하고 AI가 새 턴에서 §7.8을 조회한다. AI는 조회 결과를 저장하고 같은 턴에서 재사용한다. BE는 기존 DB에 원래 질문 요청을 보관한다.
- 저장 취향 원문·비선호 목록은 추천에 사용하되 발신자에게 직접 공개하거나 요약해 알려주지 않는다. 최종 답변 입력 분리는 HF에 배포됐으며 합성 자료로 확인했다. 실제 사용자에 대한 직접·간접·다중 턴 공개 방지 완료를 뜻하지 않는다. [취향 공개 정책](AI-백엔드-채팅-API-명세서#recipient-context).
- 취향 조회 실패는 `UNAVAILABLE`로 일반 상담을 계속한다. `NONE`이나 개인화 성공으로 취급하지 않는다. 수신자 접근 권한이 없으면 BE에서 차단한다.
- 테스트 QA는 보존한다. 실제 서비스의 보존 기간·탈퇴/삭제 요청·백업 반영 범위는 출시 전 확정하며, 새 삭제 API가 구현됐다고 가정하지 않는다.
- 상품·카테고리 동기화에는 AI 전용 서비스 인증을 사용하고 사용자 JWT를 재사용하지 않는다. 허용 경로·범위와 BE 접속 검증은 남아 있다.

담당과 남은 구현은 [확정 운영 정책](풀스택-AI-기능-연동-명세-v1#4-완료-기준)을 따른다. 아래 선택적 프로파일링 계약과 실제 배포된 채팅 계약을 구분한다.

### 1.2 BE 문서와 연결 전에 맞출 항목

[BE 테이블 명세](Table-Specification)와 아래 AI 계약에는 다음 차이가 남아 있다. BE 문서·구현이 이미 이 계약과 같다고 가정하지 않는다.

| 항목 | AI 계약 | BE 문서의 차이·연결 조건 |
|---|---|---|
| 원본 버전 | 취향·비선호·리뷰 원본 변경 시 증가. 같은 입력의 재시도에는 유지 | BE 테이블 문서와 확인한 develop 코드 모두 분석 발송 준비 시 증가. 원본 수정은 변경 시각만 기록하므로 GET의 현재 원본 버전에 그대로 매핑하면 안 됨. 수정 시 원본 revision·분석 요청/완료 버전의 매핑 합의 필요 |
| 콜백 저장 | §7.7은 이미 저장한 분석보다 오래된 결과만 거부하는 AI 제안 | BE 테이블 문서는 현재 처리 대상 버전과 일치하는 결과만 저장한다고 설명하나, 확인한 develop 코드는 analyzedSourceVersion보다 새롭고 sourceVersion 이하인 결과도 수용. BE 문서·실제 적용 범위를 확인하며 AI는 409 시 재시도하지 않음 |
| 분석 실패·재시도 | AI 내부 실행 재시도와 BE PENDING timeout을 구분 | BE 문서는 동일 요청 최대 2회 재시도 후 FAILED. 분석 호출·콜백 전달의 재시도 총량과 상태 변경 주체를 함께 확인 |
| 콜백 성공 응답 | §7.7 제안은 data에 수신자 ID·버전·COMPLETED 필수 | 확인한 BE develop의 POST는 `{message,data:{}}`. 응답 body를 합의하고 엄격한 ProfileSaved 파서 연결 전 맞춤 |
| 취향 원본 | §7.8은 최대 500자 giftPreference와 비선호를 반환 | 확인한 BE PreferenceController는 비선호 API만, AiProfileRequest는 recipientUserId/sourceVersion/dislikedCategories만 포함. 자연어 원본 저장·조회 범위와 §7.6 페이로드 정합성 확인 필요 |
| 조회·동기화 인증 | 사용자 JWT가 아닌 AI 전용 서비스 인증 | GET 제안 `/api/internal/v1/...`에는 controller 구현 필요. export 제안 `/internal/v1/ai/products/export`는 현재 BE 서비스 체인 `/api/internal/v1/**` 밖이며 categories는 사용자 JWT 경로. 최종 허용 URL·범위·토큰 계약 확인 필요 |

2026-10-06 읽기 비교는 로컬에 저장된 BE develop `34e628eebb1bf99a7667e6beb8e23b15347b1d84`의 코드 기준이며 배포 확인이 아니다. BE 문서는 이번 수정에서 변경하지 않았다. 턴 크레딧·보존/삭제 결정은 [연동 안내 §4](풀스택-AI-기능-연동-명세-v1#4-완료-기준)에 모았다.

선택적 프로파일링 저장 정책의 미합의가 GET의 원본 반환을 막아서는 안 된다. 추천풀이 없거나 오래돼도 현재 원본은 반환하며, 분석 버전이 맞지 않으면 AI가 캐시를 사용하지 않는다. 이 절은 차이를 공개한 것이며 BE 계약 변경을 대신하지 않는다.

## 2. 상태와 오류

### 2.3 프로파일 상태 모델 — `profileStatus`

`profileStatus`는 7.6 응답·7.7 요청/응답·7.8 응답에 등장하고, 설계상 Backend의 프로필 캐시에 저장합니다. 실제 테이블명과 저장 구현은 BE가 결정합니다. **채팅의 `Turn.status`, AI 내부 취향 조회 상태와는 다른 필드입니다.** 분석 결과가 `PENDING`/`FAILED`라는 이유만으로 원본 조회 상태를 `UNAVAILABLE`로 바꾸지 않습니다. 원본이 조회됐다면 분석 결과 없이 해당 원본으로 상담할 수 있습니다.

| 값 | 세팅 주체·시점 |
|---|---|
| `NONE` | **Backend**. 분석 이력이 없는 상태. GET의 profileSourceVersion은 null이며 현재 원본 sourceVersion과 구분 |
| `PENDING` | **AI**가 7.6 응답(`202`)으로 전달, Backend가 저장 |
| `COMPLETED` | **AI**가 7.7 콜백으로 전달, Backend가 저장 |
| `FAILED` | **Backend가 자체 판단**. `PENDING`이면서 **처리 대기 중인 수정이 없는 상태**(디바운스 시각이 비어 있음)로 일정 시간(제안: 10분, 조정 가능) 이상 지속되면 Backend가 세팅 |

> **디바운스 대기 중을 `FAILED`로 판정하지 않는 이유**: 7.6은 마지막 변경 후 1시간이 지나야 호출되므로, 분석이 취소·유실된 뒤 다음 호출까지 `PENDING`이 한 시간 넘게 유지될 수 있습니다. 이때는 실패가 아니라 **다음 분석을 기다리는 정상 상태**이므로, 처리 대기 중인 수정이 남아 있으면 타임아웃을 적용하지 않습니다. 적용하면 정상 대기 구간이 "분석 실패"로 표시됩니다.
>
> **`FAILED`를 AI가 보내지 않는 이유**: AI 내부 설계상 프로파일링 분석이 실패하면 최대 4회 재시도 후 **7.7을 호출하지 않고 조용히 종료**합니다. 실패 모드가 네 가지(LLM 실패·프로세스 중단·요청 미도달·콜백 실패)라 전용 상태값 하나로는 어느 경우인지 구분되지 않기 때문입니다. 이후 수신자가 취향을 다시 바꾸면 7.6의 디바운스 흐름을 타고 자연히 `PENDING`으로 돌아갑니다.

---



<a id="3-오류-응답-적용-범위"></a>

### 오류 응답 적용 범위

채팅 HTTP·생성 실패·SSE 복구는 [채팅 API §6](AI-백엔드-채팅-API-명세서#6-오류와-재시도)를 따른다. 프로파일링과 상품 export는 각 절의 상태 코드·재시도 규칙을 따른다. `sourceVersion`은 원본 버전이며 실행 시도 번호가 아니다.

## 3. 외부 API

### 7.1 대화 생성·복구

[채팅 API §3.1](AI-백엔드-채팅-API-명세서#31-대화-생성복구). `PUT /v1/chat/conversations/{conversationId}`.

### 7.2 질문 접수·상태 조회

[채팅 API §3.2](AI-백엔드-채팅-API-명세서#32-질문-접수상태-조회). BE는 질문을 전달한다. AI가 새 턴에서 취향을 조회·저장하며, 같은 턴 재시도에서는 질문과 저장된 조회 결과를 유지한다.

### 7.3 답변 이벤트 구독·재생

[채팅 API §3.3](AI-백엔드-채팅-API-명세서#33-답변-이벤트-구독재생). 저장된 이벤트를 `afterEventId` 이후부터 전달한다.

### 7.4 답변 생성 취소

[채팅 API §3.4](AI-백엔드-채팅-API-명세서#34-답변-생성-취소). 연결 종료와 생성 취소는 별개다.

### 7.5 채팅 오류와 복구

[채팅 API §6](AI-백엔드-채팅-API-명세서#6-오류와-재시도). 동일 UUID·동일 입력의 재시도와 저장 상태 복구를 사용한다.

### 7.6 수신자 비동기 프로파일링 웹훅

```http
POST /api/internal/v1/ai/profile/extract-and-pool
```

| 제공 | 호출 | 인증 |
|---|---|---|
| AI | Backend | 서비스 Bearer 토큰 |

Backend는 수신자의 취향·리뷰 변경을 **즉시 호출하지 않고 모아둡니다.** 해당 수신자의 **마지막 변경 시각으로부터 1시간**이 지나면 그 시점까지의 최신 상태로 이 웹훅을 호출합니다. 그 사이 추가 변경이 있으면 대기 시간이 그 변경 시각 기준으로 다시 연장되며, **구간 시작(최초 미반영 변경) 시각으로부터 6시간**이 지나면 추가 변경 여부와 무관하게 강제로 한 번 호출합니다(디바운스 + 최대 대기 상한). AI는 분석 완료를 기다리지 않고 즉시 `202 Accepted`를 반환하고 백그라운드에서 분석을 진행합니다.

여러 번의 수정이 한 호출로 합쳐지면, 그 사이 올라간 중간 `sourceVersion`은 AI에 전달되지 않고 **호출 시점의 최신 값 하나만** 실립니다.

> **`reviews` 필드 규칙**: 작성일 **최신순으로 최대 10개**만 포함합니다. 페이로드 크기와 LLM 컨텍스트 과부하를 막기 위한 상한이며, 최근 리뷰일수록 현재 취향을 더 잘 반영한다고 보기 때문입니다. 각 항목은 `productId`·`rating`·`reviewText`만 담습니다 — 상품명·카테고리명은 AI가 이미 로컬 상품 카탈로그(7.9로 받아둔 사본)를 갖고 있어 `productId`로 조인해 알아낼 수 있으므로 중복으로 보내지 않습니다.

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <serviceToken>`; Backend → AI 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Body | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 분석 대상 수신자 |
| Body | `sourceVersion` | integer | 필수 | N | 0 이상 정수; 호출 시점의 최신 값. 최초 미등록은 `0`, 기존 원본 삭제는 증가한 현재 버전 유지 |
| Body | `dislikedCategories` | array | 필수 | N | 없으면 `[]`; 필드 생략 불가 |
| Body | `dislikedCategories[].categoryId` | integer | 필수 | N | 안전한 양의 정수; 감점 대상 판정 키 |
| Body | `dislikedCategories[].categoryName` | string | 필수 | N | LLM이 의미를 이해하는 용도 |
| Body | `giftPreference` | string | 필수 | Y | 사용자가 입력한 취향 자유 텍스트; 없으면 `null` |
| Body | `reviews` | array | 필수 | N | **최대 10개**, 작성일 최신순; 없으면 `[]` |
| Body | `reviews[].productId` | integer | 필수 | N | 안전한 양의 정수; 상품 ID |
| Body | `reviews[].rating` | integer | 필수 | N | `1` 이상 `5` 이하 정수 |
| Body | `reviews[].reviewText` | string | 필수 | N | 리뷰 본문 |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Path 변수 | 없음 — 고정 경로 |
| Query | 없음 |
| 호출 시점 | Backend의 디바운스 판정 결과. 위 1시간·6시간 규칙을 따르며 AI가 주기를 정하지 않음 |
| Nullable 열 | `giftPreference`만 `null` 허용. 배열은 값이 없으면 `[]`. sourceVersion은 현재 원본 버전 유지 |

> **참조**: [프로파일 상태 모델](#23-프로파일-상태-모델--profilestatus) · [오류 응답 적용 범위](#3-오류-응답-적용-범위)

#### 요청 예시

```json
{
  "recipientUserId": 9871,
  "sourceVersion": 3,
  "dislikedCategories": [
    {
      "categoryId": 12,
      "categoryName": "캠핑용품"
    }
  ],
  "giftPreference": "실용적인 생활용품을 좋아하고 화려한 디자인보다 미니멀한 스타일을 선호합니다.",
  "reviews": [
    {
      "productId": 1001,
      "rating": 5,
      "reviewText": "매우 만족합니다."
    }
  ]
}
```

#### 응답 스키마 · 202 Accepted

> **모델**: `SuccessResponse<ProfileAccepted>`. 최상위 `message`·`data`는 공통 HTTP 봉투를 따릅니다. 아래 키는 모두 포함하며 `null`을 보내지 않습니다.

| 응답 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `data.recipientUserId` | 안전한 양의 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.sourceVersion` | 0 이상 정수 | 필수 | N | 요청의 값을 그대로 반환. AI는 이 값을 바꾸지 않습니다 |
| `data.profileStatus` | 문자열 | 필수 | N | 이 응답에서는 **항상 `"PENDING"`** (§2.3) |

#### 응답 예시 · 202 Accepted

```json
{
  "message": "프로파일 분석이 시작되었습니다.",
  "data": {
    "recipientUserId": 9871,
    "sourceVersion": 3,
    "profileStatus": "PENDING"
  }
}
```

#### 오류·재시도

| HTTP | `error.code` | 조건 | Backend 처리 |
|:---:|:---|:---|:---|
| `202` | — | 접수 완료 | 분석은 백그라운드에서 진행. 완료는 7.7 콜백으로 통지 |
| `400` | `INVALID_REQUEST` | 필수 필드 누락·타입 오류·`reviews` 10개 초과·`rating` 범위 밖 | 재시도하지 않음. 요청 구성 수정 |
| `401` / `403` | `UNAUTHORIZED` / `FORBIDDEN` | 서비스 토큰 오류 · 접근 권한 없음 | 재시도하지 않음. 토큰 설정 확인 |
| `500` / `503` | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | AI 서버 오류 | 다음 디바운스 주기에 재시도. `profileStatus`는 갱신하지 않음 |

> AI가 반환하는 code는 **7.5 채팅과 같은 체계**입니다. Backend는 code가 아니라 HTTP 상태로 분기해도 됩니다.

`profileStatus`의 전체 값 정의와 세팅 주체는 §2.3을 따릅니다. **분석이 실패해도 AI는 이 엔드포인트나 7.7로 `FAILED`를 보내지 않습니다** — Backend가 `PENDING` 지속 시간으로 판정합니다(§2.3).

#### 🔒 분석 진행 중 갱신 잠금 (Backend 책임)

이 웹훅을 호출한 뒤 7.7 콜백이 돌아오기 전(`profileStatus = PENDING`)에도 사용자는 같은 수신자의 취향·리뷰를 계속 수정할 수 있습니다. **잠금 없이 처리하면 그 수정이 유실됩니다.**

| 시각 | 벌어지는 일 |
|---|---|
| T1 | Backend가 `sourceVersion = 5`로 이 웹훅 호출 |
| T2 | 분석 중 사용자가 취향 수정 → `sourceVersion = 6`, 디바운스 시각 재기록 |
| T3 | T1 호출이 성공해 Backend가 디바운스 시각을 무조건 초기화 |

T3의 초기화가 T2의 기록을 덮어써서 그 수정이 대기 목록에서 사라집니다. 뒤늦게 도착하는 7.7 콜백 자체는 정상 저장되지만(§7.7 검증·저장 규칙), **그 결과는 T2의 수정을 반영하지 않은 것**입니다. 재호출 근거가 사라지면 **T2의 수정은 영영 분석되지 않습니다.**

Backend는 다음을 지켜야 합니다.

1. `PENDING` 구간에 들어오는 해당 수신자의 취향·비선호·리뷰 갱신은 **해당 행을 `SELECT ... FOR UPDATE`로 잠근 뒤** 처리합니다. 사용자의 수정을 막는 것이 아니라 순서를 직렬화하는 목적입니다.
2. 호출 성공 후 디바운스 시각을 초기화할 때는 **무조건 `NULL`로 밀지 않고, "호출 직전에 읽었던 값과 현재 값이 같을 때만" 초기화**하는 조건부 갱신을 사용합니다.
3. 이렇게 하면 진행 중이던 분석 결과는 7.7에 **정상 저장되어 낭비되지 않고**, 살아남은 디바운스 시각 덕분에 **다음 주기에 새 `sourceVersion`으로 이 웹훅이 다시 호출**되어 최신 수정까지 반영됩니다.

---


### 7.7 30개 추천풀 콜백 저장

```http
POST /api/internal/v1/recipients/{recipientUserId}/profile
```

| 제공 | 호출 | 인증 |
|---|---|---|
| Backend | AI Profile 모듈 | 서비스 Bearer 토큰 |

7.6의 백그라운드 처리가 끝난 후, 산출된 Top 30 추천 풀의 ID 목록을 Backend DB로 밀어넣어 캐싱합니다. 분석 태그와 근거는 AI에 저장하며 콜백으로 보내지 않습니다.

**필드 규칙**: `profileEmbedding`은 두지 않고, 추천 상품은 `recommendedProductIds`(정수 ID 배열)로만 전달하며, 요청 본문에 `recipientUserId`를 포함합니다.

#### 요청 스키마

| 위치 | 필드 | 타입 | 필수 | Nullable | 기본값·제약 |
|---|---|---|---|---|---|
| Header | `Authorization` | string | 필수 | N | `Bearer <serviceToken>`; AI → Backend 서비스 인증 |
| Header | `Content-Type` | string | 필수 | N | `application/json` |
| Path | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; 저장 대상 수신자 |
| Body | `recipientUserId` | integer | 필수 | N | 안전한 양의 정수; **Path의 `{recipientUserId}`와 반드시 일치** |
| Body | `sourceVersion` | integer | 필수 | N | 0 이상 정수; 7.6 요청으로 받은 값을 그대로 실어 보냄 |
| Body | `profileStatus` | string | 필수 | N | 이 콜백에서는 **항상 `"COMPLETED"`** (§2.3) |
| Body | `recommendedProductIds` | integer[] | 필수 | N | **최대 30개**. **배열 순서가 곧 추천 순위**이며 유사도 점수는 보내지 않음 |

#### 요청 구성

| 항목 | 규칙 |
|---|---|
| Query | 없음 |
| Method | POST는 같은 수신자·원본 버전·결과를 재전송. 같은 경로의 GET 조회는 §7.8 |
| 발신 주체 | Profile 모듈이 저장된 결과를 Backend adapter로 전달 |

> **참조**: [프로파일 상태 모델](#23-프로파일-상태-모델--profilestatus) · [오류 응답 적용 범위](#3-오류-응답-적용-범위)

#### 요청 예시

```json
{
  "recipientUserId": 9871,
  "sourceVersion": 3,
  "profileStatus": "COMPLETED",
  "recommendedProductIds": [101, 205, 318]
}
```

#### 응답 스키마 · 200 OK

아래는 AI 제안 응답이며 확인한 BE develop POST의 `{message,data:{}}`와 다르다. §1.2의 body 계약을 맞추기 전 BE 구현 완료로 해석하지 않는다.

> **모델**: `SuccessResponse<ProfileSaved>`. 최상위 `message`·`data`는 공통 HTTP 봉투를 따릅니다.

| 응답 필드 | 타입 | 포함 | Nullable | 설명 |
|---|---|---|---|---|
| `data.recipientUserId` | 안전한 양의 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.sourceVersion` | 0 이상 정수 | 필수 | N | 요청의 값을 그대로 반환 |
| `data.profileStatus` | 문자열 | 필수 | N | 항상 `"COMPLETED"` |

#### 응답 예시 · 200 OK

```json
{
  "message": "수신자 프로필이 성공적으로 저장되었습니다.",
  "data": {
    "recipientUserId": 9871,
    "sourceVersion": 3,
    "profileStatus": "COMPLETED"
  }
}
```

#### 검증·저장 규칙

아래 저장 조건은 AI 측 제안이며 BE 테이블 문서와 차이가 있다. §1.2의 확인 항목을 해결한 뒤 실제 저장 정책을 확정한다.

| 항목 | 규칙 |
|---|---|
| ID 일치 | 본문의 `recipientUserId`가 Path의 `{recipientUserId}`와 다르면 `400`, `code: "RECIPIENT_ID_MISMATCH"` |
| 저장 판정 | Backend가 **이미 저장된 것보다 새로운 분석인지** 확인한 뒤 저장 |
| 거부 조건 | **낡은 결과가 최신 결과를 덮어쓰는 경우(순서 역전)에만** `409`, `code: "STALE_SOURCE_VERSION"`. 예: `v6` 저장 후 `v5`가 뒤늦게 도착 |
| 분석 중 수정 | 사용자가 분석 도중 취향을 고쳤다는 것만으로는 거부하지 않음. 그 결과도 저장된 것보다는 새로우므로 저장하며, 바뀐 취향은 다음 7.6 호출에서 다시 분석 |
| 판정 구현 | 판정에 쓰는 컬럼과 비교 방식은 **Backend 구현 사항** |
| AI 동작 | `409`를 받으면 재시도하지 않고 결과를 폐기 |

#### 오류·재시도

| HTTP | `error.code` | 조건 | AI 처리 |
|:---:|:---|:---|:---|
| `200` | — | 저장 완료 | 종료 |
| `400` | `RECIPIENT_ID_MISMATCH` | Body와 Path의 `recipientUserId` 불일치 | 재시도하지 않음. AI 쪽 버그로 간주해 로그·메트릭 기록 |
| `400` | `INVALID_REQUEST` | 그 외 필수 필드 누락·타입 오류·`recommendedProductIds` 30개 초과 | 재시도하지 않음. 로그·메트릭 기록 |
| `409` | `STALE_SOURCE_VERSION` | 순서 역전 — 이미 더 최신 결과가 저장돼 있음 | 재시도하지 않고 결과 폐기 |
| `401` / `403` | `UNAUTHORIZED` / `FORBIDDEN` | 서비스 토큰 오류 · 접근 권한 없음 | 재시도하지 않음. 토큰 설정 확인 |
| `500` / `503` | `INTERNAL_SERVER_ERROR` / `SERVICE_UNAVAILABLE` | Backend 오류 | 최대 3회 재시도 후 로그·메트릭만 남기고 종료 |

> **code 문자열은 AI팀 제안값입니다.** 7.7 콜백 응답은 Backend가 반환하므로 확정은 BE팀 몫입니다. **AI는 code가 아니라 HTTP 상태로만 분기**하므로 Backend가 자체 체계로 바꿔도 연동은 깨지지 않습니다 — 단 `400`과 `409`는 위 표의 조건대로 구분해 주세요.

이 콜백의 `profileStatus`는 항상 `"COMPLETED"`입니다. 7.6 응답의 `PENDING`과 짝을 이뤄 프로파일링 생애주기를 표현하며, 전체 값 정의는 §2.3을 따릅니다.

---


### 7.8 수신자 프로필 캐시 조회

<a id="78-수신자-취향-프로필-조회"></a>

```http
GET /api/internal/v1/recipients/{recipientUserId}/profile
Authorization: Bearer <serviceToken>
```

**2026-09-30 변경:** AI가 새 턴에서 취향 원본·비선호·현재 원본 버전과 추천풀 캐시를 함께 조회한다. BE는 채팅 요청에 `recipientContext`를 보내지 않는다. **BE GET 구현과 AI 조회·저장 연동은 아직 미완료이며, 현재 HF 데모는 기존 v1.5 입력 방식을 사용한다.**

| 항목 | 규칙 |
|---|---|
| 제공 / 호출 | Backend / AI Chat. 새 턴의 단일 실행 소유자가 생성 전에 조회 |
| 인증 | AI 전용 서비스 Bearer 토큰. 사용자 JWT를 재사용하지 않음 |
| Path | `recipientUserId`: 안전한 양의 정수. BE가 권한 검증한 대화 binding에서 AI 서버가 주입하며 LLM 도구 인자로 받지 않음 |
| Body / Query | 없음 |
| 데이터 소유 | 취향 원본은 BE, 분석 태그·근거는 AI. GET은 태그·근거를 반환하지 않음 |

#### 성공 응답 · 200 OK

```json
{
  "message": "수신자 프로필을 조회했습니다.",
  "data": {
    "recipientUserId": 9871,
    "preferenceStatus": "AVAILABLE",
    "sourceVersion": 8,
    "giftPreference": "차를 좋아하고 강한 향은 좋아하지 않습니다.",
    "dislikedCategories": [{"categoryId": 12, "categoryName": "향수"}],
    "profileStatus": "COMPLETED",
    "profileSourceVersion": 7,
    "recommendedProductIds": [101, 205, 318]
  }
}
```

이 예시는 원본이 v8로 바뀌었지만 추천풀은 v7인 상태다. 원본은 사용하고 낡은 추천풀은 사용하지 않는다.

| 응답 필드 | 타입·규칙 |
|---|---|
| `message` | 공통 성공 봉투의 문자열 |
| `data.recipientUserId` | Path와 일치하는 안전한 양의 정수 |
| `data.preferenceStatus` | `AVAILABLE`: 등록 원본 있음 / `NONE`: 조회 성공, 등록된 취향·비선호 없음 |
| `data.sourceVersion` | **현재 취향 원본 버전**. `0..9007199254740991` 정수. 최초 미등록은 0, 기존 원본 삭제는 증가한 현재 버전 유지 |
| `data.giftPreference` | 최대 500자 원본 문자열. 없으면 `null` |
| `data.dislikedCategories` | 최대 5개, `{categoryId, categoryName}`. ID는 안전한 양의 정수이며 중복 없음, 이름 1~200자 |
| `data.profileStatus` | 추천풀 분석 상태: `NONE` / `PENDING` / `COMPLETED` / `FAILED` (§2.3) |
| `data.profileSourceVersion` | 추천풀 분석 대상 원본 버전, 0 이상 안전한 정수. NONE이면 `null`, 그 외 상태는 해당 분석 버전 |
| `data.recommendedProductIds` | 안전한 양의 상품 ID 최대 30개, 중복 없음, 배열 순서가 추천 순위. COMPLETED가 아니면 `[]` |

모든 키를 포함한다. nullable은 giftPreference·profileSourceVersion뿐이다. AVAILABLE은 비어 있지 않은 취향 문장 또는 비선호가 있어야 하며, NONE은 `giftPreference:null`, `dislikedCategories:[]`다. 캐시가 없어도 유효하고 접근 가능한 수신자는 `200`, `profileStatus:NONE`, `profileSourceVersion:null`, 상품 ID `[]`와 **현재 원본**을 반환한다. 원본도 없으면 preferenceStatus도 NONE이다. COMPLETED도 추천 가능한 상품이 없으면 빈 배열일 수 있다.

**버전 의미를 혼동하지 않는다.** GET의 sourceVersion은 현재 원본, profileSourceVersion은 분석 버전이다. §7.6·§7.7의 sourceVersion은 분석 요청 당시 원본 버전이며, §7.7 저장 값은 GET의 profileSourceVersion으로 반환한다. 원본·비선호·현재 버전은 동일 스냅샷으로 읽고 캐시와도 일관된 응답을 구성한다. 분석 상태가 PENDING/FAILED라는 이유로 현재 원본을 숨기지 않는다.

#### AI 조회·저장 규칙

1. 기존 turnId면 먼저 저장된 상태를 반환한다. 신규 턴만 실행 소유자를 하나로 확정하고, 대화에 묶인 수신자로 GET을 한 번 호출한다. 전체 생성 기한 안에 짧은 조회 제한시간을 두며 해당 턴에서 HTTP 재시도를 반복하지 않는다.
2. ID·타입·상태 조합을 검증하고, 원본과 캐시·조회 시각·조회 결과를 턴의 비공개 실행 기록에 저장한 뒤 검색·생성을 시작한다. 저장 실패 시 저장 확인 전까지 생성하지 않는다. 실패 결과인 UNAVAILABLE도 저장한다.
3. 추천풀은 COMPLETED이고 profileSourceVersion이 현재 sourceVersion과 일치할 때만 후보로 사용한다. AI 분석 태그도 같은 버전 조건을 따른다. 대화 조건·비선호·상품 유효성을 다시 검증한다.
4. 같은 턴의 PUT 재전송·SSE 재연결·상태 복구에서는 재조회하지 않는다. 진행 중 원본 변경은 다음 새 턴의 조회에 반영한다. 프로세스 중단으로 조회 결과 저장 여부가 불명확하면 상태를 확인하고 실패 마감하며, 같은 턴을 최신 원본으로 자동 재실행하지 않는다.

| HTTP·조회 결과 | AI 처리 |
|---|---|
| `200` | 원본을 사용. 캐시 미생성·버전 불일치는 원본 사용을 막지 않음 |
| `400` | Path 오류. 재시도 없이 턴 FAILED |
| `401` / `403` | 인증·권한 오류. 우회·일반 상담 fallback 없이 턴 FAILED |
| `404` | 수신자 없음·삭제됨. 캐시 미생성과 구분하며 턴 FAILED |
| `429` / `5xx` / timeout | AI가 내부 스냅샷에 UNAVAILABLE 기록. 원본·캐시 없이 대화 조건으로 일반 상담 |
| ID 불일치·스키마 오류 | 응답 폐기, 연동 오류 기록, 턴 FAILED |

UNAVAILABLE은 AI의 내부 조회 실패 상태이며 BE의 정상 200 응답 상태가 아니다. 일반 상담에서 저장 취향을 반영했다고 설명하지 않는다. 접수 후 발생한 실패는 HTTP 접수 성공과 구분하여 기존 `turn.finished: FAILED`로 전달한다. BE는 사용자별 권한을 채팅 진입점에서 검증하고 GET에서는 서비스 범위·수신자 유효성을 검증한다. 원본·캐시를 공개 HTTP·SSE·일반 로그로 전달하지 않으며 [취향 공개 정책](AI-백엔드-채팅-API-명세서#recipient-context)을 따른다.

### 7.9 상품 전체 export

Backend가 AI 검색용 전체 상품 스냅샷을 제공합니다. AI가 동기화할 때 호출하며 채팅 메시지마다 호출하지 않습니다. Backend에 별도 호출 주기나 scheduler는 두지 않습니다.

| 제공 | 호출 | 인증 |
|---|---|---|
| Backend | AI 상품 동기화 도구 | AI 전용 서비스 Bearer 토큰. 사용자 JWT를 재사용하지 않음 |

**이 절은 BE 구현 대상 명세입니다. 실제 export 배포·인증·상품 ID 대조까지 완료됐다는 뜻은 아닙니다.**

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

`productId`·`categoryId`의 안전한 정수 범위는 `1..9007199254740991`입니다. 상품 ID는 BE가 발급한 값을 그대로 사용하며 외부 수집 ID에서 숫자를 추출해 만들지 않습니다.

Backend 범위는 전체 상품을 일관되게 반환하는 곳까지입니다. 검색 자료 생성·검증·활성화는 AI가 담당합니다. 카테고리 계층은 별도 조회하며 인증·실제 갱신 절차는 [풀스택 AI 연동 안내 §6.2](풀스택-AI-기능-연동-명세-v1#62-카테고리-계층과-실제-갱신-절차)를 따릅니다. export는 제품 화면의 이미지·실시간 가격·재고 조회를 대신하지 않습니다.
