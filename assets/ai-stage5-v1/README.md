# 5단계 도표와 입력 예시의 출처

- 독자: 선물 상담 AI의 데이터 흐름을 처음 읽는 팀원과 과제 검토자.
- 질문: 어떤 자료를 미리 준비하고, 질문이 들어오면 무엇을 찾아 모델에 전달하는가?
- 범위: 현재 Chat Lab 실험의 상품 문서 준비, dense + BM25 검색, 선택 단계 입력, 최종 설명. 운영 Backend 연동 구현을 완료했다는 의미가 아니다.
- 핵심: 검색된 상품과 대화 문맥이 모델 입력에서 만난다. 선택과 최종 설명은 별도 모델 호출이다.
- 구성: 준비·검색·답변의 세 행을 사용한다. 검색 방법별 두 갈래를 크게 펼치는 안보다, 자료가 모델까지 이어지는 경로를 우선했다.
- 시각 규칙: 행은 처리 시점, 상자는 처리 또는 자료 묶음, 화살표는 전달 방향이다. 청색은 모델 입력, 회색은 준비·검색과 보조 자료다. 색상 외에도 역할 이름을 표시했다.

## 구현 근거

아래 경로는 `KTB/ai-lab/` 기준이다.

- 상품 문서 구성: `data-expansion-v1/vendor/collect_catalog.py`, `make_search_document`.
- 검색: `chat-lab/engine/vendor/harness_v3/catalog.py`, `chat-lab/engine/server/search_catalog.py`, `chat-lab/engine/server/duckdb_catalog.py`.
- 상품 참조·입력 구성: `chat-lab/engine/server/harness_candidates/grounded_recommendation.py`.
- 설명 호출의 공개 자료 구성: `chat-lab/engine/server/harness_candidates/public_presentation.py`.
- Jina 모델·입력 규약: `data-electronics-v2/merged/catalog_embedding_manifest.json`. 이 과거 manifest의 상품 수를 현재 카탈로그 수로 사용하지 않는다.

## 실제 입력 예시

- 원본: `chat-lab/experiments/core30-improvement-v1/F-S07/run-2.json`의 `choose` 호출.
- `model-request.json`: 해당 호출의 `input` 객체 전체. JSON 들여쓰기만 정리했으며 메시지 순서·내용·설정·출력 스키마를 유지했다. HTTP 헤더나 인증정보는 포함하지 않는다. 수신자 프로필은 평가용 가상 프로필이다.
- `evidence.json`: 원본 실행 파일과 내보낸 요청의 SHA-256, 호출 ID, 본문에서 발췌한 후보 참조와 실제 상품 ID 연결, 생략 범위.
- 본문 표는 과거 표시 상품 2개와 새 검색 후보 8개 중 2개를 발췌한다. 일부 상품명을 `…`로 줄였고 브랜드·설명·일부 속성·나머지 후보는 RAW에 보존한다. 실제 모델에는 이 표가 아닌 JSON 자료가 전달됐다.
- 이 한 사례는 실제 입력의 형태를 보여준다. 보강 전후 효과나 전체 검색 품질을 입증하는 비교 실험은 아니다.

## 생성·확인

`build_figure.py`는 SVG 원본을 만든다. 도표 스킬의 `check_svg.py --strict`로 검사하고 `render_svg.py`로 PNG를 렌더했다. `render.json`에 원본·이미지 해시와 렌더 환경을 기록했다. PNG에서 텍스트 잘림, 화살표 방향, 그룹과 본문의 대응을 확인했다.

이번 개정은 5단계 본문을 자료·검색·입력 예시·검증 계획으로 다시 구성했다. 상세 SQL·버전 교체 절차는 기존 아키텍처 문서로 연결하고, 외부 API 계약은 변경하지 않았다. 새 모델 호출은 하지 않았다.
