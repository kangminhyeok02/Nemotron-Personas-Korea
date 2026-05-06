"""
생애주기 리스크 분석 파이프라인 (5-Step)

Step 1. Persona 생성      → Nemotron-Personas-Korea 데이터셋 로드 (완료)
Step 2. CB 금융 Grounding → 연령대별 CB 통계 기반 금융 필드 부여
Step 3. LLM 해석          → NVIDIA NIM으로 생애주기 맥락 텍스트 생성
Step 4. 그룹 취약성 분석  → 생애주기 × 혼인상태 × 다중채무 그룹화
Step 5. 리스크 시뮬레이션 → 생애 이벤트별 리스크 변화 시뮬레이션
"""

import os
import sys
import pandas as pd
from datasets import load_dataset

from config import HF_DATASET_NAME, SAMPLE_SIZE, RANDOM_SEED, NVIDIA_API_KEY, LLM_MODEL, NVIDIA_BASE_URL
from step2_cb_grounding import apply_cb_grounding
from step3_llm_interpretation import interpret_lifecycle
from step4_group_analysis import print_vulnerability_report
from step5_risk_simulation import run_predefined_scenarios


def run_pipeline(
    sample_size: int = SAMPLE_SIZE,
    run_llm: bool = True,
    api_key: str = NVIDIA_API_KEY,
    save_output: bool = True,
) -> pd.DataFrame:

    # ──────────────────────────────────────────
    # Step 1: Persona 로드
    # ──────────────────────────────────────────
    print("\n[Step 1] Nemotron-Personas-Korea 데이터셋 로드...")
    dataset = load_dataset(HF_DATASET_NAME, split="train")
    df = (
        dataset.to_pandas()
        .sample(n=sample_size, random_state=RANDOM_SEED)
        .reset_index(drop=True)
    )
    print(f"  → {len(df):,}개 Persona 로드 완료")
    print(f"  → 컬럼: {list(df.columns)[:8]} ...")

    # ──────────────────────────────────────────
    # Step 2: CB 금융 리스크 Grounding
    # ──────────────────────────────────────────
    print("\n[Step 2] CB 금융 리스크 Grounding...")
    df = apply_cb_grounding(df, random_seed=RANDOM_SEED)
    multi_rate = df["multi_debt_status"].mean()
    avg_prob = df["multi_debt_default_probability"].mean()
    avg_exposure = df["estimated_credit_exposure"].mean()
    print(f"  → 다중채무 비율:    {multi_rate:.1%}")
    print(f"  → 평균 연체위험:    {avg_prob:.2%}")
    print(f"  → 평균 신용노출:    {avg_exposure:,.0f}원")

    # ──────────────────────────────────────────
    # Step 3: LLM 기반 생애주기 맥락 해석
    # ──────────────────────────────────────────
    print("\n[Step 3] LLM 기반 생애주기 맥락 해석...")
    if run_llm and api_key:
        rows = df.to_dict("records")
        interpretations = interpret_lifecycle(
            rows,
            api_key=api_key,
            base_url=NVIDIA_BASE_URL,
            model=LLM_MODEL,
        )
        df["financial_stability_profile"] = [r["financial_stability_profile"] for r in interpretations]
        df["life_cycle_context"] = [r["life_cycle_context"] for r in interpretations]
        print(f"  → {len(df)}건 LLM 해석 완료")

        # 샘플 출력
        sample = df[df["financial_stability_profile"].str.len() > 5].iloc[0]
        print(f"\n  [샘플 해석 결과]")
        print(f"  대상: {sample['age']}세 / {sample.get('occupation','?')} / {sample.get('life_cycle_stage','?')}")
        print(f"  → {sample['financial_stability_profile'][:120]}...")
    else:
        df["financial_stability_profile"] = ""
        df["life_cycle_context"] = ""
        print("  → NVIDIA_API_KEY 미설정 — LLM 해석 생략 (step3 스킵)")

    # ──────────────────────────────────────────
    # Step 4: 그룹별 취약성 분석
    # ──────────────────────────────────────────
    print("\n[Step 4] Persona 그룹별 금융 취약성 분석")
    print_vulnerability_report(df, top_n=8)

    # ──────────────────────────────────────────
    # Step 5: 생애주기 리스크 시뮬레이션
    # ──────────────────────────────────────────
    print("\n[Step 5] 생애주기 기반 리스크 시뮬레이션")
    run_predefined_scenarios(df)

    # ──────────────────────────────────────────
    # 결과 저장
    # ──────────────────────────────────────────
    if save_output:
        os.makedirs("output", exist_ok=True)
        out_path = "output/financial_personas.parquet"
        df.to_parquet(out_path, index=False)
        print(f"\n결과 저장 완료: {out_path}  ({len(df):,}건)")

    return df


if __name__ == "__main__":
    # 환경변수로 API 키를 설정하거나 run_llm=False로 LLM 단계를 건너뛸 수 있다.
    sample_size = int(sys.argv[1]) if len(sys.argv) > 1 else SAMPLE_SIZE
    run_llm = bool(NVIDIA_API_KEY)

    df = run_pipeline(sample_size=sample_size, run_llm=run_llm)
    print(f"\n파이프라인 완료. 최종 DataFrame shape: {df.shape}")
