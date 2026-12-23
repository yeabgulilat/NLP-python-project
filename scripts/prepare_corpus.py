
import csv
import sys
from pathlib import Path

from validate_dataset import DEFAULT_INPUT, validate_file


ROOT = Path(__file__).resolve().parent.parent

OUTPUT_FILE = ROOT / "datasets" / "processed" / "corpus_documents.csv"

OUTPUT_COLUMNS = [
    "doc_id",
    "pair_id",
    "language",
    "text",
    "topic",
    "subtopic",
    "source",
    "source_type",
    "split",
]


def prepare_corpus(input_path: Path = DEFAULT_INPUT) -> int:
    result = validate_file(input_path)

    if result["status"] != "passed":
        print("Dataset validation failed. Corpus was not generated.")

        for error in result["errors"]:
            print(f"ERROR: {error}")

        raise SystemExit(1)

    documents = []

    for pair in result["records"]:
        # Unverified data must never enter the searchable corpus.
        if not pair["verified"]:
            continue

        common = {
            "pair_id": pair["pair_id"],
            "topic": pair["topic"],
            "subtopic": pair["subtopic"],
            "source": pair["source"],
            "source_type": pair["source_type"],
            "split": pair["split"],
        }

        documents.append({
            **common,
            "doc_id": f'{pair["pair_id"]}_EN',
            "language": "en",
            "text": pair["english"],
        })

        documents.append({
            **common,
            "doc_id": f'{pair["pair_id"]}_AM',
            "language": "am",
            "text": pair["amharic"],
        })

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=OUTPUT_COLUMNS,
        )
        writer.writeheader()
        writer.writerows(documents)

    print("\n=== ETHIONLP CORPUS PREPARATION ===")
    print(f"Verified pairs: {len(documents) // 2}")
    print(f"Searchable documents: {len(documents)}")
    print(f"Output: {OUTPUT_FILE}")

    return len(documents)


if __name__ == "__main__":
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    prepare_corpus(input_path)
