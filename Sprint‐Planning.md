# 스프린트 플래닝

## 기본 정보

- 스프린트 이름: 미정
- 기간: 미정
- 참여 인원: Emet, Dylan, Ava, Neo, Theo, Peter
- 스프린트 목표: 미정

## 작업일수

| 구분 | 날짜 | 작업일수 | 비고 |
| --- | --- | --- | --- |
| 플래닝 | 2026.08.24 | 1 | 아이데이션·기획 |
| 진행 | 미정 | 미정 | 스프린트 길이 미정 |
| 리뷰·회고 | 미정 | 미정 | |

## 플래닝 포커

| 우선순위 | 업무명 | 포인트 | 담당자 | 산정 이유 |
| --- | --- | --- | --- | --- |
| 1 | Anti-Wishlist / 이력 기반 개인화 | 미정 | AI | AI 개발 1순위 |
| 2 | 실시간 중복 선물 방지 | 미정 | Full Stack | 단체 선물과 맞물리는 조회·안내 |
| 3 | 단체 선물 (모임·투표·금액·공동 메시지) | 미정 | Full Stack | Backend 개발 1순위 |
| 4 | AI 상황 맞춤 추천·조합·메시지 카드 | 미정 | AI | AI 개발 2순위 |
| 5 | 인프라 설계 | 미정 | Cloud | 시즌 피크·AI 추론 병목 대비 |

## 합의 사항

- 완료 기준: 미정 (기능 우선순위는 AI: Anti-Wishlist → 추천, Backend: 단체 선물, Cloud: 인프라)
- 확인 방법: 미정
- 공유가 필요한 사항: [FigJam](https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&p=f&t=hVJiX9gNxQFQ9R81-0), [Figma](https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&p=f&t=yaH5LfWU0QRTDVjH-0), [Wiki](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki)

---
# Ava 수정본
<!-- obsidian --><h1 data-heading="스프린트 플래닝">스프린트 플래닝</h1>
<h2 data-heading="기본 정보">기본 정보</h2>
<ul>
<li><strong>스프린트 이름:</strong> Sprint 0 — 서비스 기획 및 기술 검증<br>
</li>
<li><strong>기간:</strong> 2026.08.24 ~ 2026.08.28<br>
</li>
<li><strong>참여 인원:</strong> Emet, Dylan, Ava, Neo, Theo, Peter<br>
</li>
<li><strong>스프린트 목표:</strong> 선잘알의 핵심 사용자 문제와 MVP 범위를 확정하고, AI·Full Stack·Cloud 각 파트가 다음 설계 단계로 넘어갈 수 있는 기준과 산출물을 만든다.<br>
</li>
</ul>
<hr>
<h2 data-heading="작업일수">작업일수</h2>

구분 | 날짜 | 작업일수 | 비고
-- | -- | -- | --
플래닝 | 2026.08.24 | 1일 | 아이데이션·문제 정의·기능 우선순위 합의
진행 | 2026.08.25 ~ 2026.08.27 | 3일 | 경쟁 서비스/API 조사, 유저스토리, 기술 가능성 검토
리뷰·회고 | 2026.08.28 | 1일 | 산출물 검토, MVP 범위 확정, 다음 스프린트 준비
합계 | 08.24 ~ 08.28 | 5일 | Sprint 0


