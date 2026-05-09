"""
STEP 1 — Parse User Query
--------------------------
Input:  state["raw_query"]  — free-text user input e.g. "I want a laptop under 60k for video editing"
Output: state["requirements"] — structured dict with category, budget, use_case, must_haves, nice_to_haves
        state["needs_clarification"] — true when the query is too vague to search safely
"""

from utils.grok_client import call_llm, parse_json_response

SYSTEM_PROMPT = """You are a product requirements parser.

Your job is to read a user's natural language product query and extract structured requirements from it.

You must return a JSON object with exactly these fields:
{
  "category": "the type of product (e.g. laptop, phone, headphones). Use null if missing",
  "budget_inr": <integer, the maximum budget in Indian Rupees. If user says 60k treat as 60000. If no budget mentioned use null>,
  "use_case": "primary use case in a short phrase (e.g. video editing, gaming, daily use). Use null if missing",
  "must_haves": ["list of features the user explicitly requires"],
  "nice_to_haves": ["list of features the user mentioned as preferences but not hard requirements"],
  "search_keywords": "a compact search query string to find products (e.g. best laptop for video editing under 60000). Use null if the query is too vague",
  "is_clear_enough": <true if the query contains at least a product category and a use case or strong preference, otherwise false>,
  "missing_fields": ["list of important missing fields such as category, budget, use_case"],
  "clarification_question": "one short question to ask the user if is_clear_enough is false, otherwise null"
}

Rules:
- Do not invent a product category for vague inputs like "I want something nice".
- If the product category is missing, set is_clear_enough to false.
- If the use case and preferences are both missing, set is_clear_enough to false.
- If only the budget is missing, the query can still be clear enough.
- If a minor requirement is ambiguous, make a reasonable inference and include it.
- must_haves should only contain things the user clearly needs, not assumptions.
- search_keywords should be optimised for a Google/Serper web search.
- Respond with JSON only. No explanation, no markdown."""


def step1_parse_query(state: dict) -> dict:
    """
    Reads state["raw_query"], calls the LLM to extract structured requirements,
    and writes the result to state["requirements"].
    """
    print("\n[Step 1] Parsing your query into structured requirements...")

    raw_query = state.get("raw_query", "").strip()
    if not raw_query:
        raise ValueError("No query provided. state['raw_query'] is empty.")

    user_prompt = f"Parse this product query:\n\n{raw_query}"

    raw_response = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        expect_json=True
    )

    requirements = parse_json_response(raw_response)

    # Basic validation — make sure we got the fields we need
    required_fields = [
        "category",
        "budget_inr",
        "use_case",
        "must_haves",
        "nice_to_haves",
        "search_keywords",
        "is_clear_enough",
        "missing_fields",
        "clarification_question",
    ]
    for field in required_fields:
        if field not in requirements:
            raise ValueError(f"Step 1 LLM response missing required field: '{field}'\nGot: {requirements}")

    state["requirements"] = requirements
    state["needs_clarification"] = not _is_query_clear_enough(requirements)
    if state["needs_clarification"]:
        state["clarification_question"] = _build_clarification_question(requirements)
    else:
        state["clarification_question"] = None

    print(f"    Category   : {requirements.get('category')}")
    print(f"    Budget     : ₹{requirements.get('budget_inr')}")
    print(f"    Use case   : {requirements.get('use_case')}")
    print(f"    Must-haves : {requirements.get('must_haves')}")
    if state["needs_clarification"]:
        print("    Status     : needs clarification")
        print(f"    Ask user   : {state['clarification_question']}")

    return state


def _is_query_clear_enough(requirements: dict) -> bool:
    """
    Applies deterministic validation after the LLM parse so vague queries do not
    reach the web search step.
    """
    category = _clean_text(requirements.get("category"))
    use_case = _clean_text(requirements.get("use_case"))
    search_keywords = _clean_text(requirements.get("search_keywords"))
    must_haves = requirements.get("must_haves") or []
    nice_to_haves = requirements.get("nice_to_haves") or []

    has_preference = bool(must_haves or nice_to_haves)
    llm_thinks_clear = requirements.get("is_clear_enough") is True

    return bool(category and search_keywords and llm_thinks_clear and (use_case or has_preference))


def _build_clarification_question(requirements: dict) -> str:
    question = _clean_text(requirements.get("clarification_question"))
    if question:
        return question

    missing = requirements.get("missing_fields") or []
    if "category" in missing:
        return "What product category are you looking for, and what will you use it for?"
    if "use_case" in missing:
        return "What will you mainly use this product for?"
    return "Can you add the product category, budget, and main use case?"


def _clean_text(value) -> str:
    if value is None:
        return ""
    value = str(value).strip()
    if value.lower() in {"none", "null", "not specified", "unknown", "n/a"}:
        return ""
    return value
