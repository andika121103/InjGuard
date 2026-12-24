"""Hybrid TF-IDF char/word n-gram + LogisticRegression."""
from functools import lru_cache
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

MODEL_PATH = Path(__file__).resolve().parent / "data" / "model.joblib"


def build() -> Pipeline:
    features = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1, lowercase=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, lowercase=True)),
    ])
    return Pipeline([
        ("tfidf", features),
        ("clf", LogisticRegression(max_iter=1000, C=8.0, class_weight="balanced")),
    ])


def train(texts: list[str], labels: list[int]) -> Pipeline:
    pipe = build()
    pipe.fit(texts, labels)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, MODEL_PATH)
    load.cache_clear()
    return pipe


@lru_cache(maxsize=1)
def load() -> Pipeline | None:
    if MODEL_PATH.exists():
        return joblib.load(MODEL_PATH)
    return None


def predict_proba(pipe: Pipeline, text: str) -> float:
    """Peluang kelas injection (1)."""
    return float(pipe.predict_proba([text])[0][1])
