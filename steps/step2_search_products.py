"""
STEP 2 — Web Search Tool Call (NOT an LLM call)
-------------------------------------------------
Input:  state["requirements"] — structured requirements from Step 1
Output: state["raw_results"]  — list of raw search result dicts (title, link, snippet)
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY")
SERPER_URL = "https://google.serper.dev/search"


def step2_search_products(state: dict) -> dict:
    """
    Reads state["requirements"], builds a search query, calls the Serper API,
    and writes raw search results to state["raw_results"].
    """
    print("\n[Step 2] Searching the web for products (tool call)...")

    if not SERPER_API_KEY:
        raise ValueError("SERPER_API_KEY not found. Check your .env file.")

    requirements = state.get("requirements")
    if not requirements:
        raise ValueError("state['requirements'] is empty. Did Step 1 run successfully?")

    # Build search query from Step 1's structured output
    search_query = requirements.get("search_keywords", "")
    if not search_query:
        # Fallback: construct manually from fields
        category = requirements.get("category", "product")
        use_case = requirements.get("use_case", "")
        budget   = requirements.get("budget_inr")
        search_query = f"best {category} for {use_case}"
        if budget:
            search_query += f" under {budget} rupees"

    print(f"    Search query: \"{search_query}\"")

    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "q": search_query,
        "num": 10,          # fetch top 10 results
        "gl": "in",         # country = India (for INR pricing)
        "hl": "en"
    }

    try:
        response = requests.post(SERPER_URL, headers=headers, json=payload, timeout=15)
        response.raise_for_status()
        data = response.json()

    except requests.exceptions.Timeout:
        state["search_error"] = "Search timed out."
        raise RuntimeError("[Step 2] Serper API timed out. Check your connection.")

    except requests.exceptions.HTTPError as e:
        state["search_error"] = f"HTTP error: {e.response.status_code}"
        raise RuntimeError(f"[Step 2] Serper API error: {e.response.status_code} — {e.response.text}")

    # Extract organic results — the actual web listings
    organic = data.get("organic", [])

    if not organic:
        state["search_error"] = "No results returned."
        raise RuntimeError(
            "[Step 2] Serper returned no organic results. "
            "Try a broader query or check your API key quota."
        )

    # Normalize into clean list of dicts — only keep what the LLM needs in Step 3
    raw_results = []
    for item in organic:
        raw_results.append({
            "title":   item.get("title", ""),
            "link":    item.get("link", ""),
            "snippet": item.get("snippet", "")
        })

    state["raw_results"] = raw_results
    state["search_query_used"] = search_query

    print(f"    Found {len(raw_results)} results.")
    for r in raw_results[:3]:   # preview first 3 in terminal
        print(f"      • {r['title'][:70]}")

    return state