<blockquote>
<p>Story Point는 <code>1 / 2 / 3 / 5 / 8</code>의 상대 난이도로 산정하며, <strong>개발 시간 자체가 아니라 복잡도·불확실성·작업량을 함께 고려</strong>한다.</p>
</blockquote>
<hr>
<h2 data-heading="이후 개발 우선순위">이후 개발 우선순위</h2>
<h3 data-heading="AI">AI</h3>
<ol>
<li><strong>수령 이력·Anti-Wishlist 기반 개인화 추천</strong></li>
<li><strong>상황 맞춤 선물 추천</strong></li>
<li><strong>예산 맞춤 선물 조합</strong></li>
<li><strong>선물 메시지 카드 생성</strong></li>
<li><strong>단체 선물 후보 추천</strong></li>
</ol>
<h3 data-heading="Full Stack">Full Stack</h3>
<ol>
<li>
<p><strong>단체 선물</strong></p>
<ul>
<li>모임 생성·참여<br>
</li>
<li>선물 후보 등록<br>
</li>
<li>투표<br>
</li>
<li>참여 금액 관리<br>
</li>
<li>공동 메시지<br>
</li>
</ul>
</li>
<li>
<p><strong>실시간 중복 선물 방지</strong></p>
</li>
<li>
<p><strong>Anti-Wishlist 및 수령 이력 관리</strong></p>
</li>
<li>
<p><strong>AI 추천 결과와 상품 UI 연동</strong></p>
</li>
</ol>
<h3 data-heading="Cloud">Cloud</h3>
<ol>
<li>초기 개발·배포 인프라 설계</li>
<li>CI/CD 및 개발환경 구성</li>
<li>로그·모니터링 기반 마련</li>
<li>이후 시즌·생일 피크 및 AI 추론 부하를 가정한 성능 검증</li>
</ol>
<hr>
<h2 data-heading="Sprint 0 완료 기준">Sprint 0 완료 기준</h2>
<ul>
<li>해결하려는 핵심 사용자 문제를 한 문장으로 설명할 수 있다.<br>
</li>
<li>MVP에 포함할 기능과 제외할 기능이 합의되어 있다.<br>
</li>
<li>Anti-Wishlist → 개인화 추천에 필요한 데이터가 정의되어 있다.<br>
</li>
<li>단체 선물의 핵심 사용자 흐름과 주요 상태가 정의되어 있다.<br>
</li>
<li>카카오 API에서 실제 연동 가능한 부분과 Mock이 필요한 부분이 구분되어 있다.<br>
</li>
<li>AI 입력 데이터와 응답 형식의 초안이 존재한다.<br>
</li>
<li>초기 시스템/인프라 구성도가 존재한다.<br>
</li>
<li><a href="https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&#x26;p=f&#x26;t=hVJiX9gNxQFQ9R81-0" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&#x26;p=f&#x26;t=hVJiX9gNxQFQ9R81-0" data-tooltip-position="top">FigJam</a>, <a href="https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&#x26;p=f&#x26;t=yaH5LfWU0QRTDVjH-0" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&#x26;p=f&#x26;t=yaH5LfWU0QRTDVjH-0" data-tooltip-position="top">Figma</a>, <a href="https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki" data-tooltip-position="top">Wiki</a>에 합의된 결과가 반영되어 있다.<br>
</li>
<li>다음 주 설계 Sprint에서 수행할 Product Backlog가 작성되어 있다.<br>
</li>
</ul>
<hr>
<h2 data-heading="확인 방법">확인 방법</h2>
<ul>
<li><strong>기획:</strong> 팀원 전원이 동일한 서비스 한 줄 정의와 MVP 범위를 설명할 수 있는지 확인<br>
</li>
<li><strong>Full Stack:</strong> 주요 사용자 흐름을 화면 → API → 데이터 상태 변화 기준으로 설명 가능<br>
</li>
<li><strong>AI:</strong> 예시 입력을 넣었을 때 필요한 Context와 기대 출력 Schema를 설명 가능<br>
</li>
<li><strong>Cloud:</strong> 개발·배포 환경과 각 컴포넌트의 연결 구조를 다이어그램으로 설명 가능<br>
</li>
<li><strong>팀 공통:</strong> Sprint Review에서 각 산출물을 직접 열어 확인<br>
</li>
</ul>
<hr>
<h2 data-heading="다음 스프린트 예정">다음 스프린트 예정</h2>
<h3 data-heading="Sprint 1 — 요구사항 및 시스템 설계">Sprint 1 — 요구사항 및 시스템 설계</h3>
<p><strong>2026.08.31 ~ 2026.09.04</strong></p>
<ul>
<li>유저스토리 구체화<br>
</li>
<li>Product Backlog 확정<br>
</li>
<li>ERD 초안<br>
</li>
<li>API 명세 초안<br>
</li>
<li>AI 데이터 계약 정의<br>
</li>
<li>화면 흐름 구체화<br>
</li>
<li>인프라 구성 구체화<br>
</li>
</ul>
<h3 data-heading="Sprint 2 — 상세 설계">Sprint 2 — 상세 설계</h3>
<p><strong>2026.09.07 ~ 2026.09.11</strong></p>
<ul>
<li>Figma 주요 화면 확정<br>
</li>
<li>API·ERD 보완<br>
</li>
<li>AI Prompt/Input/Output 구조 확정<br>
</li>
<li>인프라·CI/CD 설계 확정<br>
</li>
<li>4주차 MVP 개발 진입 준비<br>
</li>
</ul>
<hr>
<h2 data-heading="공유 문서">공유 문서</h2>
<ul>
<li><a href="https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&#x26;p=f&#x26;t=hVJiX9gNxQFQ9R81-0" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&#x26;p=f&#x26;t=hVJiX9gNxQFQ9R81-0" data-tooltip-position="top">FigJam</a><br>
</li>
<li><a href="https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&#x26;p=f&#x26;t=yaH5LfWU0QRTDVjH-0" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&#x26;p=f&#x26;t=yaH5LfWU0QRTDVjH-0" data-tooltip-position="top">Figma</a><br>
</li>
<li><a href="https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki" class="external-link" target="_blank" rel="noopener nofollow" aria-label="https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki" data-tooltip-position="top">Wiki</a></li>
</ul># 스프린트 플래닝

