# Product Research Assistant

This project is a multi-step LLM agent that helps a user compare products and choose the best option for their needs. The user gives a natural language product request, such as a budget, product category, and use case. The agent turns that request into structured requirements, searches the web for current product information, extracts product specs, ranks the products, and writes a final Markdown report.

The project is implemented as a clear chain of separate steps rather than one monolithic function. Each step reads from and writes to a shared `state` dictionary, so the output of one step becomes part of the input to the next step.

## What The Agent Does

The agent accepts a product research query and produces a structured recommendation report.

Example queries:

```text
I want a laptop under 60000 for video editing
I want a phone under 20000 for photography
I need noise cancelling headphones under 10000 for travel
I want a designer handbag under 20000 for daily use
```

The final output is a Markdown report containing:

- the user's interpreted query
- the top recommended product
- a comparison table
- product-by-product pros, cons, and verdicts
- practical buying advice

Generated reports are saved in the `outputs/` folder.

## Installation

This project uses Python. Python 3.10 or newer is recommended.

1. Clone or unzip the project.

2. Move into the project folder:

```bash
cd product-research-agent
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

The required packages are:

- `requests`
- `python-dotenv`

4. Create a `.env` file in the project root:

```text
GROK_API_KEY=your_grok_api_key_here
SERPER_API_KEY=your_serper_api_key_here
```

`GROK_API_KEY` is used for the LLM calls. `SERPER_API_KEY` is used by the web search tool in Step 2.

If you use a different Grok-compatible API provider or model, update `utils/grok_client.py` before running the agent. In that file, change the API URL and model name to match the provider you are using:

```python
VENICE_API_URL = "https://api.venice.ai/api/v1/chat/completions"
MODEL = "grok-4.1-fast"
```

For example, if using another provider, replace the URL with that provider's chat completions endpoint and set `MODEL` to the exact model name supported by that API.

## How To Run

Run the agent interactively:

```bash
python main.py
```

Then enter a product request when prompted.

You can also pass the query directly from the command line:

```bash
python main.py "I want a phone under 20000 for photography"
```

After the chain finishes, the program prints a preview and saves the full report to:

```text
outputs/report_<timestamp>.md
```

## Expected Input

The input should be a natural language product request. It works best when the user includes:

- product category, such as laptop, phone, headphones, handbag
- budget, preferably in rupees
- use case, such as video editing, photography, gaming, travel, daily use
- must-have features, if any
- nice-to-have preferences, if any

Good input:

```text
I want a laptop under 60000 for video editing with good battery life
```

Vague input:

```text
I want something nice
```

For vague input, Step 1 marks the request as needing clarification and stops the chain before web search. The program prints a clarification question instead of producing unreliable recommendations.

## Chain Structure

The chain has five steps. Four of them are LLM calls, and one is an external tool call.

| Step | File | Type | Reads From State | Writes To State | Purpose |
|------|------|------|------------------|-----------------|---------|
| 1 | `steps/step1_parse_query.py` | LLM | `raw_query` | `requirements`, `needs_clarification`, `clarification_question` | Converts the user's free-text query into structured requirements and detects vague inputs. |
| 2 | `steps/step2_search_products.py` | Tool | `requirements` | `raw_results`, `search_query_used`, `search_error` | Uses Serper API to retrieve current web search results. |
| 3 | `steps/step3_extract_specs.py` | LLM | `requirements`, `raw_results` | `products` | Extracts named products, prices, specs, source URLs, and confidence values from search snippets. |
| 4 | `steps/step4_score_rank.py` | LLM | `requirements`, `products` | `ranked_products` | Scores and ranks products against the user's requirements. |
| 5 | `steps/step5_generate_report.py` | LLM | `requirements`, `ranked_products` | `final_report`, `report_path` | Writes the final structured Markdown report. |

The chain is controlled by `main.py`. The shared state is initialized there and passed through every step:

```python
state = {
    "raw_query": query,
    "requirements": None,
    "raw_results": None,
    "products": None,
    "ranked_products": None,
    "final_report": None,
    "report_path": None,
    "search_error": None,
    "needs_clarification": False,
    "clarification_question": None,
}
```

Each step depends on data produced earlier in the chain. For example, Step 2 uses the `search_keywords` produced by Step 1. If Step 1 marks the query as unclear, the chain stops and asks for clarification instead of calling the search tool. Step 3 uses the web results from Step 2 and the requirements from Step 1. Step 4 uses the extracted products from Step 3. Step 5 uses the ranked products from Step 4 to generate the final report.

## External Tool

Step 2 uses the Serper API as an external web search tool. This is separate from the LLM. The reason for using a search tool is that product prices, availability, and current models change over time, so the agent should not rely only on the LLM's stored knowledge.

The tool output is normalized into a list of dictionaries:

```python
{
    "title": "...",
    "link": "...",
    "snippet": "..."
}
```

This structured search data is stored in `state["raw_results"]` and passed into Step 3.

## Project Structure

```text
product-research-agent/
├── main.py
├── requirements.txt
├── README.md
├── steps/
│   ├── step1_parse_query.py
│   ├── step2_search_products.py
│   ├── step3_extract_specs.py
│   ├── step4_score_rank.py
│   └── step5_generate_report.py
├── utils/
│   └── grok_client.py
└── outputs/
    └── report_<timestamp>.md
```

## Failure Handling

The agent includes basic validation and error handling:

- If the user enters an empty query in interactive mode, the program exits.
- If `SERPER_API_KEY` is missing, Step 2 raises a clear error.
- If Serper times out or returns an HTTP error, Step 2 records `state["search_error"]` and stops the chain.
- If Serper returns no organic results, Step 2 stops instead of passing empty data to Step 3.
- If the user enters a vague request such as "I want something nice", Step 1 records `state["needs_clarification"]`, prints a clarification question, and stops before web search.
- If an LLM step returns invalid or unexpected JSON, the JSON parser raises an error.

For malformed or vague product queries, the agent avoids producing unreliable recommendations from an unclear search query.

## Notes For Demo

During a demo, each step prints a short preview of what it produced. This makes it possible to pause after any step and explain:

- what input the step received
- whether it was an LLM call or a tool call
- what structured output it wrote into state
- how the next step uses that output
