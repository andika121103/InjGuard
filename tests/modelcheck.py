"""Compare a freshly trained model with the one in the repository: python -m tests.modelcheck path/to/committed/model.bin

Small differences between computers are fine. A different score means that model.bin does not come from this data.
"""
import csv
import sys
from pathlib import Path

from injguard.model import MODEL_PATH, read

DATA = Path(__file__).resolve().parent.parent / "data"


def run(path: str) -> None:
    committed, trained = read(Path(path)), read(MODEL_PATH)
    for name in ("id-test-3.csv", "holdout.csv"):
        with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                old, new = committed.proba(row["text"]), trained.proba(row["text"])
                assert abs(old - new) < 0.02, f"{name}: {old:.3f} in the repository, {new:.3f} after training"
    print("modelcheck OK")


if __name__ == "__main__":
    run(sys.argv[1])
