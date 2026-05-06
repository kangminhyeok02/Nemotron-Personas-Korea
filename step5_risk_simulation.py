"""
Step 5: 생애주기 기반 리스크 시뮬레이션
특정 생애 이벤트가 발생했을 때 연체위험과 신용노출이 어떻게 변화하는지 시뮬레이션한다.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LifeEvent:
    name: str
    description: str
    default_prob_delta: float   # 연체 위험 변화량 (절대값)
    credit_exposure_delta: int  # 신용노출 변화량 (원)


LIFE_EVENTS: dict[str, LifeEvent] = {
    "marriage": LifeEvent(
        name="결혼",
        description="배우자 추가 소득 → 리스크 완화, 주거비 공동 부담",
        default_prob_delta=-0.008,
        credit_exposure_delta=30_000_000,
    ),
    "child_birth": LifeEvent(
        name="자녀 출산",
        description="양육비 발생, 배우자 소득 감소 가능성",
        default_prob_delta=0.012,
        credit_exposure_delta=30_000_000,
    ),
    "housing_purchase": LifeEvent(
        name="주택 구매",
        description="주택담보대출 발생 → 신용노출 급증",
        default_prob_delta=0.015,
        credit_exposure_delta=250_000_000,
    ),
    "job_loss": LifeEvent(
        name="실직",
        description="정기 소득 단절 → 연체위험 급등",
        default_prob_delta=0.085,
        credit_exposure_delta=15_000_000,
    ),
    "self_employment": LifeEvent(
        name="창업 / 자영업 전환",
        description="소득 불안정성 증가, 사업 초기 대출 발생",
        default_prob_delta=0.025,
        credit_exposure_delta=80_000_000,
    ),
    "retirement": LifeEvent(
        name="은퇴",
        description="정기 소득 감소, 연금 의존 전환",
        default_prob_delta=0.020,
        credit_exposure_delta=-30_000_000,
    ),
    "medical_expense": LifeEvent(
        name="의료비 발생",
        description="갑작스러운 대규모 지출",
        default_prob_delta=0.018,
        credit_exposure_delta=25_000_000,
    ),
    "interest_rate_rise": LifeEvent(
        name="금리 상승",
        description="기존 변동금리 대출 상환 부담 증가",
        default_prob_delta=0.010,
        credit_exposure_delta=0,
    ),
    "divorce": LifeEvent(
        name="이혼",
        description="단독 소득, 위자료·양육비 지출 발생",
        default_prob_delta=0.030,
        credit_exposure_delta=20_000_000,
    ),
    "income_recovery": LifeEvent(
        name="재취업 / 소득 회복",
        description="정기 소득 재개 → 연체위험 완화",
        default_prob_delta=-0.040,
        credit_exposure_delta=0,
    ),
}

# 생애주기 단계별 대표 시나리오
PREDEFINED_SCENARIOS: dict[str, list[str]] = {
    "30대_결혼_주택_출산": ["marriage", "housing_purchase", "child_birth", "interest_rate_rise"],
    "40대_자영업_전환": ["self_employment", "interest_rate_rise", "child_birth"],
    "50대_실직_의료비": ["job_loss", "medical_expense", "interest_rate_rise"],
    "60대_은퇴_의료비": ["retirement", "medical_expense", "interest_rate_rise"],
}


def simulate_life_events(persona: dict, events: list[str]) -> dict:
    """
    특정 인물에게 생애 이벤트 시퀀스를 적용하여 리스크 변화를 계산한다.
    """
    current_prob = float(persona["multi_debt_default_probability"])
    current_exposure = int(persona["estimated_credit_exposure"])
    timeline = []

    for event_key in events:
        event = LIFE_EVENTS.get(event_key)
        if event is None:
            continue

        prev_prob = current_prob
        prev_exposure = current_exposure

        current_prob = float(max(0.001, min(0.999, current_prob + event.default_prob_delta)))
        current_exposure = max(0, current_exposure + event.credit_exposure_delta)

        timeline.append({
            "event_key": event_key,
            "event_name": event.name,
            "description": event.description,
            "default_prob_before": prev_prob,
            "default_prob_after": current_prob,
            "default_prob_change": round(current_prob - prev_prob, 4),
            "credit_exposure_before": prev_exposure,
            "credit_exposure_after": current_exposure,
            "credit_exposure_change": current_exposure - prev_exposure,
        })

    return {
        "persona": persona,
        "events": events,
        "initial_default_prob": persona["multi_debt_default_probability"],
        "final_default_prob": current_prob,
        "initial_credit_exposure": persona["estimated_credit_exposure"],
        "final_credit_exposure": current_exposure,
        "total_risk_change": round(current_prob - float(persona["multi_debt_default_probability"]), 4),
        "total_exposure_change": current_exposure - int(persona["estimated_credit_exposure"]),
        "timeline": timeline,
    }


def print_simulation_report(result: dict) -> None:
    p = result["persona"]
    print("=" * 65)
    print("  Step 5. 생애주기 기반 리스크 시뮬레이션")
    print("=" * 65)
    print(
        f"  대상: {p.get('age')}세 / {p.get('occupation', '?')} / "
        f"{p.get('marital_status', '?')} / {p.get('family_type', '?')}"
    )
    print(f"  지역: {p.get('province', '?')}")
    print()
    print(
        f"  초기 연체위험:  {result['initial_default_prob']:.2%}  →  "
        f"최종: {result['final_default_prob']:.2%}  "
        f"(변화: {result['total_risk_change']:+.2%})"
    )
    print(
        f"  초기 신용노출:  {result['initial_credit_exposure']:>15,}원  →  "
        f"최종: {result['final_credit_exposure']:>15,}원"
    )
    print()
    print("  [이벤트 타임라인]")
    print(f"  {'이벤트':<16} {'연체위험 변화':>13} {'신용노출 변화':>18}")
    print("  " + "-" * 55)
    for t in result["timeline"]:
        arrow = "▲" if t["default_prob_change"] > 0 else "▼"
        print(
            f"  {t['event_name']:<16} "
            f"{arrow} {abs(t['default_prob_change']):.2%}  →  {t['default_prob_after']:.2%}"
            f"  ({t['credit_exposure_change']:>+15,}원)"
        )
    print("=" * 65)


def run_predefined_scenarios(df) -> None:
    """대표 시나리오를 각 해당 생애주기 그룹에서 샘플 한 명에게 적용한다."""
    stage_event_map = {
        "family_expansion": "30대_결혼_주택_출산",
        "peak_earning":     "40대_자영업_전환",
        "pre_retirement":   "50대_실직_의료비",
        "retirement":       "60대_은퇴_의료비",
    }

    for stage, scenario_key in stage_event_map.items():
        subset = df[df["life_cycle_stage"] == stage]
        if subset.empty:
            continue
        persona = subset.sample(1, random_state=0).iloc[0].to_dict()
        events = PREDEFINED_SCENARIOS[scenario_key]
        result = simulate_life_events(persona, events)
        print_simulation_report(result)
        print()
