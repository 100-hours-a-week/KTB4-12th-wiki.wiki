# 취향 & 비선호

## 취향 & 비선호 API

> Base URL: `/preferences`

## 1. 적용 범위

| 항목 | 내용 |
|---|---|
| 문서 범위 | 내 선물 취향 조회·저장, 비선호 카테고리 조회·저장 |
| 관련 화면 | Figma V4 `C-05 · 비선호 카테고리`, `C-06 · 내 선물 취향`, 최초 로그인 비선호 카테고리 설정 |
| API 버전 | `3.0.0` |
| 인증 방식 | JWT Bearer Access Token |
| 주요 사용자 | 로그인한 일반 사용자 |
| 데이터 범위 | JWT로 식별된 로그인 사용자의 취향 정보 |
| 요청·응답 형식 | `application/json` |
| JSON 필드 표기 | `camelCase` |


취향 도메인은 로그인 사용자가 선물 추천에 활용할 자유 형식 취향 문구와 비선호 카테고리를 조회하고 저장하는 기능을 담당한다.

- 내 선물 취향은 사용자당 하나의 nullable 문자열로 관리한다.
- 비선호 카테고리는 전체 카테고리 중 최대 5개를 선택할 수 있다.
- 두 설정은 별도 화면과 저장 버튼을 가지므로 독립된 리소스로 조회·저장한다.
- 마이페이지와 최초 로그인 설정 화면은 같은 비선호 카테고리 API를 재사용한다.
- 최초 로그인 완료 상태인 `users.is_first_login` 변경은 회원·인증 도메인의 별도 API가 담당한다.

### 사용자 시나리오

1. 사용자가 마이페이지에서 비선호 카테고리 또는 내 선물 취향 카드를 선택한다.
2. 클라이언트가 해당 설정의 `GET` API를 호출해 현재 상태를 불러온다.
3. 사용자가 화면에서 값을 편집한다. 저장 전 변경은 클라이언트의 임시 상태로 유지한다.
4. 사용자가 저장하기 버튼을 누르면 클라이언트가 해당 설정의 `PUT` API에 최종 상태 전체를 전달한다.
5. 서버가 요청을 검증하고 한 트랜잭션에서 최종 상태로 교체한다.
6. 클라이언트는 응답의 최종 저장값으로 화면 상태를 갱신하고 성공 메시지를 표시한다.

최초 로그인 화면에서도 비선호 카테고리 조회·저장 절차는 동일하다. 사용자가 나중에 설정하기를 선택하면 취향 저장 API를 호출하지 않고, 회원·인증 도메인의 온보딩 API로 다음 단계를 처리한다.

### 도메인 정책

- 모든 API는 인증이 필요하다.
- 현재 사용자의 ID는 JWT Access Token에서 식별하며 URL, Query Parameter, Request Body로 받지 않는다.
- 사용자는 본인의 취향 정보만 조회·변경할 수 있다.
- 내 선물 취향은 공백과 줄바꿈을 포함한 원문 기준 최대 500 Unicode 코드 포인트까지 허용한다.
- 내 선물 취향은 원문 길이 검증 후 앞뒤 공백과 줄바꿈을 제거하여 저장한다.
- 정리한 취향 문구가 빈 문자열이면 `null`로 저장한다.
- 비선호 카테고리는 0개부터 최대 5개까지 허용한다.
- 비선호 카테고리의 선택 순서는 의미가 없는 집합으로 취급한다.
- 삭제된 카테고리는 조회 및 신규 선택 대상에서 제외한다.
- 동일한 최종 상태를 다시 저장하는 요청은 DB를 변경하지 않고 멱등 성공으로 처리한다.
- 네트워크 오류 발생 시 클라이언트는 자동 재시도하지 않고 사용자가 수동으로 재시도하게 한다.
- 다중 기기나 탭의 동시 편집 충돌 감지 방식은 이번 API 계약 범위에서 제외한다.

## 2. 공통 규칙

### 인증

```http
Authorization: Bearer {access_token}
```

서버는 JWT Access Token의 서명, 만료, 토큰 유형 및 사용자 식별자를 검증한다.

