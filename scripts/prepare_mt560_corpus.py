
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "datasets" / "processed" / "mt560_candidates.csv"
OUTPUT_FILE = ROOT / "datasets" / "processed" / "mt560_corpus.csv"

OUTPUT_COLUMNS = [
    "document_id",
    "pair_id",
    "source_id",
    "language",
    "text",
    "paired_text",
    "source_dataset",
    "license",
    "human_verified",
]


def prepare_corpus():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    documents = []
    seen_ids = set()

    with INPUT_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required = {"source_id", "english", "amharic"}
        missing = required - set(reader.fieldnames or [])

        if missing:
            raise ValueError(f"Missing columns: {sorted(missing)}")

        for row_number, row in enumerate(reader, start=1):
            source_id = row["source_id"].strip()
            english = row["english"].strip()
            amharic = row["amharic"].strip()

            if not source_id or not english or not amharic:
                continue

            pair_id = f"mt560_{source_id}"

            english_id = f"{pair_id}_en"
            amharic_id = f"{pair_id}_am"

            if english_id in seen_ids or amharic_id in seen_ids:
                raise ValueError(
                    f"Duplicate document ID near input row {row_number}"
                )

            seen_ids.update([english_id, amharic_id])

            common = {
                "pair_id": pair_id,
                "source_id": source_id,
                "source_dataset": row.get("source_dataset", "MT560"),
                "license": row.get("license", "CC BY 4.0"),
                "human_verified": row.get("human_verified", "false"),
            }

            documents.append({
                **common,
                "document_id": english_id,
                "language": "en",
                "text": english,
                "paired_text": amharic,
            })

            documents.append({
                **common,
                "document_id": amharic_id,
                "language": "am",
                "text": amharic,
                "paired_text": english,
            })

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(documents)

    print("\n===== CORPUS PREPARATION REPORT =====")
    print(f"Input pairs: {len(documents) // 2:,}")
    print(f"Searchable documents: {len(documents):,}")
    print(f"English documents: {sum(d['language'] == 'en' for d in documents):,}")
    print(f"Amharic documents: {sum(d['language'] == 'am' for d in documents):,}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    prepare_corpus()
