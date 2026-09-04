# 선물 API

> Base URL: `/gifts`
> 

수신자와 상품이 확정된 이후의 사전 검증, 선물 완료, 보낸·받은 선물 이력 조회를 담당한다. 실제 결제·배송은 현재 범위에 포함하지 않는다.

---

# 1. 적용 범위

| 항목 | 내용 |
| --- | --- |
| 관련 화면 | A-04 마이페이지, C-01 상품 상세, D-01 선물 완료, H-01~H-04 선물 이력 |
| API 버전 | 3.0.0 |
| 인증 | 필수 |
| 주요 사용자 | 로그인한 일반 사용자 |
| 데이터 범위 | 사용자가 보내거나 받은 완료 상태의 선물 이력 |
| 적용할 배포 단계 | v1, v2, v3 |

### 사용자 시나리오

1. 마이페이지에서 보낸 선물 또는 받은 선물 목록에서 완료 이력을 최신순으로 조회한다.
2. 목록의 `giftId`로 본인이 보내거나 받은 선물 상세를 조회한다.
3. 상품과 수신자를 선택한 뒤 사전 검증으로 가격, 재고, 친구 관계와 비선호 카테고리를 확인한다.
4. 경고를 확인한 사용자가 선물 완료를 요청한다.
5. 서버는 조건을 다시 검증하고 선물 이력, 재고·판매량 및 알림을 하나의 작업으로 반영한다.
6. 클라이언트는 생성 응답으로 선물 완료 화면을 구성한다.

### 도메인 정책

- 모든 API는 액세스 토큰 인증이 필요하다.
- 사용자는 자신이 발신자 또는 수신자인 선물 이력만 조회할 수 있다.
- 상세 대상이 없거나 다른 사용자의 이력이면 존재 여부를 숨기기 위해 모두 `404 Not Found`를 반환한다.
- 목록에는 선물 처리가 완료되었고 삭제되지 않은 선물만 포함한다.
- 비선호 카테고리는 경고 조건이며 선물 차단 조건이 아니다.
- 최종 생성 시 가격, 재고, 친구 관계를 다시 검증한다.
- 동일 선물 시도의 재요청은 멱등하게 처리한다.
- 현재 범위에는 결제, 배송, 취소, 환불이 없다.

---

# 2. 엔드포인트 목록

| Method | URL | 인증 | 설명 |
| --- | --- | --- | --- |
| `POST` | `/gifts/preflight` | 필수 | 선물 사전 검증 |
| `POST` | `/gifts` | 필수 | 선물 완료 |
| `GET` | `/gifts/sent` | 필수 | 내가 보낸 1:1 선물 목록 조회 |
| `GET` | `/gifts/sent/{giftId}` | 필수 | 내가 보낸 1:1 선물 상세 조회 |
| `GET` | `/gifts/received` | 필수 | 내가 받은 1:1 선물 목록 조회 |
| `GET` | `/gifts/received/{giftId}` | 필수 | 내가 받은 1:1 선물 상세 조회 |

---

# 3. 선물 사전 검증

## 3.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 선물 생성 전 친구 관계, 상품, 가격, 재고와 비선호 카테고리 확인 |
| Method | `POST` |
| URL | `/gifts/preflight` |
| 인증 | 필수 |
| 권한 | 로그인 발신자 |
| 멱등성 | 보장 |

```
POST /gifts/preflight
```

---

## 3.2 설계 근거

### 서비스 기능과 사용 시나리오

선물하기 진행 시 호출하고 비선호 경고와 최종 확인 화면을 구성한다.

### HTTP Method 선택 이유

복합 입력으로 계산·검증 작업을 요청하므로 `POST`를 사용한다. 이 호출은 선물 리소스를 생성하지 않는다.

### URL 설계 이유

`/gifts/preflight`는 실제 생성 전에 수행하는 검증 동작을 나타낸다.

### 인증과 권한

인증 사용자를 발신자로 사용하며 수신자가 친구인지 검증한다.

### 서버 처리

1. 인증과 Body를 검증한다.
2. 상품·수신자·친구 관계를 확인한다.
3. 가격·재고와 비선호 카테고리를 확인한다.
4. 계산 결과와 선택적 경고를 반환한다.

### 트랜잭션 및 동시성

데이터를 변경하지 않는다. 사전 검증은 재고를 예약하지 않으므로 생성 API에서 다시 검증한다.

---

## 3.3 요청

### Path parameter

Path parameter는 없다.

### Query parameter

Query parameter는 없다.

### Request Body

```json
{
  "productId": 101,
  "recipientUserId": 27,
  "quantity": 2
}
```

| 필드 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `productId` | Number | O | 양의 정수 | 상품 ID |
| `recipientUserId` | Number | O | 양의 정수, 본인 제외 | 수신자 ID |
| `quantity` | Number | O | 1 이상의 정수 | 선물 수량 |

### 요청 데이터 설계 근거

발신자 ID와 검증 시각은 서버가 결정한다.

---

## 3.4 응답

### 성공 상태

`200 OK`

#### 비선호 경고 없음

