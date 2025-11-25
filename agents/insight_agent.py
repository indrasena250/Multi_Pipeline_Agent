import json
import os
import google.generativeai as genai

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

MODEL_NAME = "models/gemini-2.5-flash"


def generate_insight_report(schema, clean_log, validation_report):
    """
    Use LLM to generate a human-readable final analysis report.
    """

    prompt = f"""
You are an AI data quality analyst. Write a clear, professional, structured report.

You must include:

1. **Schema Summary**
2. **Major data quality issues found**
3. **Cleaning Steps Performed**
4. **Validation Score** and what it means
5. **Recommendations** for improving data collection
6. **Before vs After** examples if available

Use clean formatting and clear bullet points.

Schema:
{json.dumps(schema, indent=2)}

Cleaning Log:
{json.dumps(clean_log, indent=2)}

Validation Report:
{json.dumps(validation_report, indent=2)}
"""

    model = genai.GenerativeModel(
        MODEL_NAME,
        generation_config={"response_mime_type": "text/plain"}
    )

    response = model.generate_content(prompt)
    return response.text
