# 4단계 도표 출처와 구성

- 독자: 선물 상담 AI를 처음 보는 과제 검토자와 팀원.
- 질문: 한 번의 추천에서 모델과 코드가 각각 무엇을 처리하는가?
- 범위: Chat Lab 하네스 `10085f472a6e2f98`의 일반 추천 경로. 대화 준비는 입력으로, 검증·계산·기록은 한 단계로 묶었다. 분기와 재시도는 본문에서 설명한다.
- 핵심: 같은 모델의 세 역할 사이에 검색과 계산이 있다. 노드 개수나 별도 서버 배치를 나타내는 그림이 아니다.
- 대안: 가로 6열은 Wiki 본문 폭에서 글자가 작았다. 세로 흐름과 역할 설명을 나란히 두어 한 단계씩 읽도록 바꿨다.
- 색상: 청색은 모델 호출, 회색은 코드·검색과 입출력이다. 역할 이름을 함께 표시했다.
- 위치·선: 위에서 아래로 처리 순서. 화살표는 일반 추천 경로의 순서이며 생략 경로는 본문에 설명한다.
- 근거: `ai-lab/chat-lab/harness.json`, `engine/server/runtime.py`, `engine/server/public_view_runtime.py`, `engine/server/harness_candidates/public_presentation.py`.
- 결과 근거: `chat-lab/experiments/core30-improvement-v1/README.md`, `cerebras-qwen38-v1/README.md`. 이번 편집에서 새 모델 실험은 하지 않았다.
- SVG는 build_figure.py로 생성하며 PNG는 yh-editorial-diagrams의 render_svg.py로 렌더한다. font, image 등의 외부 자원은 쓰지 않는다.
