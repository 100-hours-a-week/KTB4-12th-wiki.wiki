# 리뷰 API

> Base URL: `/gifts/{giftId}/review`
로그인 사용자가 자신이 받은 완료 상태의 선물에 대해 리뷰를 조회·등록·수정·삭제하는 API다. 
선물 이력 한 건에는 활성 리뷰를 최대 한 건만 유지한다.

---
| 항목 | 내용 |
| --- | --- |
| 관련 화면 | D-03 받은 선물 상세, D-03-1 리뷰 수정, D-03-2 리뷰 삭제 확인 |
| 화면 버전 | 4.0.0 |
| 인증 | 필수 |
| 주요 사용자 | 선물을 받은 로그인 사용자 |
| 데이터 범위 | 로그인 사용자가 받은 완료 상태의 선물에 작성한 리뷰 |
| 적용할 배포 단계 | v4 |


### 인증 헤더
```javascript
Authorization: Bearer {accessToken}
Content-Type: application/json
```
조회와 삭제 요청에는 Request Body가 없으므로 `Content-Type`을 생략할 수 있다.

### 사용자 시나리오
1. 사용자가 받은 선물 목록 또는 알림에서 받은 선물 상세 화면으로 이동한다.
2. 클라이언트는 받은 선물 상세 정보와 해당 선물의 리뷰를 조회한다.
3. 활성 리뷰가 없으면 `리뷰 남기기` 버튼을 표시한다.
4. 사용자가 버튼을 누르면 리뷰 작성 팝업을 열고 별점과 선택 리뷰 내용을 입력받는다.
5. 별점이 선택되면 `제출하기` 버튼을 활성화한다.
6. 사용자가 제출하면 클라이언트가 리뷰 등록 API를 호출한다.
7. 서버는 선물의 존재 여부, 완료 상태, 수신자 소유권과 활성 리뷰 중복 여부를 검증한다.
8. 등록에 성공하면 팝업을 닫고 별점, 리뷰 내용, 작성일, 수정·삭제 버튼이 포함된 `내 리뷰` 카드를 표시한다.
9. 사용자가 `수정`을 선택하면 기존 별점과 리뷰 내용을 입력한 상태로 수정 팝업을 연다.
10. 유효한 별점이 존재하고 기존 값과 달라지면 `수정 완료` 버튼을 활성화한다.
11. 수정에 성공하면 팝업을 닫고 리뷰 카드를 최신 값으로 갱신한다.
12. 사용자가 `삭제`를 선택하면 `리뷰를 삭제할까요?` 확인 모달을 표시한다.
13. 삭제를 확정하면 리뷰 삭제 API를 호출한다.
14. 삭제에 성공하면 리뷰 카드를 제거하고 `리뷰 남기기` 버튼을 다시 표시한다.
15. 등록·수정·삭제에 실패하면 현재 입력값과 화면 상태를 유지하고 오류를 안내한 뒤 재시도할 수 있게 한다.

### 도메인 정책
- 모든 리뷰 API는 액세스 토큰 인증이 필요하다.
- 완료된 선물의 수신자만 해당 선물의 리뷰를 조회·등록·수정·삭제할 수 있다.
- 존재하지 않거나 삭제됐거나 완료되지 않았거나 다른 사용자 소유인 선물은 모두 `404 GIFT_NOT_FOUND`로 처리한다.
- 존재하지 않거나 삭제된 리뷰는 `404 REVIEW_NOT_FOUND`로 처리한다.
- 선물 이력 한 건에는 활성 리뷰를 최대 한 건만 작성할 수 있다.
- 별점은 1~5 사이의 정수이며 0.5 단위는 허용하지 않는다.
- 리뷰 내용은 선택 사항이며 공백과 줄바꿈을 포함해 최대 300자다.
- 생략한 리뷰 내용, `null`, 빈 문자열과 공백만 있는 문자열은 서버에서 `null`로 정규화한다.
- 리뷰를 삭제하면 해당 선물에 다시 리뷰를 작성할 수 있다.
- 삭제된 리뷰는 일반 사용자 API에서 조회하거나 복구할 수 없다.
- 리뷰 수정 시 최종 수정 시각을, 삭제 시 삭제 시각을 서버 시각으로 기록한다.
- 응답 날짜·시간은 ISO 8601 형식을 사용한다.

