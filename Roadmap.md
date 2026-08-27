# 로드맵

## 작성 기준

- 기간별 목표와 완료 기준을 함께 적습니다.
- 팀이 확인할 수 있는 결과물을 기준으로 적습니다.
- 2027년 이후는 실제 개발 계획이 아니라 **서비스의 확장 가능성**을 보여주기 위한 방향입니다.

<table>
<thead>
<tr>
<th width="18%" nowrap>분기</th>
<th width="82%">개발 목표</th>
</tr>
</thead>
<tbody>
<tr><td nowrap><strong>2026년 3분기</strong></td><td>- 기획·설계: 서비스 기획, 요구사항·시스템·화면 설계(08/24~09/04)</td></tr>
<tr><td nowrap><strong>2026년 4분기</strong></td><td>- MVP 개발·배포: 개인정보 이용동의(PB-1), 선물 이력 조회(PB-2), 비선호 카테고리(PB-3), 선호 카테고리(PB-4), 받은 선물 리뷰(PB-5) 개발 후 1차 배포<br> - v2 개발·배포: 실시간 중복 선물 방지(PB-6), 상황 맞춤 선물 추천(PB-7) 개발 후 2차 배포<br> - v3 개발·배포: 예산 맞춤 조합(PB-8) 개발 및 안정화·운영 체계 구축 후 11/06 최종 배포<br> - 마무리: 문서 총 정리, 발표·수료 (09/07~11/17)</td></tr>
<tr><td nowrap><strong>2027년 1분기</strong></td><td><em>(2년차 — 경험 확장)</em><br> - 경험형 O2O 선물: 실물 상품 외 공연·클래스·다이닝 등 경험형 선물 카테고리 도입<br> - 캘린더 기반 사전 추천: 기념일·시즌을 미리 감지해 선물 준비 시점에 먼저 제안</td></tr>
<tr><td nowrap><strong>2027년 2분기</strong></td><td><em>(2년차 — 맞춤형 생태계 구축)</em><br> - 수령자 옵션 변경: 받는 사람이 색상·사이즈·수령 시점 등을 직접 조정</td></tr>
</tbody>
</table>

---

## 상세 로드맵 (2026년)

<table>
<thead>
<tr>
<th width="12%" nowrap>기간</th>
<th width="22%">개발 목표</th>
<th width="22%">사용자·운영 목표</th>
<th width="32%">완료 기준</th>
<th width="12%" nowrap>담당자</th>
</tr>
</thead>
<tbody>
<tr><td nowrap>08/24</td><td>아이데이션</td><td>서비스명·핵심 기능 합의</td><td>선잘알 기능 정의, FigJam·Figma 링크 정리</td><td nowrap>전원</td></tr>
<tr><td nowrap>08/24~08/28</td><td>서비스 기획 및 기존 서비스/API 조사</td><td>해결할 사용자 문제와 핵심 기능 합의</td><td>서비스명·핵심 기능 정의, 경쟁 서비스 조사, FigJam·Wiki 정리</td><td nowrap>전원</td></tr>
<tr><td nowrap>08/31~09/04</td><td>요구사항 및 시스템 설계</td><td>핵심 사용자 흐름 확정</td><td>유저스토리, 프로덕트 백로그, ERD·API 초안 작성</td><td nowrap>전원</td></tr>
<tr><td nowrap>09/07~09/11</td><td>화면·AI·인프라 상세 설계 및 개발 환경 구축</td><td>실제 사용 가능한 UX 흐름 검증 및 개발 착수 준비 완료</td><td>API·ERD·서버 아키텍처 설계 확정, FE/BE Git·GitHub 세팅(프로젝트·레포지토리 생성), 서버 세팅, 전체 API 스웨거 작성(BE), FE 프로젝트 ESLint·Prettier·Semantic Release 적용, BE 프로젝트 IntelliJ 기반·Semantic Release 적용, 디스콰이엇 홍보 내용 작성(FE) (09/11 토크콘서트·2차 행사로 작업일 축소)</td><td nowrap>AI / Full Stack / Cloud</td></tr>
<tr><td nowrap>09/14~09/25</td><td>MVP 개발 — PB-1~PB-5 병렬</td><td>동의 후 서비스를 이용하고, 비선호·선호를 반영한 개인화 추천을 받으며, 선물 이력과 리뷰를 확인할 수 있음</td><td>개인정보 이용동의 API·화면 동작, 선물 이력 조회 API·화면 동작, 비선호·선호·리뷰 API 동작, 우선순위 정렬이 반영된 추천 결과 화면 확인, 별점·리뷰 작성 및 조회 동작 (09/18 연동 체크포인트, 추석 연휴 09/24~26 휴무로 실작업 09/23까지)</td><td nowrap>AI / Full Stack</td></tr>
<tr><td nowrap>09/28~10/02</td><td>MVP 통합 및 1차 배포</td><td>핵심 흐름을 처음부터 끝까지 사용 가능</td><td>통합 테스트 통과, 09/30 배포, 시연·부하테스트 녹화, 10/02 출시 홍보·회고</td><td nowrap>전원</td></tr>
<tr><td nowrap>10/05~10/16</td><td>v2 개발 — PB-6·PB-7 병렬</td><td>자연어 입력으로 추천받고 중복 선물을 피할 수 있음</td><td>중복 판정·대체 후보 안내 및 자연어 입력 처리·추천 동작 (10/13 연동 체크포인트, 공휴일 10/05·10/09 휴무로 7주차 작업일 축소)</td><td nowrap>AI / Full Stack</td></tr>
<tr><td nowrap>10/19~10/23</td><td>v2 통합 및 2차 배포</td><td>MVP 피드백 반영 및 v2 기능 통합</td><td>통합 테스트 통과, 10/21 배포, v2 시연 녹화, 10/23 홍보·회고</td><td nowrap>전원</td></tr>
<tr><td nowrap>10/26~11/06</td><td>v3 개발 — PB-8, 안정화·운영 및 최종 배포</td><td>예산 조합을 사용할 수 있고, 최종 데모가 안정적으로 동작</td><td>1개 기능 동작, 성능 측정·병목 개선, 로그·모니터링 구성, AI 실패 처리, E2E 검증, 부하·회귀 테스트, 11/06 최종 배포 및 v3 시연 녹화</td><td nowrap>전원</td></tr>
<tr><td nowrap>11/09~11/13</td><td>문서 총 정리</td><td>프로젝트 산출물을 팀 외부에서도 이해할 수 있게 정리</td><td>README·Wiki·아키텍처·트러블슈팅 문서 정리, 출시 홍보·회고</td><td nowrap>전원</td></tr>
<tr><td nowrap>11/16</td><td>최종 점검</td><td>프로젝트 결과를 재현·설명 가능하게 정리</td><td>README·Wiki·아키텍처·트러블슈팅 문서 완료, 발표 리허설 1회</td><td nowrap>전원</td></tr>
<tr><td nowrap>11/17</td><td>프로젝트 종료</td><td>최종 결과 공유</td><td>최종 발표 및 수료</td><td nowrap>전원</td></tr>
</tbody>
</table>

