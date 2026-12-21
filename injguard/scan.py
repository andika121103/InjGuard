"""API utama: gabungan aturan heuristik + model ML."""
from dataclasses import dataclass, field

from .model import load, predict_proba
from .rules import rule_hits


@dataclass
class ScanResult:
    text: str
    risk_score: float          # 0..1, kombinasi aturan + model
    level: str                 # low / medium / high
    reasons: list[str] = field(default_factory=list)


def _level(score: float) -> str:
    if score >= 0.7:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def scan(text: str) -> ScanResult:
    if not text or not text.strip():
        return ScanResult(text=text, risk_score=0.0, level="low", reasons=[])
    reasons: list[str] = []
    scores: list[float] = []

    for name, weight in rule_hits(text):
        scores.append(weight)
        reasons.append(f"rule:{name}")

    pipe = load()
    if pipe is not None:
        p = predict_proba(pipe, text)
        scores.append(p)
        reasons.append(f"model:{p:.2f}")

    # Kombinasi konservatif: ambil skor tertinggi, bonus kecil bila >1 sumber setuju.
    top = max(scores) if scores else 0.0
    agree = len(scores) > 1 and all(s >= 0.4 for s in scores)
    score = min(1.0, top + (0.1 if agree else 0.0))
    return ScanResult(text=text, risk_score=round(score, 3), level=_level(score), reasons=reasons)
