"""
Step 2: CB 금융 리스크 Grounding
Persona DataFrame에 연령대별 CB 통계를 기반으로 금융 필드를 추가한다.
"""

import numpy as np
import pandas as pd
from cb_statistics import (
    CB_STATS_BY_AGE,
    get_occupation_multiplier,
    get_family_multiplier,
)


def get_age_group(age: int) -> str:
    if age < 30:
        return "20s"
    elif age < 40:
        return "30s"
    elif age < 50:
        return "40s"
    elif age < 60:
        return "50s"
    elif age < 70:
        return "60s"
    else:
        return "70+"


def get_life_cycle_stage(row: pd.Series) -> str:
    age = int(row.get("age", 30))
    marital = str(row.get("marital_status", "")).lower()
    family = str(row.get("family_type", "")).lower()

    if age >= 65:
        return "retirement"
    elif age >= 55:
        return "pre_retirement"
    elif age >= 40:
        if any(k in family for k in ["children", "child", "자녀"]):
            return "family_expansion"
        return "peak_earning"
    elif age >= 30:
        if any(k in marital for k in ["married", "기혼", "결혼"]):
            if any(k in family for k in ["children", "child", "자녀"]):
                return "family_expansion"
            return "family_formation"
        return "early_career"
    else:
        return "early_career"


def apply_cb_grounding(df: pd.DataFrame, random_seed: int = 42) -> pd.DataFrame:
    """
    Persona DataFrame에 CB 금융 리스크 필드를 추가한다.

    추가 필드:
    - age_group: 연령대 (20s, 30s, ...)
    - life_cycle_stage: 생애주기 단계
    - multi_debt_status: 다중채무 여부
    - multi_debt_default_probability: 연체 위험도
    - estimated_credit_exposure: 추정 신용노출 (원)
    """
    rng = np.random.default_rng(random_seed)
    result = df.copy()

    result["age_group"] = result["age"].apply(get_age_group)
    result["life_cycle_stage"] = result.apply(get_life_cycle_stage, axis=1)

    multi_debt_list = []
    default_prob_list = []
    exposure_list = []

    for _, row in result.iterrows():
        stats = CB_STATS_BY_AGE[row["age_group"]]

        # 다중채무 여부 샘플링
        is_multi_debt = bool(rng.random() < stats["multi_debt_rate"])
        multi_debt_list.append(is_multi_debt)

        # 기본 연체 위험도
        base_rate = (
            stats["default_rate_given_multi_debt"]
            if is_multi_debt
            else stats["default_rate_overall"]
        )

        # 직업군 조정
        occ_mult = get_occupation_multiplier(row.get("occupation", ""))

        # 개인차 노이즈
        noise = rng.normal(0, 0.004)
        prob = float(np.clip(base_rate * occ_mult + noise, 0.001, 0.999))
        default_prob_list.append(round(prob, 4))

        # 신용노출: 정규분포 샘플 후 가족구조 조정
        fam_mult = get_family_multiplier(row.get("family_type", ""))
        raw_exposure = rng.normal(stats["avg_loan_amount"], stats["std_loan_amount"])
        exposure = int(
            np.clip(raw_exposure, stats["min_loan_amount"], stats["max_loan_amount"])
            * fam_mult
        )
        exposure_list.append(exposure)

    result["multi_debt_status"] = multi_debt_list
    result["multi_debt_default_probability"] = default_prob_list
    result["estimated_credit_exposure"] = exposure_list

    return result
