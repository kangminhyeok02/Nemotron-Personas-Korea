"""
Step 4: Persona 그룹별 금융 취약성 분석
생애주기 단계 × 혼인상태 × 다중채무 여부로 그룹화하여 취약성 점수를 산출한다.
"""

import pandas as pd
import numpy as np


def analyze_group_vulnerability(df: pd.DataFrame) -> pd.DataFrame:
    """
    그룹별 금융 취약성 지표를 집계한다.

    그룹 기준: life_cycle_stage × marital_status × multi_debt_status
    """
    group_cols = ["life_cycle_stage", "marital_status", "multi_debt_status"]

    agg = (
        df.groupby(group_cols)
        .agg(
            count=("age", "count"),
            avg_age=("age", "mean"),
            avg_default_prob=("multi_debt_default_probability", "mean"),
            p90_default_prob=("multi_debt_default_probability", lambda x: x.quantile(0.9)),
            avg_credit_exposure=("estimated_credit_exposure", "mean"),
            total_credit_exposure=("estimated_credit_exposure", "sum"),
        )
        .reset_index()
    )

    # 취약성 점수: default_prob(50%) + multi_debt_여부(30%) + exposure 상대규모(20%)
    max_prob = agg["avg_default_prob"].max() or 1
    max_exposure = agg["avg_credit_exposure"].max() or 1
    multi_debt_weight = agg["multi_debt_status"].astype(float)

    agg["vulnerability_score"] = (
        0.50 * (agg["avg_default_prob"] / max_prob)
        + 0.30 * multi_debt_weight
        + 0.20 * (agg["avg_credit_exposure"] / max_exposure)
    ).round(4)

    return agg.sort_values("vulnerability_score", ascending=False).reset_index(drop=True)


def print_vulnerability_report(df: pd.DataFrame, top_n: int = 8) -> None:
    stats = analyze_group_vulnerability(df)

    print("=" * 65)
    print("  Step 4. Persona 그룹별 금융 취약성 분석 결과")
    print("=" * 65)

    for rank, (_, row) in enumerate(stats.head(top_n).iterrows(), start=1):
        multi_label = "다중채무O" if row["multi_debt_status"] else "다중채무X"
        print(
            f"\n[{rank}위] {row['life_cycle_stage']} / "
            f"{row['marital_status']} / {multi_label}"
        )
        print(f"  표본: {int(row['count'])}명  |  평균연령: {row['avg_age']:.1f}세")
        print(f"  평균 연체위험:   {row['avg_default_prob']:.2%}  (90th: {row['p90_default_prob']:.2%})")
        print(f"  평균 신용노출:   {row['avg_credit_exposure']:>15,.0f}원")
        print(f"  취약성 점수:     {row['vulnerability_score']:.4f}")

    print("\n" + "=" * 65)

    # 생애주기 단계별 요약
    stage_summary = (
        df.groupby("life_cycle_stage")
        .agg(
            count=("age", "count"),
            avg_default_prob=("multi_debt_default_probability", "mean"),
            multi_debt_rate=("multi_debt_status", "mean"),
            avg_exposure=("estimated_credit_exposure", "mean"),
        )
        .sort_values("avg_default_prob", ascending=False)
    )

    print("\n  [생애주기 단계별 요약]")
    print(f"  {'단계':<20} {'표본':>5} {'평균연체위험':>12} {'다중채무율':>10} {'평균노출':>18}")
    print("  " + "-" * 70)
    for stage, row in stage_summary.iterrows():
        print(
            f"  {stage:<20} {int(row['count']):>5} "
            f"{row['avg_default_prob']:>11.2%} "
            f"{row['multi_debt_rate']:>9.1%} "
            f"{row['avg_exposure']:>17,.0f}원"
        )
    print("=" * 65)
