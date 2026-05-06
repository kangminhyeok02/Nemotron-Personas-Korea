"""
한국 CB(신용정보원) 다중채무자 통계 기반 연령대별 금융 리스크 파라미터
출처: 금융감독원, 신용정보원 공개 통계 (2023-2024 기준 추정치)
"""

# 연령대별 CB 통계
CB_STATS_BY_AGE = {
    "20s": {
        "age_range": (19, 29),
        "multi_debt_rate": 0.085,
        "default_rate_given_multi_debt": 0.032,
        "default_rate_overall": 0.012,
        "avg_loan_amount": 35_000_000,
        "std_loan_amount": 18_000_000,
        "min_loan_amount": 3_000_000,
        "max_loan_amount": 100_000_000,
    },
    "30s": {
        "age_range": (30, 39),
        "multi_debt_rate": 0.195,
        "default_rate_given_multi_debt": 0.068,
        "default_rate_overall": 0.028,
        "avg_loan_amount": 185_000_000,
        "std_loan_amount": 85_000_000,
        "min_loan_amount": 30_000_000,
        "max_loan_amount": 500_000_000,
    },
    "40s": {
        "age_range": (40, 49),
        "multi_debt_rate": 0.235,
        "default_rate_given_multi_debt": 0.075,
        "default_rate_overall": 0.033,
        "avg_loan_amount": 210_000_000,
        "std_loan_amount": 95_000_000,
        "min_loan_amount": 20_000_000,
        "max_loan_amount": 600_000_000,
    },
    "50s": {
        "age_range": (50, 59),
        "multi_debt_rate": 0.198,
        "default_rate_given_multi_debt": 0.089,
        "default_rate_overall": 0.038,
        "avg_loan_amount": 150_000_000,
        "std_loan_amount": 85_000_000,
        "min_loan_amount": 10_000_000,
        "max_loan_amount": 500_000_000,
    },
    "60s": {
        "age_range": (60, 69),
        "multi_debt_rate": 0.145,
        "default_rate_given_multi_debt": 0.092,
        "default_rate_overall": 0.029,
        "avg_loan_amount": 95_000_000,
        "std_loan_amount": 60_000_000,
        "min_loan_amount": 5_000_000,
        "max_loan_amount": 350_000_000,
    },
    "70+": {
        "age_range": (70, 100),
        "multi_debt_rate": 0.085,
        "default_rate_given_multi_debt": 0.061,
        "default_rate_overall": 0.018,
        "avg_loan_amount": 55_000_000,
        "std_loan_amount": 35_000_000,
        "min_loan_amount": 2_000_000,
        "max_loan_amount": 200_000_000,
    },
}

# 직업군별 연체위험 조정 계수
# 키워드 매칭 방식 (한국어/영어 공통)
OCCUPATION_RISK_MULTIPLIER = [
    (["공무원", "public_servant", "government"], 0.70),
    (["교사", "교수", "professor", "teacher"], 0.75),
    (["의사", "변호사", "회계사", "전문직", "professional", "doctor", "lawyer"], 0.80),
    (["직장인", "사무직", "office_worker", "employee", "회사원"], 0.85),
    (["연구원", "researcher", "engineer", "엔지니어"], 0.88),
    (["자영업", "소상공인", "self_employed", "business_owner", "상인"], 1.35),
    (["프리랜서", "freelancer", "freelance"], 1.30),
    (["아르바이트", "비정규직", "part_time", "contract"], 1.40),
    (["학생", "student"], 1.15),
    (["무직", "실업", "unemployed", "jobless"], 1.60),
    (["농업", "어업", "임업", "farmer", "fisherman"], 1.20),
]
DEFAULT_OCCUPATION_MULTIPLIER = 1.0

# 가족구조별 신용노출 조정 계수
FAMILY_TYPE_EXPOSURE_MULTIPLIER = [
    (["couple_with_children", "자녀_있는_부부", "부부_자녀"], 1.35),
    (["single_parent", "한부모", "모자", "부자"], 1.25),
    (["extended_family", "대가족", "3세대"], 1.15),
    (["couple_without_children", "부부", "자녀_없는_부부"], 1.10),
    (["single", "1인가구", "독신"], 0.75),
]
DEFAULT_FAMILY_MULTIPLIER = 1.0


def get_occupation_multiplier(occupation: str) -> float:
    occ_lower = str(occupation).lower()
    for keywords, mult in OCCUPATION_RISK_MULTIPLIER:
        if any(kw in occ_lower for kw in keywords):
            return mult
    return DEFAULT_OCCUPATION_MULTIPLIER


def get_family_multiplier(family_type: str) -> float:
    fam_lower = str(family_type).lower()
    for keywords, mult in FAMILY_TYPE_EXPOSURE_MULTIPLIER:
        if any(kw in fam_lower for kw in keywords):
            return mult
    return DEFAULT_FAMILY_MULTIPLIER
