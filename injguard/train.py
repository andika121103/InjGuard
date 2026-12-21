"""Latih + evaluasi holdout: python -m injguard.train"""
import csv
from pathlib import Path

from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

from .model import train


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
    if len(texts) < 10:
        print("dataset terlalu kecil")
        return 1

    X_tr, X_te, y_tr, y_te = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42
    )
    pipe = train(X_tr, y_tr)
    y_pred = pipe.predict(X_te)
    p, r, f1, _ = precision_recall_fscore_support(y_te, y_pred, average="binary", zero_division=0)
    print(f"contoh: {len(texts)} (latih {len(X_tr)}, uji {len(X_te)})")
    print(f"akurasi latih: {pipe.score(X_tr, y_tr):.2%} | akurasi uji: {pipe.score(X_te, y_te):.2%}")
    print(f"kelas injection (uji): precision={p:.2f} recall={r:.2f} f1={f1:.2f}")
    print(f"model disimpan: {csv_path.parent / 'model.joblib'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