---

## 변경 기록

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
    <tr>
      <td nowrap>2026.08.26</td>
      <td>MVP에 비선호·선호 카테고리를 포함하고 PB1~PB3 범위로 조정</td>
      <td>최신 프로덕트 백로그와 MVP 범위를 일치시키기 위해</td>
      <td nowrap>Theo</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>v2를 PB4~PB5로 재번호화하고 PB3을 제외</td>
      <td>선호 카테고리 추가에 따른 백로그 번호 변경을 반영하기 위해</td>
      <td nowrap>Theo</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>기존 PB7을 삭제하고 v3 범위와 의존성을 PB6~PB8 기준으로 정리</td>
      <td>삭제된 기능과 변경된 백로그 순서를 로드맵 전반에 반영하기 위해</td>
      <td nowrap>Theo</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>수령 이력 기반 개인화 추천과 단체 선물 모임 관리를 로드맵 범위에서 삭제하고 받은 선물 리뷰를 MVP(PB-3)에 반영. 전체 백로그 번호를 우선순위 기준 체계로 갱신하고, 우선순위별 반영 메모·v3 구간 유의사항·중장기 확장 방향 섹션을 삭제</td>
      <td>프로덕트 백로그의 항목 변경과 재넘버링을 반영하고, 로드맵을 일정 중심으로 간결하게 유지하기 위해</td>
      <td nowrap>Emet</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>MVP 완료 기준의 "필터링"을 "우선순위 정렬"로 변경</td>
      <td>비선호 상품을 목록에서 제외하는 것이 아니라 추천 우선순위를 낮추는 방식으로 프로덕트 백로그가 정리되어, 완료 기준을 실제 구현 방식과 일치시키기 위해</td>
      <td nowrap>Emet</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>
        상세 로드맵을 부트캠프 공식 주차 일정 기준으로 재정렬.<br>
        MVP 개발 구간을 09/14~09/25, v2 개발 구간을 10/05~10/16으로 조정하고 공휴일 휴무를 완료 기준에 명시.<br>
        최종 배포를 11/06(11주차)로 앞당겨 v3 개발 구간에 통합하고, 12주차(11/09~11/13)를 문서 총 정리로 변경
      </td>
      <td>공식 주차 일정과 로드맵의 구간·내용이 어긋나 있어 실제 업무 기간에 맞추기 위해</td>
      <td nowrap>Emet</td>
    </tr>
    <tr>
      <td nowrap>2026.08.26</td>
      <td>3주차(09/07~09/11) 완료 기준을 실제 산출물 기준으로 구체화 — 설계 확정, FE/BE Git·GitHub·서버 세팅, 전체 API 스웨거, 린터·Semantic Release 적용, 디스콰이엇 홍보 내용 작성</td>
      <td>3주차 산출물이 확정되어 완료 기준을 실제 결과물과 일치시키기 위해</td>
      <td nowrap>Emet</td>
    </tr>
    <tr>
      <td nowrap>2026.08.27</td>
      <td>
        개인정보 이용동의(PB-1), 선물 이력 조회(PB-2) 신규 항목을 MVP 구간에 반영하고 이후
        백로그 번호를 전부 한 칸씩 재배정 (기존 PB-1~PB-6 → PB-3~PB-8).<br>
        분기 표의 2027년 2분기 "단체 선물 고도화" 서술을 삭제하고, v3 개발 목표를 "1개 기능
        동작"으로 축소, PB-7 체크포인트 표기를 삭제
      </td>
      <td>프로덕트 백로그에 신규 추가된 이용동의·이력조회 기능을 로드맵에 반영하고, 단체 선물 관련
      항목이 백로그에서 완전히 제외되어 관련 서술을 정리하기 위해</td>
      <td nowrap>Emet</td>
    </tr>
  </tbody>
</table>
