분류나 후보 선택에 쓸 Decision 모델과, Modal에서 빌릴 GPU를 함께 살펴봤어요. **2026-10-22 기준**이에요.

## 모델 비교

![공개 가중치 5종과 Jev·d1-ultra의 두 평가 지수 비교. 세부 수치는 아래 접힌 표 제공.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.png)

먼저 **Elephant 9B와 d3 27B 양자화 버전**을 써보고, **Jev 1.14·d1-ultra API**와 비교해보면 좋겠어요.

Decider v1.2와 Elephant의 순위는 평가에 따라 뒤바뀌어요. 우리 업무에서는 어느 쪽이 나은지 한국어 입력으로 확인해봐야 해요.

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

공개 모델 5종은 현재 Hugging Face에서 가중치를 받을 수 있어요. 라이선스도 각 공식 모델 카드에서 확인했어요.

- Elephant는 9B, Mammoth는 같은 계열의 27B 모델이에요.
- d3는 텍스트·이미지·영상을 받고, 공식 FP8·INT4 버전도 제공해요.
- Decider v1.2는 여러 질문을 한 번에 보낼 수 있어요. 질문을 묶는 방식에 따라 답이 달라질 수 있어요.
- Decider Flash 4B는 더 작은 모델로도 충분한지 볼 때 함께 비교하면 좋아요.

Jev와 AA는 서로 다른 평가라 각 열 안에서 비교하면 돼요. Elephant·Mammoth는 학습 데이터 중복 징후 때문에 Jev의 비공개 시험 하나가 점수에서 빠졌다는 운영자 설명도 있어요.

</details>

## GPU 비교

![Modal GPU 요금은 A10 약 1.10달러/시간, L40S 약 1.95달러/시간, A100 40GB 약 2.10달러/시간. 메모리는 각각 24GB, 48GB, 40GB이고 대역폭은 600GB/s, 864GB/s, 1555GB/s. L40S는 FP8 지원.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.png)

**작게 시작할 땐 A10, 27B FP8을 쓰려면 L40S**가 좋아 보여요. A10은 저렴한 대신 24GB라 입력 길이와 배치를 작게 잡아야 해요. L40S는 48GB에 FP8을 지원하고, A100 40GB는 메모리 대역폭이 가장 커요.

[Modal GPU 요금](https://modal.com/pricing)은 초 단위로 계산해요. CPU·메모리 사용료는 별도로 붙어요.

## 한 장에 올려볼 모델

| 용도 | 모델·형식 | 메모리 참고값 | GPU |
|---|---|---:|---|
| 9B부터 시작 | Elephant BF16 | 약 18.8GB | A10 / L40S / A100 40GB |
| 27B · FP8 | d3 FP8 | 약 31.9GB | **L40S 48GB** |
| 27B · INT4 | d3 W4A16 AWQ | 약 16.5GB | A10 / L40S / A100 40GB |
| 더 작게 시작 | Decider Flash BF16 | 약 9GB | A10 / L40S / A100 40GB |
| API와 비교 | Jev `jev-1.14.0` / d1-ultra | 직접 GPU를 빌릴 필요 없음 | 외부 API |

27B BF16은 약 52~55GB라 세 GPU 모두 한 장에 담기 어려워요. **27B는 FP8이나 INT4 버전부터** 보면 돼요. A10의 Elephant BF16·d3 INT4는 짧은 입력과 작은 배치로 메모리 여유를 확인하며 시작하면 좋아요.

### 27B 시작 시간

27B를 띄울 때는 아래 정도 기다릴 수 있다고 보고 준비하면 좋아요.

| 첫 실행 | 스냅샷 적용 시 |
|---:|---:|
| **약 8분** | **약 60초** |

<details>
<summary>출처와 실행 조건</summary>

- 평가 점수는 [Jev 0.4.1](https://multimodalart-jev-decision-index.static.hf.space/data/v03.json)과 [Artificial Analysis](https://artificialanalysis.ai/evaluations/artificial-analysis-decision-index)에서 가져왔어요. 학습 데이터 관련 설명은 [Jev 운영자 주석](https://multimodalart-jev-decision-index.static.hf.space/data/index.json)에 있어요.
- GPU 사양은 [NVIDIA A10](https://www.nvidia.com/en-us/data-center/products/a10-gpu/), [L40S](https://www.nvidia.com/en-us/data-center/l40s/), [A100 40GB 데이터시트](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf)를 봤어요. 연산량은 제조사 최대값이고, Sparse는 구조적 희소성을 적용했을 때의 수치예요.
- [Modal 공식 가격](https://modal.com/pricing)은 A10 $0.000306/초, L40S $0.000542/초, A100 40GB $0.000583/초예요. 도표는 GPU 한 장의 기본 GPU Tasks 요금을 시간당으로 환산해 반올림했어요.
- 메모리는 d3의 경우 개발사 런타임 보고값, Elephant·Flash는 가중치 크기예요. 실제 실행에는 입력 길이와 배치에 맞춰 여유가 더 필요해요. [d3 FP8](https://huggingface.co/vllm-sr/d3-FP8) · [d3 INT4 AWQ](https://huggingface.co/vllm-sr/d3-W4A16-AWQ) · [실행 조건](https://vllm-sr.ai/docs/next/model-runtime/choose-a-model/).
- d3 공개 0.3 평가에서 BF16은 65.45, FP8은 65.40, AWQ는 65.00이었어요. 위 도표의 0.4.1 점수와는 별개예요. FP8은 NVIDIA CC 8.9 이상이 필요해 L40S에서 사용할 수 있어요.
- 27B 시작 시간은 팀의 운영 예상치를 반영했어요. [Modal 스냅샷](https://modal.com/docs/guide/memory-snapshots)은 초기화한 상태를 저장해 다음 시작에 활용하는 기능이에요.
- [vLLM 양자화 지원표](https://docs.vllm.ai/en/latest/features/quantization/)에서 Ampere는 AWQ를 지원해요. A10의 d3 INT4는 메모리와 형식을 바탕으로 고른 실행 후보예요.
- 한국어 정확도와 세 GPU의 속도는 아직 직접 측정하지 않았어요. Jev를 비교할 때는 [공식 모델 문서](https://docs.typesafe.ai/models)의 버전 이름 `jev-1.14.0`을 사용하면 돼요.
- 그림 원본: [모델 HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.html) · [GPU HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.html) · [확인 데이터](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/evidence.json).

</details>