## 기본 정보

- **스프린트 이름:** Sprint 0 — 서비스 기획 및 기술 검증
    
- **기간:** 2026.08.24 ~ 2026.08.28
    
- **참여 인원:** Emet, Dylan, Ava, Neo, Theo, Peter
    
- **스프린트 목표:** 선잘알의 핵심 사용자 문제와 MVP 범위를 확정하고, AI·Full Stack·Cloud 각 파트가 다음 설계 단계로 넘어갈 수 있는 기준과 산출물을 만든다.
    

---

## 작업일수

|구분|날짜|작업일수|비고|
|---|---|--:|---|
|플래닝|2026.08.24|1일|아이데이션·문제 정의·기능 우선순위 합의|
|진행|2026.08.25 ~ 2026.08.27|3일|경쟁 서비스/API 조사, 유저스토리, 기술 가능성 검토|
|리뷰·회고|2026.08.28|1일|산출물 검토, MVP 범위 확정, 다음 스프린트 준비|
|**합계**|**08.24 ~ 08.28**|**5일**|Sprint 0|

---

## 이번 스프린트 플래닝 포커

|우선순위|업무명|포인트|담당자|산정 이유|
|---|---|--:|---|---|
|1|핵심 사용자 문제·서비스 가치 정의|3|전원|이후 모든 기능 설계의 기준|
|2|핵심 기능 및 MVP 범위 확정|5|전원|기능 과다 개발 방지를 위해 반드시 선행|
|3|카카오 API 및 상품 데이터 활용 가능 범위 조사|5|Full Stack|실제 연동/Mock 범위를 조기에 확정해야 함|
|4|Anti-Wishlist·수령 이력 기반 추천 구조 조사|5|AI / Full Stack|AI 1순위 기능의 데이터 요구사항 확인 필요|
|5|단체 선물 사용자 흐름 및 상태 정의|5|Full Stack|Backend 1순위 기능 설계를 위한 선행 작업|
|6|AI 입력·출력 및 추천 Context 초안|3|AI|관계·상황·예산·이력 데이터 구조 확정 필요|
|7|초기 인프라 구조 및 배포 환경 초안|3|Cloud|이후 개발 환경과 배포 기준 마련|
|8|FigJam·Figma·Wiki 산출물 통합|3|전원|다음 스프린트에서 동일한 기준으로 개발하기 위함|

> Story Point는 `1 / 2 / 3 / 5 / 8`의 상대 난이도로 산정하며, **개발 시간 자체가 아니라 복잡도·불확실성·작업량을 함께 고려**한다.

---

## 이후 개발 우선순위

### AI

1. **수령 이력·Anti-Wishlist 기반 개인화 추천**
    
2. **상황 맞춤 선물 추천**
    
