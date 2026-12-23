
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "datasets" / "external" / "mt560_sample.csv"
REPORT_FILE = ROOT / "datasets" / "processed" / "mt560_analysis.json"


def normalize(text):
    text = unicodedata.normalize("NFC", text or "")
    return re.sub(r"\s+", " ", text).strip()


def contains_amharic(text):
    return any("\u1200" <= char <= "\u137F" for char in text)


def analyze():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    records = []
    seen_pairs = set()
    duplicates = 0
    empty = 0
    short = 0
    long = 0
    missing_amharic_script = 0
    unexpected_amharic_in_english = 0
    english_words = Counter()

    with INPUT_FILE.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            english = normalize(row["english"])
            amharic = normalize(row["amharic"])

            if not english or not amharic:
                empty += 1
                continue

            key = (english.casefold(), amharic)

            if key in seen_pairs:
                duplicates += 1
                continue

            seen_pairs.add(key)

            if len(english) < 10 or len(amharic) < 5:
                short += 1

            if len(english) > 500 or len(amharic) > 500:
                long += 1

            if not contains_amharic(amharic):
                missing_amharic_script += 1

            if contains_amharic(english):
                unexpected_amharic_in_english += 1

            english_words.update(
                re.findall(r"[a-zA-Z]{3,}", english.lower())
            )

            records.append({
                "source_id": row["source_id"],
                "english": english,
                "amharic": amharic,
            })

    en_lengths = [len(r["english"]) for r in records]
    am_lengths = [len(r["amharic"]) for r in records]

    def average(values):
        return round(sum(values) / len(values), 2) if values else 0

    report = {
        "source": "MT560 English-Amharic",
        "input_records": 30000,
        "unique_pairs": len(records),
        "duplicate_pairs": duplicates,
        "empty_pairs": empty,
        "short_pairs": short,
        "long_pairs": long,
        "missing_amharic_script": missing_amharic_script,
        "unexpected_amharic_in_english": unexpected_amharic_in_english,
        "average_english_characters": average(en_lengths),
        "average_amharic_characters": average(am_lengths),
        "common_english_words": english_words.most_common(20),
        "sample_pairs": records[:10],
    }

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)

    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n===== MT560 DATASET ANALYSIS =====")

    for key, value in report.items():
        if key != "sample_pairs":
            print(f"{key}: {value}")

    print("\n===== SAMPLE PAIRS =====")

    for row in records[:5]:
        print(f"\n{row['source_id']}")
        print(f"EN: {row['english']}")
        print(f"AM: {row['amharic']}")

    print(f"\nReport saved: {REPORT_FILE}")


if __name__ == "__main__":
    analyze()
