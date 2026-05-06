# 생애주기 리스크 분석 프레임워크

**Nemotron-Personas-Korea × 한국 CB 통계 기반 금융 취약성 분석 파이프라인**

---

## 프로젝트 개요

기존 신용평가(CB)는 **현재 시점의 정량적 위험**만을 측정합니다.  
이 프로젝트는 여기에 **한국형 인간 Persona**와 **생애주기 맥락**을 결합하여:

> **"어떤 사람이, 왜, 언제 금융적으로 취약해지는가?"**

를 분석하는 5단계 프레임워크를 구현합니다.

---

## 5단계 파이프라인

```
[Step 1] Persona 생성          Nemotron-Personas-Korea 데이터셋 로드
             ↓
[Step 2] CB 금융 Grounding     연령대별 CB 통계 → 금융 필드 부여
             ↓
[Step 3] LLM 생애주기 해석     NVIDIA NIM → 맥락 텍스트 생성
             ↓
[Step 4] 그룹 취약성 분석      생애주기 × 혼인상태 × 다중채무 세그먼트
             ↓
[Step 5] 리스크 시뮬레이션     생애 이벤트별 리스크 변화 시뮬레이션
```

---

## Step 1. Persona 생성 (완료 — 데이터셋 기존 존재)

**데이터셋**: [nvidia/Nemotron-Personas-Korea](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea)

| 항목 | 내용 |
|------|------|
| 규모 | 100만 레코드, 17억 토큰 |
| 필드 | 26개 (인구통계 12 + 페르소나 서사 7 + 속성 6 + UUID 1) |
| 지역 | 전국 17개 시도, 252개+ 시군구 |
| 연령 | 19~100세 |
| 라이선스 | CC BY 4.0 |

**주요 필드**

```
age, sex, marital_status, family_type, occupation,
education_level, province, district,
professional_persona, family_persona, culinary_persona, ...
```

---

## Step 2. CB 금융 리스크 Grounding

한국 금융감독원·신용정보원 공개 통계를 기반으로 각 Persona에 금융 필드를 부여합니다.

### 연령대별 CB 통계

| 연령대 | 다중채무율 | 다중채무자 연체율 | 평균 대출잔액 |
|--------|-----------|----------------|-------------|
| 20대   | 8.5%      | 3.2%           | 3,500만원   |
| 30대   | 19.5%     | 6.8%           | 1억 8,500만원 |
| 40대   | 23.5%     | 7.5%           | 2억 1,000만원 |
| 50대   | 19.8%     | 8.9%           | 1억 5,000만원 |
| 60대   | 14.5%     | 9.2%           | 9,500만원   |
| 70대+  | 8.5%      | 6.1%           | 5,500만원   |

### 추가 조정 계수

- **직업군**: 공무원(×0.70) ~ 실업자(×1.60)
- **가족구조**: 자녀 있는 부부(×1.35), 1인 가구(×0.75)

### 생성 필드

```python
{
  "age_group": "30s",
  "life_cycle_stage": "family_expansion",
  "multi_debt_status": True,
  "multi_debt_default_probability": 0.0681,
  "estimated_credit_exposure": 185_000_000
}
```

---

## Step 3. LLM 기반 생애주기 맥락 해석

NVIDIA NIM API(`meta/llama-3.3-70b-instruct`)를 활용하여  
각 Financial Persona의 **금융 안정성 서사**를 생성합니다.

### 입력

```
나이, 혼인상태, 가족구조, 직업, 지역, 생애주기 단계,
다중채무 여부, 연체위험도, 추정 신용노출
```

### 출력

```json
{
  "financial_stability_profile": "안정적인 직장 기반 소득을 보유하고 있으나,
    자녀 양육과 주거비 부담이 동시에 존재하는 생애 단계로 해석된다.",
  "life_cycle_context": "family_expansion 단계에 해당하며,
    고정지출 증가 가능성이 높은 구간이다."
}
```

---

## Step 4. 그룹별 금융 취약성 분석

`life_cycle_stage × marital_status × multi_debt_status` 기준으로 그룹화하여  
**취약성 점수(Vulnerability Score)**를 산출합니다.

### 취약성 점수 산식

```
Vulnerability Score =
  0.50 × (평균 연체위험 / max) +
  0.30 × (다중채무 여부) +
  0.20 × (평균 신용노출 / max)
```

### 예시 결과

```
[1위] family_expansion / married / 다중채무O
  표본: 47명  |  평균연령: 36.2세
  평균 연체위험: 8.91%  (90th: 12.3%)
  평균 신용노출: 248,500,000원
  취약성 점수: 0.8821
```

---

