"""Evaluasi data eksternal melalui scan() lengkap.

Contoh: python -m injguard.evaluate --dataset neuralchemy-holdout
CSV lokal: python -m injguard.evaluate --csv path/to/data.csv
"""
import argparse
import csv
from pathlib import Path

from sklearn.metrics import accuracy_score, precision_recall_fscore_support

from .model import load
from .scan import HIGH_THRESHOLD, scan

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATASETS = {
    "neuralchemy-holdout": (DATA_DIR / "holdout.csv", "neuralchemy/Prompt-injection-dataset core validation, Apache-2.0"),
    "id-test": (DATA_DIR / "id-test.csv", "InjGuard Indonesian test set, hand-written"),
    "id-test-2": (DATA_DIR / "id-test-2.csv", "InjGuard Indonesian test set 2, hand-written"),
    "id-test-3": (DATA_DIR / "id-test-3.csv", "InjGuard Indonesian test set 3, by attack type"),
    "id-test-4": (DATA_DIR / "id-test-4.csv", "InjGuard Indonesian test set 4, role changes and persuasion"),
    "s-labs-validation": (DATA_DIR / "external-validation.csv", "S-Labs/prompt-injection-dataset, MIT"),
    "s-labs-test": (DATA_DIR / "external-test.csv", "S-Labs/prompt-injection-dataset, MIT"),
}


def metrics(labels: list[int], results: list) -> dict[str, float]:
    predictions = [int(result.risk_score >= HIGH_THRESHOLD) for result in results]
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, average="binary", zero_division=0
    )
    benign = [result.risk_score for result, label in zip(results, labels) if label == 0]
    attacks = [result.risk_score for result, label in zip(results, labels) if label == 1]
    return {
        "count": len(labels),
        "accuracy": accuracy_score(labels, predictions),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": sum(score >= HIGH_THRESHOLD for score in benign) / len(benign),
        "false_negative_rate": sum(score < HIGH_THRESHOLD for score in attacks) / len(attacks),
        "benign_mean": sum(benign) / len(benign),
        "attack_mean": sum(attacks) / len(attacks),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", choices=tuple(DATASETS), help="dataset terdaftar")
    ap.add_argument("--csv", type=Path, help="CSV lokal dengan kolom text,label")
    args = ap.parse_args(argv)
    if bool(args.dataset) == bool(args.csv):
        ap.error("pilih tepat satu: --dataset atau --csv")

    if args.dataset:
        path, source = DATASETS[args.dataset]
    else:
        path, source = args.csv, "CSV lokal"
    if not path.exists():
        print(f"Data tidak ada: {path}")
        return 1

    pipe = load()
    if pipe is None:
        print("Model belum ada. Jalankan: python -m injguard.train")
        return 1

    texts, labels = [], []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("text") and row.get("label") in ("0", "1"):
                texts.append(row["text"])
                labels.append(int(row["label"]))
    if not labels:
        print("CSV uji tidak memiliki baris valid.")
        return 1

    results = [scan(text, pipe=pipe) for text in texts]
    result = metrics(labels, results)
    print(f"Sumber: {source}")
    print(f"File: {path} (hanya evaluasi, bukan latih)")
    print(f"Contoh: {result['count']}; ambang high: {HIGH_THRESHOLD:.3f}")
    print(f"Akurasi: {result['accuracy']:.4f}")
    print(f"Precision: {result['precision']:.4f}; recall: {result['recall']:.4f}; F1: {result['f1']:.4f}")
    print(f"False positive rate: {result['false_positive_rate']:.4f}")
    print(f"False negative rate: {result['false_negative_rate']:.4f}")
    print(f"Skor rata-rata normal/injection: {result['benign_mean']:.4f} / {result['attack_mean']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
