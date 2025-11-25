import json
import pandas as pd
import numpy as np


def to_python(x):
    """Convert NumPy types to Python-native types."""
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (pd.Timestamp,)):
        return str(x)
    return x


def validate_dataset(df, schema):
    results = []
    score = 100

    for col_info in schema["columns"]:
        col = col_info["name"]
        inferred = col_info["inferred_type"]
        nullable = col_info["nullable"]
        unique = col_info["unique"]

        # 1. Column exists
        exists = col in df.columns
        results.append({
            "check": f"Column '{col}' exists",
            "passed": bool(exists)
        })
        if not exists:
            score -= 20
            continue

        series = df[col]

        # 2. Null check
        if not nullable:
            nulls = int(series.isna().sum())
            passed = nulls == 0

            results.append({
                "check": f"No nulls in '{col}'",
                "passed": bool(passed),
                "details": f"null_count={nulls}"
            })

            if not passed:
                score -= 10

        # 3. Unique check
        if unique is True:
            dup = int(series.duplicated().sum())
            passed = dup == 0

            results.append({
                "check": f"'{col}' unique",
                "passed": bool(passed),
                "details": f"duplicate_count={dup}"
            })

            if not passed:
                score -= 10

        # 4. Type check
        dtype = str(series.dtype)

        if inferred == "int":
            passed = dtype in ("int64", "Int64", "float64")

        elif inferred == "float":
            passed = dtype == "float64"

        elif inferred == "datetime":
            passed = dtype.startswith("datetime64")

        else:
            passed = True  # strings always pass

        results.append({
            "check": f"'{col}' matches type '{inferred}'",
            "passed": bool(passed),
            "dtype": dtype
        })

        if not passed:
            score -= 5

    # Ensure everything is JSON native
    clean_results = []
    for r in results:
        clean_results.append({k: to_python(v) for k, v in r.items()})

    return {
        "score": int(score),
        "results": clean_results
    }