### 데이터 무결성 정책
- 리뷰는 대상 선물과 작성자에 연결한다.
- 선물 하나에는 삭제되지 않은 활성 리뷰를 최대 한 건만 유지한다.
- 삭제된 리뷰는 같은 선물에 대한 새 리뷰 등록을 막지 않는다.
- 중복 등록은 애플리케이션 검증과 저장소 제약을 함께 적용해 방지한다.

---

## 2. 엔드포인트 목록

| Method | URL | 인증 | Request Body | 설명 |
| --- | --- | --- | --- | --- |
| `GET` | `/gifts/{giftId}/review` | 필수 | 없음 | 해당 선물의 활성 리뷰 조회 |
| `POST` | `/gifts/{giftId}/review` | 필수 | 별점, 선택 리뷰 내용 | 해당 선물에 리뷰 등록 |
| `PATCH` | `/gifts/{giftId}/review` | 필수 | 변경할 별점 또는 리뷰 내용 | 해당 선물의 리뷰 수정 |
| `DELETE` | `/gifts/{giftId}/review` | 필수 | 없음 | 해당 선물의 리뷰 삭제 |


### 인증 헤더
```javascript
Authorization: Bearer {accessToken}
Content-Type: application/json
```
조회와 삭제 요청에는 Request Body가 없으므로 `Content-Type`을 생략할 수 있다.

---

# 4. 리뷰 조회

## 4.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 특정 받은 선물에 작성된 활성 리뷰 한 건 조회 |
| Method | `GET` |
| URL | `/gifts/{giftId}/review` |
| 인증 | 필수 |
| 권한 | 해당 선물의 수신자 |
| 멱등성 | 보장 |


```plain text
GET /gifts/{giftId}/review
```

## 4.2 설계 근거

### 서비스 기능과 사용 시나리오
D-03 받은 선물 상세 화면에서 기존 리뷰 카드를 구성하거나 수정 팝업을 열기 전 최신 리뷰를 확인할 때 사용한다.

### HTTP Method 선택 이유
- 서버 상태를 변경하지 않는 단건 조회이므로 `GET`을 사용한다.
- 반복 호출해도 리뷰 상태가 변경되지 않는다.
- 생성·수정·삭제가 아니므로 `POST`, `PATCH`, `DELETE`를 사용하지 않는다.

### URL 설계 이유
- 리뷰는 선물당 활성 상태로 최대 한 건이므로 선물의 단일 하위 리소스로 표현한다.
- D-03 화면이 이미 보유한 `giftId`로 조회할 수 있어 별도의 `reviewId`가 필요하지 않다.
- 사용자 ID는 URL에 포함하지 않고 인증 토큰에서 확인한다.

### 인증과 권한
- 유효한 액세스 토큰이 필요하다.
- 해당 선물이 완료·미삭제 상태이며 인증 사용자가 수신자여야 한다.
- 선물이 없거나 삭제·미완료 상태이거나 다른 사용자 소유이면 `404 GIFT_NOT_FOUND`를 반환한다.
- 선물은 유효하지만 활성 리뷰가 없으면 `404 REVIEW_NOT_FOUND`를 반환한다.

### 서버 처리
1. 액세스 토큰과 `giftId`를 검증한다.
2. 완료·미삭제·수신자 본인 소유 조건으로 선물을 조회한다.
3. 해당 선물에 연결된 삭제되지 않은 활성 리뷰를 조회한다.
4. 활성 리뷰가 없으면 `404 REVIEW_NOT_FOUND`를 반환한다.
5. 리뷰 정보를 반환한다.

### 트랜잭션 및 동시성
단순 조회이므로 변경 트랜잭션은 없다. 응답은 조회 시점의 최신 커밋 상태다.

## 4.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `giftId` | Number | O | 양의 정수 | 리뷰가 연결된 받은 선물 식별자 |


### Query parameter
Query parameter는 없다.