- 현재 사용자의 `user_id`는 검증된 토큰의 사용자 식별 claim으로 결정한다.
- 인증 헤더 누락, Bearer 형식 오류, 만료 또는 유효하지 않은 토큰은 `401 Unauthorized`로 처리한다.
- 탈퇴·정지 등 서비스 이용이 불가능한 계정의 토큰도 인증 실패로 처리한다.
- 인증은 성공했지만 활성 사용자 데이터를 찾지 못하면 `404 USER_NOT_FOUND`를 반환한다.

### 명명 규칙

- JSON 필드: 카멜 케이스
- `error.code`: 대문자 스네이크 케이스
- `error.details[].reason`: 대문자 스네이크 케이스
- `message`: 사용자에게 표시할 수 있는 한국어 문장

### 성공 응답 구조

```json
{
  "message": "요청을 처리했습니다.",
  "data": {}
}
```

- `message`와 `data`를 항상 포함한다.
- 성공 응답에는 `error`를 포함하지 않는다.
- 조회와 수정 성공은 최초 저장 여부와 관계없이 `200 OK`를 사용한다.
- 저장 API는 서버에 최종 반영된 값을 `data`에 반환한다.

### 실패 응답 구조

```json
{
  "message": "요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "preference",
        "reason": "TOO_LONG"
      }
    ]
  }
}
```

- 실패 응답은 `message`와 `error`를 포함하고 `data`를 포함하지 않는다.
- 모든 실패 응답에 서버 로그와 연결되는 `error.traceId`를 포함한다.
- `error.code`와 `error.details[].reason`은 대문자 스네이크 케이스를 사용한다.
- `error.details`는 Request Body의 필드별 검증 오류가 있을 때만 포함한다.
- 입력 원문이나 토큰과 같은 민감한 값은 오류 응답에 포함하지 않는다.

### 공통 HTTP 상태 코드

| Status | Error Code | 사용 기준 |
|---:|---|---|
| `200 OK` | 없음 | 조회 또는 저장 성공, 동일 상태의 멱등 재요청 성공 |
| `400 Bad Request` | `INVALID_REQUEST` | 필드 누락, 타입·형식 오류, 알 수 없는 필드, 중복 ID, 취향 길이 초과 |
| `401 Unauthorized` | `UNAUTHORIZED` | 인증 정보 누락 또는 JWT 검증 실패 |
| `404 Not Found` | `USER_NOT_FOUND` | 인증은 성공했지만 활성 사용자를 찾지 못함 |
| `422 Unprocessable Content` | 도메인별 코드 | 형식은 유효하지만 비선호 카테고리 선택 정책에 위배됨 |
| `500 Internal Server Error` | `INTERNAL_SERVER_ERROR` | 예상하지 못한 서버 오류 |

#### 공통 오류 응답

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
| `GET` | `/preferences` | 필수 | 내 선물 취향 조회 |
| `PUT` | `/preferences` | 필수 | 내 선물 취향 전체 교체 |
| `GET` | `/preferences/dislike-categories` | 필수 | 전체 카테고리와 비선호 선택 상태 조회 |
| `PUT` | `/preferences/dislike-categories` | 필수 | 비선호 카테고리 전체 교체 |

### HTTP Method 선택 기준

- `GET`은 서버 상태를 변경하지 않고 현재 설정을 조회하므로 사용한다.
- `PUT`은 클라이언트가 각 설정 리소스의 최종 상태 전체를 전달하고 서버가 그 상태로 교체하므로 사용한다.
- 최초 저장도 위치가 정해진 사용자별 단일 리소스의 생성으로 보아 `PUT`으로 처리한다.
- 동일한 `PUT`을 반복해도 최종 상태가 같으므로 멱등성이 보장된다.
- `POST`는 호출마다 새 리소스를 생성하는 의미가 강하므로 사용자별 단일 설정에 사용하지 않는다.
- `PATCH`는 일부 속성만 전달하는 방식이 아니므로 사용하지 않는다.

## 4. 내 선물 취향 조회

### 4.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 로그인 사용자의 자유 형식 선물 취향 조회 |
| Method | `GET` |
| URL | `/preferences` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```http
GET /preferences
```

