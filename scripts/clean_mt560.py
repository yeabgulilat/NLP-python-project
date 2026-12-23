
import csv
import json
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "datasets/external/mt560_sample.csv"
OUTPUT_DIR = ROOT / "datasets/processed"

CLEAN_FILE = OUTPUT_DIR / "mt560_candidates.csv"
REJECTED_FILE = OUTPUT_DIR / "mt560_rejected.csv"
REVIEW_FILE = OUTPUT_DIR / "mt560_human_review.csv"
REPORT_FILE = OUTPUT_DIR / "mt560_cleaning_report.json"

SEED = 42
REVIEW_SIZE = 100

MIN_ENGLISH_LENGTH = 10
MIN_AMHARIC_LENGTH = 5
MAX_TEXT_LENGTH = 500


def normalize(text):
    text = unicodedata.normalize("NFC", text or "")
    return re.sub(r"\s+", " ", text).strip()


def has_amharic(text):
    return any("\u1200" <= char <= "\u137F" for char in text)


def has_english(text):
    return any("a" <= char.lower() <= "z" for char in text)


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    accepted = []
    rejected = []
    seen = set()
    rejection_counts = Counter()

    with INPUT_FILE.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            english = normalize(row.get("english", ""))
            amharic = normalize(row.get("amharic", ""))

            reasons = []

            if not english or not amharic:
                reasons.append("empty_translation")

            if len(english) < MIN_ENGLISH_LENGTH:
                reasons.append("english_too_short")

            if len(amharic) < MIN_AMHARIC_LENGTH:
                reasons.append("amharic_too_short")

            if len(english) > MAX_TEXT_LENGTH:
                reasons.append("english_too_long")

            if len(amharic) > MAX_TEXT_LENGTH:
                reasons.append("amharic_too_long")

            if amharic and not has_amharic(amharic):
                reasons.append("missing_amharic_script")

            if english and has_amharic(english):
                reasons.append("unexpected_amharic_in_english")

            key = (english.casefold(), amharic)

            if key in seen:
                reasons.append("duplicate_pair")
            else:
                seen.add(key)

            record = {
                "source_id": row.get("source_id", ""),
                "english": english,
                "amharic": amharic,
                "source_dataset": row.get("source_dataset", ""),
                "license": row.get("license", ""),
                "human_verified": "false",
            }

            if reasons:
                rejection_counts.update(reasons)
                rejected.append({
                    **record,
                    "rejection_reason": ";".join(reasons),
                })
            else:
                accepted.append(record)

    # Select a reproducible review sample.
    review_size = min(REVIEW_SIZE, len(accepted))

    review_sample = random.Random(SEED).sample(
        accepted,
        review_size,
    )

    clean_fields = [
        "source_id",
        "english",
        "amharic",
        "source_dataset",
        "license",
        "human_verified",
    ]

    write_csv(CLEAN_FILE, accepted, clean_fields)

    write_csv(
        REJECTED_FILE,
        rejected,
        clean_fields + ["rejection_reason"],
    )

    write_csv(
        REVIEW_FILE,
        review_sample,
        clean_fields,
    )

    report = {
        "input_records": len(accepted) + len(rejected),
        "candidate_records": len(accepted),
        "rejected_records": len(rejected),
        "human_review_sample_size": review_size,
        "rejection_reasons": dict(rejection_counts),
        "automatically_semantically_verified": False,
        "random_seed": SEED,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    REPORT_FILE.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n===== MT560 CLEANING REPORT =====")

    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nGenerated files:")
    print(CLEAN_FILE)
    print(REJECTED_FILE)
    print(REVIEW_FILE)
    print(REPORT_FILE)


if __name__ == "__main__":
    main()
