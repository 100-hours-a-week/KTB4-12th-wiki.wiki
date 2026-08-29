# 스프린트 백로그

## 기본 정보

- 스프린트 이름: Sprint 1 — 기획·설계 기준선
- 기간: 2026년 8월 24일 → 2026년 9월 4일
- 목표: 핵심 사용자 문제와 v1 MVP 후보를 정리하고 상세 설계를 시작할 기준선을 만든다.

## 작업 목록

<table>
<thead>
<tr>
<th width="46%">이름</th>
<th width="30%" nowrap>기간</th>
<th width="24%" nowrap>담당자</th>
</tr>
</thead>
<tbody>
<tr><td>GitHub 스크럼·회의·이슈·PR 템플릿 적용</td><td nowrap>2026년 8월 24일 → 2026년 8월 26일</td><td nowrap>전원</td></tr>
<tr><td>비전·핵심 사용자·문제 정의 정리</td><td nowrap>2026년 8월 24일 → 2026년 8월 26일</td><td nowrap>전원</td></tr>
<tr><td>외부 API - 기술 검토 (1차: 후보 선정 및 사용 가능 여부 판단)</td><td nowrap>2026년 8월 24일 → 2026년 8월 26일</td><td nowrap>AI / Full Stack</td></tr>
<tr><td>상품 데이터 - 기술 검토</td><td nowrap>2026년 8월 25일 → 2026년 8월 25일</td><td nowrap>Emet</td></tr>
<tr><td>v1 MVP 포함·제외 범위 검토</td><td nowrap>2026년 8월 25일 → 2026년 8월 26일</td><td nowrap>전원</td></tr>
<tr><td>프로덕트 백로그 우선순위 정리</td><td nowrap>2026년 8월 25일 → 2026년 8월 26일</td><td nowrap>전원</td></tr>
<tr><td>핵심 사용자 흐름 - 기획 (기능정의서 작성)</td><td nowrap>2026년 8월 25일 → 2026년 8월 27일</td><td nowrap>Full Stack</td></tr>
<tr><td>핵심 사용자 흐름 - 화면설계 (흑백 와이어프레임)</td><td nowrap>2026년 8월 25일 → 2026년 8월 26일</td><td nowrap>Full Stack</td></tr>
<tr><td>외부 API - 기술 검토 (2차: 상세 스펙·연동 조건 검증)</td><td nowrap>2026년 8월 31일 → 2026년 9월 1일</td><td nowrap>AI / Full Stack</td></tr>
<tr><td>AI 추천 - 설계 (입력·출력·평가 기준 초안)</td><td nowrap>2026년 8월 31일 → 2026년 9월 3일</td><td nowrap>AI</td></tr>
<tr><td>핵심 흐름 - 설계 (API·ERD 초안 작성)</td><td nowrap>2026년 8월 31일 → 2026년 9월 3일</td><td nowrap>Full Stack</td></tr>
<tr><td>개발·배포 인프라 - 세팅 (구성 초안)</td><td nowrap>2026년 8월 31일 → 2026년 9월 3일</td><td nowrap>Cloud</td></tr>
<tr><td>스프린트 리뷰·회고 작성</td><td nowrap>2026년 9월 4일 → 2026년 9월 4일</td><td nowrap>전원</td></tr>
</tbody>
</table>

## 진행 중 확인 사항