### 4.2 설계 근거

#### 서비스 기능과 사용 시나리오

사용자가 마이페이지에서 내 선물 취향 카드를 선택하면 호출한다. 서버는 JWT로 사용자를 식별하고 현재 취향 문구를 반환한다. 클라이언트는 반환된 문구를 입력 영역의 초기값으로 사용한다.

사용자당 하나의 취향 상태를 표현하므로 별도 식별자를 URL에 포함하지 않는다. 사용자 ID도 JWT에서 확인하므로 URL이나 요청 파라미터로 받지 않는다.

단순 조회 API이므로 데이터를 변경하는 트랜잭션은 발생하지 않는다.

#### 서버 처리

1. JWT Access Token을 검증하고 로그인 사용자를 식별한다.
2. 활성 사용자 존재 여부를 확인한다.
3. 삭제되지 않은 `user_preferences` 행을 조회한다.
4. 행이 없거나 `preference`가 `NULL`이면 `preference: null`을 반환한다.

### 4.3 요청

```http
GET /preferences
Authorization: Bearer {access_token}
```

- Path Parameter는 없다.
- Query Parameter는 없다.
- Request Body는 없다.

### 4.4 응답

#### 성공 상태 — 200 OK — 저장된 취향 있음

```json
{
  "message": "내 선물 취향을 조회했습니다.",
  "data": {
    "preference": "향수와 문구류를 좋아해요.\n실용적인 선물을 선호해요."
  }
}
```

#### 성공 상태 — 200 OK — 저장된 취향 없음

```json
{
  "message": "내 선물 취향을 조회했습니다.",
  "data": {
    "preference": null
  }
}
```

