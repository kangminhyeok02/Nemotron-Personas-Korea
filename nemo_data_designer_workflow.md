# NeMo Data Designer: 4-Step Workflow 코드 기반 설명

## 개요

NeMo Data Designer는 **Configure → Design → Preview → Create** 4단계로 고품질 합성 데이터를 생성합니다.
각 단계는 Python API로 제어하며, 통계적 샘플러와 LLM을 조합하여 비용 효율적으로 데이터를 만들 수 있습니다.

```
[Configure] → [Design] → [Preview] → [Create & Validate]
   모델 설정     스키마 설계   소량 검증     대량 생성 + 품질 검증
```

---

## Step 1. Configure — 모델 설정

데이터 생성에 사용할 LLM 프로바이더와 모델을 지정합니다.

### 지원 프로바이더

| 프로바이더 | 환경변수 | 비고 |
|-----------|---------|------|
| NVIDIA NIM | `NVIDIA_API_KEY` | NeMo 추천 기본값 |
| OpenAI | `OPENAI_API_KEY` | GPT-4o 등 |
| OpenRouter | `OPENROUTER_API_KEY` | 다양한 오픈소스 모델 |

### CLI로 설정하기

```bash
# 사용 가능한 프로바이더 목록 확인
data-designer config providers

# 특정 프로바이더의 모델 목록 확인
data-designer config models --provider nvidia

# 기본 모델 지정
data-designer config set --provider nvidia --model meta/llama-3.3-70b-instruct
```

### Python으로 설정하기

```python
import os
from data_designer.essentials import DataDesigner

# 환경변수로 API 키 설정
os.environ["NVIDIA_API_KEY"] = "nvapi-xxxx"

# DataDesigner 초기화 시 모델 별칭(alias) 지정
data_designer = DataDesigner(
    model_aliases={
        "nvidia-text": {
            "provider": "nvidia",
            "model": "meta/llama-3.3-70b-instruct",
        },
        "nvidia-judge": {
            "provider": "nvidia",
            "model": "nvidia/nemotron-4-340b-reward",
        },
    }
)
```

**핵심 전략**: 모든 컬럼을 LLM으로 생성하면 비용이 높아집니다.
정형 데이터(카테고리, 숫자 등)는 **통계적 샘플러**로, 문맥이 필요한 텍스트만 **LLM**으로 생성합니다.

---

## Step 2. Design — 데이터셋 설계

`DataDesignerConfigBuilder`로 컬럼별 생성 방식을 정의합니다.
컬럼은 선언 순서대로 생성되며, 이전 컬럼의 값을 `{{ 컬럼명 }}` 템플릿으로 참조할 수 있습니다.

### 전체 예시 코드

```python
from data_designer.essentials import (
    CategorySamplerParams,
    IntSamplerParams,
    DataDesigner,
    DataDesignerConfigBuilder,
    LLMTextColumnConfig,
    SamplerColumnConfig,
    SamplerType,
)

data_designer = DataDesigner()
config_builder = DataDesignerConfigBuilder()
```

### 2-1. Statistical Sampler — 통계적 샘플러

분포가 중요한 수치·카테고리 데이터를 빠르게 생성합니다. LLM 호출 없이 동작하므로 비용이 없습니다.

```python
# 카테고리 샘플러: 균등하지 않은 확률 분포 설정 가능
config_builder.add_column(
    SamplerColumnConfig(
        name="product_category",
        sampler_type=SamplerType.CATEGORY,
        params=CategorySamplerParams(
            values=["Electronics", "Clothing", "Home & Kitchen", "Books"],
            weights=[0.4, 0.3, 0.2, 0.1],   # 40%:30%:20%:10% 비율로 생성
        ),
    )
)

# 정수 샘플러: 범위와 분포 지정
config_builder.add_column(
    SamplerColumnConfig(
        name="rating",
        sampler_type=SamplerType.INT,
        params=IntSamplerParams(
            min_value=1,
            max_value=5,
        ),
    )
)
```

### 2-2. LLM Text Column — LLM 기반 텍스트 생성

이전 컬럼 값을 `{{ 컬럼명 }}`으로 참조하여 문맥이 연결된 텍스트를 생성합니다.

```python
# product_category와 rating 값을 참조하여 리뷰 생성
config_builder.add_column(
    LLMTextColumnConfig(
        name="review",
        model_alias="nvidia-text",
        prompt="""You are a customer writing a product review.
Product category: {{ product_category }}
Rating: {{ rating }} out of 5

Write a realistic and concise product review (2-3 sentences) that matches the rating.""",
    )
)

# 리뷰를 요약한 제목 생성 (review 컬럼 참조)
config_builder.add_column(
    LLMTextColumnConfig(
        name="review_title",
        model_alias="nvidia-text",
        prompt="""Summarize the following review in one short sentence (max 10 words):

Review: {{ review }}""",
    )
)
```

