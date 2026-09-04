선잘알 서비스의 REST API를 도메인별로 설계한 문서입니다.

## 제출용 API 명세서

- [Google Sheet API 명세서](https://docs.google.com/spreadsheets/d/1XOZnXAud8XNKR1QaoxsG7l7bxTVFgEqa4VTBkC3sKCs/edit?usp=sharing)

## 공통 문서

- [[공통 API 응답 규칙]]
- [[API 명세 작성 양식]]

## 도메인별 API 문서

| 도메인 | Base URL | 주요 기능 | 상세 문서 |
| --- | --- | --- | --- |
| 회원·인증 | `/auth` | 회원가입, 로그인, 비밀번호 변경 | [[회원·인증 API]] |
| 회원 | `/users` | 내 정보 조회, 회원 검색 | [[회원 API]] |
| 친구 | `/friends` | 친구 목록, 검색, 등록 | [[친구 API]] |
| 취향·비선호 | `/preferences` | 선물 취향과 비선호 카테고리 관리 | [[취향·비선호 API]] |
| 상품·카테고리 | `/products` | 상품 목록, 검색, 상세 조회 | [[상품·카테고리 API]] |
| 선물 | `/gifts` | 선물 검증, 생성, 내역 조회 | [[선물 API]] |
| 리뷰 | `/reviews` | 받은 선물 리뷰 관리 | [[리뷰 API]] |
| 알림 | `/notifications` | 알림 목록, 개수, 읽음 처리 | [[알림 API]] |

## 원본·참고 문서

- [공통 API 응답 규칙 원본](https://app.notion.com/p/API-3cf4c7f9a74980cc8d76cee02a4d4f1c?source=copy_link)
- [회원·인증 원본](https://app.notion.com/p/auth-3d04c7f9a7498087be9ccb01cf7e9887?source=copy_link)
- [친구 원본](https://app.notion.com/p/friends-3d04c7f9a74980c482d9d9101d694c03?source=copy_link)
- [상품·카테고리 원본](https://app.notion.com/p/products-3d04c7f9a74980618e55cd01988cac8e?source=copy_link)
- [취향·비선호 원본](https://app.notion.com/p/preferences-3cf4c7f9a74980beb032f843ed2a53f7?source=copy_link)
- [선물 원본](https://app.notion.com/p/gifts-3cf4c7f9a74980f6ad09d9af3549f9ee?source=copy_link)
- [리뷰 원본](https://app.notion.com/p/review-3d04c7f9a7498052a11bfd484b4cbd1d?source=copy_link)
- [알림 원본](https://app.notion.com/p/notifications-3cf4c7f9a7498048ae78c6033022e82d?source=copy_link)