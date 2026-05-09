import os
import time
import requests
import json
from dotenv import load_dotenv

load_dotenv()

VENICE_API_KEY = os.getenv("GROK_API_KEY")   # reads GROK_API_KEY from .env
VENICE_API_URL = "https://api.venice.ai/api/v1/chat/completions"
MODEL = "grok-4.1-fast"


def call_llm(system_prompt: str, user_prompt: str, expect_json: bool = False) -> str:
    """
    Makes a single call to the Grok LLM.

    Args:
        system_prompt: Sets the behaviour/role of the model for this step.
        user_prompt:   The actual input content for this step.
        expect_json:   If True, instructs the model to return only valid JSON.

    Returns:
        The model's response as a string.
    """
    if not VENICE_API_KEY:
        raise ValueError("VENICE_API_KEY not found. Check your .env file.")

    # If we expect JSON back, append a hard reminder so the model doesn't add
    # markdown fences or explanation text around the JSON.
    if expect_json:
        system_prompt += "\n\nCRITICAL: Respond with valid JSON only. No markdown, no backticks, no explanation. Raw JSON only."

    headers = {
        "Authorization": f"Bearer {VENICE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt}
        ],
        "temperature": 0.3   # low temperature = more consistent, structured output
    }

    for attempt in range(2):   # try twice before giving up
        try:
            response = requests.post(VENICE_API_URL, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()

        except requests.exceptions.Timeout:
            if attempt == 0:
                print("    [Timeout] Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise RuntimeError("Venice API timed out after 2 attempts. Try again later.")
        except requests.exceptions.HTTPError as e:
            raise RuntimeError(f"Venice API HTTP error: {e.response.status_code} — {e.response.text}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected response format from Venice API.")


def parse_json_response(raw: str) -> dict | list:
    """
    Safely parses a JSON string returned by the LLM.
    Strips markdown fences if the model added them anyway.
    """
    # Strip common markdown wrapping the model might add despite instructions
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first line (```json or ```) and last line (```)
        cleaned = "\n".join(lines[1:-1]).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Could not parse LLM response as JSON.\nRaw response:\n{raw}\nError: {e}")