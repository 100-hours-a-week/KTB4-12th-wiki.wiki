# AI 서비스 아키텍처 연구 도표

2026-09-10 연구 결과를 시각화한 설계 제안이다. 실제 구현·배포 완료나 운영 성능 검증을 뜻하지 않는다.

| 도표 | PNG | 편집 가능한 SVG |
|---|---|---|
| 전체 구조 | [PNG](overview.png) | [SVG](overview.svg) |
| 채팅·SSE | [PNG](chat-sse.png) | [SVG](chat-sse.svg) |
| 프로파일링 | [PNG](profile.png) | [SVG](profile.svg) |
| 종료·복구 | [PNG](shutdown.png) | [SVG](shutdown.svg) |
| 카탈로그 | [PNG](catalog.png) | [SVG](catalog.svg) |

파랑은 처리 모듈, 주황은 저장 데이터를 나타낸다. 데이터는 이중 테두리로도 구분한다. 실선은 호출·처리 순서, 파선은 반환·전송, 점선은 저장 후 알림이다. 전체 구조의 공통 분기선은 Chat·Profile이 필요에 따라 사용하는 기능을 나타낸다.

SVG·PNG·렌더 기록은 원본과 변경 없이 복사했다. 다섯 SVG의 엄격한 구조 검사를 통과했고, 각 SVG·PNG의 SHA-256이 원본 검증 기록 및 `*.render.json`과 일치함을 확인했다. 기존 검증 기록에는 한국어 글자, 텍스트 경계, 화살표 끝점과 자원 수명에 대한 시각 검토가 포함되어 있다. 위키 반영 시에는 재렌더하지 않았다.