```json
{
  "message": "선물 조건을 확인했습니다.",
  "data": {
    "recipient": { "userId": 27, "name": "김민지" },
    "product": {
      "productId": 101,
      "unitPrice": 32000,
      "quantity": 2,
      "totalPrice": 64000,
      "maxOrderQuantity": 5
    },
    "preferenceWarning": null
  }
}
```

#### 비선호 경고 있음

```json
{
  "message": "수신자의 비선호 카테고리를 확인했습니다.",
  "data": {
    "recipient": { "userId": 27, "name": "김민지" },
    "product": {
      "productId": 101,
      "unitPrice": 32000,
      "quantity": 2,
      "totalPrice": 64000,
      "maxOrderQuantity": 5
    },
    "preferenceWarning": {
      "categoryId": 3,
      "categoryName": "뷰티"
    }
  }
}
```

`maxOrderQuantity`는 현재 재고와 서버 구매 정책으로 계산한다. 

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `recipient.userId` | Number | N | 수신자 ID | 최종 요청 |
| `recipient.name` | String | N | 수신자 이름 | 확인 화면 |
| `product.unitPrice` | Number | N | 현재 단가 | 가격 확인 |
| `product.totalPrice` | Number | N | 단가 × 수량 | 총액 표시 |
| `product.maxOrderQuantity` | Number | N | 현재 최대 가능 수량 | 수량 제한 |
| `preferenceWarning` | Object 또는 null | Y | 일치한 비선호 카테고리 | 경고 모달 |

### 응답 데이터 설계 근거

최종 확인과 비선호 경고에 필요한 데이터만 반환한다. 비선호가 없으면 `preferenceWarning`은 `null`이다.

---

## 3.5 페이징·정렬·필터링

### 페이징

적용하지 않는다.

### 정렬

적용하지 않는다.

### 필터링

현재 상품과 일치하는 비선호 카테고리만 확인한다.

---

## 3.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `200` | 없음 | `선물 조건을 확인했습니다.` | 검증 성공. 비선호 경고 포함 |
| `400` | `INVALID_REQUEST` | `입력값을 확인해 주세요.` | Body 형식·필수값 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `PRODUCT_NOT_FOUND` | `상품을 찾을 수 없습니다.` | 상품 없음·삭제 |
| `404` | `RECIPIENT_NOT_FOUND` | `수신자를 찾을 수 없습니다.` | 수신자 없음·삭제 |
| `422` | `RECIPIENT_NOT_FRIEND` | `친구에게만 선물할 수 있습니다.` | 친구 관계가 아님 |
| `422` | `INSUFFICIENT_STOCK` | `상품 재고가 부족합니다.` | 요청 수량보다 재고 부족 |
| `500` | `INTERNAL_SERVER_ERROR` | `선물 조건을 확인하지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |

Body 검증 오류만 `details`에 카멜 케이스 필드명과 대문자 사유 코드를 포함한다. 모든 실패 응답에 `traceId`를 포함한다.

### 400 Bad Request

```json
{"message":"입력값을 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q","details":[{"field":"quantity","reason":"OUT_OF_RANGE"}]}}
```

### 401 Unauthorized

```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found

