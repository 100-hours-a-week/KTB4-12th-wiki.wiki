# 카카오 API 가용성 조사

> 조사일: 2026-08-25  
> 대상: 선잘알 MVP

| 프로젝트에 필요한 기능 | 카카오 API 지원 여부 | 확인된 제약 |
| --- | --- | --- |
| 선물하기 상품 전체 조회 | 공개 API 확인 안 됨 | 소비자용 선물하기 상품 카탈로그를 조회하는 공개 API가 없음 |
| 상품 가격·재고·옵션 조회 | 공개 API 확인 안 됨 | 실시간 가격, 판매 상태, 재고와 옵션을 제공하는 공개 API가 없음 |
| 받은 선물·보낸 선물 이력 조회 | 공개 API 확인 안 됨 | 카카오 로그인으로 선물하기의 주문·수령 이력을 받을 수 없음 |
| 중복 선물 확인 | 직접 지원하지 않음 | 외부 선물 이력을 조회할 수 없어 전체 중복 여부를 확인할 수 없음 |
| 일반 사용자 간 선물 발송 | 공개 API 확인 안 됨 | 소비자가 친구에게 선물하기 상품을 보내는 공개 API가 없음 |
| 선물 주문·배송 상태 조회 | 공개 API 확인 안 됨 | 일반 사용자의 선물 주문, 배송과 수령 상태를 조회할 수 없음 |
| 선물하기 for Biz 발송 | 조건부 지원 | 사업자 그룹, 비즈캐시와 마스터 권한이 필요하며 API 연동 상품은 모바일 교환권으로 제한됨 |
| 카카오톡 친구 목록 조회 | 조건부 지원 | 비즈 앱 전환, 추가 기능 심사와 사용자 동의가 필요하며 같은 앱 사용자만 대상이 됨 |
| 카카오톡 메시지 발송 | 조건부 지원 | 발신자와 수신자 모두 같은 서비스에 연결되어야 하고 친구·메시지 권한 심사가 필요함 |
| 카카오톡 공유 | 지원 | 사용자가 카카오톡에서 직접 대상을 선택하며 SDK와 허용 도메인 설정이 필요함 |
| 카카오 로그인 | 지원 | 앱 등록, 리다이렉트 URI, 토큰 처리와 개인정보 동의 관리가 필요함 |
| 카카오페이 결제 | 사업자 심사 후 지원 | 비즈 앱, 가맹점 신청과 결제·취소·환불 처리가 필요함 |
| 톡캘린더 일정 등록 | 조건부 지원 | 정식 사용자 제공에는 추가 기능 권한 심사가 필요함 |
| 카카오맵·장소 검색 | 지원 | 장소·주소·좌표 검색용 API이며 상품 카탈로그와는 연결되지 않음 |

## 공식 문서

| 확인 대상 | 공식 문서 |
| --- | --- |
| 카카오 공개 API 목록 | [카카오디벨로퍼스 문서](https://developers.kakao.com/docs/ko) |
| 카카오 로그인 | [카카오 로그인 설정](https://developers.kakao.com/docs/ko/kakaologin/prerequisite) |
| 카카오톡 공유 | [카카오톡 공유](https://developers.kakao.com/docs/ko/kakaotalk-share/common) |
| 친구 목록·메시지 | [카카오톡 메시지](https://developers.kakao.com/docs/ko/kakaotalk-message/common) |
| 선물하기 for Biz | [Open API 안내](https://kakaobusiness.gitbook.io/main/tool/for-biz/tools/api) |
| 카카오페이 | [온라인 결제 API](https://developers.kakaopay.com/docs/payment/online/common) |
| 톡캘린더 | [톡캘린더 API](https://developers.kakao.com/docs/ko/talkcalendar/common) |
| 카카오맵 | [카카오맵 REST API](https://developers.kakao.com/docs/ko/kakaomap/rest-api) |
