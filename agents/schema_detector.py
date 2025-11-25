import json
import os
import google.generativeai as genai
from prompts import SCHEMA_PROMPT

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

MODEL_NAME = "models/gemini-2.5-flash"


def call_llm(prompt_text, model=MODEL_NAME):
    """
    Force Gemini to return strict JSON.
    """
    try:
        model_obj = genai.GenerativeModel(
            model,
            generation_config={
                "temperature": 0,
                "response_mime_type": "application/json"
            }
        )

        response = model_obj.generate_content(prompt_text)

        # response.text already contains JSON
        return response.text

    except Exception as e:
        print("LLM Error:", e)
        return "{}"


def infer_schema(columns, sample_rows, basic_stats):
    prompt = f"""
{SCHEMA_PROMPT}

Column Names:
{json.dumps(columns, indent=2)}

Sample Rows:
{json.dumps(sample_rows[:30], indent=2)}

Basic Stats:
{json.dumps(basic_stats, indent=2)}
"""

    raw_output = call_llm(prompt)

    # It will always be JSON now:
    try:
        return json.loads(raw_output)
    except Exception as e:
        print("JSON Parse Error:", e, "\nRaw:", raw_output)
        return {"columns": [], "global_notes": "Failed to parse JSON."}
