# 회원 (/users)

> Base URL: `/users`

## 1. 적용 범위

| 항목 | 내용 |
|---|---|
| 문서 범위 | 회원 정보 조회·수정, 친구 추가를 위한 회원 검색 |
| 인증 방식 | JWT Bearer Access Token |
| 요청·응답 형식 | `application/json` |
| JSON 필드 표기 | `camelCase` |
| 일시 표기 | ISO 8601 문자열 |
| 기준 시간대 | 정책 미정 (`TBD-01`) |


### 도메인 정책

회원 도메인은 다음 기능을 담당한다.

- 로그인한 사용자의 정보와 생일 공개 설정 조회
- 로그인한 사용자의 생년월일 및 생일 공개 설정 수정
- 친구 추가를 위한 이메일 기반 회원 검색

친구 관계 생성은 친구 도메인의 `POST /friends`가 담당한다. 보낸 선물·받은 선물 목록 및 상세 조회는 핵심 리소스가 선물이므로 선물 도메인의 `/gifts` API 명세에서 관리한다.

## 2. 공통 규칙

### 인증

인증이 필요한 모든 API는 다음 헤더를 사용한다.

```http
Authorization: Bearer {access_token}
```

서버는 서명·만료·토큰 유형 등을 검증한 JWT Access Token의 사용자 식별자(예: `sub`)로 로그인 사용자를 결정한다.

- URL, Query Parameter, Request Body로 현재 사용자의 `userId`를 받지 않는다.
- 클라이언트가 임의의 사용자 ID를 전달하더라도 현재 사용자 식별에 사용하지 않는다.
- 탈퇴·정지 등 서비스 이용이 불가능한 사용자 토큰은 인증 실패로 처리한다.

### 명명 규칙

- JSON 필드: 카멜 케이스
- 추적 식별자: `traceId` 사용
- `error.code`: 대문자 스네이크 케이스
- `error.details[].reason`: 대문자 스네이크 케이스
- `message`: 사용자에게 표시할 수 있는 한국어 문장
- 날짜 및 시각: ISO 8601 형식

### 성공 응답 구조

```json
{
  "message": "요청을 처리했습니다.",
  "data": {}
}
```

목록 조회 결과가 없으면 `404 Not Found`가 아니라 `200 OK`와 빈 배열을 반환한다.

### 실패 응답 구조

