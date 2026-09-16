from pathlib import Path
from xml.sax.saxutils import escape
P=Path(__file__).resolve().parent
parts=['''<svg xmlns="http://www.w3.org/2000/svg" id="catalog-context" width="2400" height="1640" viewBox="0 0 1200 820" role="img" aria-labelledby="context-title context-desc">
<title id="context-title">상품 자료를 모델의 답변 근거로</title>
<desc id="context-desc">현재 실험의 자료 준비와 질의 처리. 상품별 텍스트로 Jina 벡터와 BM25 색인을 준비하고, 질문의 조건으로 검색한 후보를 대화 이력 및 수신자 취향과 함께 모델에 제공한다.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#77818b"/></marker>
<style>text{font-family:"Apple SD Gothic Neo","Noto Sans KR",Arial,sans-serif;fill:#18212b}.title{font-size:36px;font-weight:700;letter-spacing:-.7px}.section{font-size:21px;font-weight:700}.heading{font-size:22px;font-weight:700}.body{font-size:18px;fill:#3f4a54}.small{font-size:16px;fill:#5e6873}.arrow{fill:none;stroke:#77818b;stroke-width:1.6;marker-end:url(#arrow)}.rule{stroke:#d9dee3;stroke-width:1}</style></defs><rect width="1200" height="820" fill="white"/>''']
def t(x,y,s,c='body'):parts.append(f'<text x="{x}" y="{y}" class="{c}">{escape(s)}</text>')
def box(x,y,w,h,title,lines,blue=False):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{"#f5f8fd" if blue else "#ffffff"}" stroke="{"#9db0d2" if blue else "#bcc5cd"}" stroke-width="1.3"/>')
    t(x+20,y+33,title,'heading')
    for i,s in enumerate(lines):t(x+20,y+64+i*27,s)
def arrow(d):parts.append(f'<path d="{d}" class="arrow"/>')
t(48,65,'상품 자료를 모델의 답변 근거로','title')
t(48,101,'현재 실험 구현 · 상품 자료는 미리 준비하고, 질문에 맞는 후보를 찾아 제공합니다.','small')
t(48,153,'자료를 준비할 때','section')
box(48,175,260,110,'상품 자료',['카카오 선물하기 수집 자료','이름·설명·속성·가격'])
box(350,175,300,110,'상품별 검색 자료',['상품 하나를 하나의 문서로','상품 ID로 원본과 연결'])
box(700,175,452,110,'검색 자료 저장',['Jina 임베딩 벡터 + BM25 색인','가격·분류·판매 상태는 별도 필드'])
arrow('M308 230 H343');arrow('M650 230 H693')
t(48,345,'질문을 받을 때','section')
box(48,370,222,110,'검색 요청',['질문에서 얻은 검색어','예산·제외 조건'])
box(305,370,208,110,'조건 적용',['가격·판매 상태','명시적 제외 조건'])
box(548,370,310,110,'후보 검색',['dense + BM25','검색 순위를 RRF로 통합'])
box(900,370,252,110,'후보 자료',['상품 번호·이름·가격','설명·세부 속성'])
arrow('M270 425 H298');arrow('M513 425 H541');arrow('M858 425 H893');arrow('M820 285 V363')
t(842,328,'저장한 자료 사용','small')
t(48,565,'모델이 답할 때','section')
box(48,590,380,115,'대화에 필요한 자료',['이전 대화·보여준 상품과 순서','수신자 취향이 있으면 함께 참고'])
box(478,590,380,115,'모델 입력 구성',['현재 질문 + 후보 + 대화 자료','상품 선택에 필요한 정보를 전달'],True)
box(905,590,247,115,'모델의 답변',['상품 선택·추천 설명','선택 후 설명은 별도 호출'])
arrow('M428 649 H471');arrow('M858 649 H898');arrow('M1026 480 V530 H668 V583')
parts.append('<line x1="48" y1="744" x2="1152" y2="744" class="rule"/>')
t(48,778,'파란 칸은 모델에 전달할 자료입니다. 마지막 설명 호출에서는 비공개 취향 원문을 제외합니다.','small')
parts.append('</svg>')
(P/'catalog-context.svg').write_text('\n'.join(parts)+'\n')
