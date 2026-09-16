from pathlib import Path
from xml.sax.saxutils import escape
P = Path(__file__).resolve().parent
parts = ['''<svg xmlns="http://www.w3.org/2000/svg" id="gift-flow-v2" width="2400" height="2020" viewBox="0 0 1200 1010" role="img" aria-labelledby="gift-flow-title gift-flow-desc">
<title id="gift-flow-title">질문에서 선물 추천까지</title>
<desc id="gift-flow-desc">질문과 대화 이력, 선택적으로 수신자 취향을 받아 같은 모델이 요청 파악, 상품 선택, 설명 작성을 맡는다. 사이에서 코드가 dense와 BM25 검색, 상품 확인과 계산을 한다. 새 상품을 추천하는 경로이며 모든 질문에서 전체 단계를 실행하지는 않는다.</desc>
<defs>
<marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#77818b"/></marker>
<style>
text{font-family:"Apple SD Gothic Neo","Noto Sans KR",Arial,sans-serif;fill:#18212b}
.title{font-size:36px;font-weight:700;letter-spacing:-.8px}
.subtitle{font-size:18px;fill:#5e6873}
.heading{font-size:24px;font-weight:700}
.body{font-size:20px;fill:#3f4a54}
.small{font-size:16px;fill:#5e6873}
.role{font-size:15px;font-weight:700;fill:#355ca8}
.code{fill:#5e6873}
.number{font-size:20px;fill:#5e6873;font-weight:600}
.rule{stroke:#d9dee3;stroke-width:1}
.arrow{fill:none;stroke:#77818b;stroke-width:1.6;marker-end:url(#arrow)}
</style></defs>
<rect width="1200" height="1010" fill="#ffffff"/>
''']
def text(x,y,s,cls='body'):
    parts.append(f'<text x="{x}" y="{y}" class="{cls}">{escape(s)}</text>')
def line(x,y,x2,y2,cls='rule'):
    parts.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" class="{cls}"/>')
text(48,65,'질문에서 선물 추천까지','title')
text(48,101,'같은 모델이 요청을 이해하고 상품을 고릅니다. 검색과 계산은 코드가 처리합니다.','subtitle')
parts.append('<rect x="48" y="131" width="1104" height="68" rx="4" fill="#f6f7f9"/>')
text(70,158,'상담에 사용하는 정보','role code')
text(70,183,'현재 질문  +  이전 대화와 보여준 상품  +  수신자의 저장된 취향(있는 경우)')
line(81,201,81,275,'arrow')
text(145,233,'처리 단계','small')
text(470,233,'이 단계에서 하는 일','small')
rows=[
('요청 파악','모델',['찾을 상품과 예산, 필요한 개수를 정리합니다.','조건을 바꿨다면 최근 요청을 반영합니다.']),
('상품 검색','검색 도구',['가격·제외 조건을 적용하고 dense + BM25로 찾습니다.','후보의 이름·가격·설명을 다음 단계에 넘깁니다.']),
('상품 선택','모델',['후보와 이전에 보여준 상품에서 대상을 고릅니다.','요청과 취향에 맞는지 판단하고 상품 번호를 반환합니다.']),
('확인과 계산','코드',['실제 상품인지 확인하고 필요하면 금액을 계산합니다.','고른 상품과 표시 순서를 다음 대화를 위해 저장합니다.']),
('추천 설명','모델',['선택한 상품 자료를 바탕으로 추천 이유를 씁니다.','상품과 수량은 바꾸지 않고 설명을 덧붙입니다.']),
]
for i,(title,role,lines) in enumerate(rows):
    y=255+i*116
    color='#f5f8fd' if role=='모델' else '#ffffff'
    border='#b6c6e1' if role=='모델' else '#d9dee3'
    parts.append(f'<rect x="120" y="{y}" width="1032" height="96" rx="4" fill="{color}" stroke="{border}" stroke-width="1.2"/>')
    text(72,y+55,str(i+1),'number')
    text(144,y+28,role,'role' if role=='모델' else 'role code')
    text(144,y+64,title,'heading')
    line(440,y+20,440,y+76)
    text(470,y+40,lines[0]);text(470,y+69,lines[1])
    if i<4:line(81,y+68,81,y+144,'arrow')
line(81,790,81,850,'arrow')
parts.append('<rect x="48" y="859" width="1104" height="65" rx="4" fill="#f6f7f9"/>')
text(70,899,'사용자에게 전달','heading')
text(310,898,'추천 설명과 상품 카드 · 계산을 요청했다면 계산 결과')
text(48,962,'새 상품을 추천할 때의 흐름입니다. 안내·정보 확인·계산은 필요한 단계만 거칩니다.','small')
text(48,988,'파란 칸은 모두 같은 모델을 호출합니다. 오류 수정까지 합쳐 한 요청에 최대 3회 호출합니다.','small')
parts.append('</svg>')
(P/'gift-agent-pipeline.svg').write_text('\n'.join(parts)+'\n')
