import pandas as pd
import numpy as np
from dateutil import parser

def safe_list(values):
    """Convert all values to JSON-safe strings."""
    return [str(v) for v in values]


def clean_string_column(series):
    """Trim spaces and remove quotes."""
    return (
        series.astype(str)
        .str.strip()
        .str.replace('"', '', regex=False)
        .str.replace("'", "", regex=False)
    )


def convert_numeric(series):
    """Convert numeric-like strings to numbers."""
    return pd.to_numeric(series, errors="coerce")


def convert_datetime(series):
    """Convert mixed date formats to datetime."""
    return pd.to_datetime(series, errors="coerce")


def clean_email(series):
    """Fix emails like bob_at_example.com → bob@example.com."""
    s = series.astype(str).str.strip()
    s = s.str.replace("_at_", "@", regex=False)
    return s


def apply_operations(df, schema):
    """
    Clean the dataframe based on schema rules.
    Returns: cleaned_df, cleaning_log
    """

    log = []
    df = df.copy()

    for col_info in schema["columns"]:
        col = col_info["name"]
        inferred = col_info["inferred_type"]

        if col not in df.columns:
            log.append({"column": col, "action": "missing_column"})
            continue

        before = df[col].copy()

        # STRING CLEANING
        if inferred == "string":
            df[col] = clean_string_column(df[col])

            if "email" in col.lower():
                df[col] = clean_email(df[col])

            log.append({
                "column": col,
                "action": "string_clean",
                "before_samples": safe_list(before.head(3).tolist()),
                "after_samples": safe_list(df[col].head(3).tolist())
            })

        # NUMERIC CLEANING
        elif inferred in ("int", "float"):
            df[col] = clean_string_column(df[col])
            df[col] = convert_numeric(df[col])

            if df[col].isna().sum() > 0:
                imputed_value = df[col].median()
                df[col] = df[col].fillna(imputed_value)

            log.append({
                "column": col,
                "action": "numeric_clean",
                "before_samples": safe_list(before.head(3).tolist()),
                "after_samples": safe_list(df[col].head(3).tolist())
            })

        # DATETIME CLEANING
        elif inferred == "datetime":
            df[col] = clean_string_column(df[col])
            df[col] = convert_datetime(df[col])

            if df[col].isna().sum() > 0:
                try:
                    df[col] = df[col].fillna(df[col].mode()[0])
                except:
                    pass

            log.append({
                "column": col,
                "action": "datetime_clean",
                "before_samples": safe_list(before.head(3).tolist()),
                "after_samples": safe_list(df[col].head(3).tolist())
            })

    # FINAL: REMOVE DUPLICATES
    before_rows = len(df)
    df = df.drop_duplicates()
    removed = before_rows - len(df)

    log.append({
        "action": "drop_duplicates",
        "removed_rows": removed
    })

    return df, log
