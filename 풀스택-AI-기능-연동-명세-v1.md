# 풀스택 AI 채팅 연동

BE에서 `https://wjo-ai-chat-demo.hf.space/v1/chat/conversations`를 호출하며, 모든 요청에 `Authorization: Bearer <AI_SERVICE_TOKEN>`을 사용합니다.

대화 PUT에는 senderUserId·recipientUserId, 턴 PUT에는 message가 필수입니다. 턴 PUT의 202는 접수 상태이며, 최종 결과는 SSE 또는 GET 턴으로 받습니다. 상품 카드에는 productId·reason이 포함됩니다.

메서드·필드·응답과 재연결·재시도·취소·오류 규칙은 [AI 채팅 API 명세](AI-백엔드-채팅-API-명세서)에서 확인합니다. 같은 내용의 [웹 가이드](https://wjo-ai-chat-demo.hf.space/guide)에는 실제 생성 없이 호출하는 고정 응답 테스트도 포함되어 있습니다.
