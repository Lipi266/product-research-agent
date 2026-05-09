"""
Product Research Assistant — Main Entry Point
==============================================
A multi-step LLM agent that takes a natural language product query and produces
a structured research report by chaining 5 steps:

  Step 1 (LLM)  — Parse raw query into structured requirements
  Step 2 (Tool) — Search the web for real products via Serper API
  Step 3 (LLM)  — Extract and normalize product specs from search results
  Step 4 (LLM)  — Score and rank products against user requirements
  Step 5 (LLM)  — Generate a structured Markdown report

Each step reads from and writes to a shared state dictionary.
"""

import sys
import json
from steps.step1_parse_query    import step1_parse_query
from steps.step2_search_products import step2_search_products
from steps.step3_extract_specs  import step3_extract_specs
from steps.step4_score_rank     import step4_score_rank
from steps.step5_generate_report import step5_generate_report


def run_agent(query: str) -> dict:
    """
    Runs the full agent chain for a given user query.
    Returns the final state dictionary.
    """

    # ── Shared state ──────────────────────────────────────────────────────────
    # This dict is the backbone of the chain. Every step reads from it and
    # writes its output back to it. At the end it contains the full history
    # of everything the agent learned and produced.
    state = {
        "raw_query":        query,   # set before chain starts
        "requirements":     None,    # written by Step 1
        "raw_results":      None,    # written by Step 2
        "products":         None,    # written by Step 3
        "ranked_products":  None,    # written by Step 4
        "final_report":     None,    # written by Step 5
        "report_path":      None,    # written by Step 5
        "search_error":     None,    # written by Step 2 on failure
        "needs_clarification": False, # written by Step 1 for vague inputs
        "clarification_question": None,
    }

    print("\n" + "="*60)
    print("  PRODUCT RESEARCH ASSISTANT")
    print("="*60)
    print(f"\nQuery: {query}\n")

    # ── Step 1 ────────────────────────────────────────────────────────────────
    try:
        state = step1_parse_query(state)
    except Exception as e:
        print(f"\n[ERROR] Step 1 failed: {e}")
        sys.exit(1)

    if state.get("needs_clarification"):
        print("\n[NEEDS CLARIFICATION]")
        print("The request is too vague to search safely.")
        print(f"Question: {state.get('clarification_question')}")
        print("\nExample: I want a phone under 20000 for photography")
        return state

    # ── Step 2 ────────────────────────────────────────────────────────────────
    try:
        state = step2_search_products(state)
    except Exception as e:
        print(f"\n[ERROR] Step 2 (web search) failed: {e}")
        print("  → The agent cannot continue without real product data.")
        print("  → Check your SERPER_API_KEY and internet connection.")
        sys.exit(1)

    # ── Step 3 ────────────────────────────────────────────────────────────────
    try:
        state = step3_extract_specs(state)
    except Exception as e:
        print(f"\n[ERROR] Step 3 failed: {e}")
        sys.exit(1)

    # ── Step 4 ────────────────────────────────────────────────────────────────
    try:
        state = step4_score_rank(state)
    except Exception as e:
        print(f"\n[ERROR] Step 4 failed: {e}")
        sys.exit(1)

    # ── Step 5 ────────────────────────────────────────────────────────────────
    try:
        state = step5_generate_report(state)
    except Exception as e:
        print(f"\n[ERROR] Step 5 failed: {e}")
        sys.exit(1)

    # ── Done ──────────────────────────────────────────────────────────────────
    print("\n" + "="*60)
    print("  DONE")
    print("="*60)
    print(f"\n✅ Report saved to: {state['report_path']}")
    print("\n── REPORT PREVIEW ──────────────────────────────────────\n")
    # Print first 40 lines of report as preview
    lines = state["final_report"].split("\n")
    print("\n".join(lines[:40]))
    if len(lines) > 40:
        print(f"\n... [{len(lines)-40} more lines in file]")

    return state


def main():
    # ── Accept query from command line arg or prompt interactively ─────────────
    if len(sys.argv) > 1:
        # Allow passing query as a command-line argument for demo purposes:
        # python main.py "I want a phone under 20000 for photography"
        query = " ".join(sys.argv[1:])
    else:
        print("\n" + "="*60)
        print("  PRODUCT RESEARCH ASSISTANT")
        print("="*60)
        print("\nDescribe what you're looking for.")
        print("Example: 'I want a laptop under 60000 for video editing'")
        print()
        query = input("Your query: ").strip()

        if not query:
            print("No query entered. Exiting.")
            sys.exit(0)

    run_agent(query)


if __name__ == "__main__":
    main()