- 막힌 작업: 없음
- 도움이 필요한 내용: 상품 데이터·외부 API, AI 입력·출력, 로그인·사용자 데이터 범위 확인 필요
- 범위 변경 사항: v1(MVP) 범위를 PB-1 회원가입·PB-2 선물 보내기·PB-3 선물 이력 조회·PB-4 비선호 카테고리로 확정. 선호 카테고리(직접 설정 방식)는 삭제하고, 수신자가 자연어로 취향을 남기는 개인 취향으로 선물 추천 기능을 도입. AI 추천을 V1(단순형: 등록 정보)·V2(일반형: +발신자 대화)·V3(순환형: +수신자 리뷰) 3단계로 정의하여, v2는 PB-5 실시간 중복 선물 방지·PB-6 상황 맞춤 선물 추천 및 발신자의 보낸 선물 목록 확인(PB-3 확장)으로, v3는 PB-7 받은 선물 리뷰·PB-8 개인 취향으로 선물 추천 및 선물 이력 상세 정보 조회(PB-3 확장)로 구성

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
<tr><td nowrap>2026.08.24</td><td>스프린트 1 백로그 초안 작성</td><td>스프린트 착수</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.25</td><td>v1 범위를 PB-4에서 PB-1·PB-2로 변경 반영</td><td>프로덕트 백로그 우선순위 재결정</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.26</td><td>PB-1의 Anti-Wishlist 명칭을 비선호 카테고리로 변경하고 PB-3 선호 카테고리를 v1에 추가</td><td>변경된 프로덕트 백로그와 MVP 범위를 일치시키기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>기존 PB-3~PB-6을 PB-4~PB-7로 재번호화하고 v2·v3 범위를 조정</td><td>PB-3 추가에 따른 백로그 순서 변경을 반영하기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>기존 메시지 카드 PB-7을 스프린트 범위에서 삭제</td><td>삭제된 백로그를 스프린트 계획에서 제외하기 위해</td><td nowrap>Theo</td></tr>
<tr><td nowrap>2026.08.26</td><td>수령 이력 기반 개인화 추천과 단체 선물 모임 관리를 범위에서 삭제하고 받은 선물 리뷰를 v1에 추가. v1~v3 범위를 우선순위 기준 백로그 번호로 갱신</td><td>프로덕트 백로그의 항목 삭제·추가와 우선순위 기준 재넘버링을 스프린트 범위에 반영하기 위해</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.26</td><td>외부 API 가용성 검토를 1차(후보 선정·사용 가능 여부 판단)와 2차(상세 스펙·연동 조건 검증)로 분할</td><td>단일 작업이 스프린트 전 기간에 걸쳐 완료 시점이 불분명했으며, 작업 단위를 나누어 진행 상황을 추적하기 위해</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.27</td><td>범위 변경 사항을 v1(MVP)=PB-1 회원가입·PB-2 선물 보내기·PB-3 선물 이력 조회·PB-4 비선호 카테고리, v2=PB-5 받은 선물 리뷰·PB-6 중복 방지·PB-7 개인 취향 추천·PB-8 상황 맞춤 추천, v3=신규 기능 없이 안정화로 갱신</td><td>프로덕트 백로그에서 회원가입·선물 보내기가 신규 추가되고 선호 카테고리가 개인 취향으로 선물 추천으로 대체되었으며 예산 조합·단체 선물 관련 항목이 모두 삭제되어 최신 구성과 일치시키기 위해</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.28</td><td>AI 추천 3단계(V1 단순형·V2 일반형·V3 순환형) 모델을 정의하고, 범위 변경 사항을 v2=PB-5 중복 방지·PB-6 상황 맞춤 추천, v3=PB-7 받은 선물 리뷰·PB-8 개인 취향 추천 및 선물 이력 상세 조회로 갱신</td><td>프로덕트 백로그에서 리뷰·개인 취향 등록 기능이 리뷰 데이터가 쌓여야 의미가 생기는 순환형(v3) 단계로 재배치되어 스프린트 백로그의 범위 서술을 최신 구성과 일치시키기 위해</td><td nowrap>Emet</td></tr>
<tr><td nowrap>2026.08.30</td><td>범위 변경 사항에서 "발신자가 보낸 선물 목록 확인"을 v2로, "선물 이력 상세 정보 조회"를 v3로 구분해 명시</td><td>프로덕트 백로그에서 PB-3의 목록 확인과 상세 정보 확인이 각각 v2·v3로 세분화되어 스프린트 백로그 서술을 최신 구성과 일치시키기 위해</td><td nowrap>Emet</td></tr>
</tbody>
</table>