취향이 없는 상태는 정상적인 조회 결과이므로 `404`가 아닌 `200`을 반환한다.

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.preference` | String | Y | 저장된 내 선물 취향. 값이 없으면 `null` | 취향 입력 영역 초기값 |

### 4.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 로그인 사용자의 단일 취향 리소스를 조회하므로 목록 처리 기능이 필요하지 않다.

### 4.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 내 선물 취향을 조회했습니다. | 저장된 취향 조회 성공 또는 취향이 저장되지 않음 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | 내 선물 취향 조회에 실패했습니다. 다시 시도해 주세요. | 취향 조회 중 예상하지 못한 서버 오류 |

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

저장된 취향 행이 없는 경우에는 `404`를 사용하지 않고 `200 OK`와 `preference: null`을 반환한다.

#### `500 Internal Server Error`

```json
{
  "message": "내 선물 취향 조회에 실패했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: JWT는 유효하지만 연결된 활성 회원 데이터가 없는 경우이다.
- `500`: 취향 데이터 조회 과정에서 예상하지 못한 서버 오류가 발생한 경우이다.

## 5. 내 선물 취향 저장

### 5.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 로그인 사용자의 내 선물 취향 전체 교체 |
| Method | `PUT` |
| URL | `/preferences` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```http
PUT /preferences
```

### 5.2 설계 근거

#### 서비스 기능과 사용 시나리오

사용자가 C-06 화면에서 취향 문구를 편집한 뒤 저장하기 버튼을 누르면 호출한다. 입력 문구 전체가 사용자별 취향 리소스의 최종 상태이므로 `PUT`을 사용한다.

행이 없는 최초 저장과 기존 값 수정 모두 같은 URL과 메서드를 사용하며 `200 OK`로 응답한다. `preference: null`은 취향을 입력하지 않은 최종 상태를 의미한다.

#### 서버 처리

1. JWT로 로그인 사용자를 식별한다.
2. 활성 사용자 존재 여부를 확인한다.
3. Request Body를 검증하고 `preference`를 정규화한다.
4. 사용자별 `user_preferences` 행을 조회한다.
5. 행이 없으면 새 행을 생성한다.
6. 소프트 삭제된 행이 있으면 `deleted_at`을 `NULL`로 복구하고 값을 갱신한다.
7. 활성 행이 있으면 정규화된 값으로 갱신한다.
8. 현재 값과 정규화된 요청값이 같으면 DB를 갱신하지 않는다.
9. 최종 저장값을 반환한다.

#### 트랜잭션 및 동시성

최초 생성, 복구 또는 갱신은 하나의 트랜잭션에서 처리한다. 실패하면 전체 변경을 롤백한다. 구체적인 잠금 및 다중 클라이언트 충돌 감지 방식은 구현 세부사항으로 남긴다.

### 5.3 요청

```http
PUT /preferences
Authorization: Bearer {access_token}
Content-Type: application/json
```

```json
{
  "preference": "향수와 문구류를 좋아해요.\n실용적인 선물을 선호해요."
}
```

취향을 비우는 요청:

```json
{
  "preference": null
}
```

#### Request Body

| 필드 | 타입 | 필수 | Null | 규칙 | 설명 |
|---|---|---:|---:|---|---|
| `preference` | String | 필수 | Y | 원문 기준 최대 500 Unicode 코드 포인트 | 저장할 내 선물 취향 전체 값 |

검증 및 정규화 순서:

1. Request Body가 JSON 객체인지 확인한다.
2. `preference` 필드가 포함됐는지 확인한다.
3. 정의되지 않은 추가 필드가 없는지 확인한다.
4. 값이 String 또는 `null`인지 확인한다.
5. String이면 정규화 전 원문의 길이를 공백과 줄바꿈을 포함해 Unicode 코드 포인트 기준으로 계산한다.
6. 원문이 500자를 초과하면 `400 INVALID_REQUEST`를 반환한다.
7. 길이 검증을 통과하면 앞뒤 공백과 줄바꿈을 제거한다.
8. 결과가 빈 문자열이면 `null`로 정규화한다.
9. 내부 공백과 내부 줄바꿈은 유지한다.

클라이언트도 원문 기준 글자 수를 표시하고 500자 초과 입력을 방지해야 한다. 서버 검증은 우회할 수 없으며 최종 기준이다.

### 5.4 응답

#### 성공 상태 — 200 OK

```json
{
  "message": "내 선물 취향을 저장했습니다.",
  "data": {
    "preference": "향수와 문구류를 좋아해요.\n실용적인 선물을 선호해요."
  }
}
```

`null` 저장 응답:

```json
{
  "message": "내 선물 취향을 저장했습니다.",
  "data": {
    "preference": null
  }
}
```

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.preference` | String | Y | 서버가 정규화하여 최종 저장한 취향 | 저장 후 화면 상태 갱신 |

### 5.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 로그인 사용자의 단일 취향 리소스를 저장하므로 목록 처리 기능이 필요하지 않다.

### 5.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 내 선물 취향을 저장했습니다. | 최초 저장·수정·비우기 또는 동일 상태의 멱등 재요청 성공 |
| `400` | `INVALID_REQUEST` | 내 선물 취향 입력값을 확인해 주세요. | JSON 구조, 필드 누락·타입·길이 또는 허용 필드 검증 실패 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | 내 선물 취향을 저장하지 못했습니다. 다시 시도해 주세요. | 취향 저장 트랜잭션 중 예상하지 못한 서버 오류 |

#### `400 Bad Request`

```json
{
  "message": "내 선물 취향 입력값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "preference",
        "reason": "TOO_LONG"
      }
    ]
  }
}
```

| reason | 발생 조건 |
|---|---|
| `REQUIRED_FIELD` | `preference` 필드 누락 |
| `INVALID_TYPE` | String 또는 `null`이 아닌 값 |
| `TOO_LONG` | 정규화 전 원문이 500 Unicode 코드 포인트를 초과함 |
| `UNKNOWN_FIELD` | 정의되지 않은 Request Body 필드 포함 |

Request Body가 객체가 아니거나 JSON 문법이 잘못된 경우에도 `400 INVALID_REQUEST`를 반환한다. 필드를 특정할 수 없으면 `details`를 생략할 수 있다.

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
  "message": "내 선물 취향을 저장하지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `400`: Request Body의 구조나 취향 값이 명세에 맞지 않는 경우이다.
- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: 인증된 사용자 식별자에 해당하는 활성 회원 데이터가 없는 경우이다.
- `500`: 취향 행 생성·복구·수정 트랜잭션 중 예상하지 못한 서버 오류가 발생한 경우이다.



## 6. 비선호 카테고리 조회

### 6.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 전체 활성 카테고리와 로그인 사용자의 비선호 선택 상태 조회 |
| Method | `GET` |
| URL | `/preferences/dislike-categories` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```http
GET /preferences/dislike-categories
```

### 6.2 설계 근거

#### 서비스 기능과 사용 시나리오

사용자가 마이페이지의 C-05 화면 또는 최초 로그인 비선호 카테고리 설정 화면에 진입하면 호출한다. 서버는 선택 가능한 카테고리 목록과 현재 선택 상태를 반환하여 화면이 별도 카테고리 API를 조합하지 않도록 한다.

카테고리 증가에 대응하고 최초 응답 크기를 제한하기 위해 커서 기반 페이지네이션을 적용한다. 서버는 페이지 크기를 20개로 고정하고 클라이언트에는 크기 변경 파라미터를 제공하지 않는다. 현재 선택된 전체 카테고리 ID는 페이지에 포함되지 않은 선택 상태도 보존할 수 있도록 `selectedCategoryIds`로 함께 반환한다.

#### 서버 처리

1. JWT로 로그인 사용자를 식별한다.
2. 활성 사용자 존재 여부를 확인한다.
3. `cursor`가 전달된 경우 형식과 유효성을 검증한다.
4. 로그인 사용자의 `user_dislike_categories.deleted_at IS NULL`인 전체 관계를 조회해 `selectedCategoryIds`를 구성한다.
5. 커서가 없으면 `categories.deleted_at IS NULL`인 카테고리의 처음부터 조회한다.
6. 커서가 있으면 커서가 가리키는 `category_id` 이후의 활성 카테고리를 조회한다.
7. `category_id ASC`로 내부적으로 최대 21개를 조회해 다음 페이지 존재 여부를 판단하고 응답에는 최대 20개를 포함한다.
8. 반환할 각 활성 카테고리에 `isSelected`를 계산한다.
9. 다음 페이지가 있으면 마지막으로 반환한 `category_id`를 기준으로 불투명한 `nextCursor`를 생성한다.
10. 최대 선택 개수, 전체 선택 ID, 카테고리 목록 및 페이지 정보를 반환한다.

### 6.3 요청

```http
GET /preferences/dislike-categories
Authorization: Bearer {access_token}
```

- Path Parameter는 없다.
- Request Body는 없다.

다음 페이지 요청 예시:

```http
GET /preferences/dislike-categories?cursor={nextCursor}
Authorization: Bearer {access_token}
```

#### Query parameter

| 필드 | 타입 | 필수 | 기본값 | 허용 값 | 설명 |
|---|---|---:|---|---|---|
| `cursor` | String | 선택 | 없음 | 서버가 직전 응답에서 발급한 유효한 커서 | 해당 커서 다음의 카테고리부터 조회 |

- 첫 페이지에서는 `cursor`를 생략한다.
- 다음 페이지에서는 직전 응답의 `data.pagination.nextCursor`를 그대로 전달한다.
- 페이지 크기는 서버 코드에서 20개로 고정하므로 `size` Query Parameter를 제공하지 않는다.

### 6.4 응답

#### 성공 상태 — 200 OK

```json
{
  "message": "비선호 카테고리를 조회했습니다.",
  "data": {
    "maxSelectableCount": 5,
    "selectedCategoryIds": [2],
    "categories": [
      {
        "categoryId": 1,
        "name": "향수",
        "isSelected": false
      },
      {
        "categoryId": 2,
        "name": "식품",
        "isSelected": true
      }
    ],
    "pagination": {
      "nextCursor": "eyJjYXRlZ29yeUlkIjoyMH0",
      "hasNext": true
    }
  }
}
```

#### 빈 결과

```json
{
  "message": "비선호 카테고리를 조회했습니다.",
  "data": {
    "maxSelectableCount": 5,
    "selectedCategoryIds": [],
    "categories": [],
    "pagination": {
      "nextCursor": null,
      "hasNext": false
    }
  }
}
```

활성 카테고리가 없는 상태는 정상 조회 결과이므로 `404`가 아닌 `200`과 빈 배열을 반환한다.

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.maxSelectableCount` | Number | N | 비선호 카테고리 최대 선택 개수, 항상 `5` | 추가 선택 활성화 판단 |
| `data.selectedCategoryIds` | Array\<Number\> | N | 현재 사용자가 선택한 전체 활성 카테고리 ID. `category_id ASC` 정렬 | 페이지에 포함되지 않은 선택 상태 보존 및 저장 요청 구성 |
| `data.categories` | Array | N | `category_id ASC`로 정렬된 활성 카테고리 목록. 페이지당 최대 20개 | 카테고리 카드 목록 |
| `data.categories[].categoryId` | Number | N | 카테고리 고유 ID | 저장 요청의 `categoryIds` 요소 |
| `data.categories[].name` | String | N | 카테고리명 | 카테고리 카드 문구 |
| `data.categories[].isSelected` | Boolean | N | 로그인 사용자의 현재 비선호 선택 여부 | 체크 상태 초기값 |
| `data.pagination` | Object | N | 커서 페이지 정보 | 무한 스크롤 상태 관리 |
| `data.pagination.nextCursor` | String | Y | 다음 요청에 사용할 불투명 커서. 마지막 페이지면 `null` | 다음 페이지 요청 |
| `data.pagination.hasNext` | Boolean | N | 다음 페이지 존재 여부 | 추가 조회 여부 판단 |

