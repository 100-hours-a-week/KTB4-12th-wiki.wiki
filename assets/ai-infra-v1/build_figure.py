"""팀원 도표 규칙(assets/ai-stage5-v1/build_figure.py)으로 AI 실행 환경의 출발점과 확장 순서를 그린다."""
from pathlib import Path
from xml.sax.saxutils import escape
P=Path(__file__).resolve().parent
parts=['''<svg xmlns="http://www.w3.org/2000/svg" id="infra-scale" width="2400" height="1640" viewBox="0 0 1200 820" role="img" aria-labelledby="is-title is-desc">
<title id="is-title">AI 실행 환경 — 출발점과 확장 순서</title>
<desc id="is-desc">지금은 GPU 호스트 한 대에 실행 프로세스 하나와 모델 서빙을 함께 둔다. 부하가 늘면 모델 서빙을 GPU 풀로 먼저 분리하고 프로파일링 워커를 떼어낸 뒤, 실행 프로세스 다중화는 실행 소유권과 이벤트 전달을 재설계한 뒤에 한다.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#77818b"/></marker>
<style>text{font-family:"Apple SD Gothic Neo","Noto Sans KR",Arial,sans-serif;fill:#18212b}.title{font-size:36px;font-weight:700;letter-spacing:-.7px}.section{font-size:21px;font-weight:700}.heading{font-size:22px;font-weight:700}.body{font-size:18px;fill:#3f4a54}.small{font-size:16px;fill:#5e6873}.arrow{fill:none;stroke:#77818b;stroke-width:1.6;marker-end:url(#arrow)}.rule{stroke:#d9dee3;stroke-width:1}</style></defs><rect width="1200" height="820" fill="white"/>''']
def t(x,y,s,c='body'):parts.append(f'<text x="{x}" y="{y}" class="{c}">{escape(s)}</text>')
def box(x,y,w,h,title,lines,blue=False):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{"#f5f8fd" if blue else "#ffffff"}" stroke="{"#9db0d2" if blue else "#bcc5cd"}" stroke-width="1.3"/>')
    t(x+20,y+33,title,'heading')
    for i,s in enumerate(lines):t(x+20,y+64+i*27,s)
def arrow(d):parts.append(f'<path d="{d}" class="arrow"/>')
t(48,65,'AI 실행 환경 — 출발점과 확장 순서','title')
t(48,101,'12주 이후를 가정합니다. 파란 칸은 지금 확정된 구성, 흰 칸은 부하가 늘 때 순서대로 바꾸는 구성입니다.','small')
t(48,153,'출발점 — GPU 호스트 한 대','section')
box(48,175,400,110,'AI 실행 프로세스 1개',['Chat · Search · Catalog · Profile','활성 프로세스 하나가 모든 작업을 소유'],True)
box(490,175,662,110,'모델 서빙 · 저장소 (같은 호스트)',['생성 모델 1개 + 임베딩 모델 1개 (GPU 상주)','PostgreSQL + pgvector (볼륨)'],True)
arrow('M448 230 H483')
t(48,345,'1차 확장 — 서빙과 백그라운드를 떼어냄','section')
box(48,370,300,110,'AI 실행 프로세스 1개',['채팅 접수·이벤트 전송은 그대로','프로파일링은 워커로 넘김'])
box(390,370,340,110,'프로파일링 워커 (별도)',['리뷰가 쌓일 때만 실행','채팅 슬롯을 우선하고 뒤로 물러남'])
box(772,370,380,110,'GPU 풀 — 모델 서빙 N대',['생성·임베딩 서빙을 호스트에서 분리','앞에 서빙용 로드밸런서'])
arrow('M348 425 H383');arrow('M730 425 H765');arrow('M410 285 V363');arrow('M947 285 V363')
t(422,328,'프로파일링을 떼어냄','small');t(959,328,'GPU만 먼저 늘림','small')
t(48,565,'2차 확장 — 실행 프로세스 다중화 (조건 충족 후)','section')
box(48,590,300,115,'로드밸런서',['채팅 접수를 여러 프로세스로','SSE는 접수한 프로세스가 전송'])
box(390,590,380,115,'AI 실행 프로세스 N개',['실행 소유권 · 취소 · 재시작 복구 · 이벤트 전달','카탈로그 버전 참조를 다시 설계한 뒤'])
box(812,590,340,115,'관리형 PostgreSQL + 연결 풀',['pgvector 유지 · 연결 수 보호','백업·복원 시험 포함'])
arrow('M348 649 H383');arrow('M770 649 H805');arrow('M580 480 V583')
t(592,536,'위 조건이 갖춰지면','small')
parts.append('<line x1="48" y1="744" x2="1152" y2="744" class="rule"/>')
t(48,778,'오케스트레이션(ECS·Kubernetes)은 2차 확장에서 고르는 수단입니다. 1차 확장까지는 호스트 두 대와 Docker 컨테이너로도 됩니다.','small')
parts.append('</svg>')
(P/'infra-scale.svg').write_text('\n'.join(parts)+'\n'); print('svg ok')
