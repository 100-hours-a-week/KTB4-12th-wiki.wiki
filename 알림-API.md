# 알림 API

> Base URL: `/notifications`
> 

로그인 사용자가 받은 선물 알림 목록, 읽지 않은 알림 개수 및 개별 알림의 읽음 상태를 관리한다.

알림 바텀시트를 열었다는 이유만으로 전체 알림을 읽음 처리하지 않는다. 

사용자가 특정 알림을 선택했을 때 해당 알림 한 건만 읽음 처리한다.

---

## 1. 적용 범위

| 항목 | 내용 |
| --- | --- |
| 관련 화면 | B-01 친구 화면의 알림 버튼 및 알림 바텀시트 |
| API 버전 | 3.0.0 |
| 인증 | 필수 |
| 주요 사용자 | 로그인 사용자 |
| 현재 알림 범위 | 받은 선물 확인 알림 |
| 적용할 배포 단계 | v2, v3 |

### 사용자 시나리오

1. 친구 화면 진입 시 읽지 않은 알림 개수를 조회해 배지를 표시한다.
2. 알림 버튼을 누르면 받은 선물 알림 목록을 조회한다.
3. 서버는 로그인 사용자의 알림만 최신순으로 반환한다.
4. 사용자가 알림 카드 한 건을 선택하면 해당 알림 한 건을 읽음 처리한다.
5. 읽음 처리 응답의 `unreadCount`를 기준으로 알림 배지가 갱신된다.
6. 목록의 `giftId`로 받은 선물 상세 API를 호출하고 상세 화면으로 이동한다. (v3 기능)

### 도메인 정책

- 모든 알림 API는 로그인이 필요하다.
- 사용자는 자신의 알림만 조회하거나 변경할 수 있다.
- 다른 사용자의 알림은 목록과 읽지 않은 개수에 포함하지 않는다.
- 다른 사용자의 `notificationId`로 읽음 처리를 요청해도 데이터 존재 여부를 노출하지 않기 위해 `404 Not Found`를 반환한다.
- 알림 바텀시트를 열거나 닫는 것만으로 읽음 상태는 변경되지 않는다.
- 사용자가 선택한 알림 한 건만 읽음 처리한다.
- 이미 읽은 알림을 다시 읽음 처리해도 `200 OK`를 반환한다.
- 알림 목록이 비어 있는 것은 오류가 아니므로 빈 배열과 `200 OK`를 반환한다.

---

# 2. 엔드포인트 목록

| Method | URL | 인증 | Request Body | 설명 |
| --- | --- | --- | --- | --- |
| `GET` | `/notifications/unread-count` | 필수 | 없음 | 읽지 않은 알림 개수 조회 |
| `GET` | `/notifications` | 필수 | 없음 | 알림 목록 조회 |
| `PATCH` | `/notifications/{notificationId}/read` | 필수 | 없음 | 개별 알림 읽음 처리 |

### 인증 헤더

```
Authorization: Bearer {accessToken}
Content-Type: application/json
```

모든 엔드포인트는 Request Body가 없으므로 `Content-Type`을 생략할 수 있다.

---

# 3. 읽지 않은 알림 개수 조회