```json
{
  "message": "요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "fieldName",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

- `error.code`와 `reason`은 `UPPER_SNAKE_CASE`로 작성한다.
- 사용자에게 노출되는 `message`는 한국어로 작성한다.
- 필드 단위 오류가 없으면 `details`를 생략할 수 있다.

### 공통 HTTP 상태 코드

| 상태 코드 | 의미 |
|---|---|
| `200 OK` | 조회 또는 수정 성공 |
| `400 Bad Request` | JSON, Query Parameter 또는 필드 검증 실패 |
| `401 Unauthorized` | Access Token 누락·형식 오류·만료·검증 실패 |
| `404 Not Found` | 인증은 성공했지만 활성 회원 데이터를 찾지 못함 |
| `429 Too Many Requests` | 회원 검색 요청 제한 초과 |
| `500 Internal Server Error` | 예상하지 못한 서버 오류 |

#### 401 응답

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- `Authorization` 헤더 누락
- Bearer 형식 오류
- Access Token 만료
- 서명 또는 토큰 유형 검증 실패
- 사용자 식별자가 없거나 올바르지 않은 토큰
- 탈퇴·정지 등 이용할 수 없는 계정의 토큰

#### 500 응답

```json
{
  "message": "일시적인 오류가 발생했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

## 3. 엔드포인트 목록

| Method | URL | 인증 | 설명 |
|---|---|---|---|
| `GET` | `/users/me` | 필요 | 내 정보와 마이페이지 요약 조회 |
| `PATCH` | `/users/me` | 필요 | 내 생년월일·생일 공개 설정 수정 |
| `GET` | `/users/search` | 필요 | 친구 추가 대상 회원 이메일 검색 |

### HTTP Method 선택 기준

| Method | 사용 목적 | 설계 기준 |
|---|---|---|
| `GET` | 회원 정보·검색 결과 조회 | 서버의 회원 데이터를 변경하지 않는 경우 |
| `PATCH` | 내 정보 일부 수정 | 허용된 회원 정보 필드만 부분 변경하는 경우 |


## 4. 내 정보와 마이페이지 요약 조회

### 4.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 로그인 사용자의 정보와 마이페이지 선물 요약 조회 |
| Method | `GET` |
| URL | `/users/me` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```http
GET /users/me
```

JWT Access Token으로 식별된 사용자의 정보와 마이페이지에 표시할 보낸·받은 선물 건수를 조회한다.

### 4.2 설계 근거

#### 서비스 기능과 사용 시나리오

- 마이페이지 진입
- 이름, 이메일, 생년월일 표시
- 생일 공개 토글의 현재 상태 표시
- 회원정보 수정 화면 진입 전 기존 값 조회
- 보낸 선물·받은 선물 카드에 건수 표시
- 새로고침 후 화면 상태 복구

#### URL 설계 이유

로그인 사용자를 JWT에서 식별하므로 `/users/{user_id}`가 아닌 `/users/me`를 사용한다. 이를 통해 클라이언트가 다른 사용자 ID를 임의로 전달하는 문제를 방지한다.

#### 서버 처리

1. JWT Access Token을 검증한다.
2. 토큰의 사용자 식별자로 활성 회원을 조회한다.
3. 마이페이지에 표시할 보낸 선물·받은 선물 건수를 집계한다.
4. 회원 정보와 선물 요약을 반환한다.

### 4.3 요청

Path Parameter, Query Parameter 및 Request Body가 없다.

```http
GET /users/me
Authorization: Bearer {access_token}
```

### 4.4 응답

#### 성공 상태 — 200 OK

```json
{
  "message": "내 정보를 조회했습니다.",
  "data": {
    "userId": 1,
    "name": "홍길동",
    "email": "user@example.com",
    "birth": "1998-03-15",
    "isBirthdayPublic": true,
    "giftSummary": {
      "sentCount": 12,
      "receivedCount": 8,
      "period": {
        "from": "2026-01-01T00:00:00+09:00",
        "to": "2026-09-03T23:59:59+09:00"
      }
    }
  }
}
```

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.userId` | Number | N | 로그인 사용자의 고유 ID | 화면에는 표시하지 않음 |
| `data.name` | String | N | 사용자 이름 | 마이페이지 프로필 |
| `data.email` | String | N | 사용자 이메일 | 마이페이지 프로필 |
| `data.birth` | String | N | 생년월일 | 프로필 및 수정 화면 초기값 |
| `data.isBirthdayPublic` | Boolean | N | 생일 공개 여부 | 공개 설정 토글 |
| `data.giftSummary` | Object | N | 마이페이지 선물 요약 | 보낸·받은 선물 카드 |
| `data.giftSummary.sentCount` | Number | N | 집계 기간 동안 보낸 선물 건수 | 보낸 선물 카드 |
| `data.giftSummary.receivedCount` | Number | N | 집계 기간 동안 받은 선물 건수 | 받은 선물 카드 |
| `data.giftSummary.period.from` | String | N | 집계 시작 일시, ISO 8601 | 화면에는 표시하지 않음 |
| `data.giftSummary.period.to` | String | N | 집계 종료 일시, ISO 8601 | 화면에는 표시하지 않음 |

> 선물 건수의 집계 기간과 기준 시간대는 `TBD-01`에서 확정한다. 응답에 실제 집계 범위를 포함하여 클라이언트가 건수의 의미를 알 수 있도록 한다.

### 4.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 로그인 사용자의 단일 정보 리소스를 조회하므로 목록 처리 기능이 필요하지 않다.

### 4.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 내 정보를 조회했습니다. | 사용자 정보와 마이페이지 요약 조회 성공 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | 내 정보 조회에 실패했습니다. 다시 시도해 주세요. | 회원 조회 또는 선물 요약 집계 중 예상하지 못한 서버 오류 |

#### `401 Unauthorized`

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### `404 Not Found`

```json
{
  "message": "사용자 정보를 찾을 수 없습니다.",
  "error": {
    "code": "USER_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- 인증은 성공했지만 사용자 데이터가 존재하지 않음
- 인증 시스템의 사용자와 회원 데이터가 불일치함

#### `500 Internal Server Error`

```json
{
  "message": "내 정보 조회에 실패했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `401`: JWT가 없거나 유효하지 않아 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: JWT 자체는 유효하지만 연결된 활성 회원 데이터가 없어 조회 대상을 구성할 수 없는 경우이다.
- `500`: 회원 조회 또는 선물 요약 집계 과정에서 클라이언트가 해결할 수 없는 서버 오류가 발생한 경우이다.


## 5. 내 정보 및 공개 설정 수정

### 5.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 로그인 사용자의 생년월일과 생일 공개 설정 부분 수정 |
| Method | `PATCH` |
| URL | `/users/me` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 동일한 값으로 재요청하면 최종 상태가 동일함 |

```http
PATCH /users/me
```

JWT Access Token으로 식별된 사용자의 생년월일 또는 생일 공개 여부를 부분 수정한다. 이름과 이메일은 이 API에서 수정할 수 없다.

### 5.2 설계 근거

#### 서비스 기능과 사용 시나리오

- 생년월일 수정
- 생일 공개 여부 변경

#### HTTP Method 선택 이유

회원 정보 전체를 교체하지 않고 허용된 일부 필드만 수정하므로 `PATCH`를 사용한다.

#### 서버 처리

1. JWT로 로그인 사용자를 식별한다.
2. Request Body와 허용 필드를 검증한다.
3. 회원 존재 및 활성 상태를 확인한다.
4. 전달된 필드만 하나의 트랜잭션에서 수정한다.
5. 수정된 결과를 반환한다.

#### 트랜잭션 및 동시성

전달된 필드의 수정은 하나의 트랜잭션으로 처리하며, 실패하면 전체 변경을 롤백한다. 별도의 버전 필드나 ETag를 이용한 동시 수정 충돌 감지는 현재 범위에 포함하지 않는다.

### 5.3 요청

```http
PATCH /users/me
Authorization: Bearer {access_token}
Content-Type: application/json
```

```json
{
  "birth": "03-15",
  "isBirthdayPublic": true
}
```

#### Request Body

| 필드 | 타입 | 필수 | Null | 설명 |
|---|---|---:|---:|---|
| `birth` | String | 선택 | N | 수정할 생년월일. 형식은 `TBD-02` 참고 |
| `isBirthdayPublic` | Boolean | 선택 | N | 생일 공개 여부 |

검증 규칙:

- 두 필드 중 하나 이상을 포함해야 한다.
- `name`, `email`, `userId` 등 허용되지 않은 필드는 수정할 수 없다.
- `null`은 값 삭제가 아닌 유효하지 않은 요청으로 처리한다.
- 빈 객체는 `400 INVALID_REQUEST`로 처리하고 `details[].reason`에 `EMPTY_UPDATE_FIELDS`를 사용한다.
- 기존 초안의 `MM-DD`와 조회 응답의 `YYYY-MM-DD`가 충돌하므로 최종 입력 형식은 `TBD-02`에서 확정한다.

### 5.4 응답

#### 성공 상태 — 200 OK

```json
{
  "message": "사용자 정보를 수정했습니다.",
  "data": {
    "birth": "1998-03-15",
    "isBirthdayPublic": true,
    "updatedAt": "2026-09-03T14:30:00+09:00"
  }
}
```

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 |
|---|---|---:|---|
| `data.birth` | String | N | 수정 후 생년월일 |
| `data.isBirthdayPublic` | Boolean | N | 수정 후 생일 공개 여부 |
| `data.updatedAt` | String | N | 수정 일시, ISO 8601 |

### 5.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 로그인 사용자의 단일 정보 리소스를 수정하므로 목록 처리 기능이 필요하지 않다.

### 5.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 사용자 정보를 수정했습니다. | 요청한 필드 수정 성공 |
| `400` | `INVALID_REQUEST` | 요청값을 확인해 주세요. | JSON 구조, 필드 타입·형식·값 또는 허용 필드 검증 실패 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | 사용자 정보를 수정하지 못했습니다. 다시 시도해 주세요. | 회원 정보 수정 중 예상하지 못한 서버 오류 |

#### `400 Bad Request`

```json
{
  "message": "요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "birth",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

발생 상황:

- JSON 문법 오류
- Request Body가 객체가 아님
- 빈 객체
- 허용되지 않은 필드 포함
- `birth` 타입 또는 형식 오류
- 존재하지 않는 날짜
- `isBirthdayPublic`이 Boolean이 아님

| reason | 설명 |
|---|---|
| `EMPTY_UPDATE_FIELDS` | 수정할 필드가 없음 |
| `INVALID_FORMAT` | 문자열 형식이 잘못됨 |
| `INVALID_TYPE` | 필드 타입이 잘못됨 |
| `INVALID_DATE` | 실제 존재하지 않는 날짜 |
| `UNKNOWN_FIELD` | 허용되지 않은 필드를 포함함 |

#### `401 Unauthorized`

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### `404 Not Found`

```json
{
  "message": "사용자 정보를 찾을 수 없습니다.",
  "error": {
    "code": "USER_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### `500 Internal Server Error`

```json
{
  "message": "사용자 정보를 수정하지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `400`: 수정 요청의 JSON 구조나 필드 값이 명세에 맞지 않는 경우이다.
- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: 인증된 사용자 식별자에 해당하는 활성 회원 데이터가 없는 경우이다.
- `500`: 검증을 통과한 요청을 저장하는 과정에서 예상하지 못한 서버 오류가 발생한 경우이다.



## 6. 이메일 회원 검색

### 6.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 친구 추가 대상 회원의 이메일 완전 일치 검색 |
| Method | `GET` |
| URL | `/users/search` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 |
| 멱등성 | 보장 |

```http
GET /users/search?email=user%40example.com
```

친구 추가 화면에서 이메일과 정확히 일치하는 서비스 회원을 검색한다.

### 6.2 설계 근거

#### 서비스 기능과 사용 시나리오

- 사용자가 친구의 이메일 입력
- 검색 버튼 또는 Enter 입력
- 이메일과 정확히 일치하는 회원 조회
- 검색 결과 카드에 이름과 이메일 표시
- 검색된 회원 ID를 친구 생성 API의 `friendUserId`로 전달

#### HTTP Method 선택 이유

- 회원 데이터를 변경하지 않는 조회 요청이다.
- 검색 조건을 Query Parameter로 표현할 수 있다.
- 동일 요청을 반복해도 서버 데이터가 변경되지 않는다.

#### 서버 처리

1. JWT로 로그인 사용자를 식별한다.
2. 이메일 입력값을 검증하고 앞뒤 공백을 제거한다.
3. 활성 상태이며 삭제되지 않은 회원 중 이메일이 정확히 일치하는 회원을 조회한다.
4. 검색 대상과 로그인 사용자의 관계를 확인한다.
5. 정책에 맞는 검색 결과를 반환한다.

#### 보안 및 개인정보 정책

- 부분 일치 검색을 제공하지 않는다.
- 이메일과 완전히 일치하는 회원 한 명만 반환한다.
- 탈퇴·삭제된 회원은 반환하지 않는다.
- 검색 요청 제한을 적용하여 회원 존재 여부 대입 공격을 완화한다.
- 실제 친구 관계 생성은 `POST /friends`에서 다시 권한과 중복 여부를 검증한다.

### 6.3 요청

```http
GET /users/search?email=user%40example.com
Authorization: Bearer {access_token}
```

#### Query parameter

| 필드 | 타입 | 필수 | 규칙 |
|---|---|---:|---|
| `email` | String | 필수 | 최대 254자, 앞뒤 공백 제거, 대소문자 구분 없이 완전 일치 검색 |

#### 요청 데이터 설계 근거

- `email`은 검색할 회원을 특정하기 위한 필수 검색 조건이다.
- 이메일 완전 일치 검색만 제공하여 불필요한 회원 정보 노출을 줄인다.
- 현재 사용자의 ID는 JWT Access Token에서 식별하므로 Query Parameter로 받지 않는다.
- 검색 결과는 최대 한 명이므로 페이지네이션 파라미터를 제공하지 않는다.

### 6.4 응답

#### 성공 상태 — 200 OK — 검색 결과 있음

```json
{
  "message": "친구 추가 대상 회원을 조회했습니다.",
  "data": {
    "user": {
      "userId": 27,
      "name": "김민정",
      "email": "kakao@kakao.co.kr"
    }
  }
}
```

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.user` | Object | Y | 이메일이 정확히 일치하는 검색 결과 | 검색 결과 카드 |
| `data.user.userId` | Number | N | 검색된 회원의 고유 ID | `POST /friends` 요청에 사용 |
| `data.user.name` | String | N | 검색된 회원 이름 | 검색 결과 카드 |
| `data.user.email` | String | N | 검색된 회원 이메일 | 검색 결과 카드 |

#### 성공 상태 — 200 OK — 검색 결과 없음

```json
{
  "message": "일치하는 사용자가 없습니다.",
  "data": {
    "user": null
  }
}
```

> 본인 또는 이미 친구인 회원을 `user: null`로 제외할지, 관계 상태를 함께 반환하여 버튼만 비활성화할지는 `TBD-03`에서 확정한다. 기존 초안의 동작을 유지하는 동안에는 검색 결과에서 제외한다.

### 6.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 이메일과 정확히 일치하는 회원 한 명만 조회하므로 목록 처리 기능이 필요하지 않다.

### 6.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 친구 추가 대상 회원을 조회했습니다. | 검색 성공 또는 검색 결과 없음 |
| `400` | `INVALID_REQUEST` | 이메일 형식을 확인해 주세요. | 이메일 누락·빈 값·형식·길이 오류 또는 허용되지 않은 Query Parameter |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 검색을 수행할 활성 로그인 회원 데이터가 없음 |
| `429` | `TOO_MANY_REQUESTS` | 검색 요청이 너무 많습니다. 잠시 후 다시 시도해 주세요. | 사용자별 검색 요청 제한 초과 |
| `500` | `INTERNAL_SERVER_ERROR` | 회원 검색에 실패했습니다. 다시 시도해 주세요. | 회원 검색 중 예상하지 못한 서버 오류 |

#### `400 Bad Request`

```json
{
  "message": "이메일 형식을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- `email` 누락
- 빈 문자열 또는 공백만 입력
- 이메일 형식 오류
- 최대 길이 초과
- 잘못된 UTF-8, 개행 또는 제어 문자 포함
- 허용되지 않은 Query Parameter 사용

`email`은 Query Parameter이므로 공통 규칙에 따라 `error.details`에 포함하지 않는다.

#### `401 Unauthorized`

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### `404 Not Found`

```json
{
  "message": "사용자 정보를 찾을 수 없습니다.",
  "error": {
    "code": "USER_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

검색 대상 이메일과 일치하는 회원이 없는 경우에는 이 오류를 사용하지 않고 `200 OK`와 `user: null`을 반환한다. 이 `404`는 JWT의 사용자 식별자에 대응하는 활성 로그인 회원 데이터가 없을 때만 사용한다.

#### `429 Too Many Requests`

```json
{
  "message": "검색 요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.",
  "error": {
    "code": "TOO_MANY_REQUESTS",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- 사용자별 검색 요청이 10초 이내 5회를 초과함

응답 헤더 예시:

```http
Retry-After: 10
```

#### `500 Internal Server Error`

```json
{
  "message": "회원 검색에 실패했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `400`: 검색 조건인 이메일 또는 Query Parameter 구성이 유효하지 않은 경우이다.
- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: 검색 결과가 아니라, 검색을 요청한 로그인 회원의 활성 데이터를 찾을 수 없는 경우이다.
- `429`: 회원 존재 여부 대입 공격을 줄이기 위한 검색 요청 제한을 초과한 경우이다.
- `500`: 회원 검색 처리 중 예상하지 못한 서버 오류가 발생한 경우이다.