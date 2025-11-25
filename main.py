import sys
import json
from agents.ingestor import ingest_csv
from agents.schema_detector import infer_schema
from agents.cleaner import apply_operations
from agents.validator import validate_dataset
from agents.insight_agent import generate_insight_report


def main(path):
    print("=== STEP 1: INGESTING CSV ===")
    df, sample, stats = ingest_csv(path)
    print("Loaded rows:", stats["nrows"])

    print("\n=== STEP 2: SCHEMA DETECTION ===")
    schema = infer_schema(stats["columns"], sample, stats)
    print("Schema detected.")

    print("\n=== STEP 3: CLEANING DATA ===")
    cleaned_df, clean_log = apply_operations(df, schema)
    print("Cleaning done.")

    print("\n=== STEP 4: VALIDATION ===")
    validation_report = validate_dataset(cleaned_df, schema)
    print(f"Validation Score: {validation_report['score']}")

    print("\n=== STEP 5: GENERATING FINAL INSIGHT REPORT ===")
    insight_text = generate_insight_report(schema, clean_log, validation_report)

    # Save everything
    cleaned_df.to_csv("outputs/cleaned_data.csv", index=False)

    with open("outputs/cleaning_log.json", "w") as f:
        json.dump(clean_log, f, indent=2)

    with open("outputs/validation_report.json", "w") as f:
        json.dump(validation_report, f, indent=2)

    with open("outputs/final_report.txt", "w", encoding="utf-8") as f:
        f.write(insight_text)

    print("\nFinal report saved to outputs/final_report.txt")
    print("Pipeline complete!")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py path/to/csv")
    else:
        main(sys.argv[1])