### 6.5 페이징·정렬·필터링

- 페이지네이션: 커서 기반 적용
- 페이지 크기: 서버 코드에서 20개로 고정
- 페이지 크기 Query Parameter: 제공하지 않음
- 다음 페이지 요청: 직전 응답의 `data.pagination.nextCursor`를 `cursor`로 전달
- 정렬: `category_id ASC` 고정
- 검색 및 필터링: 미제공
- 삭제된 카테고리: 응답에서 제외

### 6.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 비선호 카테고리를 조회했습니다. | 조회 성공 또는 활성 카테고리가 없음 |
| `400` | `INVALID_CURSOR` | 페이지 정보를 확인해 주세요. | 커서 구조·서명·정렬값 검증 실패 또는 현재 목록과 호환되지 않는 커서 |
| `400` | `INVALID_REQUEST` | 요청값을 확인해 주세요. | 정의되지 않은 Query Parameter가 포함됨 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | 비선호 카테고리 조회에 실패했습니다. 다시 시도해 주세요. | 카테고리 또는 선택 상태 조회 중 예상하지 못한 서버 오류 |

#### `400 Bad Request`

```json
{
  "message": "페이지 정보를 확인해 주세요.",
  "error": {
    "code": "INVALID_CURSOR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- 커서 형식 또는 유효성 검증 실패
- 변조됐거나 사용할 수 없는 커서
- 다른 목록이나 정렬 조건에서 발급된 호환되지 않는 커서

Query Parameter 오류는 공통 규칙에 따라 `error.details`에 포함하지 않는다.

최초 요청에서 `cursor`를 생략한 것은 오류가 아니다.

#### `400 Bad Request` — 허용되지 않은 Query Parameter

```json
{
  "message": "요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

`cursor` 외의 Query Parameter를 전달한 경우에 반환한다. Query Parameter 오류이므로 `error.details`는 포함하지 않는다.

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

활성 카테고리가 없는 경우에는 `404`를 사용하지 않고 `200 OK`와 빈 `categories` 배열을 반환한다.

#### `500 Internal Server Error`

```json
{
  "message": "비선호 카테고리 조회에 실패했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `400`: 서버가 발급한 정상적인 커서로 해석하거나 현재 목록에 적용할 수 없는 경우이다.
- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: JWT는 유효하지만 연결된 활성 회원 데이터가 없는 경우이다.
- `500`: 카테고리 또는 사용자 선택 상태 조회 중 예상하지 못한 서버 오류가 발생한 경우이다.

## 7. 비선호 카테고리 저장

### 7.1 API 요약

| 항목 | 내용 |
|---|---|
| 기능 | 로그인 사용자의 비선호 카테고리 선택 전체 교체 |
| Method | `PUT` |
| URL | `/preferences/dislike-categories` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```http
PUT /preferences/dislike-categories
```

### 7.2 설계 근거

#### 서비스 기능과 사용 시나리오

사용자가 비선호 카테고리 화면에서 선택을 변경하고 저장하기 버튼을 누르면 호출한다. 클라이언트는 개별 추가·삭제 요청이 아니라 최종 선택 집합 전체를 한 번에 전달한다.

전체 선택 상태를 교체하므로 `PUT`을 사용한다. 최초 저장에도 같은 API를 사용한다. 빈 배열은 모든 비선호 카테고리를 해제한 유효한 최종 상태다.

#### 서버 처리

1. JWT로 로그인 사용자를 식별한다.
2. 활성 사용자 존재 여부를 확인한다.
3. Request Body의 구조, 타입, ID 형식, 중복 및 개수 제한을 검증한다.
4. 요청된 모든 카테고리가 존재하고 삭제되지 않았는지 확인한다.
5. 현재 활성 비선호 카테고리 집합과 요청 집합을 비교한다.
6. 요청에서 제외된 활성 관계의 `deleted_at`을 기록해 소프트 삭제한다.
7. 과거에 소프트 삭제됐으나 다시 선택된 관계는 `deleted_at`을 `NULL`로 복구한다.
8. 기존 관계가 전혀 없는 신규 선택만 행으로 생성한다.
9. 현재 집합과 요청 집합이 같으면 DB를 갱신하지 않는다.
10. 최종 활성 ID를 `category_id ASC`로 정렬해 반환한다.

#### 트랜잭션 및 동시성

소프트 삭제, 복구 및 신규 생성은 하나의 트랜잭션에서 원자적으로 처리한다. 중간 단계에서 실패하면 전체 변경을 롤백한다. `(user_id, category_id)` UNIQUE 제약을 유지하며 재선택 시 새 행을 생성하지 않는다.

### 7.3 요청

```http
PUT /preferences/dislike-categories
Authorization: Bearer {access_token}
Content-Type: application/json
```

```json
{
  "categoryIds": [1, 3, 7]
}
```

전체 해제 요청:

```json
{
  "categoryIds": []
}
```

#### Request Body

| 필드 | 타입 | 필수 | Null | 규칙 | 설명 |
|---|---|---:|---:|---|---|
| `categoryIds` | Array\<Number\> | 필수 | N | 중복 없는 1 이상 정수, 0~5개 | 최종 비선호 카테고리 ID 집합 |

검증 규칙:

- Request Body는 JSON 객체여야 한다.
- `categoryIds` 필드는 반드시 포함해야 하며 `null`은 허용하지 않는다.
- 빈 배열은 유효하다.
- 각 요소는 자동 형 변환 없이 JSON Number 중 1 이상의 정수여야 한다.
- `0`, 음수, 소수 및 숫자 문자열은 허용하지 않는다.
- 같은 ID가 중복되면 잘못된 요청으로 처리한다.
- 6개 이상이면 비즈니스 선택 제한 위반으로 처리한다.
- 모든 ID는 존재하고 삭제되지 않은 카테고리여야 한다.
- 정의되지 않은 Request Body 필드는 허용하지 않는다.
- 한 항목이라도 검증에 실패하면 어떤 관계도 변경하지 않는다.

### 7.4 응답

#### 성공 상태 — 200 OK

```json
{
  "message": "비선호 카테고리를 저장했습니다.",
  "data": {
    "selectedCategoryIds": [1, 3, 7]
  }
}
```

전체 해제 응답:

```json
{
  "message": "비선호 카테고리를 저장했습니다.",
  "data": {
    "selectedCategoryIds": []
  }
}
```

#### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 화면 사용 |
|---|---|---:|---|---|
| `data.selectedCategoryIds` | Array\<Number\> | N | 최종 저장된 활성 비선호 카테고리 ID. `category_id ASC` 정렬 | 저장 후 체크 상태 기준값 갱신 |

### 7.5 페이징·정렬·필터링

- 페이징: 미적용
- 정렬: 미적용
- 필터링: 미적용
- 비선호 카테고리 선택 집합 전체를 저장하므로 목록 처리 기능이 필요하지 않다.

### 7.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
|---|---|---|---|
| `200` | 없음 | 비선호 카테고리를 저장했습니다. | 선택 집합 저장·전체 해제 또는 동일 상태의 멱등 재요청 성공 |
| `400` | `INVALID_REQUEST` | 비선호 카테고리 요청값을 확인해 주세요. | JSON 구조, 필드 누락·타입·ID 형식·중복 또는 허용 필드 검증 실패 |
| `401` | `UNAUTHORIZED` | 로그인이 필요합니다. | 인증 정보가 없거나 Access Token이 유효하지 않음 |
| `404` | `USER_NOT_FOUND` | 사용자 정보를 찾을 수 없습니다. | 토큰 검증은 성공했지만 활성 회원 데이터가 없음 |
| `422` | `TOO_MANY_DISLIKE_CATEGORIES` | 비선호 카테고리는 최대 5개까지 선택할 수 있습니다. | 형식이 유효한 카테고리 ID를 6개 이상 요청 |
| `422` | `DISLIKE_CATEGORY_NOT_AVAILABLE` | 선택할 수 없는 비선호 카테고리가 포함되어 있습니다. | 요청 ID 중 존재하지 않거나 삭제된 카테고리가 있음 |
| `500` | `INTERNAL_SERVER_ERROR` | 비선호 카테고리를 저장하지 못했습니다. 다시 시도해 주세요. | 선택 집합 저장 트랜잭션 중 예상하지 못한 서버 오류 |

#### `400 Bad Request`

```json
{
  "message": "비선호 카테고리 요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "categoryIds",
        "reason": "DUPLICATE_CATEGORY_ID"
      }
    ]
  }
}
```

| reason | 발생 조건 |
|---|---|
| `REQUIRED_FIELD` | `categoryIds` 필드 누락 |
| `INVALID_TYPE` | 배열이 아니거나 요소가 Number가 아님 |
| `INVALID_CATEGORY_ID` | 요소가 1 이상의 정수가 아님 |
| `DUPLICATE_CATEGORY_ID` | 같은 ID가 중복됨 |
| `UNKNOWN_FIELD` | 정의되지 않은 Request Body 필드 포함 |

Request Body가 객체가 아니거나 JSON 문법이 잘못된 경우에도 `400 INVALID_REQUEST`를 반환한다. 필드를 특정할 수 없으면 `details`를 생략할 수 있다.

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

#### `422 Unprocessable Content` — 최대 선택 개수 초과

```json
{
  "message": "비선호 카테고리는 최대 5개까지 선택할 수 있습니다.",
  "error": {
    "code": "TOO_MANY_DISLIKE_CATEGORIES",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

요청 구조와 ID 형식은 유효하지만 `categoryIds`가 6개 이상이면 반환한다.

#### `422 Unprocessable Content` — 선택할 수 없는 카테고리

```json
{
  "message": "선택할 수 없는 비선호 카테고리가 포함되어 있습니다.",
  "error": {
    "code": "DISLIKE_CATEGORY_NOT_AVAILABLE",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

요청 ID 중 하나 이상이 존재하지 않거나 `categories.deleted_at`이 `NULL`이 아니면 반환한다. 유효한 다른 ID도 저장하지 않는다.

#### `500 Internal Server Error`

```json
{
  "message": "비선호 카테고리를 저장하지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

#### 오류 상태 설계 근거

- `400`: Request Body의 구조, 필드 또는 카테고리 ID 값 자체가 유효하지 않은 경우이다.
- `401`: JWT로 로그인 사용자를 식별할 수 없는 경우이다.
- `404`: 인증된 사용자 식별자에 해당하는 활성 회원 데이터가 없는 경우이다.
- `422`: 요청 형식은 유효하지만 최대 선택 개수 또는 선택 가능한 카테고리 정책을 위반한 경우이다.
- `500`: 비선호 관계의 소프트 삭제·복구·생성 트랜잭션 중 예상하지 못한 서버 오류가 발생한 경우이다.