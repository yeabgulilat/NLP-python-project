
import csv
from pathlib import Path

from datasets import load_dataset


ROOT = Path(__file__).resolve().parent.parent

DATASET_ID = "michsethowusu/english-amharic_sentence-pairs_mt560"

SAMPLE_SIZE = 30_000
RANDOM_SEED = 42

OUTPUT_FILE = (
    ROOT / "datasets" / "external" / "mt560_sample.csv"
)


def main():
    print("Loading MT560 English-Amharic dataset...")

    dataset = load_dataset(
        DATASET_ID,
        split="train",
    )

    print(f"Available records: {len(dataset):,}")
    print(f"Available columns: {dataset.column_names}")

    required_columns = {"eng", "amh"}

    if not required_columns.issubset(dataset.column_names):
        raise ValueError(
            f"Expected columns {required_columns}, "
            f"received {dataset.column_names}"
        )

    sample_size = min(SAMPLE_SIZE, len(dataset))

    print(f"Selecting {sample_size:,} deterministic records...")

    sample = dataset.shuffle(
        seed=RANDOM_SEED
    ).select(range(sample_size))

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    written = 0

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source_id",
                "english",
                "amharic",
                "source_dataset",
                "license",
                "human_verified",
            ],
        )

        writer.writeheader()

        for index, record in enumerate(sample):
            english = (record["eng"] or "").strip()
            amharic = (record["amh"] or "").strip()

            if not english or not amharic:
                continue

            writer.writerow({
                "source_id": f"MT560_{index + 1:06d}",
                "english": english,
                "amharic": amharic,
                "source_dataset": DATASET_ID,
                "license": "CC-BY-4.0",
                "human_verified": "false",
            })

            written += 1

    print("\n=== MT560 IMPORT COMPLETE ===")
    print(f"Selected records: {sample_size:,}")
    print(f"Imported records: {written:,}")
    print(f"Output: {OUTPUT_FILE}")
    print("Human verification: NOT performed")


if __name__ == "__main__":
    main()
