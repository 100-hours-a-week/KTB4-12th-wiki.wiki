# AI 서비스 아키텍처 연구 도표

2026-09-10 연구 결과를 시각화한 설계 제안이다. 실제 구현·배포 완료나 운영 성능 검증을 뜻하지 않는다.

| 도표 | PNG | 편집 가능한 SVG |
|---|---|---|
| 전체 구조 | [PNG](overview.png) | [SVG](overview.svg) |
| 채팅·SSE | [PNG](chat-sse.png) | [SVG](chat-sse.svg) |
| 프로파일링 | [PNG](profile.png) | [SVG](profile.svg) |
| 종료·복구 | [PNG](shutdown.png) | [SVG](shutdown.svg) |
| 카탈로그 | [PNG](catalog.png) | [SVG](catalog.svg) |

파랑은 처리 모듈, 주황은 저장 데이터를 나타낸다. 데이터는 이중 테두리로도 구분한다. 각 그림에는 실제 사용한 선의 범례만 표시한다. 실선은 호출·처리 순서, 파선은 반환·전송이며, 점선은 채팅·SSE 도표의 저장 후 알림에만 사용한다. 전체 구조의 공통 분기선은 Chat·Profile이 필요에 따라 사용하는 기능을 나타낸다.

2026-09-14에 범례와 설명을 정정했다. 이 디렉터리의 SVG가 현재 편집 원본이며, PNG는 같은 이름의 SVG를 렌더한 결과다. `*.render.json`에 크기·렌더러·SVG 및 PNG의 SHA-256을 기록한다. 연구 당시의 로컬 생성 스크립트와 이미지는 이전 판본이다.

도표 하단의 절 번호는 [서비스 아키텍처 구현 상세](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/서비스-아키텍처-구현-상세)를 가리킨다. 프로파일링 도표의 모델 API 참조는 [모델 API 설계](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki/모델-API-설계) §7.6–§7.8이다.