```json
{"message":"상품을 찾을 수 없습니다.","error":{"code":"PRODUCT_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error

```json
{"message":"선물 조건을 확인하지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거

`400`은 Body 오류, `401`은 인증 실패, `404`는 대상 없음, `422`는 비즈니스 규칙 위반, `500`은 서버 오류에 사용한다.

---

# 4. 선물 완료

## 4.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 조건을 재검증하고 선물 이력·재고·판매량·알림을 반영 |
| Method | `POST` |
| URL | `/gifts` |
| 인증 | 필수 |
| 권한 | 로그인 발신자 |
| 멱등성 | `Idempotency-Key`로 보장 |

```
POST /gifts
```

---

## 4.2 설계 근거

### 서비스 기능과 사용 시나리오

최종 확인 후 호출하며 성공 응답으로 선물 완료 화면을 구성한다.

### HTTP Method 선택 이유

새로운 선물 리소스를 생성하므로 `POST`를 사용한다.

### URL 설계 이유

`/gifts`는 선물 컬렉션을 나타내며 `POST`로 새 선물을 생성한다.

### 인증과 권한

인증 사용자를 발신자로 사용하고 수신자와의 친구 관계를 다시 검증한다.

### 서버 처리

1. 인증, 멱등 키와 Body를 검증한다.
2. 동일 키 요청 상태를 확인한다.
3. 상품·수신자·친구 관계·가격·재고를 다시 검증한다.
4. 재고 차감과 판매량 증가를 반영한다.
5. 상품명·단가 스냅샷을 포함한 선물 이력을 생성한다.
6. 받은 선물 알림을 생성한다.
7. 완료 결과를 저장하고 반환한다.

### 트랜잭션 및 동시성

- 선물 이력, 재고, 판매량, 알림, 멱등 성공 상태를 하나의 트랜잭션으로 처리한다.
- 하나라도 실패하면 전체 롤백한다. 동일 키·동일 요청은 최초 결과를 반환한다.

---

## 4.3 요청

### Path parameter

Path parameter는 없다.

### Query parameter

Query parameter는 없다.

### Request Body

```
Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
```

```json
{
  "productId": 101,
  "recipientUserId": 27,
  "quantity": 2,
  "expectedUnitPrice": 32000
}
```

| 항목 | 타입 | 필수 | 규칙 | 설명 |
| --- | --- | --- | --- | --- |
| `Idempotency-Key` Header | String | O | 선물 시도별 고유 값, 재시도 시 동일 값 | 중복 방지 |
| `productId` | Number | O | 양의 정수 | 상품 ID |
| `recipientUserId` | Number | O | 친구 사용자 ID | 수신자 |
| `quantity` | Number | O | 1 이상의 정수 | 수량 |
| `expectedUnitPrice` | Number | O | 0 이상의 정수 | 사용자가 확인한 단가 |

수신자 비선호는 차단 조건이 아니므로 별도 강제 플래그를 받지 않는다.

### 요청 데이터 설계 근거

- 상품, 수신자, 수량과 확인 단가는 생성 조건 재검증에 필요하다.
- 발신자와 완료 시각은 서버에서 결정한다.
- 멱등 키는 Header로 받아 재시도 요청을 식별한다.

---

## 4.4 응답

### 성공 상태

`201 Created`

```json
{
  "message": "선물을 보냈습니다.",
  "data": {
    "gift": {
      "giftId": 501,
      "sentAt": "2026-08-27T14:30:15",
      "recipientName": "김민지",
      "product": {
        "productName": "이니스프리 그린티 수분 크림",
        "quantity": 2,
        "unitPrice": 32000,
        "totalPrice": 64000,
        "imageUrl": "<https://example.com/gifts/501/product.webp>"
      }
    }
  }
}
```

- `productName`, `unitPrice`는 생성 시 저장한 스냅샷이다.
- `totalPrice`는 단가 스냅샷 × 수량이다.
- `recipientName`과 `imageUrl`은 응답 시점의 연관 데이터이며 `imageUrl`만 nullable이다.
- `Location` 헤더는 사용하지 않는다.

### 응답 필드

| 필드 | 타입 | Nullable | 설명 | 사용 위치 |
| --- | --- | --- | --- | --- |
| `gift.giftId` | Number | N | 생성된 이력 ID | 복원·상세 조회 |
| `gift.sentAt` | String | N | 완료 시각 | 완료 화면 |
| `gift.recipientName` | String | N | 현재 수신자 이름 | 완료 화면 |
| `gift.product.productName` | String | N | 완료 상품명 스냅샷 | 완료 화면 |
| `gift.product.quantity` | Number | N | 선물 수량 | 완료 화면 |
| `gift.product.unitPrice` | Number | N | 완료 단가 스냅샷 | 완료 화면 |
| `gift.product.totalPrice` | Number | N | 단가 × 수량 | 완료 화면 |
| `gift.product.imageUrl` | String 또는 null | Y | 현재 대표 이미지 | 완료 화면 |

### 응답 데이터 설계 근거

- 완료 화면과 후속 상세 조회에 필요한 데이터만 반환한다.
- 내부 상태·삭제 시각·멱등 저장 정보는 제외한다.

---

## 4.5 페이징·정렬·필터링

### 페이징

생성 API이므로 적용하지 않는다.

### 정렬

적용하지 않는다.

### 필터링

적용하지 않는다.

---

## 4.6 HTTP 상태 코드

| Status | Error Code | Message | 발생 조건 |
| --- | --- | --- | --- |
| `201` | 없음 | `선물을 보냈습니다.` | 생성 성공 또는 같은 키·같은 요청 재시도 |
| `400` | `INVALID_REQUEST` | `입력값을 확인해 주세요.` | Body·멱등 키 형식 오류 |
| `401` | `UNAUTHORIZED` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `PRODUCT_NOT_FOUND` | `상품을 찾을 수 없습니다.` | 상품 없음·삭제 |
| `404` | `RECIPIENT_NOT_FOUND` | `수신자를 찾을 수 없습니다.` | 수신자 없음·삭제 |
| `409` | `GIFT_CONDITIONS_CHANGED` | `상품 가격이 변경되었습니다. 다시 확인해 주세요.` | 확인 단가와 현재 단가 불일치 |
| `409` | `IDEMPOTENCY_KEY_CONFLICT` | `동일한 요청 키를 다른 요청에 사용할 수 없습니다.` | 같은 키·다른 요청 |
| `422` | `RECIPIENT_NOT_FRIEND` | `친구에게만 선물할 수 있습니다.` | 친구 관계가 아님 |
| `422` | `INSUFFICIENT_STOCK` | `상품 재고가 부족합니다.` | 재고 부족 |
| `500` | `INTERNAL_SERVER_ERROR` | `선물을 보내지 못했습니다. 다시 시도해 주세요.` | 서버 오류 |

모든 실패 응답에 `traceId`를 포함한다. Body 검증 오류에서만 `details`를 사용할 수 있다.

### 400 Bad Request

```json
{"message":"입력값을 확인해 주세요.","error":{"code":"INVALID_REQUEST","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 401 Unauthorized

```json
{"message":"로그인이 필요합니다.","error":{"code":"UNAUTHORIZED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 404 Not Found

```json
{"message":"상품을 찾을 수 없습니다.","error":{"code":"PRODUCT_NOT_FOUND","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 409 Conflict

```json
{"message":"상품 가격이 변경되었습니다. 다시 확인해 주세요.","error":{"code":"GIFT_CONDITIONS_CHANGED","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 500 Internal Server Error

```json
{"message":"선물을 보내지 못했습니다. 다시 시도해 주세요.","error":{"code":"INTERNAL_SERVER_ERROR","traceId":"01JXYZ8D7G5K2M4N6P8Q"}}
```

### 오류 상태 설계 근거

- `400`은 입력 오류
- `401`은 인증 실패
- `404`는 대상 없음
- `409`는 상태·멱등 충돌
- `422`는 비즈니스 규칙 위반
- `500`은 서버 오류에 사용

---

# 5. 보낸 선물 목록 조회

## 5.1 API 요약

JWT로 식별된 사용자가 발신자인 1:1 선물 이력을 최신순으로 조회한다.

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자의 발송 완료 처리된 1:1 선물 목록 조회 |
| Method | `GET` |
| URL | `/gifts/sent` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /gifts/sent?cursor={cursor}
```

---

## 5.2 설계 근거

### 서비스 기능과 사용 시나리오

- 마이페이지의 보낸 선물 카드를 선택
- 보낸 선물 목록 무한 스크롤
- 선물 카드에 보낸 날짜, 수신자, 상품, 수량 및 총 금액 표시
- 카드를 선택하여 보낸 선물 상세 화면으로 이동

### HTTP Method 선택 이유

서버 상태를 변경하지 않는 조회이므로 `GET`을 사용한다.

### URL 설계 이유

- `/gifts/sent`는 인증 사용자가 발신자인 선물 컬렉션을 나타낸다.
- 로그인 사용자는 JWT에서 식별하므로 URL이나 Query Parameter로 `userId`를 받지 않는다.

### 인증과 권한

인증 사용자가 발신자인 완료·미삭제 선물만 조회한다.

### 서버 처리

1. JWT Access Token과 Query parameter를 검증한다.
2. 인증 사용자가 발신자인 완료·미삭제 1:1 선물 이력을 조회한다.
3. 선물 완료 일시 내림차순으로 정렬하고, 완료 일시가 같으면 선물 ID 내림차순을 적용해 다음 커서를 계산한다.
4. 화면 표시 데이터와 페이지 정보를 반환한다.

### 트랜잭션 및 동시성

- 단순 조회이므로 변경 트랜잭션은 없다.
- 복합 커서를 사용해 조회 도중 데이터 추가에 따른 중복과 누락 가능성을 줄인다.

---

## 5.3 요청

### Path parameter

Path parameter는 없다.

### 요청 예시

```sql
GET /gifts/sent?cursor={cursor}
Authorization: Bearer {accessToken}
```

### Query parameter

| 필드 | 타입 | 필수 | 규칙 |
| --- | --- | --- | --- |
| `cursor` | String | 선택 | 서버가 직전 응답에서 발급한 불투명 커서 |
- 클라이언트는 커서의 내부 값을 생성하거나 수정하지 않는다.
- 정렬 순서는 선물 완료 일시 내림차순, 선물 ID 내림차순으로 고정한다.
- 오프셋 대신 커서 방식을 사용하여 무한 스크롤 중 데이터 추가로 인한 중복·누락 가능성을 줄인다.
- 조회 기간은 TBD-01에서 확정한다. 완료된 선물 중 삭제되지 않은 선물만 조회한다.

### Request Body

Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

사용자 ID와 정렬 조건은 서버가 결정하고 클라이언트는 페이지 이동에 필요한 `cursor`만 전달한다.

---

## 5.4 응답

### 성공 상태

### `200 OK`

```json
{
  "message": "보낸 선물 목록을 조회했습니다.",
  "data": {
    "items": [
      {
        "giftId": 301,
        "sentAt": "2026-08-29T14:20:00+09:00",
        "recipient": {
          "userId": 27,
          "name": "김민정"
        },
        "product": {
          "productId": 51,
          "name": "오 드 퍼퓸 50ml",
          "brand": "Example Brand",
          "thumbnailUrl": "<https://cdn.example.com/products/51/main.jpg>"
        },
        "quantity": 2,
        "unitPrice": 35000,
        "totalPrice": 70000
      }
    ],
    "pagination": {
      "nextCursor": "eyJjb21wbGV0ZWRfYXQiOiIyMDI2LTA4LTI5VDE0OjIwOjAwKzA5OjAwIiwiaWQiOjMwMX0",
      "hasNext": true
    }
  }
}
```

### 응답 필드

| 필드 | 타입 | Null | 설명 | 화면 사용 |
| --- | --- | --- | --- | --- |
| `data.items` | Array | N | 보낸 선물 목록 | 선물 카드 목록 |
| `giftId` | Number | N | 선물 ID | 상세 API 경로 변수 |
| `sentAt` | String | N | 선물 완료 일시, ISO 8601 | 보낸 날짜 |
| `recipient` | Object | N | 1:1 선물 수신자 | 받는 사람 |
| `recipient.userId` | Number | N | 수신자 ID | 화면에는 표시하지 않음 |
| `recipient.name` | String | N | 수신자 이름 | 받는 사람 |
| `product` | Object | N | 상품 표시 정보 | 상품 카드 |
| `product.productId` | Number | N | 상품 ID | 화면에는 표시하지 않음 |
| `product.name` | String | N | 선물 이력의 상품명 | 상품명 |
| `product.brand` | String | Y | 브랜드명 | 브랜드명 |
| `product.thumbnailUrl` | String | Y | 대표 이미지 URL | 상품 이미지 |
| `quantity` | Number | N | 선물 수량 | 수량 |
| `unitPrice` | Number | N | 선물 완료 당시 상품 단가 | 가격 계산 표시 |
| `totalPrice` | Number | N | `unitPrice × quantity` | 총 금액 |
| `data.pagination.nextCursor` | String | Y | 다음 요청용 커서. 마지막이면 `null` | 무한 스크롤 |
| `data.pagination.hasNext` | Boolean | N | 다음 페이지 존재 여부 | 무한 스크롤 종료 판단 |

### 빈 목록 `200 OK`

```json
{
  "message": "보낸 선물 내역이 없습니다.",
  "data": {
    "items": [],
    "pagination": {
      "nextCursor": null,
      "hasNext": false
    }
  }
}
```

### 응답 데이터 설계 근거

목록 카드 구성과 상세 이동에 필요한 식별자·수신자·상품·가격·페이지 정보만 반환한다.

---

## 5.5 페이징·정렬·필터링

### 페이징

서버가 발급한 불투명 Cursor를 사용한다. 첫 요청에서는 `cursor`를 생략하고 이후 응답의 `nextCursor`를 전달한다.

### 정렬

선물 완료 일시 내림차순, 선물 ID 내림차순으로 고정한다.

### 필터링

인증 사용자가 발신자인 완료·미삭제 1:1 선물만 포함한다.

---

## 5.6 HTTP 상태 코드

| Status | Error Code | 의미 |
| --- | --- | --- |
| `200` | 없음 | 빈 목록을 포함한 조회 성공 |
| 400 | INVALID_REQUEST | ~~커서 또는 페이지 크기 검증 실패~~ 커서 검증 실패 |
| `401` | `UNAUTHORIZED` | 인증 실패 |
| `500` | `INTERNAL_SERVER_ERROR` | 서버 내부 오류 |

### `400 Bad Request`

```json
{
  "message": "페이지 요청값을 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "cursor",
        "reason": "INVALID_CURSOR"
      }
    ]
  }
}
```

발생 상황:

- 커서 형식 또는 서명 검증 실패
- size는 요청받지 않으며 조회 크기는 서버에서 20건으로 고정한다.
- 허용되지 않은 Query Parameter 사용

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
  "message": "보낸 선물 목록 조회 중 일시적인 오류가 발생했습니다.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `400`: 요청 형식 또는 조회 조건이 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `404`: 접근 가능한 상세 선물을 찾지 못한 경우에만 사용한다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.

---

# 6. 보낸 선물 상세 조회

## 6.1 API 요약

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자가 보낸 특정 1:1 선물 상세 조회 |
| Method | `GET` |
| URL | `/gifts/sent/{giftId}` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /gifts/sent/{giftId}
```

---

JWT로 식별된 사용자가 발신자인 특정 1:1 선물의 상세 정보를 조회한다.

---

## 6.2 설계 근거

### 서비스 기능과 사용 시나리오

보낸 선물 목록에서 카드를 선택하거나 완료 화면을 복원할 때 호출한다.

### HTTP Method 선택 이유

서버 상태를 변경하지 않는 단건 조회이므로 `GET`을 사용한다.

### URL 설계 이유

발신자 관점의 `/gifts/sent` 컬렉션 아래에서 `giftId`로 특정 선물을 식별한다.

### 인증과 권한

- 인증 사용자가 해당 선물의 발신자여야 한다.
- 선물 이력이 없거나 로그인 사용자가 발신자가 아니면 동일하게 `404 GIFT_NOT_FOUND`를 반환한다.

### 서버 처리

1. JWT Access Token과 `giftId`를 검증한다.
2. 로그인 사용자의 소유권과 완료·미삭제 조건을 함께 적용한다.
3. 사용자 및 상품 표시 정보를 조합하여 반환한다.

### 트랜잭션 및 동시성

단순 조회이므로 변경 트랜잭션은 없다.

---

## 6.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 |
| --- | --- | --- | --- |
| `giftId` | Number | 필수 | 1 이상의 정수 |

### Query parameter

Query parameter는 없다.

### 요청 예시

```
GET /gifts/sent/301
Authorization: Bearer {accessToken}
```

### Request Body

Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

선물은 `giftId`로 식별하고 현재 사용자는 JWT에서 확인한다.

---

## 6.4 응답

### 성공 상태

### `200 OK`

```json
{
  "message": "보낸 선물 상세 정보를 조회했습니다.",
  "data": {
    "giftId": 301,
    "sentAt": "2026-08-29T14:20:00+09:00",
    "recipient": {
      "userId": 27,
      "name": "김민정"
    },
    "product": {
      "productId": 51,
      "name": "오 드 퍼퓸 50ml",
      "brand": "Example Brand",
      "imageUrl": "<https://cdn.example.com/products/51/main.jpg>"
    },
    "quantity": 2,
    "unitPrice": 35000,
    "totalPrice": 70000
  }
}
```

### 응답 필드

| 필드 | 타입 | Null | 설명 |
| --- | --- | --- | --- |
| `data.giftId` | Number | N | 선물 ID |
| `data.sentAt` | String | N | 선물 완료 일시, ISO 8601 |
| `data.recipient` | Object | N | 1:1 선물 수신자 |
| `data.recipient.userId` | Number | N | 수신자 ID |
| `data.recipient.name` | String | N | 수신자 이름 |
| `data.product` | Object | N | 상품 표시 정보 |
| `data.product.productId` | Number | N | 상품 ID |
| `data.product.name` | String | N | 선물 완료 당시 상품명 |
| `data.product.brand` | String | Y | 브랜드명 |
| `data.product.imageUrl` | String | Y | 상품 대표 이미지 URL |
| `data.quantity` | Number | N | 선물 수량 |
| `data.unitPrice` | Number | N | 선물 완료 당시 단가 |
| `data.totalPrice` | Number | N | 단가와 수량을 곱한 총 금액 |

### 응답 데이터 설계 근거

선물 완료 시점의 상품·가격 정보와 현재 수신자 표시 정보를 상세 화면 단위로 반환한다.

---

## 6.5 페이징·정렬·필터링

### 페이징

단건 조회이므로 적용하지 않는다.

### 정렬

단건 조회이므로 적용하지 않는다.

### 필터링

로그인 사용자가 발신자이고 완료·미삭제 상태인 선물만 조회한다.

---

## 6.6 HTTP 상태 코드

| Status | Error Code | 의미 |
| --- | --- | --- |
| `200` | 없음 | 상세 조회 성공 |
| `400` | ~~INVALID_GIFT_ID~~ INVALID_REQUEST | 경로 변수 검증 실패 |
| `401` | `UNAUTHORIZED` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | 접근 가능한 선물을 찾지 못함 |
| `500` | `INTERNAL_SERVER_ERROR` | 서버 내부 오류 |

### `400 Bad Request`

```json
{
  "message": "선물 ID를 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "giftId",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

### `404 Not Found`

```json
{
  "message": "보낸 선물 내역을 찾을 수 없습니다.",
  "error": {
    "code": "GIFT_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- 해당 선물 이력이 존재하지 않음
- 삭제된 선물 이력
- 로그인 사용자가 해당 선물의 발신자가 아님
- 확정된 조회 정책에 포함되지 않는 상태의 선물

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
  "message": "보낸 선물 상세 조회 중 일시적인 오류가 발생했습니다.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `400`: 요청 형식 또는 조회 조건이 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `404`: 접근 가능한 상세 선물을 찾지 못한 경우에만 사용한다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.

---

# 7. 받은 선물 목록 조회

## 7.1 API 요약

JWT로 식별된 사용자가 수신자인 1:1 선물 이력을 최신순으로 조회한다.

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자의 수신 완료 처리된받 1:1 선물 목록 조회 |
| Method | `GET` |
| URL | `/gifts/received` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /gifts/received
```

---

## 7.2 설계 근거

### 서비스 기능과 사용 시나리오

- 마이페이지의 받은 선물 카드를 선택
- 받은 선물 목록 무한 스크롤
- 선물 카드에 받은 날짜, 발신자, 상품, 수량 및 금액 표시
- 카드를 선택하여 받은 선물 상세 화면으로 이동

### HTTP Method 선택 이유

서버 상태를 변경하지 않는 조회이므로 `GET`을 사용한다.

### URL 설계 이유

`/gifts/received`는 인증 사용자가 수신자인 선물 컬렉션을 나타낸다. 사용자 ID는 JWT에서 확인한다.

### 인증과 권한

인증 사용자가 수신자인 완료·미삭제 선물만 조회한다.

### 서버 처리

1. JWT Access Token과 Query parameter를 검증한다.
2. 인증 사용자가 수신자인 완료·미삭제 1:1 선물 이력을 조회한다.
3. 선물 완료 일시 내림차순으로 정렬하고, 완료 일시가 같으면 선물 ID 내림차순을 적용해 다음 커서를 계산한다.
4. 화면 표시 데이터와 페이지 정보를 반환한다.

### 트랜잭션 및 동시성

단순 조회이므로 변경 트랜잭션은 없다. 복합 커서를 사용해 조회 도중 데이터 추가에 따른 중복과 누락 가능성을 줄인다.

---

## 7.3 요청

### Path parameter

Path parameter는 없다.

### 요청 예시

```
GET /gifts/received?cursor={cursor}
Authorization: Bearer {accessToken}
```

### Query parameter

| 필드 | 타입 | 필수 | 규칙 |
| --- | --- | --- | --- |
| `cursor` | String | 선택 | 서버가 직전 응답에서 발급한 불투명 커서 |
- 정렬 순서는 선물 완료 일시 내림차순, 선물 ID 내림차순으로 고정한다.
- 조회 기간은 TBD-01에서 확정한다. 완료된 선물 중 삭제되지 않은 선물만 조회한다.

### Request Body

Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

사용자 ID와 정렬 조건, 조회 사이즈(기본 값)는 서버가 결정하고 클라이언트는 페이지 이동에 필요한 `cursor`만 전달한다.

---

## 7.4 응답

### 성공 상태

### `200 OK`

```json
{
  "message": "받은 선물 목록을 조회했습니다.",
  "data": {
    "items": [
      {
        "giftId": 410,
        "receivedAt": "2026-08-31T09:10:00+09:00",
        "sender": {
          "userId": 19,
          "name": "이철수"
        },
        "product": {
          "productId": 72,
          "name": "핸드크림 세트",
          "brand": "Example Brand",
          "thumbnailUrl": "<https://cdn.example.com/products/72/main.jpg>"
        },
        "quantity": 1,
        "unitPrice": 24000,
        "totalPrice": 24000
      }
    ],
    "pagination": {
      "nextCursor": "eyJjb21wbGV0ZWRfYXQiOiIyMDI2LTA4LTMxVDA5OjEwOjAwKzA5OjAwIiwiaWQiOjQxMH0",
      "hasNext": true
    }
  }
}
```

### 응답 필드

| 필드 | 타입 | Null | 설명 | 화면 사용 |
| --- | --- | --- | --- | --- |
| `data.items` | Array | N | 받은 선물 목록 | 선물 카드 목록 |
| `giftId` | Number | N | 선물 ID | 상세 API 경로 변수 |
| `receivedAt` | String | N | 선물 완료 일시, ISO 8601 | 받은 날짜 |
| `sender` | Object | N | 1:1 선물 발신자 | 보낸 사람 |
| `sender.userId` | Number | N | 발신자 ID | 화면에는 표시하지 않음 |
| `sender.name` | String | N | 발신자 이름 | 보낸 사람 |
| `product` | Object | N | 상품 표시 정보 | 상품 카드 |
| `product.productId` | Number | N | 상품 ID | 화면에는 표시하지 않음 |
| `product.name` | String | N | 선물 이력의 상품명 | 상품명 |
| `product.brand` | String | Y | 브랜드명 | 브랜드명 |
| `product.thumbnailUrl` | String | Y | 대표 이미지 URL | 상품 이미지 |
| `quantity` | Number | N | 받은 수량 | 수량 |
| `unitPrice` | Number | N | 선물 완료 당시 상품 단가 | 가격 표시 |
| `totalPrice` | Number | N | `unitPrice × quantity` | 총 금액 |
| `data.pagination.nextCursor` | String | Y | 다음 요청용 커서. 마지막이면 `null` | 무한 스크롤 |
| `data.pagination.hasNext` | Boolean | N | 다음 페이지 존재 여부 | 무한 스크롤 종료 판단 |

### 빈 목록 `200 OK`

```json
{
  "message": "받은 선물 내역이 없습니다.",
  "data": {
    "items": [],
    "pagination": {
      "nextCursor": null,
      "hasNext": false
    }
  }
}
```

### 응답 데이터 설계 근거

목록 카드 구성과 상세 이동에 필요한 식별자·발신자·상품·날짜·페이지 정보만 반환한다.

---

## 7.5 페이징·정렬·필터링

### 페이징

서버가 발급한 불투명 Cursor를 사용한다. 첫 요청에서는 `cursor`를 생략하고 이후 응답의 `nextCursor`를 전달한다.

### 정렬

선물 완료 일시 내림차순, 선물 ID 내림차순으로 고정한다.

### 필터링

인증 사용자가 수신자인 완료·미삭제 1:1 선물만 포함한다.

---

## 7.6 HTTP 상태 코드

| Status | Error Code | 의미 |
| --- | --- | --- |
| `200` | 없음 | 빈 목록을 포함한 조회 성공 |
| `400` | `INVALID_REQUEST` | ~~커서 또는 페이지 크기 검증 실패~~ 커서 검증 실패 |
| `401` | `UNAUTHORIZED` | 인증 실패 |
| `500` | `INTERNAL_SERVER_ERROR` | 서버 내부 오류 |

### `400 Bad Request`

~~보낸 선물 목록 조회와 같은 커서·페이지 크기 검증 규칙을 적용한다.~~ 커서만 검증하며, 조회 크기는 서버에서 20건으로 고정한다. 마지막 페이지는 nextCursor: null, hasNext: false를 반환한다.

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
  "message": "받은 선물 목록 조회 중 일시적인 오류가 발생했습니다.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `400`: 요청 형식 또는 조회 조건이 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `404`: 접근 가능한 상세 선물을 찾지 못한 경우에만 사용한다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.

---

# 8. 받은 선물 상세 조회

## 8.1 API 요약

JWT로 식별된 사용자가 수신자인 특정 1:1 선물의 상세 정보를 조회한다.

| 항목 | 내용 |
| --- | --- |
| 기능 | 로그인 사용자가 받은 특정 1:1 선물 상세 조회 |
| Method | `GET` |
| URL | `/gifts/received/{giftId}` |
| 인증 | 필수 |
| 권한 | 로그인 사용자 본인 |
| 멱등성 | 보장 |

```
GET /gifts/received/{giftId}
```

---

## 8.2 설계 근거

### 서비스 기능과 사용 시나리오

받은 선물 목록에서 카드를 선택하거나 리뷰 화면으로 진입할 때 호출한다.

### HTTP Method 선택 이유

서버 상태를 변경하지 않는 단건 조회이므로 `GET`을 사용한다.

### URL 설계 이유

수신자 관점의 `/gifts/received` 컬렉션 아래에서 `giftId`로 특정 선물을 식별한다.

### 인증과 권한

- 인증 사용자가 해당 선물의 수신자여야 한다.
- 선물 이력이 없거나 로그인 사용자가 수신자가 아니면 동일하게 `404 GIFT_NOT_FOUND`를 반환한다.

### 서버 처리

1. JWT Access Token과 `giftId`를 검증한다.
2. 로그인 사용자의 소유권과 완료·미삭제 조건을 함께 적용한다.
3. 사용자 및 상품 표시 정보를 조합하여 반환한다.

### 트랜잭션 및 동시성

단순 조회이므로 변경 트랜잭션은 없다.

---

## 8.3 요청

### Path parameter

| 필드 | 타입 | 필수 | 규칙 |
| --- | --- | --- | --- |
| `giftId` | Number | 필수 | 1 이상의 정수 |

### Query parameter

Query parameter는 없다.

### 요청 예시

```
GET /gifts/received/410
Authorization: Bearer {accessToken}
```

### Request Body

Request Body는 사용하지 않는다.

### 요청 데이터 설계 근거

선물은 `giftId`로 식별하고 현재 사용자는 JWT에서 확인한다.

---

## 8.4 응답

### 성공 상태

### `200 OK`

```json
{
  "message": "받은 선물 상세 정보를 조회했습니다.",
  "data": {
    "giftId": 410,
    "receivedAt": "2026-08-31T09:10:00+09:00",
    "sender": {
      "userId": 19,
      "name": "이철수"
    },
    "product": {
      "productId": 72,
      "name": "핸드크림 세트",
      "brand": "Example Brand",
      "imageUrl": "<https://cdn.example.com/products/72/main.jpg>"
    },
    "quantity": 1,
    "unitPrice": 24000,
    "totalPrice": 24000
  }
}
```

### 응답 필드

| 필드 | 타입 | Null | 설명 |
| --- | --- | --- | --- |
| `data.giftId` | Number | N | 선물 ID |
| `data.receivedAt` | String | N | 선물 완료 일시, ISO 8601 |
| `data.sender` | Object | N | 1:1 선물 발신자 |
| `data.sender.userId` | Number | N | 발신자 ID |
| `data.sender.name` | String | N | 발신자 이름 |
| `data.product` | Object | N | 상품 표시 정보 |
| `data.product.productId` | Number | N | 상품 ID |
| `data.product.name` | String | N | 선물 완료 당시 상품명 |
| `data.product.brand` | String | Y | 브랜드명 |
| `data.product.imageUrl` | String | Y | 상품 대표 이미지 URL |
| `data.quantity` | Number | N | 받은 수량 |
| `data.unitPrice` | Number | N | 선물 완료 당시 단가 |
| `data.totalPrice` | Number | N | 단가와 수량을 곱한 총 금액 |

### 응답 데이터 설계 근거

선물 완료 시점의 상품·가격 정보와 현재 발신자 표시 정보를 상세 화면 단위로 반환한다.

---

## 8.5 페이징·정렬·필터링

### 페이징

단건 조회이므로 적용하지 않는다.

### 정렬

단건 조회이므로 적용하지 않는다.

### 필터링

로그인 사용자가 수신자이고 완료·미삭제 상태인 선물만 조회한다.

---

## 8.6 HTTP 상태 코드

| Status | Error Code | 의미 |
| --- | --- | --- |
| `200` | 없음 | 상세 조회 성공 |
| `400` | ~~INVALID_GIFT_ID~~ INVALID_REQUEST | 경로 변수 검증 실패 |
| `401` | `UNAUTHORIZED` | 인증 실패 |
| `404` | `GIFT_NOT_FOUND` | 접근 가능한 선물을 찾지 못함 |
| `500` | `INTERNAL_SERVER_ERROR` | 서버 내부 오류 |

### `400 Bad Request`

```json
{
  "message": "선물 ID를 확인해 주세요.",
  "error": {
    "code": "INVALID_REQUEST",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q",
    "details": [
      {
        "field": "giftId",
        "reason": "INVALID_FORMAT"
      }
    ]
  }
}
```

### `404 Not Found`

```json
{
  "message": "받은 선물 내역을 찾을 수 없습니다.",
  "error": {
    "code": "GIFT_NOT_FOUND",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

발생 상황:

- 해당 선물 이력이 존재하지 않음
- 삭제된 선물 이력
- 로그인 사용자가 해당 선물의 수신자가 아님
- 확정된 조회 정책에 포함되지 않는 상태의 선물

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
  "message": "받은 선물 상세 조회 중 일시적인 오류가 발생했습니다.",
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "traceId": "01JXYZ8D7G5K2M4N6P8Q"
  }
}
```

### 오류 상태 설계 근거

- `400`: 요청 형식 또는 조회 조건이 잘못된 경우다.
- `401`: 로그인 사용자를 확인할 수 없는 경우다.
- `404`: 접근 가능한 상세 선물을 찾지 못한 경우에만 사용한다.
- `500`: 클라이언트가 해결할 수 없는 서버 오류다.

---