3. **예산 맞춤 선물 조합**
    
4. **선물 메시지 카드 생성**
    
5. **단체 선물 후보 추천**
    

### Full Stack

1. **단체 선물**
    
    - 모임 생성·참여
        
    - 선물 후보 등록
        
    - 투표
        
    - 참여 금액 관리
        
    - 공동 메시지
        
2. **실시간 중복 선물 방지**
    
3. **Anti-Wishlist 및 수령 이력 관리**
    
4. **AI 추천 결과와 상품 UI 연동**
    

### Cloud

1. 초기 개발·배포 인프라 설계
    
2. CI/CD 및 개발환경 구성
    
3. 로그·모니터링 기반 마련
    
4. 이후 시즌·생일 피크 및 AI 추론 부하를 가정한 성능 검증
    

---

## Sprint 0 완료 기준

-  해결하려는 핵심 사용자 문제를 한 문장으로 설명할 수 있다.
    
-  MVP에 포함할 기능과 제외할 기능이 합의되어 있다.
    
-  Anti-Wishlist → 개인화 추천에 필요한 데이터가 정의되어 있다.
    
-  단체 선물의 핵심 사용자 흐름과 주요 상태가 정의되어 있다.
    
-  카카오 API에서 실제 연동 가능한 부분과 Mock이 필요한 부분이 구분되어 있다.
    
-  AI 입력 데이터와 응답 형식의 초안이 존재한다.
    
-  초기 시스템/인프라 구성도가 존재한다.
    
-  [[FigJam](https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&p=f&t=hVJiX9gNxQFQ9R81-0)](https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&p=f&t=hVJiX9gNxQFQ9R81-0), [[Figma](https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&p=f&t=yaH5LfWU0QRTDVjH-0)](https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&p=f&t=yaH5LfWU0QRTDVjH-0), [[Wiki](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki)](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki)에 합의된 결과가 반영되어 있다.
    
-  다음 주 설계 Sprint에서 수행할 Product Backlog가 작성되어 있다.
    

---

## 확인 방법

- **기획:** 팀원 전원이 동일한 서비스 한 줄 정의와 MVP 범위를 설명할 수 있는지 확인
    
- **Full Stack:** 주요 사용자 흐름을 화면 → API → 데이터 상태 변화 기준으로 설명 가능
    
- **AI:** 예시 입력을 넣었을 때 필요한 Context와 기대 출력 Schema를 설명 가능
    
- **Cloud:** 개발·배포 환경과 각 컴포넌트의 연결 구조를 다이어그램으로 설명 가능
    
- **팀 공통:** Sprint Review에서 각 산출물을 직접 열어 확인
    

---

## 다음 스프린트 예정

### Sprint 1 — 요구사항 및 시스템 설계

**2026.08.31 ~ 2026.09.04**

- 유저스토리 구체화
    
- Product Backlog 확정
    
- ERD 초안
    
- API 명세 초안
    
- AI 데이터 계약 정의
    
- 화면 흐름 구체화
    
- 인프라 구성 구체화
    

### Sprint 2 — 상세 설계

**2026.09.07 ~ 2026.09.11**

- Figma 주요 화면 확정
    
- API·ERD 보완
    
- AI Prompt/Input/Output 구조 확정
    
- 인프라·CI/CD 설계 확정
    
- 4주차 MVP 개발 진입 준비
    

---

## 공유 문서

- [[FigJam](https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&p=f&t=hVJiX9gNxQFQ9R81-0)](https://www.figma.com/board/L4LUWjw9IG4fwzt1yDGjTZ/KTB4-Team12-%EA%B8%B0%ED%9A%8D-idea-draft-?node-id=0-1&p=f&t=hVJiX9gNxQFQ9R81-0)
    
- [[Figma](https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&p=f&t=yaH5LfWU0QRTDVjH-0)](https://www.figma.com/design/Pf6DvdFK01a90F6Gw5FglO/KTB4-Team12?node-id=7223-21707&p=f&t=yaH5LfWU0QRTDVjH-0)
    
- [[Wiki](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki)](https://github.com/100-hours-a-week/KTB4-12th-wiki/wiki)