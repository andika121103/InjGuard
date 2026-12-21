"""Latih model: python -m injguard.train"""
from .model import train
from pathlib import Path
import csv


def main() -> int:
    csv_path = Path(__file__).resolve().parent.parent / "data" / "train.csv"
    if not csv_path.exists():
        print(f"dataset tidak ada: {csv_path}")
        return 1
    texts, labels = [], []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("text") and row.get("label") in ("0", "1"):
                texts.append(row["text"])
                labels.append(int(row["label"]))
    if not texts:
        print("dataset kosong")
        return 1
    pipe = train(texts, labels)
    acc = pipe.score(texts, labels)
    print(f"terlatih pada {len(texts)} contoh, akurasi train: {acc:.2%}")
    print(f"model disimpan: {csv_path.parent / 'model.joblib'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
