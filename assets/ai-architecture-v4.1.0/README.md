# AI 아키텍처 v4.1.0 도표

2026-09-14 PostgreSQL + pgvector 선정과 저장 설계를 반영했다. 구현·운영 성능 검증은 별도다.

| 도표 | PNG | 편집 원본 |
|---|---|---|
| 전체 구조 | [overview.png](overview.png) | [overview.svg](overview.svg) |
| 카탈로그 | [catalog.png](catalog.png) | [catalog.svg](catalog.svg) |
| DB 관계 | [storage-erd.png](storage-erd.png) | [storage-erd.svg](storage-erd.svg) |

각 render.json에 원본·PNG hash와 렌더러를 기록한다. 전체·카탈로그의 처리 노드는 파랑, 저장소는 주황 이중 테두리다. ERD는 주황 이중 테두리로 테이블을, 실선 화살표로 자식 FK → 부모 키를 나타낸다.

채팅·Profile·종료 도표는 변경 없는 v4.0.2 자산을 계속 사용한다. 새 경로는 게시된 이미지 캐시와 이전 도표를 구분한다.
