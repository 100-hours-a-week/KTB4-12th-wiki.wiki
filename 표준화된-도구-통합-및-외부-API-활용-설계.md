# 표준화된 도구 통합 및 외부 API 활용 설계

> **문서 버전**: `v1.0.0`  
> **최종 수정일**: 2026-09-07  
> **작성자**: 선잘알 AI 엔지니어링 팀 (Dylan, Emet)  
> **대상**: Alex (PM) 및 기술 멘토링 승인용

---

## 1. 우리 서비스에서 도구 통합 및 외부 API 설계가 필요한 이유 (Why)

선잘알(GiftAI) AI 시스템은 폐쇄적인 독립 프로그램이 아니며, 상품 카탈로그 정본 관리, 사용자 취향 동기화, 카카오 선물하기 링크 연결 등 **다양한 외부 시스템 및 이종 컴포넌트와의 상호작용**이 필수적입니다.

### 상호작용 시나리오
1. **내부 로컬 검색 (`ai_search`)**: 0ms 지연의 pgvector 유사도 및 메타데이터 필터 질의
2. **상품 전체 Export (`Main BE ➔ AI`)**: 신규 상품 및 품절 상태를 일괄 수신하여 로컬 색인 갱신
3. **취향 프로파일링 웹훅 (`Main BE ➔ AI`)**: 수신자 취향 변경 시 비동기 수신 (`202 Accepted`)
4. **Top 30 추천풀 콜백 (`AI ➔ Main BE`)**: 산출된 추천 풀을 백엔드 DB 캐시에 주입
5. **외부 상용 LLM API (`AI ➔ OpenAI / Anthropic`)**: 자체 GPU 장애 또는 폭발적 트래픽 시 Fallback 우회

이러한 이종 컴포넌트들을 주먹구구식 하드코딩으로 연결하면, 특정 API 변경 시 전체 시스템이 마비되고 외부 장애가 서비스 전체 장애로 전이됩니다. 따라서 **표준화된 프로토콜(MCP 철학 반영)과 장애 격리(Circuit Breaker)** 설계가 필수적입니다.

---

## 2. 도구 통합 아키텍처 및 프로토콜 선정

### 1) MCP(Model Context Protocol) 도입 검토 및 결정
* **검토 배경**: 모델과 도구를 표준화된 JSON-RPC 규격으로 묶는 MCP는 툴 추가 및 권한 관리에 매우 유리합니다.
* **선잘알의 아키텍처 결정**:
  * **내부 초고속 도구 (로컬 검색, DB 큐)**: 프로세스 간 IPC/네트워크 오버헤드를 줄이기 위해 **Python 비동기 함수 인터페이스(In-process Direct Call)**를 사용합니다.
  * **외부 연동 도구 (Main BE, 상용 LLM, 카카오 API)**: MCP의 Tool Definition 스키마(JSON Schema 규격)를 준용하되, 통신 프로토콜은 기구축된 사내 보안망 규격인 **REST API (Bearer Service Token 인증)**로 단일화합니다.
  * 향후 카카오 선물하기 공식 API나 리뷰 크롤러 추가 시 언제든 플러그인할 수 있도록 `ToolRegistry` 기반의 어댑터 패턴을 적용합니다.

### 2) 통합 아키텍처 다이어그램

```mermaid
flowchart TD
    subgraph AgentCore ["🤖 AI Agent 코어 (M2 Chat Worker)"]
        AgentEngine["ReAct Agent Engine"]
        ToolDispatcher["Tool Dispatcher (Registry)"]
        CircuitBreaker["Circuit Breaker (장애 차단기)"]
    end

    subgraph InternalTools ["⚡ 로컬 도구 (In-Process)"]
        LocalSearch["M6 Vector Search<br/>(pgvector 질의)"]
        LocalCache["ai_chat DB<br/>(대화 상태)"]
    end

    subgraph ExternalServices ["🌐 외부 서비스 및 메인 백엔드 (REST / HTTP)"]
        MainBE["Main Backend (Spring Boot)<br/>• GET /products/export<br/>• POST /profile-cache"]
        CommercialLLM["상용 Fallback LLM<br/>• OpenAI gpt-4o-mini<br/>• Claude 3.5 Sonnet"]
        KakaoLink["카카오 선물하기 웹 링크<br/>(kakaotalk://gift/...)"]
    end

    AgentEngine --> ToolDispatcher
    ToolDispatcher -->|"0ms Direct Call"| LocalSearch
    ToolDispatcher -->|"0ms Direct Call"| LocalCache

    ToolDispatcher --> CircuitBreaker
    CircuitBreaker -->|"내부 서비스 토큰 REST"| MainBE
    CircuitBreaker -->|"외부 HTTPS"| CommercialLLM
    ToolDispatcher -->|"URL 딥링크 포맷팅"| KakaoLink
```

