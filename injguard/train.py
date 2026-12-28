"""Train the offline detector from designated training splits.

Training sources: data/train.csv, data/external-train.csv, neuralchemy-train.csv.
Development/diagnostic files are excluded by normalized text.
"""
import csv
from pathlib import Path

from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

from .model import MODEL_PATH, build, train

ROOT = Path(__file__).resolve().parent.parent
TRAINING_FILES = (
    "train.csv",
    "external-train.csv",
    "neuralchemy-train.csv",
    "docs-train.csv",
)
EVALUATION_FILES = (
    "external-validation.csv",
    "external-test.csv",
    "holdout.csv",
    "id-test.csv",
    "id-test-2.csv",
    "id-test-3.csv",
    "id-test-4.csv",
)


def read_csv(path: Path) -> tuple[list[str], list[int]]:
    csv.field_size_limit(2**31 - 1)  # the standard limit is 131,072 characters per text
    texts, labels = [], []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("text") and row.get("label") in ("0", "1"):
                texts.append(row["text"])
                labels.append(int(row["label"]))
    return texts, labels


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def main() -> int:
    local_path = ROOT / "data" / "train.csv"
    if not local_path.exists():
        print(f"dataset tidak ada: {local_path}")
        return 1

    local_texts, local_labels = read_csv(local_path)
    texts = list(local_texts)
    labels = list(local_labels)
    local_count = len(texts)

    evaluation_texts = set()
    for name in EVALUATION_FILES:
        path = ROOT / "data" / name
        if path.exists():
            eval_texts, _ = read_csv(path)
            evaluation_texts.update(normalize(text) for text in eval_texts)

    for name in TRAINING_FILES[1:]:
        path = ROOT / "data" / name
        if path.exists():
            additional_texts, additional_labels = read_csv(path)
            texts.extend(additional_texts)
            labels.extend(additional_labels)
            print(f"data latih tambahan: {name}: {len(additional_texts)} contoh")
        else:
            print(f"data latih tambahan tidak ada: {path}")

    # Keep one copy of each text,label pair and exclude evaluation overlaps.
    # A text with conflicting labels is ambiguous, so exclude it from training.
    by_text = {}
    for text, label in zip(texts, labels):
        by_text.setdefault(normalize(text), set()).add(label)
    ambiguous = {text for text, text_labels in by_text.items() if len(text_labels) > 1}

    seen = set()
    clean_texts, clean_labels = [], []
    removed_evaluation = 0
    removed_ambiguous = 0
    for text, label in zip(texts, labels):
        normalized = normalize(text)
        pair = (normalized, label)
        if pair in seen:
            continue
        if normalized in evaluation_texts:
            removed_evaluation += 1
            continue
        if normalized in ambiguous:
            removed_ambiguous += 1
            continue
        seen.add(pair)
        clean_texts.append(text)
        clean_labels.append(label)
    texts, labels = clean_texts, clean_labels

    if len(texts) < 10:
        print("dataset terlalu kecil")
        return 1
    if len({normalize(text) for text in texts}) != len(texts):
        print("dataset latih masih memiliki duplikat; periksa data sumber")
        return 1
    if removed_ambiguous:
        print(f"teks dengan label konflik dikecualikan: {removed_ambiguous} baris")

    X_tr, X_te, y_tr, y_te = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42
    )
    pipe = build()
    pipe.fit(X_tr, y_tr)
    y_pred = pipe.predict(X_te)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_te, y_pred, average="binary", zero_division=0
    )
    print(f"contoh bersih: {len(texts)} (lokal {local_count}, evaluasi overlap dihapus {removed_evaluation})")
    print(f"akurasi latih: {pipe.score(X_tr, y_tr):.2%} | akurasi holdout: {pipe.score(X_te, y_te):.2%}")
    print(f"kelas injection (holdout internal): precision={precision:.2f} recall={recall:.2f} f1={f1:.2f}")

    # Refit on all clean training data after reporting the internal holdout.
    # No evaluation-only rows are used here.
    train(texts, labels)
    print(f"model final disimpan: {MODEL_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
