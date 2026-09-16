"""팀원 도표(ai-stage5-v1/build_figure.py)와 같은 시각 규칙으로 프로파일링 자료 흐름을 그린다."""
from pathlib import Path
from xml.sax.saxutils import escape
P=Path(__file__).resolve().parent
parts=['''<svg xmlns="http://www.w3.org/2000/svg" id="profiling-flow" width="2400" height="1640" viewBox="0 0 1200 820" role="img" aria-labelledby="pf-title pf-desc">
<title id="pf-title">리뷰와 취향을 모델이 읽고, 코드가 확정한 태그로</title>
<desc id="pf-desc">프로파일링 요청 한 건의 자료 흐름. 리뷰에 상품 정보를 붙여 모델에 주고, 모델이 낸 태그를 코드가 검증한 뒤 같은 카탈로그 버전에서 추천 풀을 만들어 저장하고 상품 번호만 콜백한다.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#77818b"/></marker>
<style>text{font-family:"Apple SD Gothic Neo","Noto Sans KR",Arial,sans-serif;fill:#18212b}.title{font-size:36px;font-weight:700;letter-spacing:-.7px}.section{font-size:21px;font-weight:700}.heading{font-size:22px;font-weight:700}.body{font-size:18px;fill:#3f4a54}.small{font-size:16px;fill:#5e6873}.arrow{fill:none;stroke:#77818b;stroke-width:1.6;marker-end:url(#arrow)}.rule{stroke:#d9dee3;stroke-width:1}</style></defs><rect width="1200" height="820" fill="white"/>''']
def t(x,y,s,c='body'):parts.append(f'<text x="{x}" y="{y}" class="{c}">{escape(s)}</text>')
def box(x,y,w,h,title,lines,blue=False):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{"#f5f8fd" if blue else "#ffffff"}" stroke="{"#9db0d2" if blue else "#bcc5cd"}" stroke-width="1.3"/>')
    t(x+20,y+33,title,'heading')
    for i,s in enumerate(lines):t(x+20,y+64+i*27,s)
def arrow(d):parts.append(f'<path d="{d}" class="arrow"/>')
t(48,65,'리뷰와 취향을 모델이 읽고, 코드가 확정한 태그로','title')
t(48,101,'프로파일링 · 요청 한 건이 태그와 추천 30개가 되기까지. 모델은 한 번만 부릅니다.','small')
t(48,153,'자료를 받을 때','section')
box(48,175,300,110,'프로파일링 요청',['취향 문장·비선호 카테고리·리뷰 ≤10','리뷰는 상품 번호·별점·글만'])
box(390,175,380,110,'상품 맥락 붙이기',['활성 카탈로그 버전을 하나 고정','상품 번호로 이름·브랜드·카테고리·설명'])
box(812,175,340,110,'모델 입력 구성',['취향 문장 + 비선호 + 리뷰 r1~rN','상품 번호는 넣지 않음'],True)
arrow('M348 230 H383');arrow('M770 230 H805')
t(48,345,'모델이 뽑고 코드가 거를 때','section')
box(48,370,330,110,'태그 추출 (모델 1회)',['종류·특징·싫어함 세 묶음','항목마다 근거 문장·리뷰 번호'])
box(420,370,380,110,'검증 (코드)',['근거 문장이 출처에 있는지 대조','종류·특징 분리 · 승격 · 충돌 · 병합'])
box(842,370,310,110,'확정 태그',['선호·비선호 2필드','내부 3축과 근거는 함께 보관'])
arrow('M378 425 H413');arrow('M800 425 H835');arrow('M982 285 V330 H360 V363')
t(996,318,'같은 자료로 검증','small')
t(48,565,'추천 풀을 만들고 남길 때','section')
box(48,590,380,115,'추천 풀 검색',['고정한 버전에서 dense + BM25 → RRF','종류는 가중 · 싫어함은 감점'])
box(478,590,330,115,'저장 (AI)',['수신자 프로필: 태그·3축·근거','실행 기록: 콜백 본문'])
box(855,590,297,115,'결과 콜백 (Backend)',['상품 번호 30개 · sourceVersion','태그는 보내지 않음'])
arrow('M428 649 H471');arrow('M808 649 H848');arrow('M997 480 V530 H400 V583')
parts.append('<line x1="48" y1="744" x2="1152" y2="744" class="rule"/>')
t(48,778,'파란 칸은 모델에 전달할 자료입니다. 검증·검색·저장·콜백은 모델 없이 코드가 처리합니다.','small')
parts.append('</svg>')
(P/'profiling-flow.svg').write_text('\n'.join(parts)+'\n')
print('svg ok')
