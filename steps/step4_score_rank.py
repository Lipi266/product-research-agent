"""
STEP 4 — Score & Rank Products
--------------------------------
Input:  state["products"]      — normalized product list from Step 3
        state["requirements"]  — structured requirements from Step 1
Output: state["ranked_products"] — same products, each with a score, pros, cons, and verdict
"""

from utils.grok_client import call_llm, parse_json_response

SYSTEM_PROMPT = """You are an expert product analyst helping a user choose the best product.

You will receive:
1. The user's requirements (budget, use case, must-haves, nice-to-haves)
2. A list of products with their specs

Your job is to score each product against the user's requirements and return a ranked list.

Return a JSON array sorted from best to worst match. Each element must follow this schema:
{
  "name": "Full product name",
  "price_inr": <integer or null>,
  "score": <float from 0.0 to 10.0>,
  "score_breakdown": {
    "budget_fit": "short note on how well it fits the budget",
    "use_case_fit": "short note on how well specs match the use case",
    "must_haves_met": ["list of must-haves this product satisfies"],
    "must_haves_missed": ["list of must-haves this product fails"]
  },
  "pros": ["2-4 concrete advantages"],
  "cons": ["2-4 concrete disadvantages"],
  "verdict": "one sentence summary of who this product is best for"
}

Scoring rules:
- A product that exceeds budget should lose 2-3 points unless it is exceptional value.
- A product missing a must-have should lose 2 points per missed requirement.
- nice-to-haves add up to 1 point total.
- Prioritise the use case match above all else.
- Return the JSON array only. No markdown, no explanation."""


def step4_score_rank(state: dict) -> dict:
    """
    Reads state["products"] and state["requirements"],
    calls the LLM to score and rank each product,
    and writes the result to state["ranked_products"].
    """
    print("\n[Step 4] Scoring and ranking products against your requirements...")

    products = state.get("products")
    requirements = state.get("requirements")

    if not products:
        raise ValueError("state['products'] is empty. Did Step 3 run successfully?")
    if not requirements:
        raise ValueError("state['requirements'] is empty. Did Step 1 run successfully?")

    import json

    user_prompt = f"""User Requirements:
- Category: {requirements.get('category')}
- Budget: ₹{requirements.get('budget_inr')} (hard limit)
- Use case: {requirements.get('use_case')}
- Must-haves: {requirements.get('must_haves')}
- Nice-to-haves: {requirements.get('nice_to_haves')}

Products to Score:
{json.dumps(products, indent=2)}

Score and rank these products from best to worst match for this user."""

    raw_response = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        expect_json=True
    )

    ranked = parse_json_response(raw_response)

    if not isinstance(ranked, list):
        raise ValueError(f"Step 4 expected a JSON array, got: {type(ranked)}")

    state["ranked_products"] = ranked

    print(f"    Ranked {len(ranked)} products:")
    for i, p in enumerate(ranked, 1):
        score = p.get('score', '?')
        name  = p.get('name', 'Unknown')
        print(f"      {i}. {name} — Score: {score}/10")

    return state