### 2-3. Person Sampling — 현실적인 페르소나 생성

나이·성별·직업 등 인구통계 속성이 서로 모순되지 않도록 일관된 페르소나를 생성하는 특수 기능입니다.
(예: "5세 의사", "80세 대학생" 같은 비현실적 조합 방지)

```python
from data_designer.essentials import PersonSamplerColumnConfig

config_builder.add_column(
    PersonSamplerColumnConfig(
        name="reviewer_persona",
        attributes=["age", "gender", "occupation", "location"],
    )
)

# 페르소나를 활용한 개인화 리뷰 생성
config_builder.add_column(
    LLMTextColumnConfig(
        name="personalized_review",
        model_alias="nvidia-text",
        prompt="""Persona: {{ reviewer_persona }}
Product category: {{ product_category }}

Write a product review from this person's perspective.""",
    )
)
```

### 컬럼 간 의존성 흐름

```
product_category (CategorySampler)
        │
        ▼
rating (IntSampler)
        │
        ├──────────────────────┐
        ▼                      ▼
review (LLM)          reviewer_persona (PersonSampler)
        │                      │
        ▼                      ▼
review_title (LLM)    personalized_review (LLM)
```

---

## Step 3. Preview — 결과 미리보기 및 반복 개선

대량 생성 전에 소량 샘플을 메모리에서 생성하여 프롬프트와 샘플러 설정을 검증합니다.

```python
# 미리보기 실행 (기본 5건)
preview = data_designer.preview(
    config_builder=config_builder,
    num_records=5,
)

# 단일 레코드 출력 — 컬럼별 생성 결과 확인
preview.display_sample_record()

# 전체 샘플 DataFrame 반환
df_preview = preview.to_dataframe()
print(df_preview.head())

# 카테고리 분포 확인 — 편향 여부 점검
print(df_preview["product_category"].value_counts())
print(df_preview["rating"].describe())
```

### 미리보기 출력 예시

```
product_category : Electronics
rating           : 4
review           : The wireless headphones delivered exceptional sound quality
                   and the battery lasted well beyond the 20-hour claim.
                   Highly recommended for commuters.
review_title     : Outstanding headphones with impressive battery life
```

### 반복 개선 패턴

```python
# 프롬프트 수정 후 재실행
config_builder.update_column(
    "review",
    LLMTextColumnConfig(
        name="review",
        model_alias="nvidia-text",
        prompt="""...(수정된 프롬프트)...""",
    )
)

# 다시 미리보기로 확인
preview = data_designer.preview(config_builder=config_builder)
preview.display_sample_record()
```

---

## Step 4. Create & Validate — 대량 생성 및 품질 검증

검증이 완료된 설정으로 실제 데이터셋을 생성하고, 규칙 기반 및 LLM 평가자로 품질을 검증합니다.

### 4-1. 대량 데이터셋 생성

```python
# 1,000건 생성 후 파일 저장
dataset = data_designer.create(
    config_builder=config_builder,
    num_records=1000,
    output_path="./output/product_reviews",  # 메타데이터·로그 포함 저장
)

# DataFrame으로 변환
df = dataset.to_dataframe()
print(f"생성된 레코드 수: {len(df)}")
print(df.dtypes)
```

### 4-2. 규칙 기반 검증 (Python 함수)

사용자가 작성한 Python 함수로 데이터 형식·범위·패턴을 검증합니다.

```python
from data_designer.essentials import PythonValidatorConfig

def validate_rating(record: dict) -> bool:
    """평점이 1~5 범위 내에 있는지 확인"""
    return 1 <= record["rating"] <= 5

def validate_review_length(record: dict) -> bool:
    """리뷰가 최소 20자 이상인지 확인"""
    return len(record["review"]) >= 20

def validate_title_length(record: dict) -> bool:
    """제목이 10단어 이하인지 확인"""
    return len(record["review_title"].split()) <= 10

config_builder.add_validator(
    PythonValidatorConfig(
        name="rating_range_check",
        fn=validate_rating,
    )
)

config_builder.add_validator(
    PythonValidatorConfig(
        name="review_length_check",
        fn=validate_review_length,
    )
)
```

### 4-3. SQL 기반 검증

