"""
Step 3: LLM 기반 생애주기 맥락 해석
NVIDIA NIM API를 사용하여 Financial Persona의 생애주기 맥락과 금융 안정성을 해석한다.
"""

import json
import re
import time
from openai import OpenAI


def _build_prompt(row: dict) -> str:
    multi_debt_str = "예" if row.get("multi_debt_status") else "아니오"
    default_prob = row.get("multi_debt_default_probability", 0)
    exposure = row.get("estimated_credit_exposure", 0)

    return f"""당신은 한국 금융 생애주기 분석 전문가입니다.
아래 인물의 정보를 바탕으로 금융 안정성 프로필과 생애주기 맥락을 분석하세요.

[인물 정보]
- 나이: {row.get('age', '?')}세
- 성별: {row.get('sex', '?')}
- 혼인상태: {row.get('marital_status', '?')}
- 가족구조: {row.get('family_type', '?')}
- 직업: {row.get('occupation', '?')}
- 거주지역: {row.get('province', '?')}
- 학력: {row.get('education_level', '?')}
- 생애주기 단계: {row.get('life_cycle_stage', '?')}

[금융 정보]
- 다중채무 여부: {multi_debt_str}
- 연체 위험도: {default_prob:.1%}
- 추정 신용노출: {exposure:,}원

다음 두 항목을 JSON 형식으로 작성하세요 (한국어, 각 2~3문장):
{{
  "financial_stability_profile": "이 사람의 현재 금융 안정성 상태에 대한 설명",
  "life_cycle_context": "현재 생애주기 단계에서 발생하는 금융 압박 요인에 대한 설명"
}}

JSON만 출력하세요. 다른 텍스트는 포함하지 마세요."""


def _parse_llm_response(content: str) -> dict:
    json_match = re.search(r"\{.*\}", content, re.DOTALL)
    if json_match:
        try:
            parsed = json.loads(json_match.group())
            return {
                "financial_stability_profile": parsed.get("financial_stability_profile", ""),
                "life_cycle_context": parsed.get("life_cycle_context", ""),
            }
        except json.JSONDecodeError:
            pass
    return {
        "financial_stability_profile": content[:300],
        "life_cycle_context": "",
    }


def interpret_lifecycle(
    rows: list[dict],
    api_key: str,
    base_url: str = "https://integrate.api.nvidia.com/v1",
    model: str = "meta/llama-3.3-70b-instruct",
    request_delay: float = 0.3,
) -> list[dict]:
    """
    Financial Persona 리스트에 대해 LLM 기반 생애주기 해석을 수행한다.

    Returns:
        각 row에 대응하는 dict 리스트:
        [{"financial_stability_profile": ..., "life_cycle_context": ...}, ...]
    """
    client = OpenAI(base_url=base_url, api_key=api_key)
    results = []

    for i, row in enumerate(rows):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": _build_prompt(row)}],
                temperature=0.7,
                max_tokens=400,
            )
            content = response.choices[0].message.content.strip()
            results.append(_parse_llm_response(content))
        except Exception as e:
            results.append({
                "financial_stability_profile": f"[오류: {str(e)[:100]}]",
                "life_cycle_context": "",
            })

        if (i + 1) % 10 == 0:
            print(f"  [{i + 1}/{len(rows)}] LLM 해석 진행 중...")

        time.sleep(request_delay)

    return results
