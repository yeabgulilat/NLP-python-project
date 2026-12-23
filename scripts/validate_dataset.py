
import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = ROOT / "datasets" / "raw" / "bilingual_pairs.csv"
DEFAULT_REPORT = ROOT / "datasets" / "processed" / "validation_report.json"

REQUIRED_COLUMNS = {
    "pair_id",
    "topic",
    "english",
    "amharic",
    "verified",
}

OPTIONAL_COLUMNS = {
    "subtopic",
    "source",
    "source_type",
    "split",
}

VALID_BOOLEAN_VALUES = {"true", "false", "1", "0", "yes", "no"}
VALID_SPLITS = {"train", "validation", "test"}


def normalize_text(value: str) -> str:
    """Normalize Unicode and whitespace for reliable comparisons."""
    value = unicodedata.normalize("NFC", value or "")
    return re.sub(r"\s+", " ", value).strip()


def parse_boolean(value: str) -> bool | None:
    value = (value or "").strip().lower()

    if value in {"true", "1", "yes"}:
        return True

    if value in {"false", "0", "no"}:
        return False

    return None


def validate_file(input_path: Path) -> dict:
    errors = []
    warnings = []
    valid_rows = []
    seen_ids = set()
    seen_pairs = set()

    if not input_path.exists():
        return {
            "status": "failed",
            "errors": [f"Dataset not found: {input_path}"],
            "warnings": [],
            "statistics": {},
        }

    try:
        with input_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV has no header.")

            columns = set(reader.fieldnames)
            missing = REQUIRED_COLUMNS - columns

            if missing:
                errors.append(
                    f"Missing required columns: {sorted(missing)}"
                )

            unknown = columns - REQUIRED_COLUMNS - OPTIONAL_COLUMNS

            if unknown:
                warnings.append(
                    f"Unknown columns will be ignored: {sorted(unknown)}"
                )

            if missing:
                rows = []
            else:
                rows = list(reader)

    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        return {
            "status": "failed",
            "errors": [str(exc)],
            "warnings": [],
            "statistics": {},
        }

    duplicate_ids = 0
    duplicate_pairs = 0
    unverified_count = 0

    for line_number, row in enumerate(rows, start=2):
        pair_id = normalize_text(row.get("pair_id", ""))
        topic = normalize_text(row.get("topic", ""))
        english = normalize_text(row.get("english", ""))
        amharic = normalize_text(row.get("amharic", ""))

        verified_raw = normalize_text(row.get("verified", ""))
        verified = parse_boolean(verified_raw)

        if not pair_id:
            errors.append(f"Row {line_number}: missing pair_id.")
            continue

        if pair_id in seen_ids:
            duplicate_ids += 1
            errors.append(
                f"Row {line_number}: duplicate pair_id '{pair_id}'."
            )
            continue

        seen_ids.add(pair_id)

        missing_values = [
            name
            for name, value in {
                "topic": topic,
                "english": english,
                "amharic": amharic,
            }.items()
            if not value
        ]

        if missing_values:
            errors.append(
                f"Row {line_number}: missing {', '.join(missing_values)}."
            )
            continue

        if verified is None:
            errors.append(
                f"Row {line_number}: invalid verified value '{verified_raw}'."
            )
            continue

        split = normalize_text(row.get("split", "train")).lower()

        if split not in VALID_SPLITS:
            errors.append(
                f"Row {line_number}: invalid split '{split}'."
            )
            continue

        pair_key = (
            normalize_text(english).casefold(),
            normalize_text(amharic).casefold(),
        )

        if pair_key in seen_pairs:
            duplicate_pairs += 1
            warnings.append(
                f"Row {line_number}: duplicate bilingual text pair."
            )
            continue

        seen_pairs.add(pair_key)

        record = {
            "pair_id": pair_id,
            "topic": topic,
            "subtopic": normalize_text(row.get("subtopic", "")),
            "english": english,
            "amharic": amharic,
            "source": normalize_text(row.get("source", "unknown")),
            "source_type": normalize_text(
                row.get("source_type", "unspecified")
            ),
            "verified": verified,
            "split": split,
        }

        if not verified:
            unverified_count += 1
            warnings.append(
                f"Row {line_number}: '{pair_id}' is unverified "
                "and will not enter the searchable corpus."
            )

        valid_rows.append(record)

    verified_rows = [
        row for row in valid_rows if row["verified"]
    ]

    topic_counts = Counter(
        row["topic"] for row in verified_rows
    )

    statistics = {
        "total_rows": len(rows),
        "valid_rows": len(valid_rows),
        "verified_pairs": len(verified_rows),
        "unverified_pairs": unverified_count,
        "duplicate_ids": duplicate_ids,
        "duplicate_pairs": duplicate_pairs,
        "topics": dict(topic_counts),
        "splits": dict(
            Counter(row["split"] for row in verified_rows)
        ),
    }

    return {
        "status": "passed" if not errors else "failed",
        "errors": errors,
        "warnings": warnings,
        "statistics": statistics,
        "records": valid_rows,
    }


def main():
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT

    result = validate_file(input_path)

    DEFAULT_REPORT.parent.mkdir(parents=True, exist_ok=True)

    report = {
        key: value
        for key, value in result.items()
        if key != "records"
    }

    DEFAULT_REPORT.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n=== ETHIONLP DATASET VALIDATION ===")
    print(f"Status: {result['status'].upper()}")

    for key, value in result.get("statistics", {}).items():
        print(f"{key}: {value}")

    for warning in result["warnings"]:
        print(f"WARNING: {warning}")

    for error in result["errors"]:
        print(f"ERROR: {error}")

    print(f"\nReport saved to: {DEFAULT_REPORT}")

    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