SQL 쿼리로 조건을 표현합니다. 데이터 분석가에게 익숙한 방식입니다.

```python
from data_designer.essentials import SQLValidatorConfig

# rating이 낮을수록 부정적 리뷰여야 한다는 규칙 (단순 예시)
config_builder.add_validator(
    SQLValidatorConfig(
        name="category_not_empty",
        query="SELECT * FROM data WHERE product_category IS NOT NULL AND product_category != ''",
    )
)
```

### 4-4. LLM-as-a-Judge — LLM 품질 평가자

또 다른 LLM이 생성된 텍스트의 품질을 평가하여 점수 또는 합격/불합격을 판정합니다.

```python
from data_designer.essentials import LLMJudgeConfig

config_builder.add_validator(
    LLMJudgeConfig(
        name="review_quality_judge",
        model_alias="nvidia-judge",
        prompt="""Evaluate the following product review for quality.

Product category: {{ product_category }}
Rating: {{ rating }}
Review: {{ review }}

Score the review from 1 to 5 on:
- Relevance to the product category (1-5)
- Consistency with the rating (1-5)
- Natural language quality (1-5)

Respond in JSON: {"relevance": X, "consistency": X, "quality": X, "pass": true/false}""",
        pass_threshold=0.7,
    )
)
```

### 4-5. 검증 결과 확인

```python
# 검증 포함 생성 실행
dataset = data_designer.create(
    config_builder=config_builder,
    num_records=1000,
    output_path="./output/product_reviews_validated",
)

# 검증 통과 레코드만 필터링
df_valid = dataset.to_dataframe(filter_passing=True)
print(f"전체: {len(dataset.to_dataframe())}건 / 검증 통과: {len(df_valid)}건")

# 검증 실패 원인 분석
print(dataset.validation_report())
```

---

## 전체 파이프라인 코드 (요약)

```python
import os
from data_designer.essentials import (
    CategorySamplerParams, IntSamplerParams,
    DataDesigner, DataDesignerConfigBuilder,
    LLMTextColumnConfig, SamplerColumnConfig, SamplerType,
    PythonValidatorConfig, LLMJudgeConfig,
)

os.environ["NVIDIA_API_KEY"] = "nvapi-xxxx"

# Step 1. Configure
data_designer = DataDesigner(
    model_aliases={
        "nvidia-text":  {"provider": "nvidia", "model": "meta/llama-3.3-70b-instruct"},
        "nvidia-judge": {"provider": "nvidia", "model": "nvidia/nemotron-4-340b-reward"},
    }
)

# Step 2. Design
config_builder = DataDesignerConfigBuilder()

config_builder.add_column(SamplerColumnConfig(
    name="product_category", sampler_type=SamplerType.CATEGORY,
    params=CategorySamplerParams(values=["Electronics", "Clothing", "Books"]),
))
config_builder.add_column(SamplerColumnConfig(
    name="rating", sampler_type=SamplerType.INT,
    params=IntSamplerParams(min_value=1, max_value=5),
))
config_builder.add_column(LLMTextColumnConfig(
    name="review", model_alias="nvidia-text",
    prompt="Write a {{ rating }}-star review for a {{ product_category }} product.",
))
config_builder.add_validator(PythonValidatorConfig(
    name="length_check",
    fn=lambda r: len(r["review"]) >= 20,
))
config_builder.add_validator(LLMJudgeConfig(
    name="quality_judge", model_alias="nvidia-judge",
    prompt="Rate this review quality (1-5) and return JSON {score, pass}: {{ review }}",
    pass_threshold=0.7,
))

# Step 3. Preview
preview = data_designer.preview(config_builder=config_builder, num_records=5)
preview.display_sample_record()

# Step 4. Create & Validate
dataset = data_designer.create(
    config_builder=config_builder,
    num_records=1000,
    output_path="./output/product_reviews",
)
df = dataset.to_dataframe(filter_passing=True)
print(f"최종 데이터셋: {len(df)}건")
```

---

## 핵심 설계 원칙 요약

| 원칙 | 내용 |
|------|------|
| **비용 효율** | 정형 데이터는 샘플러, 문맥 텍스트만 LLM 사용 |
| **문맥 연결** | `{{ 컬럼명 }}`으로 컬럼 간 의존성 체인 구성 |
| **반복 개선** | Preview로 소량 검증 후 대량 생성 |
| **이중 검증** | 규칙 기반(Python/SQL) + LLM 평가자 조합 |
| **재현성** | 설정을 코드로 관리하여 동일 데이터 재생성 가능 |
