# 릴리즈 플래닝

<table>
<thead>
<tr>
<th width="14%" nowrap>백로그 번호</th>
<th width="66%">유저스토리 요약</th>
<th width="20%" nowrap>데드라인</th>
</tr>
</thead>
<tbody>
<tr><td nowrap>PB-1</td><td>수신자가 등록한 비선호 정보와 수령 이력을 반영해, 원하지 않거나 이미 받은 상품의 추천 우선순위를 낮춘 선물 목록을 보여주는 기능 개발</td><td nowrap>2026년 9월 23일</td></tr>
<tr><td nowrap>PB-2</td><td>수신자가 등록한 선호 카테고리와 수령 이력을 반영해, 원하는 상품의 추천 우선순위를 높인 선물 목록을 보여주는 기능 개발</td><td nowrap>2026년 9월 23일</td></tr>
<tr><td nowrap>PB-3</td><td>수신자가 받은 선물에 별점과 리뷰를 남기고, 작성된 내용이 선호 정보로 반영되어 이후 추천에 활용되는 기능 개발</td><td nowrap>2026년 9월 23일</td></tr>
<tr><td nowrap>PB-4</td><td>발신자가 다른 발신자와 중복된 선물인지 확인하고 대체 후보를 안내받는 기능 개발</td><td nowrap>2026년 10월 16일</td></tr>
<tr><td nowrap>PB-5</td><td>발신자가 관계·목적·예산·관심사를 자연어로 입력해 선물 후보를 추천받는 기능 개발</td><td nowrap>2026년 10월 16일</td></tr>
<tr><td nowrap>PB-6</td><td>발신자가 총예산 내에서 여러 상품 조합을 추천받는 기능 개발</td><td nowrap>2026년 11월 6일</td></tr>
<tr><td nowrap>PB-7</td><td>발신자들이 함께 선물 후보를 모아 투표하고, 대표가 최종 선물을 결정해 발송하며 참여자들이 부담 금액을 확인하는 기능 개발</td><td nowrap>2026년 11월 6일</td></tr>
</tbody>
</table>

## 변경 이력

<table>
<thead>
<tr>
<th width="12%" nowrap>변경일</th>
<th width="33%">변경 내용</th>
<th width="43%">변경 이유</th>
<th width="12%" nowrap>작성자</th>
</tr>
</thead>
<tbody>
<tr><td nowrap>2026.08.25</td><td>릴리즈 플랜 초안 작성 (PB-4 기준, 데드라인 09월 28일)</td><td>릴리즈 계획 착수</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>최우선 항목을 PB-4에서 PB-1·PB-2로 교체하고 PB-4 데드라인을 이후로 조정</td><td>프로덕트 백로그 우선순위 재결정 반영</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>PB-1~PB-8 전체 항목으로 확장하고 11월 17일까지 데드라인 배정</td><td>프로젝트 전 기간 계획 수립</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>공휴일(추석 09/24~26, 개천절 대체공휴일 10/05, 한글날 10/09) 반영해 데드라인 재배치</td><td>기존 데드라인이 공휴일과 겹침</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>부트캠프 공식 주차 일정에 맞춰 데드라인 최종 조정</td><td>공식 배포 주차와 정합성 확보</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>PB-1·PB-2와 PB-3·PB-4를 각각 AI·백엔드 병렬 개발로 전환하고 데드라인을 구간 종료일로 통일</td><td>순차 개발에서 병렬 개발로 진행 방식 변경</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>PB-5~PB-8을 조건부 범위에서 v3 정식 범위로 전환하고 데드라인 배정</td><td>v3에서 전 항목 배포하기로 결정</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.26</td><td>선호 카테고리를 PB-3으로 추가하고 MVP 데드라인을 9월 23일로 지정</td><td>변경된 프로덕트 백로그와 MVP 범위를 일치시키기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>기존 PB-3~PB-6을 PB-4~PB-7로 재번호화하고 기존 데드라인을 유지</td><td>PB-3 추가에 따른 백로그 순서 변경을 반영하기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>기존 메시지 카드 PB-7을 릴리즈 범위에서 삭제</td><td>삭제된 백로그를 릴리즈 계획에서 제외하기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>수령 이력 기반 개인화 추천 항목과 단체 선물 모임 관리 항목을 릴리즈 범위에서 삭제하고, 받은 선물 리뷰 항목을 MVP 구간(9월 23일)에 신규 배정. 전체 항목을 우선순위 순 백로그 번호에 맞추어 재정렬하고 유저스토리 요약을 갱신</td><td>프로덕트 백로그의 항목 삭제·추가와 우선순위 기준 재넘버링을 릴리즈 계획에 반영하기 위해. 리뷰 기능은 우선순위가 높아 MVP 구간에 배정함</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.26</td><td>PB-1에서 대체 상품 안내 범위를 제외하고, PB-1·PB-2 요약을 우선순위를 반영한 선물 목록 제공 기준으로 정리</td><td>우선순위 조정 결과가 이미 추천 목록에 반영되므로 별도의 대체 상품 안내는 중복 기능으로 판단됨. 프로덕트 백로그의 변경된 세부사항과 릴리즈 범위를 일치시키기 위해</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.26</td><td>PB-6·PB-7 데드라인을 2026년 11월 4일에서 11월 6일로 조정</td><td>공식 주차 일정상 v3 개발 구간이 11월 6일에 종료되어 실제 개발 종료일과 데드라인을 일치시키기 위해</td><td nowrap>Emet</td></tr>
</tbody>
</table>
