"""
STEP 3 — Extract & Normalize Product Specs
--------------------------------------------
Input:  state["raw_results"]   — raw search snippets from Step 2
        state["requirements"]  — structured requirements from Step 1
Output: state["products"]      — list of normalized product dicts with specs
"""

import json
from utils.grok_client import call_llm, parse_json_response

SYSTEM_PROMPT = """You are a product data extraction specialist.

You will receive:
1. A list of web search result snippets about products
2. The user's product requirements

Your job is to extract structured product information from the snippets.

Return a JSON array. Each element represents one distinct product and must follow this schema:
{
  "name": "Full product name including brand and model",
  "price_inr": <integer price in rupees, or null if not found>,
  "key_specs": {
    "any relevant spec": "value"
  },
  "source_url": "the link this data came from",
  "confidence": "high / medium / low — how complete the data is from the snippet"
}

Rules:
- Only include products you can name specifically (brand + model). Skip generic list titles.
- Extract as many real specs as the snippet contains. Do not invent specs.
- If multiple snippets mention the same product, merge their data into one entry.
- If a snippet is a listicle (e.g. "10 best laptops"), extract individual products it names.
- Return between 3 and 8 products. Quality over quantity.
- Return a JSON array only. No markdown, no explanation."""


def step3_extract_specs(state: dict) -> dict:
    """
    Reads state["raw_results"] and state["requirements"],
    calls the LLM to extract normalized product specs,
    and writes the result to state["products"].
    """
    print("\n[Step 3] Extracting product specs from search results...")

    raw_results = state.get("raw_results")
    raw_results = raw_results[:5]   # only use top 5 results
    requirements = state.get("requirements")

    if not raw_results:
        raise ValueError("state['raw_results'] is empty. Did Step 2 run successfully?")
    if not requirements:
        raise ValueError("state['requirements'] is empty. Did Step 1 run successfully?")
    

    # Format search results as readable text for the LLM
    snippets_text = ""
    for i, result in enumerate(raw_results, 1):
        snippets_text += f"\n[Result {i}]\nTitle: {result['title']}\nURL: {result['link']}\nSnippet: {result['snippet']}\n"

    user_prompt = f"""User Requirements:
- Category: {requirements.get('category')}
- Budget: ₹{requirements.get('budget_inr')}
- Use case: {requirements.get('use_case')}
- Must-haves: {', '.join(requirements.get('must_haves', []))}

Search Results to Extract From:
{snippets_text}

Extract all named products from these results."""

    raw_response = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        expect_json=True
    )

    products = parse_json_response(raw_response)

    # Validate it's a list
    if not isinstance(products, list):
        raise ValueError(f"Step 3 expected a JSON array of products, got: {type(products)}")

    if len(products) == 0:
        raise ValueError("Step 3 returned no products. The search results may be too vague.")

    state["products"] = products

    print(f"    Extracted {len(products)} products:")
    for p in products:
        price = f"₹{p.get('price_inr')}" if p.get('price_inr') else "price unknown"
        print(f"      • {p.get('name', 'Unknown')} — {price}")

    return state