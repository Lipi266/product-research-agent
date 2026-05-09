"""
STEP 5 — Generate Final Report
--------------------------------
Input:  state["ranked_products"] — scored and ranked products from Step 4
        state["requirements"]    — original requirements from Step 1
Output: state["final_report"]    — formatted markdown string
        File saved to: outputs/report.md
"""

import os
import json
from datetime import datetime
from utils.grok_client import call_llm

SYSTEM_PROMPT = """You are a product research writer. Your job is to write a clear, 
well-structured Markdown report that a real user can act on directly.

You will receive:
1. The user's original requirements
2. A ranked list of products with scores, pros, cons, and verdicts

Write the report in this exact structure:

# 🛒 Product Research Report

## Your Query
[Restate what the user was looking for in one sentence]

## 🏆 Top Pick
[Name the #1 ranked product, give a 2-3 sentence explanation of why it wins]

## 📊 Full Comparison

| Rank | Product | Price | Score | Best For |
|------|---------|-------|-------|----------|
[Fill this table with all products]

## 📋 Detailed Breakdown
[For each product (top 3 at minimum), write a short section with pros, cons, and verdict]

## ✅ Our Recommendation
[Final 2-3 sentence summary — who should buy the top pick, and when to consider alternatives]

## ⚠️ Before You Buy
[2-4 practical tips specific to this product category and use case]

Rules:
- Use concrete language. Avoid filler phrases like "great value" without explanation.
- Reference the user's specific use case when explaining recommendations.
- The comparison table must include all ranked products.
- Write in Markdown. Use headers, tables, and bullet points as shown."""


def step5_generate_report(state: dict) -> dict:
    """
    Reads state["ranked_products"] and state["requirements"],
    calls the LLM to write a structured Markdown report,
    saves it to outputs/report.md,
    and writes the report string to state["final_report"].
    """
    print("\n[Step 5] Generating your final report...")

    ranked_products = state.get("ranked_products")
    requirements    = state.get("requirements")

    if not ranked_products:
        raise ValueError("state['ranked_products'] is empty. Did Step 4 run successfully?")
    if not requirements:
        raise ValueError("state['requirements'] is empty. Did Step 1 run successfully?")

    user_prompt = f"""User Requirements:
- Original query: {state.get('raw_query')}
- Category: {requirements.get('category')}
- Budget: ₹{requirements.get('budget_inr')}
- Use case: {requirements.get('use_case')}
- Must-haves: {requirements.get('must_haves')}
- Nice-to-haves: {requirements.get('nice_to_haves')}

Ranked Products:
{json.dumps(ranked_products, indent=2)}

Write the full product research report."""

    raw_response = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        expect_json=False     # this step returns prose markdown, not JSON
    )

    state["final_report"] = raw_response

    # Save to file
    os.makedirs("outputs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"outputs/report_{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(raw_response)

    state["report_path"] = filename
    print(f"    Report saved to: {filename}")

    return state