### Request Body
조회 대상은 Path와 인증 정보로 확인하므로 Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거
- `giftId`는 리뷰가 속한 선물과 수신자 소유권을 확인하는 데 사용한다.
- 사용자 ID는 위변조를 막기 위해 요청에서 받지 않고 액세스 토큰에서 확인한다.
- 리뷰가 선물당 하나이므로 `reviewId`를 추가로 받지 않는다.

## 4.4 응답

### 성공 상태
`200 OK`
```json
{
  "message": "리뷰를 조회했습니다.",
  "data": {
    "review": {
      "reviewId": 71,
      "giftId": 501,
      "rating": 5,
      "content": "정말 만족스러운 선물이었어요.",
      "createdAt": "2026-07-03T15:20:30",
      "updatedAt": "2026-07-03T15:20:30"
    }
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `review.reviewId` | Number | N | 리뷰 식별자 | 클라이언트 캐시 및 로깅 |
| `review.giftId` | Number | N | 리뷰가 연결된 선물 식별자 | D-03 화면 상태 확인 |
| `review.rating` | Number | N | 1~5 정수 별점 | 리뷰 카드와 수정 팝업 |
| `review.content` | String 또는 null | Y | 선택 리뷰 내용 | 리뷰 카드와 수정 팝업 |
| `review.createdAt` | String | N | ISO 8601 형식의 작성 시각 | 리뷰 작성일 표시 |
| `review.updatedAt` | String | N | ISO 8601 형식의 최종 수정 시각 | 최신 상태 확인 |


### 응답 데이터 설계 근거
- D-03의 리뷰 카드와 수정 팝업을 구성하는 데 필요한 별점, 선택 내용과 작성일을 반환한다.
- `reviewId`는 내부 리뷰 식별, 캐시 키와 로그 추적을 위해 반환하지만 후속 API Path에는 사용하지 않는다.
- `giftId`는 현재 선물과 응답 리뷰가 일치하는지 확인하는 데 사용한다.
- 리뷰 내용은 선택 사항이므로 작성하지 않았다면 `null`이다.
- `updatedAt`은 수정 이후 최신 응답인지 확인하는 데 사용한다.
- 작성자 ID와 `deletedAt`은 현재 화면에서 사용하지 않고 내부 정보이므로 제외한다.

## 4.5 페이징·정렬·필터링

### 페이징
단일 리뷰 조회이므로 적용하지 않는다.

### 정렬
단일 리뷰 조회이므로 적용하지 않는다.

### 필터링
삭제되지 않은 활성 리뷰만 조회한다. 사용자 선택 필터는 제공하지 않는다.

## 4.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `리뷰를 조회했습니다.` | 조회 성공 |
| `400` | `INVALID_REQUEST` | `선물 식별자를 확인해 주세요.` | `giftId` 형식 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | `받은 선물을 찾을 수 없습니다.` | 선물 없음·삭제·미완료·타인 소유 |
| `404` | `REVIEW_NOT_FOUND` | `작성된 리뷰가 없습니다.` | 활성 리뷰 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | `리뷰를 불러오지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |


### 400 Bad Request
```json
{"message":"선물 식별자를 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 401 Unauthorized
```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found
```json
{"message":"작성된 리뷰가 없습니다.","error":{"code":"REVIEW_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error
```json
{"message":"리뷰를 불러오지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거
- `400`은 Path parameter가 API 계약에 맞지 않는 경우다.
- `401`은 로그인 사용자를 확인할 수 없는 경우다.
- `404`는 선물 또는 활성 리뷰가 없거나 존재·소유 여부를 노출하지 않아야 하는 경우다.
- `500`은 클라이언트가 해결할 수 없는 서버 내부 오류다.

---

# 5. 리뷰 등록

## 5.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자가 자신이 받은 완료 선물에 리뷰 한 건 등록 |
| Method | `POST` |
| URL | `/gifts/{giftId}/review` |
| 인증 | 필수 |
| 권한 | 해당 선물의 수신자 |
| 멱등성 | 보장하지 않음. 활성 리뷰가 있으면 `409` |


```plain text
POST /gifts/{giftId}/review
```

## 5.2 설계 근거

### 서비스 기능과 사용 시나리오
D-03의 리뷰 작성 팝업에서 별점과 선택 리뷰 내용을 입력하고 `제출하기`를 선택할 때 호출한다. 등록 결과로 별도 재조회 없이 리뷰 카드를 구성한다.

### HTTP Method 선택 이유
- 새로운 리뷰 리소스를 생성하므로 `POST`를 사용한다.
- 기존 리뷰 조회·수정·삭제 작업이 아니므로 `GET`, `PATCH`, `DELETE`를 사용하지 않는다.
- 같은 선물에 활성 리뷰가 있는 상태에서 반복하면 충돌하므로 멱등성을 보장하지 않는다.

### URL 설계 이유
- 리뷰는 특정 선물에 종속된 단일 하위 리소스이므로 `/gifts/{giftId}/review`를 사용한다.
- 대상 선물은 Path로 식별하므로 Request Body에 `giftId`를 중복 전달하지 않는다.
- 리뷰 ID는 서버가 생성하며 성공 응답으로 반환한다.

### 인증과 권한
- 유효한 액세스 토큰이 필요하다.
- 서버는 액세스 토큰에서 로그인 사용자를 식별하고 리뷰 작성자로 기록한다.
- 로그인 사용자가 해당 선물의 수신자여야 한다.
- 선물이 완료·미삭제 상태여야 한다.
- 조건을 만족하지 않으면 존재와 소유 여부를 숨기기 위해 `404 GIFT_NOT_FOUND`를 반환한다.
- 작성자 ID를 Body로 받지 않아 다른 사용자를 작성자로 지정하는 것을 방지한다.

### 서버 처리
1. 액세스 토큰, `giftId`와 Request Body를 검증한다.
2. 완료·미삭제·수신자 본인 소유 조건으로 선물을 조회한다.
3. 같은 선물에 활성 리뷰가 있는지 확인한다.
4. 인증 사용자 ID를 작성자로 설정해 리뷰를 생성한다.
5. 생성된 리뷰 정보를 반환한다.

### 트랜잭션 및 동시성
- 선물 검증과 리뷰 생성을 하나의 트랜잭션으로 처리한다.
- 애플리케이션 사전 확인과 활성 리뷰 부분 UNIQUE 인덱스를 함께 사용한다.
- 동시에 요청이 도착하면 하나만 생성하고 나머지는 `409 REVIEW_ALREADY_EXISTS`로 변환한다.
- 생성 과정에서 실패하면 트랜잭션을 롤백한다.

## 5.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `giftId` | Number | O | 양의 정수 | 리뷰를 작성할 받은 선물 식별자 |


### Query parameter
Query parameter는 없다.

### Request Body
```json
{
  "rating": 5,
  "content": "정말 만족스러운 선물이었어요."
}
```

| 필드 | 타입 | 필수 | 허용 값·규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `rating` | Number | O | 1~5 정수 | 별점 |
| `content` | String 또는 null | X | 공백·줄바꿈 포함 최대 300자 | 선택 리뷰 내용 |


### Request Body JSON Schema(Optional)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["rating"],
  "properties": {
    "rating": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    },
    "content": {
      "type": ["string", "null"],
      "maxLength": 300
    }
  }
}
```

### 요청 데이터 설계 근거
- `giftId`는 Path에서 받고 리뷰 대상과 수신자 소유권을 확인한다.
- `rating`은 필수 평가 값이다.
- `content`는 추가 의견이 있을 때만 필요하므로 선택 사항이다.
- `giftId`, `userId`, `reviewId`와 작성 시각은 Path·인증 정보·서버에서 결정하므로 Body로 받지 않는다.
- 생략, `null`, 빈 문자열과 공백만 있는 내용은 `null`로 정규화한다.

## 5.4 응답

### 성공 상태
`201 Created`
```json
{
  "message": "리뷰를 등록했습니다.",
  "data": {
    "review": {
      "reviewId": 71,
      "giftId": 501,
      "rating": 5,
      "content": "정말 만족스러운 선물이었어요.",
      "createdAt": "2026-08-29T15:20:30",
      "updatedAt": "2026-08-29T15:20:30"
    }
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `review.reviewId` | Number | N | 생성된 리뷰 식별자 | 클라이언트 캐시 및 로깅 |
| `review.giftId` | Number | N | 리뷰 대상 선물 식별자 | D-03 화면 상태 확인 |
| `review.rating` | Number | N | 등록된 1~5 정수 별점 | 리뷰 카드 |
| `review.content` | String 또는 null | Y | 등록된 선택 리뷰 내용 | 리뷰 카드 |
| `review.createdAt` | String | N | ISO 8601 형식의 작성 시각 | 리뷰 작성일 표시 |
| `review.updatedAt` | String | N | ISO 8601 형식의 최종 수정 시각 | 최신 상태 확인 |


### 응답 데이터 설계 근거
- 등록 직후 D-03의 리뷰 카드를 구성하는 데 필요한 모든 값을 반환한다.
- `reviewId`는 내부 식별과 캐시 키를 위해 반환하며 후속 API는 `giftId` 기반 경로를 사용한다.
- 선택 내용을 작성하지 않았다면 `content`는 `null`이다.
- 등록 직후 `createdAt`과 `updatedAt`은 동일하다.
- 생성 결과로 화면을 갱신할 수 있으므로 별도의 등록 결과 조회를 요구하지 않는다.
- 작성자 ID와 삭제 시각은 화면에서 사용하지 않아 제외한다.

## 5.5 페이징·정렬·필터링

### 페이징
단일 리뷰 생성이므로 적용하지 않는다.

### 정렬
단일 리뷰 생성이므로 적용하지 않는다.

### 필터링
적용하지 않는다.

## 5.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `201` | 없음 | `리뷰를 등록했습니다.` | 등록 성공 |
| `400` | `INVALID_REQUEST` | `리뷰 입력값을 확인해 주세요.` | Path·필수값·타입·별점 범위·300자 제한 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | `리뷰를 작성할 선물을 찾을 수 없습니다.` | 선물 없음·삭제·미완료·타인 소유 |
| `409` | `REVIEW_ALREADY_EXISTS` | `이미 리뷰를 등록한 선물입니다.` | 활성 리뷰가 이미 존재 |
| `500` | `INTERNAL_SERVER_ERROR` | `리뷰를 등록하지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |


### 400 Bad Request
```json
{"message":"리뷰 입력값을 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q","details":[{"field":"rating","reason":"OUT_OF_RANGE"},{"field":"content","reason":"MAX_LENGTH_EXCEEDED"}]}}
```

### 401 Unauthorized
```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found
```json
{"message":"리뷰를 작성할 선물을 찾을 수 없습니다.","error":{"code":"GIFT_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 409 Conflict
```json
{"message":"이미 리뷰를 등록한 선물입니다.","error":{"code":"REVIEW_ALREADY_EXISTS","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error
```json
{"message":"리뷰를 등록하지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거
- `400`은 Path 또는 Request Body가 API 계약에 맞지 않는 경우다.
- `401`은 로그인 사용자를 확인할 수 없는 경우다.
- `404`는 선물이 없거나 존재·소유 여부를 노출하지 않아야 하는 경우다.
- `409`는 요청 형식은 올바르지만 활성 리뷰가 이미 존재해 리소스 상태와 충돌하는 경우다.
- `500`은 클라이언트가 해결할 수 없는 서버 내부 오류다.

---

# 6. 리뷰 수정

## 6.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 기존 리뷰의 별점 또는 리뷰 내용을 부분 수정 |
| Method | `PATCH` |
| URL | `/gifts/{giftId}/review` |
| 인증 | 필수 |
| 권한 | 해당 선물의 수신자이자 리뷰 작성자 |
| 멱등성 | 동일 요청 반복 시 동일한 최종 상태 |


```plain text
PATCH /gifts/{giftId}/review
```

## 6.2 설계 근거

### 서비스 기능과 사용 시나리오
D-03-1 수정 팝업에서 기존 별점과 리뷰 내용을 변경하고 `수정 완료`를 선택할 때 호출한다.

### HTTP Method 선택 이유
- 리뷰 전체를 교체하지 않고 요청에 포함된 필드만 변경하므로 `PATCH`를 사용한다.
- 새로운 리뷰 생성이나 삭제가 아니므로 `POST`와 `DELETE`를 사용하지 않는다.
- 동일 값으로 반복 요청하면 같은 최종 상태가 되도록 처리한다.

### URL 설계 이유
- 선물당 활성 리뷰가 하나이므로 `giftId`만으로 수정 대상을 식별할 수 있다.
- 사용자가 D-03 화면에서 이미 가진 식별자를 사용해 별도 `reviewId` 전달을 요구하지 않는다.

### 인증과 권한
- 유효한 액세스 토큰이 필요하다.
- 해당 선물의 수신자이자 리뷰 작성자만 수정할 수 있다.
- 선물이 없거나 삭제·미완료 상태이거나 타인 소유이면 `404 GIFT_NOT_FOUND`를 반환한다.
- 활성 리뷰가 없거나 삭제된 경우 `404 REVIEW_NOT_FOUND`를 반환한다.
- 작성자 ID는 요청에서 받지 않고 기존 값과 인증 사용자를 비교한다.

### 서버 처리
1. 액세스 토큰, `giftId`와 Request Body를 검증한다.
2. 완료·미삭제·수신자 본인 소유 조건으로 선물을 조회한다.
3. 해당 선물의 활성 리뷰와 작성자를 확인한다.
4. 요청에 포함된 `rating` 또는 `content`만 변경한다.
5. 최종 수정 시각을 서버 시각으로 변경한다.
6. 갱신된 리뷰를 반환한다.

### 트랜잭션 및 동시성
리뷰 조회와 갱신을 하나의 트랜잭션으로 처리한다. 동일 값 요청은 오류로 처리하지 않고 현재 리뷰 상태를 반환한다.

## 6.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `giftId` | Number | O | 양의 정수 | 수정할 리뷰가 연결된 받은 선물 식별자 |


### Query parameter
Query parameter는 없다.

### Request Body
```json
{
  "rating": 4,
  "content": "수정한 리뷰입니다."
}
```

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `rating` | Number | 조건부 | 1~5 정수 | 변경할 별점 |
| `content` | String 또는 null | 조건부 | 최대 300자 | 변경할 리뷰 내용. `null`은 내용 삭제 |


`rating`과 `content` 중 하나 이상을 포함해야 한다. 생략한 필드는 기존 값을 유지한다.

### Request Body JSON Schema(Optional)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "minProperties": 1,
  "properties": {
    "rating": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    },
    "content": {
      "type": ["string", "null"],
      "maxLength": 300
    }
  }
}
```

### 요청 데이터 설계 근거
- `rating`과 `content`를 선택 필드로 정의해 변경하려는 값만 전달할 수 있게 한다.
- `content: null`은 기존 리뷰 내용 삭제를 명시적으로 표현한다.
- 리뷰 ID와 사용자 ID는 Path 및 인증 정보로 대상을 확인할 수 있어 받지 않는다.
- 변경 시각은 서버가 신뢰할 수 있는 값으로 결정한다.

## 6.4 응답

### 성공 상태
`200 OK`
```json
{
  "message": "리뷰를 수정했습니다.",
  "data": {
    "review": {
      "reviewId": 71,
      "giftId": 501,
      "rating": 4,
      "content": "수정한 리뷰입니다.",
      "createdAt": "2026-07-03T15:20:30",
      "updatedAt": "2026-09-03T18:20:30"
    }
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `review.reviewId` | Number | N | 수정된 리뷰 식별자 | 클라이언트 캐시 및 로깅 |
| `review.giftId` | Number | N | 리뷰 대상 선물 식별자 | D-03 화면 상태 확인 |
| `review.rating` | Number | N | 수정 후 1~5 정수 별점 | 리뷰 카드 |
| `review.content` | String 또는 null | Y | 수정 후 리뷰 내용 | 리뷰 카드 |
| `review.createdAt` | String | N | ISO 8601 형식의 최초 작성 시각 | 리뷰 작성일 표시 |
| `review.updatedAt` | String | N | ISO 8601 형식의 최종 수정 시각 | 최신 상태 확인 |


### 응답 데이터 설계 근거
- 수정 완료 직후 별도 조회 없이 D-03의 리뷰 카드를 최신 상태로 교체할 수 있도록 전체 리뷰를 반환한다.
- 최초 작성일 표시를 유지하기 위해 `createdAt`을 반환한다.
- 수정 반영 시점을 확인하고 캐시를 갱신할 수 있도록 `updatedAt`을 반환한다.
- 선택 내용을 삭제했다면 `content`는 `null`이다.
- 사용자 ID와 삭제 시각은 화면에서 사용하지 않아 제외한다.

## 6.5 페이징·정렬·필터링

### 페이징
단일 리뷰 수정이므로 적용하지 않는다.

### 정렬
단일 리뷰 수정이므로 적용하지 않는다.

### 필터링
활성 리뷰만 수정할 수 있으며 별도 사용자 필터는 제공하지 않는다.

## 6.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `리뷰를 수정했습니다.` | 수정 성공 또는 동일 값 재요청 |
| `400` | `INVALID_REQUEST` | `리뷰 입력값을 확인해 주세요.` | Path·빈 Body·타입·범위·300자 제한 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | `받은 선물을 찾을 수 없습니다.` | 선물 없음·삭제·미완료·타인 소유 |
| `404` | `REVIEW_NOT_FOUND` | `수정할 리뷰를 찾을 수 없습니다.` | 활성 리뷰 없음 |
| `500` | `INTERNAL_SERVER_ERROR` | `리뷰를 수정하지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |


### 400 Bad Request
```json
{"message":"리뷰 입력값을 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q","details":[{"field":"content","reason":"MAX_LENGTH_EXCEEDED"}]}}
```

### 401 Unauthorized
```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found
```json
{"message":"수정할 리뷰를 찾을 수 없습니다.","error":{"code":"REVIEW_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error
```json
{"message":"리뷰를 수정하지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거
- `400`은 Path 또는 수정 요청 Body가 API 계약에 맞지 않는 경우다.
- `401`은 로그인 사용자를 확인할 수 없는 경우다.
- `404`는 선물 또는 활성 리뷰가 없거나 존재·소유 여부를 노출하지 않아야 하는 경우다.
- `500`은 클라이언트가 해결할 수 없는 서버 내부 오류다.

---

# 7. 리뷰 삭제

## 7.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 해당 선물의 활성 리뷰 삭제 |
| Method | `DELETE` |
| URL | `/gifts/{giftId}/review` |
| 인증 | 필수 |
| 권한 | 해당 선물의 수신자이자 리뷰 작성자 |
| 멱등성 | 첫 삭제 성공 후 재요청은 `404 REVIEW_NOT_FOUND` |


```plain text
DELETE /gifts/{giftId}/review
```

## 7.2 설계 근거

### 서비스 기능과 사용 시나리오
D-03-2에서 사용자가 `리뷰를 삭제할까요?` 모달의 `삭제하기`를 선택할 때 호출한다. 성공하면 리뷰 카드를 제거하고 다시 리뷰를 작성할 수 있는 상태로 전환한다.

### HTTP Method 선택 이유
- 기존 리뷰 리소스를 제거하므로 `DELETE`를 사용한다.
- 조회·생성·부분 수정 작업이 아니므로 `GET`, `POST`, `PATCH`를 사용하지 않는다.

### URL 설계 이유
- 선물당 활성 리뷰가 하나이므로 `giftId`만으로 삭제 대상을 식별한다.
- D-03 화면이 가진 선물 식별자를 그대로 사용해 별도 `reviewId`를 요구하지 않는다.

### 인증과 권한
- 유효한 액세스 토큰이 필요하다.
- 해당 선물의 수신자이자 리뷰 작성자만 삭제할 수 있다.
- 선물이 없거나 삭제·미완료 상태이거나 타인 소유이면 `404 GIFT_NOT_FOUND`를 반환한다.
- 활성 리뷰가 없거나 이미 삭제된 경우 `404 REVIEW_NOT_FOUND`를 반환한다.
- 다른 사용자에게 선물 또는 리뷰의 존재 여부를 노출하지 않기 위해 `403` 대신 `404`를 사용한다.

### 서버 처리
1. 액세스 토큰과 `giftId`를 검증한다.
2. 완료·미삭제·수신자 본인 소유 조건으로 선물을 조회한다.
3. 해당 선물의 활성 리뷰와 작성자를 확인한다.
4. 삭제 시각을 서버 시각으로 변경한다.
5. 삭제 후 화면 상태를 반환한다.

### 트랜잭션 및 동시성
- 리뷰 조회와 소프트 삭제를 하나의 트랜잭션으로 처리한다.
- 삭제되지 않은 활성 리뷰에만 조건부 갱신을 적용해 동시에 들어온 삭제 요청 중 하나만 성공한다.
- 삭제된 리뷰는 활성 리뷰 중복 제약에서 제외하므로 같은 선물에 새 리뷰를 작성할 수 있다.

## 7.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `giftId` | Number | O | 양의 정수 | 삭제할 리뷰가 연결된 받은 선물 식별자 |


### Query parameter
Query parameter는 없다.

### Request Body
삭제 대상은 Path와 인증 정보로 확인하므로 Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거
- `giftId`는 리뷰 대상 선물과 수신자 소유권을 확인하는 데 사용한다.
- 사용자 ID와 리뷰 ID는 서버가 선물의 활성 리뷰를 조회해 결정한다.
- 삭제 시각은 서버 시각으로 기록하므로 요청에서 받지 않는다.

## 7.4 응답

### 성공 상태
`200 OK`
```json
{
  "message": "리뷰를 삭제했습니다.",
  "data": {
    "giftId": 501,
    "reviewStatus": "NOT_WRITTEN"
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `giftId` | Number | N | 리뷰가 삭제된 선물 식별자 | D-03 화면 대상 확인 |
| `reviewStatus` | String | N | 삭제 후 리뷰 상태. 항상 `NOT_WRITTEN` | 리뷰 카드 제거 및 버튼 표시 |


### 응답 데이터 설계 근거
- 클라이언트가 삭제 대상 선물을 확인할 수 있도록 `giftId`를 반환한다.
- `reviewStatus`를 반환해 별도 재조회 없이 리뷰 카드를 제거하고 `리뷰 남기기` 버튼을 표시할 수 있게 한다.
- 삭제된 리뷰 내용과 `deletedAt`은 화면에서 사용하지 않고 노출할 필요가 없어 반환하지 않는다.
- 성공 메시지와 상태 데이터가 필요하므로 `204 No Content` 대신 공통 응답 구조의 `200 OK`를 사용한다.

## 7.5 페이징·정렬·필터링

### 페이징
단일 리뷰 삭제이므로 적용하지 않는다.

### 정렬
단일 리뷰 삭제이므로 적용하지 않는다.

### 필터링
삭제되지 않은 활성 리뷰만 삭제 대상으로 조회한다.

## 7.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `리뷰를 삭제했습니다.` | 삭제 성공 |
| `400` | `INVALID_REQUEST` | `선물 식별자를 확인해 주세요.` | `giftId` 형식 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | `받은 선물을 찾을 수 없습니다.` | 선물 없음·삭제·미완료·타인 소유 |
| `404` | `REVIEW_NOT_FOUND` | `삭제할 리뷰를 찾을 수 없습니다.` | 활성 리뷰 없음·이미 삭제됨 |
| `500` | `INTERNAL_SERVER_ERROR` | `리뷰를 삭제하지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |


### 400 Bad Request
```json
{"message":"선물 식별자를 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 401 Unauthorized
```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found
```json
{"message":"삭제할 리뷰를 찾을 수 없습니다.","error":{"code":"REVIEW_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error
```json
{"message":"리뷰를 삭제하지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거
- `400`은 Path parameter가 API 계약에 맞지 않는 경우다.
- `401`은 로그인 사용자를 확인할 수 없는 경우다.
- `404`는 선물 또는 활성 리뷰가 없거나 존재·소유 여부를 노출하지 않아야 하는 경우다.
- `500`은 클라이언트가 해결할 수 없는 서버 내부 오류다.
