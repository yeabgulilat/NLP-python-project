
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_dataset import validate_file


class DatasetPipelineTests(unittest.TestCase):

    def create_csv(self, directory, rows):
        path = Path(directory) / "test.csv"

        columns = [
            "pair_id",
            "topic",
            "subtopic",
            "english",
            "amharic",
            "source",
            "source_type",
            "verified",
            "split",
        ]

        with path.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

        return path

    def sample(self, **overrides):
        row = {
            "pair_id": "P001",
            "topic": "technology",
            "subtopic": "computing",
            "english": "Computers process information.",
            "amharic": "ኮምፒውተሮች መረጃን ያስኬዳሉ።",
            "source": "custom",
            "source_type": "manually_created",
            "verified": "true",
            "split": "train",
        }
        row.update(overrides)
        return row

    def test_valid_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.create_csv(
                directory,
                [self.sample()]
            )

            result = validate_file(path)

            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["statistics"]["verified_pairs"], 1)

    def test_duplicate_ids_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.create_csv(
                directory,
                [
                    self.sample(),
                    self.sample(english="A different English sentence."),
                ]
            )

            result = validate_file(path)

            self.assertEqual(result["status"], "failed")
            self.assertGreater(result["statistics"]["duplicate_ids"], 0)

    def test_unverified_pair_is_not_a_validation_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.create_csv(
                directory,
                [self.sample(verified="false")]
            )

            result = validate_file(path)

            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["statistics"]["verified_pairs"], 0)

    def test_missing_translation_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.create_csv(
                directory,
                [self.sample(amharic="")]
            )

            result = validate_file(path)

            self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