## 3.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자의 읽지 않은 알림 개수 조회 |
| Method | `GET` |
| URL | `/notifications/unread-count` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /notifications/unread-count
```

## 3.2 설계 근거

### 서비스 기능과 사용 시나리오

- 친구 화면의 알림 아이콘에 읽지 않은 알림 배지를 표시하기 위해 호출한다.
- 목록을 열기 전에도 배지가 필요하므로 전체 목록과 분리해 개수만 조회한다.

### HTTP Method 선택 이유

- 서버 상태를 변경하지 않는 조회이므로 `GET`을 사용한다.
- 반복 호출해도 서버 상태가 달라지지 않는다.
- 생성이나 상태 변경이 아니므로 `POST`, `PUT`, `PATCH`를 사용하지 않는다.

### URL 설계 이유

- `/notifications/unread-count`는 알림 컬렉션의 요약 정보를 나타낸다.
- 사용자 ID는 URL에 포함하지 않고 인증 토큰에서 확인한다.

### 인증과 권한

- 개인 알림 정보이므로 인증이 필요하다.
- 인증 사용자가 수신자인 알림만 집계한다.

### 서버 처리

1. 액세스 토큰을 검증한다.
2. 로그인 사용자를 식별한다.
3. 로그인 사용자가 수신자이며 읽지 않았고 삭제되지 않은 알림을 집계한다.
4. 결과를 `unreadCount`로 반환한다.

### 트랜잭션 및 동시성

- 단순 집계 조회이므로 데이터를 변경하는 트랜잭션은 없다. 반환값은 요청 처리 시점의 서버 기준 값이다.

## 3.3 요청

### Path parameter

Path parameter는 없다.

### Query parameter

Query parameter는 없다.

### Request Body

조회 대상은 인증 정보로 확인하므로 Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

- 사용자 ID는 인증 정보에서 결정한다.
- 조회 조건이 고정되어 있어 추가 입력이 필요하지 않다.

## 3.4 응답

### 성공 상태

`200 OK`

```json
{
  "message": "읽지 않은 알림 개수를 조회했습니다.",
  "data": {
    "unreadCount": 1
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `unreadCount` | Number | N | 읽지 않은 알림 개수. 0 이상의 정수 | 알림 아이콘 배지 |

### 응답 데이터 설계 근거

- 화면에 필요한 값만 반환한다.
- 알림 목록은 별도 API에서 제공한다.
- 읽지 않은 알림이 없으면 `null`이 아닌 `0`을 반환한다.

## 3.5 페이징·정렬·필터링

### 페이징

단일 집계값을 반환하므로 적용하지 않는다.

### 정렬

목록을 반환하지 않으므로 적용하지 않는다.

### 필터링

읽지 않은 알림으로 조회 조건이 고정되어 있으므로 별도 필터를 제공하지 않는다.

## 3.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `읽지 않은 알림 개수를 조회했습니다.` | 조회 성공 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `500` | `INTERNAL_SERVER_ERROR` | `읽지 않은 알림 개수를 불러오지 못했습니다. 다시 시도해 주세요.` | 서버 내부 오류 |

### 401 Unauthorized

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 500 Internal Server Error

```json
{
  "message": "읽지 않은 알림 개수를 불러오지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `401`: 로그인 사용자를 확인할 수 없으므로 사용한다.
- `500`: 클라이언트가 해결할 수 없는 서버 내부 오류이므로 사용한다.

---

# 4. 알림 목록 조회

## 4.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자의 받은 선물 알림 목록 조회 |
| Method | `GET` |
| URL | `/notifications` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /notifications?cursor={cursor}
```

## 4.2 설계 근거

### 서비스 기능과 사용 시나리오

- 알림 바텀시트를 열 때 호출한다.
- 카드 표시와 받은 선물 상세 이동에 필요한 요약 정보만 반환하며 목록 조회로 읽음 상태를 바꾸지 않는다.

### HTTP Method 선택 이유

- 서버 상태를 변경하지 않는 목록 조회이므로 `GET`을 사용한다.
- 반복 호출해도 읽음 상태가 바뀌지 않는다.
- 생성이나 상태 변경이 아니므로 다른 Method를 사용하지 않는다.

### URL 설계 이유

- `/notifications`는 알림 컬렉션을 나타낸다.
- 사용자 ID는 인증 토큰에서 확인한다.
- 페이지 정보는 Query parameter로 전달한다.

### 인증과 권한

- 인증 사용자가 수신자이며 삭제되지 않은 알림만 반환한다.

### 서버 처리

1. 액세스 토큰과 `cursor`를 검증한다.
2. 로그인 사용자의 알림을 조회한다.
3. 알림에 연결된 선물과 발신자 표시 정보를 조회한다.
4. 알림 발생 일시 내림차순으로 정렬하고, 같은 시각에는 알림 ID 내림차순을 적용한다.
5. 서버 고정 페이지 크기 20보다 한 건 더 조회해 다음 페이지 존재 여부를 판단한다.
6. 목록과 `pagination`을 반환한다.

### 트랜잭션 및 동시성

- 단순 조회이므로 변경 트랜잭션은 없다.
- 복합 정렬 키 커서로 조회 중 새 알림이 생성될 때의 중복과 누락을 줄인다.

## 4.3 요청

### Path parameter

Path parameter는 없다.

### Query parameter

| 필드 | 타입 | 필수 | 기본값 | 허용 값 | 설명 |
| --- | --- | --- | --- | --- | --- |
| `cursor` | String | X | 없음 | 서버가 발급한 유효한 커서 | 다음 페이지 기준 |
- 첫 페이지에서는 `cursor`를 생략한다.
- `cursor`는 서버가 발급한 불투명 값이며 임의로 해석하거나 생성하지 않는다.

### Request Body

Query parameter와 인증 정보로 충분하므로 Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

- `cursor`는 다음 조회 위치를 안정적으로 전달한다.
- 사용자 ID와 알림 발생 시각은 서버가 결정한다.
- `size` Query parameter는 제공하지 않으며 페이지 크기는 서버에서 20건으로 고정한다.

## 4.4 응답

### 성공 상태

`200 OK`

```json
{
  "message": "알림 목록을 조회했습니다.",
  "data": {
    "notifications": [
      {
        "notificationId": 701,
        "giftId": 501,
        "senderName": "김민지",
        "productName": "이니스프리 그린티 수분 크림",
        "quantity": 1,
        "notifiedAt": "2026-01-01T12:00:00",
        "isRead": false
      }
    ],
    "pagination": {
      "nextCursor": "eyJjcmVhdGVkQXQiOiIyMDI2LTAxLTAxVDEyOjAwOjAwIiwiaWQiOjcwMX0",
      "hasNext": true
    }
  }
}
```

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `notifications` | Array | N | 알림 목록 | 알림 바텀시트 |
| `notifications[].notificationId` | Number | N | 알림 식별자 | 읽음 처리 API |
| `notifications[].giftId` | Number | N | 알림에 연결된 선물 식별자 | 받은 선물 상세 API |
| `notifications[].senderName` | String | N | 발신자 이름 | 알림 카드 |
| `notifications[].productName` | String | N | 완료 당시 상품명 스냅샷 | 알림 카드 |
| `notifications[].quantity` | Number | N | 선물 수량 | 알림 카드 |
| `notifications[].notifiedAt` | String | N | 알림 생성 시각 | 카드 시간 |
| `notifications[].isRead` | Boolean | N | 알림의 읽음 여부 | 카드 스타일 |
| `pagination.nextCursor` | String 또는 null | Y | 다음 커서. 마지막 페이지이면 `null` | 추가 조회 |
| `pagination.hasNext` | Boolean | N | 다음 페이지 존재 여부 | 추가 조회 판단 |

### 응답 필드

### 응답 데이터 설계 근거

- 화면 표시에 `senderName`, `productName`, `quantity`, `notifiedAt`, `isRead`가 필요하다.
- 후속 API 호출에 `notificationId`, `giftId`가 필요하다.
- 읽음 처리 시각은 직접 노출하지 않고 `isRead`로 제공한다.
- 삭제 정보와 내부 연관 키는 API 응답에 노출하지 않는다.
- `senderName`, `productName`, `quantity`는 알림 카드 구성에 필요한 값이므로 항상 반환한다.

### 빈 결과

```json
{
  "message": "알림 목록을 조회했습니다.",
  "data": {
    "notifications": [],
    "pagination": {
      "nextCursor": null,
      "hasNext": false
    }
  }
}
```

빈 목록은 정상 결과이므로 `404`가 아닌 `200`을 반환한다.

## 4.5 페이징·정렬·필터링

### 페이징

- 적용 여부: 적용
- 방식: Cursor
- 조회 개수: 서버 고정 `20`건 (`size` Query parameter 미제공)
- 마지막 페이지: `nextCursor: null`, `hasNext: false`
- 선택 이유: 계속 추가되는 데이터에서 중복과 누락을 줄이기 위함이다.

### 정렬

- 알림 발생 일시 내림차순으로 정렬한다.
- 발생 일시가 같으면 알림 ID 내림차순으로 순서를 고정한다.

### 필터링

현재 알림 유형이 하나이므로 별도 필터를 제공하지 않는다.

## 4.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `알림 목록을 조회했습니다.` | 조회 성공. 빈 목록 포함 |
| `400` | `INVALID_REQUEST` | `목록 조회 조건을 확인해 주세요.` | `cursor` 형식 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `500` | `INTERNAL_SERVER_ERROR` | `알림 목록을 불러오지 못했습니다. 다시 시도해 주세요.` | 서버 내부 오류 |

### 400 Bad Request

```json
{
  "message": "목록 조회 조건을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "cursor",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

### 401 Unauthorized

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 500 Internal Server Error

```json
{
  "message": "알림 목록을 불러오지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `400`: Query parameter 형식이나 범위가 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.

---

# 5. 개별 알림 읽음 처리

## 5.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 선택한 알림 한 건을 읽음 처리 |
| Method | `PATCH` |
| URL | `/notifications/{notificationId}/read` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
PATCH /notifications/{notificationId}/read
```

## 5.2 설계 근거

### 서비스 기능과 사용 시나리오

- 알림 카드 선택 시 호출한다.
- 서버는 소유권을 확인해 해당 알림만 읽음 처리한다.
- ~~처리 결과의 giftId~~ 알림 목록 응답의 giftId로 받은 선물 상세 화면에 진입할 수 있다.

### HTTP Method 선택 이유

- 알림 전체가 아니라 읽음 상태만 변경하므로 `PATCH`를 사용한다.
- 생성이 아니므로 `POST`, 전체 교체가 아니므로 `PUT`, 상태 변경이므로 `GET`을 사용하지 않는다.
- 이미 읽은 알림도 같은 성공 결과를 반환하므로 멱등하다.

### URL 설계 이유

- `{notificationId}`로 단일 알림을 식별한다.
- `/read`는 Body 없이 읽음으로만 전환하는 제한된 동작을 나타낸다.
- 사용자 ID는 인증 토큰에서 확인한다.

### 인증과 권한

- 로그인 사용자 소유의 알림만 변경한다.
- 존재하지 않거나 삭제됐거나 다른 사용자 소유이면 모두 `404`를 반환한다.

### 서버 처리

1. 액세스 토큰과 `notificationId`를 검증한다.
2. 로그인 사용자가 소유한 삭제되지 않은 알림을 `notificationId`로 조회한다.
3. 읽지 않은 알림이면 읽음 처리 시각을 서버 현재 시각으로 기록한다.
4. 이미 읽은 알림이면 기존 읽음 처리 시각을 유지한다.
5. 처리 후 읽지 않은 알림 개수를 집계한다.
6. 최종 상태와 `unreadCount`를 반환한다.

### 트랜잭션 및 동시성

- 상태 변경과 이후 개수 집계를 하나의 서비스 작업으로 처리한다.
- 읽지 않은 알림에만 조건부 갱신을 적용해 중복 요청에서 최초 읽음 처리 시각을 덮어쓰지 않는다.
- 실패 시 변경을 롤백한다.

## 5.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `notificationId` | Number | O | 양의 정수 | 읽음 처리할 알림 식별자 |

### Query parameter

Query parameter는 없다.

### Request Body

대상은 Path로 식별하고 항상 읽음으로만 변경하므로 Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

- `notificationId`로 변경 대상을 식별한다.
- 사용자 ID는 인증 정보에서 확인한다.
- 읽음 상태와 변경 시각은 서버가 결정한다.

## 5.4 응답

### 성공 상태

`200 OK`

```json
{
  "message": "알림을 읽음 처리했습니다.",
  "data": {
    "notificationId": 701,
    "isRead": true,
    "unreadCount": 0
  }
}
```

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `notificationId` | Number | N | 처리된 알림 식별자 | 대상 카드 확인 |
| `isRead` | Boolean | N | 처리 후 읽음 여부. 항상 `true` | 카드 스타일 갱신 |
| `unreadCount` | Number | N | 처리 후 남은 읽지 않은 개수 | 배지 갱신 |

### 응답 데이터 설계 근거

- `notificationId`, `isRead`로 대상과 최종 상태를 확인한다.
- `unreadCount`로 별도 개수 조회 없이 배지를 갱신한다.
- 읽음 처리 시각은 내부 데이터로 유지하고 응답에는 읽음 여부만 반환한다.
- 모든 필드는 항상 존재하므로 Nullable 필드가 없다.

## 5.5 페이징·정렬·필터링

### 페이징

단일 리소스 변경이므로 적용하지 않는다.

### 정렬

단일 리소스 변경이므로 적용하지 않는다.

### 필터링

읽음 상태로만 변경하는 API이므로 별도 필터를 제공하지 않는다.

## 5.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `알림을 읽음 처리했습니다.` | 처리 성공 또는 이미 읽음 |
| `400` | `INVALID_REQUEST` | `알림 식별자를 확인해 주세요.` | ID 형식 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `NOTIFICATION_NOT_FOUND` | `알림을 찾을 수 없습니다.` | 없음·삭제·타인 소유 |
| `500` | `INTERNAL_SERVER_ERROR` | `알림을 읽음 처리하지 못했습니다. 다시 시도해 주세요.` | 서버 내부 오류 |

### 400 Bad Request

`notificationId` 형식 오류는 `error.details`에 카멜 케이스 필드명과 사유 코드를 포함한다.

```json
{
  "message": "알림 식별자를 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "notificationId",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

### 401 Unauthorized

```json
{
  "message": "로그인이 필요합니다.",
  "error": {
    "code": "UNAUTHORIZED",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 404 Not Found

```json
{
  "message": "알림을 찾을 수 없습니다.",
  "error": {
    "code": "NOTIFICATION_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 500 Internal Server Error

```json
{
  "message": "알림을 읽음 처리하지 못했습니다. 다시 시도해 주세요.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

다음 상황은 모두 동일한 `404`로 처리한다.

- `notificationId`가 존재하지 않는 경우
- 알림이 소프트 삭제된 경우
- 알림이 다른 사용자 소유인 경우

### 오류 상태 설계 근거

- `400`: Path parameter 형식이나 값이 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `404`: 알림이 없거나 존재를 노출하지 않아야 하는 경우다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.
