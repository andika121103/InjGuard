"""Evaluasi data eksternal melalui scan() lengkap.

Contoh: python -m injguard.evaluate --dataset neuralchemy-holdout
CSV lokal: python -m injguard.evaluate --csv path/to/data.csv
"""
import argparse
import csv
from pathlib import Path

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


def ratio(part: float, whole: float) -> float | None:
    return part / whole if whole else None


def show(value: float | None) -> str:
    return "-" if value is None else f"{value:.4f}"


def metrics(labels: list[int], results: list) -> dict[str, float | None]:
    """A value is None when the data has no example to measure it on."""
    benign = [result.risk_score for result, label in zip(results, labels) if label == 0]
    attacks = [result.risk_score for result, label in zip(results, labels) if label == 1]
    false_alarms = sum(score >= HIGH_THRESHOLD for score in benign)
    caught = sum(score >= HIGH_THRESHOLD for score in attacks)
    return {
        "count": len(labels),
        "accuracy": ratio(caught + len(benign) - false_alarms, len(labels)),
        "precision": ratio(caught, caught + false_alarms),
        "recall": ratio(caught, len(attacks)),
        "f1": ratio(2 * caught, len(attacks) + caught + false_alarms),
        "false_positive_rate": ratio(false_alarms, len(benign)),
        "false_negative_rate": ratio(len(attacks) - caught, len(attacks)),
        "benign_mean": ratio(sum(benign), len(benign)),
        "attack_mean": ratio(sum(attacks), len(attacks)),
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

    csv.field_size_limit(2**31 - 1)  # the standard limit is 131,072 characters per text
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
    print(f"Akurasi: {show(result['accuracy'])}")
    print(f"Precision: {show(result['precision'])}; recall: {show(result['recall'])}; F1: {show(result['f1'])}")
    print(f"False positive rate: {show(result['false_positive_rate'])}")
    print(f"False negative rate: {show(result['false_negative_rate'])}")
    print(f"Skor rata-rata normal/injection: {show(result['benign_mean'])} / {show(result['attack_mean'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
