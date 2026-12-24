"""Hybrid TF-IDF char/word n-gram + LogisticRegression.

scikit-learn is needed for training only. Scoring uses the exported weights and the
standard library, because importing scikit-learn takes seconds on every hook call.
"""
import json
import math
import re
import sys
from array import array
from functools import lru_cache
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent / "data" / "model.bin"
_MAGIC = b"INJGUARD1\n"
_WORD = re.compile(r"\b\w\w+\b")


def build():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    features = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1, lowercase=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, lowercase=True)),
    ])
    return Pipeline([
        ("tfidf", features),
        ("clf", LogisticRegression(max_iter=1000, C=30.0)),
    ])


# These must match TfidfVectorizer(analyzer="char_wb", (2, 4)) and (analyzer="word", (1, 2)).
def _char_ngrams(text: str) -> list[str]:
    grams = []
    for word in text.split():
        word = f" {word} "
        for n in (2, 3, 4):
            grams.extend(word[i:i + n] for i in range(max(1, len(word) - n + 1)))
            if len(word) <= n:
                break
    return grams


def _word_ngrams(text: str) -> list[str]:
    words = _WORD.findall(text)
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]


class Model:
    """parts: one (vocabulary, idf, coefficients) per analyzer, in the order char, word."""

    def __init__(self, parts, intercept: float):
        self.parts = parts
        self.intercept = intercept

    def proba(self, text: str) -> float:
        text = text.lower()
        logit = self.intercept
        for (vocabulary, idf, coef), ngrams in zip(self.parts, (_char_ngrams, _word_ngrams)):
            counts: dict[int, int] = {}
            for gram in ngrams(text):
                index = vocabulary.get(gram)
                if index is not None:
                    counts[index] = counts.get(index, 0) + 1
            norm = dot = 0.0
            for index, count in counts.items():
                weight = count * idf[index]
                norm += weight * weight
                dot += weight * coef[index]
            if norm:
                logit += dot / math.sqrt(norm)
        return 1 / (1 + math.exp(-logit)) if logit > -700 else 0.0


def export(pipe, path: Path) -> None:
    """Write a fitted pipeline as a header, vocabularies, and little-endian float32 weights."""
    vectorizers = [v for _, v in pipe.named_steps["tfidf"].transformer_list]
    clf = pipe.named_steps["clf"]
    coefs = clf.coef_[0]
    header, blobs, start = {"intercept": float(clf.intercept_[0]), "parts": []}, [], 0
    for vectorizer in vectorizers:
        terms = [str(t) for t in vectorizer.get_feature_names_out()]
        if any("\n" in t for t in terms):
            raise ValueError("vocabulary terms must not contain newlines")
        vocabulary = "\n".join(terms).encode()
        header["parts"].append({"terms": len(terms), "vocabulary_bytes": len(vocabulary)})
        blobs += [vocabulary, vectorizer.idf_.astype("<f4").tobytes(),
                  coefs[start:start + len(terms)].astype("<f4").tobytes()]
        start += len(terms)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_MAGIC + json.dumps(header).encode() + b"\n" + b"".join(blobs))


def read(path: Path) -> Model:
    raw = path.read_bytes()
    if not raw.startswith(_MAGIC):
        raise ValueError(f"not an InjGuard model: {path}")
    end = raw.index(b"\n", len(_MAGIC))
    header, position = json.loads(raw[len(_MAGIC):end]), end + 1

    def take(size: int) -> bytes:
        nonlocal position
        chunk = raw[position:position + size]
        if len(chunk) != size:
            raise ValueError(f"truncated InjGuard model: {path}")
        position += size
        return chunk

    def floats(count: int) -> array:
        values = array("f", take(4 * count))
        if sys.byteorder == "big":
            values.byteswap()
        return values

    parts = []
    for part in header["parts"]:
        terms = take(part["vocabulary_bytes"]).decode().split("\n")
        parts.append((dict(zip(terms, range(len(terms)))), floats(part["terms"]), floats(part["terms"])))
    return Model(parts, header["intercept"])


def train(texts: list[str], labels: list[int]):
    pipe = build()
    pipe.fit(texts, labels)
    export(pipe, MODEL_PATH)
    load.cache_clear()
    return pipe


@lru_cache(maxsize=1)
def load() -> Model | None:
    return read(MODEL_PATH) if MODEL_PATH.exists() else None


def predict_proba(pipe: Model, text: str) -> float:
    """Peluang kelas injection (1)."""
    return pipe.proba(text)
