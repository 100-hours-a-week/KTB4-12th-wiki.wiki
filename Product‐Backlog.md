<html><head></head><body><h1>프로덕트 백로그</h1>
<h2>작성 기준</h2>
<ul>
<li>사용자 관점으로 문제와 기대 결과를 적습니다.</li>
<li>완료 조건은 확인할 수 있게 적습니다.</li>
<li>우선순위가 바뀌면 근거도 함께 남깁니다.</li>
</ul>
<h2>용어</h2>
<ul>
<li>발신자: 선물을 보내는 사람</li>
<li>수신자: 선물을 받는 사람</li>
<li>사용자: 발신자와 수신자를 아우르는 표현</li>
</ul>
<hr>
<h2>프로덕트 백로그 1</h2>
<blockquote>
<p>💡 <strong>PB1 — 개인정보 이용동의: 데이터 수집·활용 전제 조건</strong></p>
<p>사용자는 자신의 선물 이력·선호 정보가 어떻게 수집되고 활용되는지 알고, 이에 동의한 뒤 서비스를 이용하고 싶어 함.</p>
</blockquote>
<ul>
<li>우선순위: 높음</li>
<li>담당자: Full Stack</li>
<li>상태: 후속 검토</li>
</ul>
<h3>프로덕트 백로그 세부사항</h3>

 
--
회원가입 시 개인정보 수집·이용 항목(선물 이력, 선호·비선호 카테고리 등)과 목적을 안내한다.
사용자는 이용약관 및 개인정보 처리방침에 동의해야 회원가입을 완료할 수 있다.
동의하지 않을 경우 서비스 이용이 제한된다.
사용자는 이후에도 마이페이지 등에서 동의 내역을 확인할 수 있다.