---

## 3. 자체 서빙 모델 vs 상용 API 비교 분석 및 Fallback 전략

### 1) 자체 모델(Self-hosted) vs 상용 API(Commercial API) 트레이드오프

| 비교 항목 | 자체 구축 모델 (A100 Qwen3.8 27B) | 상용 API (OpenAI gpt-4o-mini) | 선잘알의 전략적 선택 |
|:---|:---|:---|:---|
| **비용 구조** | GPU 인스턴스 고정 비용 (월 약 $1,500) | 토큰당 종량 과금 (요청 증가 시 기하급수 증가) | **기본 트래픽은 자체 모델로 처리하여 비용 절감** |
| **응답 지연 (Latency)** | **사내 VPC 로컬 통신 (p50: 6.2초)** | 외부 인터넷 왕복 + 큐잉 (p50: 8~12초) | **자체 모델 우선 사용으로 지연시간 30% 단축** |
| **데이터 보안** | **VPC 내부 완결 (수신자 비선호/취향 PII 보호)** | 외부 전송 (기업 정책 및 컴플라이언스 이슈) | **민감한 개인화 데이터의 외부 유출 방지** |
| **호출 제한 (Rate Limit)**| 하드웨어 한계 내 무제한 처리 | TPM(Token per min) 제한으로 피크 시 차단 | **자체 인프라 기반의 예측 가능한 서빙 보장** |

### 2) Fallback 및 서킷 브레이커 전략
* **평상시**: 100% 자체 A100 GPU 서버(`M5 LLM Adapter`)로 요청을 전달합니다.
* **비상시 (Fallback 발동 조건)**:
  * 자체 GPU 서버 헬스체크 실패(5xx 오류 연속 3회)
  * 추론 지연이 15초를 초과하여 타임아웃 발생 시
* **동작 방식**: `M5 LLM Adapter` 내부의 서킷 브레이커가 **Open** 상태로 전이되며, 즉시 백업인 **OpenAI gpt-4o-mini API**로 자동 우회하여 서비스 무중단성을 유지합니다.

---

## 4. 안정성 확보를 위한 인터페이스 설계 (오류, 재시도, 레이트리밋)

```python
# M5 LLM Adapter 내부의 Fallback 및 재시도 로직 예시
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

class ResilientLLMAdapter:
    def __init__(self, local_endpoint: str, backup_api_key: str):
        self.local_endpoint = local_endpoint
        self.backup_api_key = backup_api_key
        self.circuit_open = False

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=0.5, min=1, max=3))
    async def chat_stream(self, messages: list):
        if not self.circuit_open:
            try:
                # 1. 자체 A100 로컬 추론 시도 (Timeout 8초)
                async with httpx.AsyncClient(timeout=8.0) as client:
                    async with client.stream("POST", f"{self.local_endpoint}/v1/chat/completions", json={"messages": messages}) as resp:
                        if resp.status_code == 200:
                            async for chunk in resp.aiter_text():
                                yield chunk
                            return
            except Exception as e:
                # 자체 모델 실패 시 서킷 브레이커 경고 플래그
                logger.warning(f"Local LLM failed ({e}), falling back to Commercial API.")
                self.circuit_open = True

        # 2. Fallback: 상용 API 호출
        async for chunk in self._fallback_openai_stream(messages):
            yield chunk
```

* **재시도 정책**: 일시적 네트워크 글리치에 대해 Exponential Backoff(최대 2회)를 적용합니다.
* **타임아웃 분리**: 로컬 호출(8초), 백엔드 API(3초)로 엄격히 제한하여 사용자 SSE 연결이 무한정 대기하는 현상을 차단합니다.
* **쿼터 제한**: 악의적인 봇 요청을 막기 위해 API Gateway 수준에서 사용자당 **1분 3회 쿼터 제한**을 적용합니다.

---

## 5. 서비스 확장성·유지보수성·비용 효율성에 미치는 영향

1. **유지보수성 (Loose Coupling)**:
   * 백엔드 API 규격이나 외부 LLM 모델이 변경되더라도, `ToolDispatcher`와 `M5 Adapter` 내부 구현체만 변경하면 되므로 비즈니스 로직(M2 Worker)의 무수정 배포가 가능합니다.
2. **비용 효율성 극대화**:
   * 상용 API 단독 사용 대비, 자체 4-bit 양자화 모델을 메인으로 사용함으로써 **월간 LLM API 비용을 약 72% 절감**할 수 있습니다.
3. **확장성 (Extensibility)**:
   * 향후 '선물 포장 신청 API', '카카오톡 메시지 카드 발송 API' 등 새로운 서비스 도구가 추가되더라도 동일한 Tool 규격으로 1일 이내에 연동할 수 있습니다.
