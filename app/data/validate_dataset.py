
import csv
from pathlib import Path

DATASET_PATH = Path("datasets/raw/bilingual_pairs.csv")

REQUIRED_COLUMNS = {
    "pair_id",
    "topic",
    "english",
    "amharic",
    "verified",
    "split",
}

VALID_SPLITS = {"train", "validation", "test"}


def validate_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with open(DATASET_PATH, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("Dataset has no header.")

        missing = REQUIRED_COLUMNS - set(reader.fieldnames)

        if missing:
            raise ValueError(f"Missing columns: {missing}")

        rows = list(reader)

    if not rows:
        raise ValueError("Dataset is empty.")

    seen_ids = set()
    errors = []

    for line_number, row in enumerate(rows, start=2):
        pair_id = row["pair_id"].strip()

        if not pair_id:
            errors.append(f"Line {line_number}: Missing pair ID.")

        elif pair_id in seen_ids:
            errors.append(f"Line {line_number}: Duplicate ID {pair_id}.")

        seen_ids.add(pair_id)

        if not row["english"].strip():
            errors.append(f"Line {line_number}: Empty English text.")

        if not row["amharic"].strip():
            errors.append(f"Line {line_number}: Empty Amharic text.")

        if row["verified"].strip().lower() not in {"true", "false"}:
            errors.append(f"Line {line_number}: Invalid verified value.")

        if row["split"].strip().lower() not in VALID_SPLITS:
            errors.append(f"Line {line_number}: Invalid split.")

        elif row["verified"].strip().lower() != "true":
            errors.append(f"Line {line_number}: Unverified translation.")

    if errors:
        for error in errors:
            print("ERROR:", error)

        raise ValueError("Dataset validation failed.")

    print("Dataset validation successful!")
    print(f"Total pairs: {len(rows)}")

    for split in VALID_SPLITS:
        count = sum(
            row["split"].strip().lower() == split
            for row in rows
        )
        print(f"{split.capitalize()}: {count}")


if __name__ == "__main__":
    validate_dataset()