<hr>
<h2>변경 기록</h2>
&lt;table&gt;
  &lt;thead&gt;
    &lt;tr&gt;
      &lt;th width="12%" nowrap&gt;변경일&lt;/th&gt;
      &lt;th width="33%"&gt;변경 내용&lt;/th&gt;
      &lt;th width="43%"&gt;변경 이유&lt;/th&gt;
      &lt;th width="12%" nowrap&gt;작성자&lt;/th&gt;
    &lt;/tr&gt;
  &lt;/thead&gt;
  &lt;tbody&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.24&lt;/td&gt;
      &lt;td&gt;아이데이션 기능 기준으로 백로그 초안 작성&lt;/td&gt;
      &lt;td&gt;프로젝트 착수&lt;/td&gt;
      &lt;td nowrap&gt;Dylan&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.24&lt;/td&gt;
      &lt;td&gt;v1 후보를 PB4의 상황 맞춤 추천 흐름으로 줄이고 조합·메시지를 분리&lt;/td&gt;
      &lt;td&gt;4~5주 차에 배포 가능한 MVP 범위를 검토하기 위해&lt;/td&gt;
      &lt;td nowrap&gt;전원 (잠정)&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.24&lt;/td&gt;
      &lt;td&gt;변경된 템플릿에 맞추어 백로그 초안 수정 작업&lt;/td&gt;
      &lt;td&gt;템플릿 변경&lt;/td&gt;
      &lt;td nowrap&gt;Neo&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.25&lt;/td&gt;
      &lt;td&gt;
        팀 우선순위 결정에 따라 PB 번호·순서를 재배정하고 우선순위를 갱신&lt;br&gt;
        (PB1·PB2 높음 / PB3·PB4 중간 / PB5~PB8 낮음)
      &lt;/td&gt;
      &lt;td&gt;팀 우선순위 논의 결과 반영&lt;/td&gt;
      &lt;td nowrap&gt;전원&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.26&lt;/td&gt;
      &lt;td&gt;PB1의 Anti-Wishlist 명칭을 비선호 카테고리로 변경&lt;/td&gt;
      &lt;td&gt;기능의 목적을 사용자가 직관적으로 이해할 수 있도록 명칭 구체화&lt;/td&gt;
      &lt;td nowrap&gt;Theo&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.26&lt;/td&gt;
      &lt;td&gt;기존 PB 7 삭제&lt;/td&gt;
      &lt;td&gt;기능 범위와 백로그 우선순위를 재검토하여 불필요한 항목 정리&lt;/td&gt;
      &lt;td nowrap&gt;Theo&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.26&lt;/td&gt;
      &lt;td&gt;
        백로그 3에 선호 카테고리 백로그를 추가하고&lt;br&gt;
        비선호 카테고리와 유사한 형식으로 세부사항 구성
      &lt;/td&gt;
      &lt;td&gt;사용자의 선호 정보를 추천 우선순위에 반영하기 위해&lt;/td&gt;
      &lt;td nowrap&gt;Theo&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.26&lt;/td&gt;
      &lt;td&gt;
        기존 PB2(수령 이력 기반 개인화 추천)를 삭제하고 이후 백로그 번호를 재배정.&lt;br&gt;
        단체 선물 후보 추천 항목을 진행 흐름(후보 제안 → 투표 → 대표 결정 → 결제 확인) 기준으로 정리하고,
        받은 선물 리뷰(별점과 후기 작성) 항목을 신규 추가.&lt;br&gt;
        전체 유저스토리를 작성 가이드라인 형식에 맞추어 통일하고 각 항목의 목적을 함께 표기.&lt;br&gt;
        전체 백로그를 우선순위 순으로 재정렬하여 번호를 다시 부여
      &lt;/td&gt;
      &lt;td&gt;PB2가 PB1(비선호)·PB2(선호)의 이력 기반 우선순위 조정과 내용이 겹쳐 중복으로 판단됨.&lt;br&gt;
      리뷰는 수신자의 선호 정보로 활용되어 이후 추천 품질을 높일 수 있어 별도 항목으로 추가함.&lt;br&gt;
      유저스토리 형식과 요구사항 위주 작성 가이드라인을 준수하기 위해 전체 문서를 정비함.&lt;br&gt;
      기획·설계 단계에서는 백로그 번호를 우선순위 순으로 맞추기로 팀에서 합의함&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.26&lt;/td&gt;
      &lt;td&gt;
        PB1의 "필요할 경우 대체 상품을 안내한다"를 삭제하고,
        PB1·PB2에 "우선순위를 반영해서 선물 상품 목록을 보여준다"를 추가
      &lt;/td&gt;
      &lt;td&gt;우선순위를 조정한 결과가 이미 추천 목록에 반영되므로 별도의 대체 상품 안내는 중복 기능으로 판단됨.
      PB1·PB2를 동일한 형식으로 맞추어 두 항목이 하나의 추천 우선순위 조정 흐름임을 명확히 함&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.27&lt;/td&gt;
      &lt;td&gt;
        강사진 피드백 반영: PB1의 유저스토리 인과관계를 발신자 관점(수신자의 비선호 카테고리를
        발신자가 볼 때 낮은 우선순위로 노출)으로 명확화. PB2·PB4의 유저스토리를 각각 수신자
        관점으로 정리. 단체 선물 후보 추천(PB7)을 프로덕트 백로그에서 제거. PB6에 다중 선물하기
        기능을 추가
      &lt;/td&gt;
      &lt;td&gt;프로젝트 모토(발신자의 선택 과정 노이즈 최소화, 수신자의 수령 만족도 극대화)에 맞추어
      각 항목이 두 축 중 어디에 속하는지 관점을 명확히 함. 팀에서 개인 간(1:1) 선물을 AI로
      특화하는 방향에 집중하기로 결정하여 단체 선물 관련 항목을 범위에서 제외함&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.27&lt;/td&gt;
      &lt;td&gt;
        PB4 세부사항의 "특정 기간"을 생일·기념일 전후 일주일 등으로 구체화하고,
        "수령 이력"을 PB1과 동일한 "선물 받은 상품 이력"으로 용어를 통일.
        중복 판단 근거를 "선물 받은 상품 이력에서 판단한다"로 명시
      &lt;/td&gt;
      &lt;td&gt;PB1과 PB4가 같은 데이터(선물 받은 상품 이력)를 서로 다른 조건(전체 이력 vs 특정 기간
      이력)으로 활용하는 별개 기능임을 문서상 명확히 구분하기 위해&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.27&lt;/td&gt;
      &lt;td&gt;
        용어에 "사용자: 발신자와 수신자를 아우르는 표현"을 추가.
        PB6의 "다중 선물하기 기능을 제공한다"에 "v3 개발에 여유가 있을 경우 추가하며,
        기본 범위는 조합 내 상품 개별 결제"라는 조건을 명시
      &lt;/td&gt;
      &lt;td&gt;세부사항에서 "사용자"가 발신자·수신자 중 누구를 가리키는지 불분명해 용어를 정의함.
      다중 선물하기가 v3 기본 범위가 아닌 여유 시 스트레치 목표임을 문서에 명확히 하기 위해&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td nowrap&gt;2026.08.27&lt;/td&gt;
      &lt;td&gt;
        개인정보 이용동의, 선물 이력 조회 항목을 신규 추가하여 최상단(PB1·PB2)에 배치하고,
        기존 PB1~PB6을 PB3~PB8로 재번호화
      &lt;/td&gt;
      &lt;td&gt;사용자 데이터를 수집·활용하는 PB1(비선호)·PB2(선호) 등이 동작하려면 이용동의가 선행되어야
      하고, 쌓인 선물 이력을 사용자가 직접 확인하는 기능이 백로그에 없어 추가함.
      백엔드 인력 병렬 투입이 가능해져 MVP 내 개발이 가능하다고 판단됨&lt;/td&gt;
      &lt;td nowrap&gt;Emet&lt;/td&gt;
    &lt;/tr&gt;
  &lt;/tbody&gt;
&lt;/table&gt;</body></html>