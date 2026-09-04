# 설계 2단계: REST API 설계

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
| AI 추천 | `/recommendations` | 조건 기반 상품 추천 | [[AI 추천 API]] |

## 원본·참고 문서

초기 설계와 회의 기록은 아래 Notion 문서에서 확인할 수 있습니다.

- [공통 API 응답 규칙 원본]()
- [API 명세 양식 원본]()
- [회원·인증 원본]()
- [친구 원본]()
- [상품·카테고리 원본]()
- [회원 원본]()
- [취향·비선호 원본]()
- [선물 원본]()
- [리뷰 원본]()
- [알림 원본]()