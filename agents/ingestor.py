import pandas as pd

def ingest_csv(path, n_sample=1000):
    df = pd.read_csv(path, low_memory=False)
    sample = df.head(n_sample).to_dict(orient='records')
    basic_stats = {
        "nrows": int(df.shape[0]),
        "ncols": int(df.shape[1]),
        "columns": list(df.columns),
        "null_counts": df.isnull().sum().to_dict(),
        "dtype_preview": {c: str(df[c].dtype) for c in df.columns}
    }
    return df, sample, basic_stats

if __name__ == "__main__":
    import sys
    path = sys.argv[1]
    df, sample, stats = ingest_csv(path)
    print("Loaded", stats["nrows"], "rows")
    print("Columns:", stats["columns"])
    print("Null counts:", stats["null_counts"])
