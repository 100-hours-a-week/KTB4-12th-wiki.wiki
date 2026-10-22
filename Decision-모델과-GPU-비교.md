# Decision 모델과 GPU 비교

분류·후보 선택·채점용 모델과 단일 GPU 실행 조건을 비교한다. **기준: 2026-10-22**

## 모델 비교

![공개 가중치 5종과 Jev·d1-ultra의 두 평가 지수 비교. 세부 수치는 아래 접힌 표 제공.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.png)

**우선 비교:** 9B 기준 **Elephant** · 자체 운영 **d3 양자화** · API 기준 **Jev 1.14** · API 대안 **d1-ultra**.

- **평가별 순위가 다르다.** Decider v1.2는 Jev 지수에서, Elephant는 AA 지수에서 상대보다 높다.
- **확인할 한계:** Elephant·Mammoth는 학습 데이터 중복 징후로 비공개 시험 하나가 제외됐다는 운영자 주석이 있다.

<details>
<summary>모델별 수치·라이선스·공식 링크</summary>

| 모델 | 규모 | 공개 방식·라이선스 | Jev 0.4.1 종합 ↑ | AA 지수 ↑ |
|---|---:|---|---:|---:|
| [Elephant-1](https://huggingface.co/baselabs/elephant-1) | 9B | MIT | 60.26 | 64.69 |
| [Decider v1.2](https://huggingface.co/perplexity-ai/pplx-decider-v1.2) | 27B | Apache-2.0 | 67.98 | 56.17 |
| [vLLM-SR d3](https://huggingface.co/vllm-sr/d3) | 27B | Apache-2.0 | 67.15 | — |
| [Mammoth-1](https://huggingface.co/baselabs/mammoth-1) | 27B | MIT | 68.44 | — |
| [Decider Flash v1.2](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.2) | 4B | Apache-2.0 | 54.29 | 50.15 |
| [Jev 1.14](https://docs.typesafe.ai/models) | 비공개 | 상용 API | 60.24 | 57.07 |
| [d1-ultra](https://www.liquid.ai/blog/d1-ultra) | 비공개 | 상용 API | — | 65.25 |

라이선스는 현재 공식 모델 카드 기준이다. 공개 가중치 5종은 HF 메타데이터와 파일 목록을 확인했다. `—`는 대응 평가 결과 미확인이다.

- **Elephant:** 9B 성능 기준. **Mammoth:** 같은 계열의 27B 비교군.
- **d3:** 텍스트·이미지·영상, 공식 FP8·INT4 패키지.
- **Decider v1.2:** 한 상태의 여러 질문을 함께 처리. 질문끼리 영향을 줄 수 있다.
- **Decider Flash:** 작은 4B 대조군. **Jev·d1-ultra:** 외부 API 대조군.

</details>

## GPU 비교

![L40S는 48GB·864GB/s, A100 40GB는 40GB·1555GB/s. 연산 형식, NVLink, MIG, 전력 비교.](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.png)

**용량·FP8 실행 여유는 L40S**, **대역폭·GPU 간 연결은 A100**. 이론 연산량만으로 실제 추론 속도를 정하지 않는다.

## 단일 GPU 실행 후보

| 목적 | 모델·형식 | 가중치 메모리¹ | 검토 환경 |
|---|---|---:|---|
| 9B 기준 | Elephant BF16 | 약 18.8GB | L40S 48GB / A100 40GB |
| 27B · FP8 | d3 FP8 | 약 31.9GB | **L40S 48GB** |
| 27B · INT4 | d3 W4A16 AWQ | 약 16.5GB | **A100 40GB / L40S 48GB** |
| 경량 비교 | Decider Flash BF16 | 약 9GB | 두 GPU에서 검토 |
| API 비교 | Jev `jev-1.14.0` / d1-ultra | 로컬 GPU 불필요 | 외부 API |

¹ 전체 실행 메모리가 아니다. 입력 길이·질문 수·배치에 따른 여유가 필요하다. 27B BF16은 약 52–55GB로, 두 GPU 한 장의 VRAM을 넘는다.

**미검증:** 한국어 업무 정확도·확률 보정·L40S/A100 지연·처리량. 위 조합은 실행 검토안이며, 실제 입력으로 확인 후 선택한다.

<details>
<summary>근거·조건·그림 원본</summary>

- **평가:** [Jev 0.4.1 점수](https://multimodalart-jev-decision-index.static.hf.space/data/v03.json) · [운영자 주석](https://multimodalart-jev-decision-index.static.hf.space/data/index.json) · [Artificial Analysis](https://artificialanalysis.ai/evaluations/artificial-analysis-decision-index). 출시 홍보 점수와 자체 재현 점수는 비교에서 제외했다.
- **GPU:** [NVIDIA L40S](https://www.nvidia.com/en-us/data-center/l40s/) · [NVIDIA A100 데이터시트](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf). A100 80GB 사양은 포함하지 않았다.
- **양자화:** [d3 FP8](https://huggingface.co/vllm-sr/d3-FP8) · [d3 INT4 AWQ](https://huggingface.co/vllm-sr/d3-W4A16-AWQ) · [실행 조건](https://vllm-sr.ai/docs/next/model-runtime/choose-a-model/). 개발사 공개 0.3 평가에서 BF16 65.45 → FP8 65.40 / AWQ 65.00. 종합 0.4.1 점수와 구분한다.
- **메모리:** d3 값은 개발사 런타임 보고값, Elephant·Flash는 공개 가중치 크기다. FP8은 NVIDIA CC 8.9 이상을 요구하며 A100용 형식이 아니다. INT4의 속도 향상은 보장하지 않는다.
- **Jev:** [버전·언어 지원](https://docs.typesafe.ai/models). 비교·재현 시 별칭 대신 `jev-1.14.0`으로 고정한다. 공식 문서도 비영어 업무의 자체 검증을 요구한다.
- **그림 원본 다운로드:** [모델 HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/models.html) · [GPU HTML](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/hardware.html) · [확인 데이터](https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-12th-wiki/assets/decision-gpu-20261022/evidence.json).

</details>
