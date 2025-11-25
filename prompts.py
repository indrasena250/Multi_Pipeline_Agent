SCHEMA_PROMPT = """
You are a strict JSON generator.

Your ONLY output must be a valid JSON object following EXACTLY this format:

{
  "columns": [
    {
      "name": "column name",
      "inferred_type": "int|string|float|datetime|bool|category",
      "nullable": true,
      "unique": false,
      "examples": [],
      "notes": ""
    }
  ],
  "global_notes": ""
}

Rules:
- DO NOT include explanation outside JSON.
- DO NOT write text before or after the JSON.
- Always fill examples with real sample values.
- Always infer the most likely types.
- If unsure, choose string.
"""
