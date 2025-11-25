import streamlit as st
import pandas as pd
import numpy as np
import json
from dateutil import parser
import google.generativeai as genai
import base64

# ----------------------
# CONFIG GEMINI
# ----------------------
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
MODEL = "models/gemini-2.5-flash"


# ----------------------
# HELPERS
# ----------------------
def download_link(data, filename, text):
    b64 = base64.b64encode(data).decode()
    href = f'<a href="data:file/txt;base64,{b64}" download="{filename}">{text}</a>'
    return href


# ----------------------
# INGESTOR
# ----------------------
def ingest_csv(upload):
    df = pd.read_csv(upload)
    sample = df.head(10).to_dict(orient="records")
    stats = {"nrows": len(df), "columns": list(df.columns)}
    return df, sample, stats


# ----------------------
# SCHEMA DETECTOR (LLM)
# ----------------------
def infer_schema(columns, sample_rows, basic_stats):
    # SAFE f-string with escaped braces
    prompt = f"""
Infer a JSON schema for this CSV. Return ONLY JSON.

Columns:
{json.dumps(columns, indent=2)}

Sample Rows:
{json.dumps(sample_rows[:10], indent=2)}

Stats:
{json.dumps(basic_stats, indent=2)}

Output Format (strict JSON):
{{
  "columns": [
    {{
      "name": "",
      "inferred_type": "string|int|float|datetime",
      "nullable": false,
      "unique": false,
      "notes": ""
    }}
  ],
  "global_notes": ""
}}
"""

    model = genai.GenerativeModel(MODEL)

    try:
        response = model.generate_content(prompt)
        text = response.text

        # Try direct JSON
        try:
            return json.loads(text)
        except:
            import re
            match = re.search(r"\{.*\}", text, re.S)
            if match:
                return json.loads(match.group(0))

        return {"columns": []}

    except Exception as e:
        return {"columns": [], "error": str(e)}



# ----------------------
# CLEANING AGENT
# ----------------------
def clean_string_column(series):
    return (
        series.astype(str)
        .str.strip()
        .str.replace('"', '', regex=False)
        .str.replace("'", "", regex=False)
    )


def convert_numeric(series):
    return pd.to_numeric(series, errors="coerce")


def convert_datetime(series):
    return pd.to_datetime(series, errors="coerce")


def clean_email(series):
    s = series.astype(str).str.strip()
    return s.str.replace("_at_", "@", regex=False)


def apply_operations(df, schema):
    log = []
    df = df.copy()

    for col in schema["columns"]:
        name = col["name"]
        inferred = col["inferred_type"]

        if name not in df.columns:
            continue

        if inferred == "string":
            df[name] = clean_string_column(df[name])
            if "email" in name.lower():
                df[name] = clean_email(df[name])
            log.append({ "column": name, "action": "string_clean" })

        elif inferred in ("int", "float"):
            df[name] = clean_string_column(df[name])
            df[name] = convert_numeric(df[name])
            if df[name].isna().sum() > 0:
                df[name] = df[name].fillna(df[name].median())
            log.append({ "column": name, "action": "numeric_clean" })

        elif inferred == "datetime":
            df[name] = clean_string_column(df[name])
            df[name] = convert_datetime(df[name])
            log.append({ "column": name, "action": "datetime_clean" })

    df = df.drop_duplicates()
    return df, log


# ----------------------
# VALIDATION AGENT
# ----------------------
def validate_dataset(df, schema):
    results = []
    score = 100

    for col in schema["columns"]:
        name = col["name"]
        inferred = col["inferred_type"]

        if name not in df.columns:
            score -= 20
            results.append({"check": f"{name} exists", "passed": False})
            continue

        s = df[name]

        # Null check
        nulls = int(s.isna().sum())
        results.append({"check": f"{name} nulls", "passed": nulls == 0})
        if nulls > 0:
            score -= 10

        # Unique check
        if col["unique"]:
            dups = int(s.duplicated().sum())
            results.append({"check": f"{name} unique", "passed": dups == 0})
            if dups > 0:
                score -= 10

    return {"score": score, "results": results}


# ----------------------
# INSIGHT AGENT
# ----------------------
def generate_insight_report(schema, cleaning_log, validation):
    prompt = f"""
Write a clean professional Data Quality Report.

Schema:
{json.dumps(schema, indent=2)}

Cleaning Log:
{json.dumps(cleaning_log, indent=2)}

Validation:
{json.dumps(validation, indent=2)}
    """

    model = genai.GenerativeModel(MODEL)

    try:
        res = model.generate_content(prompt)
        return res.text
    except:
        return "Error generating report"


# =====================================================================
#                           STREAMLIT UI
# =====================================================================

st.set_page_config(page_title="AI Data Cleaning – Multi-Agent Pipeline", layout="wide")

st.title("🧹 AI Data Cleaning & Validation – Multi-Agent Pipeline")

uploaded = st.file_uploader("Upload your CSV file", type=["csv"])

if uploaded:

    # 1. Ingest
    df, sample, stats = ingest_csv(uploaded)
    st.subheader("📌 Raw Input Data")
    st.dataframe(df.head())

    # 2. Schema Detection
    st.subheader("🧠 Step 1: Schema Detection (Gemini)")
    schema = infer_schema(stats["columns"], sample, stats)
    st.json(schema)

    if len(schema["columns"]) == 0:
        st.error("Schema detection failed.")
        st.stop()

    # 3. Cleaning
    st.subheader("🧹 Step 2: Cleaning Agent")
    cleaned_df, cleaning_log = apply_operations(df, schema)
    st.write("Cleaning Log:")
    st.json(cleaning_log)

        # Before vs After preview
    st.write("### 🔍 Before vs After Preview")

    # Rename columns to avoid duplicates
    before = df.head(5).copy()
    after = cleaned_df.head(5).copy()

    before.columns = [f"{c} (before)" for c in before.columns]
    after.columns = [f"{c} (after)" for c in after.columns]

    preview = pd.concat([before, after], axis=1)

    st.dataframe(preview)



    # 4. Validation
    st.subheader("✔ Step 3: Validation Agent")
    validation = validate_dataset(cleaned_df, schema)
    st.metric("Validation Score", f"{validation['score']} / 100")
    st.json(validation)

    # 5. Final Report
    st.subheader("📄 Step 4: Insight Report (Gemini)")
    report = generate_insight_report(schema, cleaning_log, validation)
    st.text_area("Final AI Report", report, height=300)

    # 6. Downloads
    st.subheader("⬇ Downloads")

    st.download_button("Download Cleaned CSV",
                       cleaned_df.to_csv(index=False),
                       "cleaned.csv",
                       "text/csv")

    st.download_button("Download Cleaning Log",
                       json.dumps(cleaning_log, indent=2),
                       "cleaning_log.json")

    st.download_button("Download Validation Report",
                       json.dumps(validation, indent=2),
                       "validation_report.json")

    st.download_button("Download Final Report",
                       report,
                       "final_report.txt")
