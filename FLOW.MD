NeMo Data Designer의 핵심 작동 방식 (4-Step Workflow)
NeMo Data Designer 프레임워크는 Configure(설정) → Design(설계) → Preview(미리보기) → Create(생성) 의 4단계 워크플로우를 따라 데이터를 생성합니다. 각 단계별로 살펴보면 다음과 같습니다:

모델 설정 (Configure)
데이터 생성의 기초가 되는 모델을 설정하는 단계입니다. NeMo Data Designer는 OpenAI API와 호환되는 다양한 모델을 지원합니다.

유연한 모델 선택: NVIDIA NIM(NeMo Inference Microservices)에서 제공하는 모델이나 OpenAI의 GPT 시리즈 등 사용자가 원하는 모델 제공자(Provider)를 지정할 수 있습니다.
전략 수립: 모든 데이터를 LLM으로 생성할지, 아니면 이름이나 나이 같은 정형 데이터는 통계적 샘플러(Statistical Sampler)를 사용할지 결정합니다. 이는 비용 효율성과 데이터 품질을 동시에 잡는 핵심 전략입니다.
CLI 지원: data-designer config providers 등의 명령어를 통해 터미널에서도 손쉽게 설정을 관리할 수 있습니다.
모델 설정과 관련한 더 세부적인 내용은 관련 문서를 참고해주세요.

데이터셋 설계 (Design)
가장 핵심적인 단계로, 데이터셋의 스키마와 생성 로직을 정의합니다. Python 코드를 통해 컬럼별로 상세한 제약 조건을 걸 수 있습니다.

Statistical Samplers: CategorySampler, IntSampler 등을 사용하여 분포가 중요한 수치나 카테고리 데이터를 빠르고 정확하게 생성합니다.
LLM 기반 생성: 문맥이 필요한 텍스트 필드는 LLM을 사용하되, 앞서 생성된 다른 컬럼의 값을 프롬프트 변수로 활용하여 문맥을 연결합니다.
Person Sampling: 나이, 성별, 직업 등 인구통계학적 속성이 서로 모순되지 않도록(예: 5세 의사 등 방지) 현실적인 페르소나 데이터를 생성하는 특수 기능을 제공합니다.
다음은 데이터셋을 설계하는 Python 예시 코드입니다:

from data_designer.essentials import (
    CategorySamplerParams,
    DataDesigner,
    DataDesignerConfigBuilder,
    LLMTextColumnConfig,
    SamplerColumnConfig,
    SamplerType,
)

# 1. 초기화
data_designer = DataDesigner()
config_builder = DataDesignerConfigBuilder()

# 2. 통계적 샘플러: 제품 카테고리 설정
config_builder.add_column(
    SamplerColumnConfig(
        name="product_category",
        sampler_type=SamplerType.CATEGORY,
        params=CategorySamplerParams(
            values=["Electronics", "Clothing", "Home & Kitchen", "Books"],
        ),
    )
)

# 3. LLM 생성: 앞서 선택된 카테고리에 맞는 리뷰 작성 (의존성 설정)
config_builder.add_column(
    LLMTextColumnConfig(
        name="review",
        model_alias="nvidia-text",
        # {{ product_category }}를 통해 앞 컬럼의 값을 참조
        prompt="""Write a brief product review for a {{ product_category }} item you recently purchased.""",
    )
)
데이터셋 설계와 관련한 더 상세한 내용은 관련 문서를 참고해주세요.

결과 미리보기 및 반복 (Preview)
설계한 대로 데이터가 잘 나오는지 확인하는 단계입니다. 대량 생성 전에 메모리 상에서 소량의 데이터를 생성하여 검증합니다.

반복적 개선(Iterative Refinement): 샘플 데이터를 눈으로 확인하거나 통계 분포를 분석하여, 프롬프트를 수정하거나 샘플링 확률을 조정합니다.
이상치 탐지: 의도치 않은 데이터 편향이나 오류를 사전에 발견하여 수정할 수 있습니다.
# 미리보기 실행
preview = data_designer.preview(config_builder=config_builder)
preview.display_sample_record()
결과 미리보기 및 반복 단계는 예시 노트북을 실행하며 상세한 내용을 익힐 수 있습니다.

데이터셋 생성 및 검증 (Create & Validate)
앞서 검증이 완료된 설정을 바탕으로 실제 데이터셋을 생성하고 디스크에 저장합니다. 이 때 설정한 수만큼 데이터를 대규모 생성할 수 있으며, 생성한 데이터는 메타데이터와 로그를 포함하여 저장합니다.

또한, 생성 후에는 규칙 기반(Rule-based) 및 LLM 평가자(LLM-as-a-Judge)를 사용하여 자동 검증할 수 있습니다. 규칙 기반의 방식은 사용자가 작성한 Python 함수나 SQL 쿼리를 통해 데이터 형식을 검증하며, LLM 평가자를 사용하는 방식은 생성된 텍스트의 품질을 또 다른 LLM이 평가하여 점수를 매기거나 합격/불합격 여부를 판정합니다.

데이터셋 생성 및 검증과 관련한 예시 노트북을 직접 실행해보세요.