## Step 5. 생애주기 리스크 시뮬레이션

10종 생애 이벤트가 발생할 때 연체위험과 신용노출 변화를 시뮬레이션합니다.

### 정의된 생애 이벤트

| 이벤트 | 연체위험 변화 | 신용노출 변화 |
|--------|-------------|-------------|
| 결혼 | -0.8% | +3,000만원 |
| 자녀 출산 | +1.2% | +3,000만원 |
| 주택 구매 | +1.5% | +2억 5,000만원 |
| 실직 | +8.5% | +1,500만원 |
| 창업/자영업 전환 | +2.5% | +8,000만원 |
| 은퇴 | +2.0% | -3,000만원 |
| 의료비 발생 | +1.8% | +2,500만원 |
| 금리 상승 | +1.0% | 0 |
| 이혼 | +3.0% | +2,000만원 |
| 재취업/소득 회복 | -4.0% | 0 |

### 대표 시나리오

| 시나리오 | 이벤트 시퀀스 |
|----------|-------------|
| 30대 결혼·주택·출산 | 결혼 → 주택 구매 → 자녀 출산 → 금리 상승 |
| 40대 자영업 전환 | 창업 → 금리 상승 → 자녀 출산 |
| 50대 실직·의료비 | 실직 → 의료비 → 금리 상승 |
| 60대 은퇴·의료비 | 은퇴 → 의료비 → 금리 상승 |

### 시뮬레이션 출력 예시

```
대상: 35세 / office_worker / married / couple_with_children
초기 연체위험:  6.81%  →  최종: 19.11%  (변화: +12.30%)
초기 신용노출:  185,000,000원  →  최종: 463,500,000원

[이벤트 타임라인]
결혼          ▼ 0.80%  →  6.01%  ( +30,000,000원)
주택 구매     ▲ 1.50%  →  7.51%  (+250,000,000원)
자녀 출산     ▲ 1.20%  →  8.71%  ( +30,000,000원)
금리 상승     ▲ 1.00%  →  9.71%  (         0원)
```

---

## 프로젝트 의의

| 기존 CB | 본 프로젝트 |
|--------|-----------|
| 현재 시점 정량 리스크 | 생애주기 기반 행동형 리스크 |
| 연령·소득 등 정형 데이터 | Persona + 생활 맥락 + 금융 데이터 |
| 개인 단위 평가 | 생애주기 세그먼트 분석 |
| 정적 신용평가 | 미래 취약성 시뮬레이션 |

---

## 파일 구조

```
nvidia/
├── config.py                    # API 키, 모델, 데이터셋 설정
├── cb_statistics.py             # 한국 CB 통계 데이터 및 조정 계수
├── step2_cb_grounding.py        # CB 금융 리스크 grounding 로직
├── step3_llm_interpretation.py  # NVIDIA NIM 기반 생애주기 텍스트 생성
├── step4_group_analysis.py      # 그룹별 취약성 점수 집계 및 리포트
├── step5_risk_simulation.py     # 생애 이벤트 시뮬레이션
├── pipeline.py                  # 전체 파이프라인 오케스트레이션
├── requirements.txt             # 패키지 의존성
└── README.md                    # 본 문서
```

---

## 실행 방법

### 1. 패키지 설치

```bash
pip install -r requirements.txt
```

### 2. LLM 없이 실행 (Step 2·4·5만 — API 키 불필요)

```bash
python pipeline.py 200
```

### 3. 전체 파이프라인 실행 (Step 3 LLM 포함)

```bash
# Windows PowerShell
$env:NVIDIA_API_KEY = "nvapi-xxxx"
python pipeline.py 200

# Linux / macOS
NVIDIA_API_KEY="nvapi-xxxx" python pipeline.py 200
```

`200` 은 샘플 수입니다. 생략 시 `config.py`의 `SAMPLE_SIZE` 기본값(200)을 사용합니다.

### 4. 결과 확인

실행 후 `output/financial_personas.parquet`에 최종 Financial Persona DataFrame이 저장됩니다.

```python
import pandas as pd
df = pd.read_parquet("output/financial_personas.parquet")
print(df[["age", "life_cycle_stage", "multi_debt_status",
          "multi_debt_default_probability", "estimated_credit_exposure"]].head())
```

---

## 의존성

| 패키지 | 용도 |
|--------|------|
| `datasets` | Nemotron-Personas-Korea HuggingFace 로드 |
| `pandas` | DataFrame 처리 |
| `numpy` | 통계적 샘플링 |
| `openai` | NVIDIA NIM API 호출 (OpenAI 호환) |
| `pyarrow` | Parquet 저장 |
