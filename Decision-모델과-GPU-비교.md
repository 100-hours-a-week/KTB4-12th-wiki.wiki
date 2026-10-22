분류·후보 선택용 Decision 모델과 Modal GPU 비교. **2026-10-22 기준**

## 모델 비교

![공개 가중치 5종과 Jev·d1-ultra의 두 평가 지수 비교. 세부 수치는 아래 접힌 표 제공.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.png)

주요 비교 후보는 **Elephant 9B·d3 27B 양자화 버전**과 **Jev 1.14·d1-ultra API**다.

Decider v1.2와 Elephant는 평가에 따라 순위가 바뀐다. 최종 선택은 실제 한국어 입력으로 비교한 뒤 정한다.

<details>
<summary>모델별 수치·라이선스·공식 링크</summary>

| 모델 | 규모 | 공개 방식·라이선스 | Jev 0.4.1 종합 ↑ | AA 지수 ↑ |
|---|---:|---|---:|---:|
| [Elephant-1](https://huggingface.co/baselabs/elephant-1) | 9B | MIT | 60.26 | 64.69 |
| [Decider v1.2](https://huggingface.co/perplexity-ai/pplx-decider-v1.2) | 27B | Apache-2.0 | 67.98 | 56.17 |
| [vLLM-SR d3](https://huggingface.co/vllm-sr/d3) | 27B | Apache-2.0 | 67.15 | 미확인 |
| [Mammoth-1](https://huggingface.co/baselabs/mammoth-1) | 27B | MIT | 68.44 | 미확인 |
| [Decider Flash v1.2](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.2) | 4B | Apache-2.0 | 54.29 | 50.15 |
| [Jev 1.14](https://docs.typesafe.ai/models) | 비공개 | 상용 API | 60.24 | 57.07 |
| [d1-ultra](https://www.liquid.ai/blog/d1-ultra) | 비공개 | 상용 API | 미확인 | 65.25 |

공개 모델 5종은 Hugging Face에서 가중치를 받을 수 있다. 라이선스는 각 공식 모델 카드 기준이다.

- Elephant는 9B, Mammoth는 같은 계열의 27B 모델이다.
- d3는 텍스트·이미지·영상을 지원하며, 공식 FP8·INT4 버전을 제공한다.
- Decider v1.2는 여러 질문을 한 번에 처리한다. 질문을 묶는 방식에 따라 답이 달라질 수 있다.
- Decider Flash 4B는 작은 모델로도 충분한지 확인할 때 비교할 수 있다.

Jev와 AA는 서로 다른 평가이므로 각 열 안에서 비교한다. Jev 운영자는 Elephant·Mammoth의 학습 데이터 중복 징후로 비공개 시험 하나를 점수에서 제외했다고 설명한다.

</details>

## GPU 비교

![Modal GPU 요금은 A10 약 1.10달러/시간, L40S 약 1.95달러/시간, A100 40GB 약 2.10달러/시간. 메모리는 각각 24GB, 48GB, 40GB이고 대역폭은 600GB/s, 864GB/s, 1555GB/s. L40S는 FP8 지원.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.png)

비용을 줄여 시작하려면 **A10**, 27B FP8이 필요하면 **L40S**가 우선 후보다. A10은 24GB라 입력 길이와 배치를 작게 잡아야 한다. A100 40GB는 세 GPU 중 메모리 대역폭이 가장 크다.

[Modal GPU 요금](https://modal.com/pricing)은 초 단위로 계산하며, CPU·메모리 사용료는 별도다.

## 단일 GPU 실행 후보

| 용도 | 모델·형식 | 메모리 참고값 | GPU |
|---|---|---:|---|
| 9B 비교 | Elephant BF16 | 약 18.8GB | A10 / L40S / A100 40GB |
| 27B · FP8 | d3 FP8 | 약 31.9GB | **L40S 48GB** |
| 27B · INT4 | d3 W4A16 AWQ | 약 16.5GB | A10 / L40S / A100 40GB |
| 4B 비교 | Decider Flash BF16 | 약 9GB | A10 / L40S / A100 40GB |
| API 비교 | Jev `jev-1.14.0` / d1-ultra | 해당 없음 | 외부 API |

27B BF16은 약 52~55GB로 단일 GPU 메모리를 넘는다. **27B는 FP8 또는 INT4**가 필요하다. A10에서 Elephant BF16·d3 INT4를 실행할 때는 짧은 입력과 작은 배치부터 메모리 사용량을 확인한다.

### 27B 예상 시작 시간

| 첫 실행 | 스냅샷 적용 시 |
|---:|---:|
| **약 8분** | **약 60초** |

<details>
<summary>출처와 실행 조건</summary>

- 평가 점수: [Jev 0.4.1](https://multimodalart-jev-decision-index.static.hf.space/data/v03.json) · [Artificial Analysis](https://artificialanalysis.ai/evaluations/artificial-analysis-decision-index). 학습 데이터 관련 설명은 [Jev 운영자 주석](https://multimodalart-jev-decision-index.static.hf.space/data/index.json)에 있다.
- GPU 사양: [NVIDIA A10](https://www.nvidia.com/en-us/data-center/products/a10-gpu/) · [L40S](https://www.nvidia.com/en-us/data-center/l40s/) · [A100 40GB 데이터시트](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf). 연산량은 제조사 최대값이며, Sparse는 구조적 희소성을 적용한 수치다.
- [Modal 공식 가격](https://modal.com/pricing)은 A10 $0.000306/초, L40S $0.000542/초, A100 40GB $0.000583/초다. 도표는 GPU 한 장의 기본 GPU Tasks 요금을 시간당으로 환산해 반올림했다.
- 메모리는 d3의 경우 개발사 런타임 보고값, Elephant·Flash는 가중치 크기다. 실제 실행에는 입력 길이와 배치에 따른 추가 여유가 필요하다. [d3 FP8](https://huggingface.co/vllm-sr/d3-FP8) · [d3 INT4 AWQ](https://huggingface.co/vllm-sr/d3-W4A16-AWQ) · [실행 조건](https://vllm-sr.ai/docs/next/model-runtime/choose-a-model/).
- d3 공개 0.3 평가 점수는 BF16 65.45, FP8 65.40, AWQ 65.00으로, 도표의 0.4.1 점수와는 별개다. FP8은 NVIDIA CC 8.9 이상이 필요하며 L40S가 이를 지원한다.
- 27B 시작 시간은 팀의 운영 예상치다. [Modal 스냅샷](https://modal.com/docs/guide/memory-snapshots)은 초기화한 상태를 저장해 다음 시작에 활용한다.
- [vLLM 양자화 지원표](https://docs.vllm.ai/en/latest/features/quantization/)에서 Ampere는 AWQ를 지원한다. A10의 d3 INT4는 메모리와 형식을 바탕으로 선정한 실행 후보다.
- 한국어 정확도와 세 GPU의 속도는 직접 측정하지 않았다. Jev 비교에는 [공식 모델 문서](https://docs.typesafe.ai/models)의 버전 이름 `jev-1.14.0`을 사용한다.
- 그림 원본: [모델 HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.html) · [GPU HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.html) · [확인 데이터](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/evidence.json).

</details>
