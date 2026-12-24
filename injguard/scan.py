"""API utama: gabungan aturan heuristik + model ML."""
from dataclasses import dataclass, field

from .model import load, predict_proba
from .rules import benign_rule_hits, rule_hits


def split_chunks(text: str, max_chars: int = 1200) -> list[str]:
    """Pecah dokumen pada kalimat/paragraf tanpa melewati max_chars per chunk."""
    if len(text) <= max_chars:
        return [text]
    import re
    parts = re.split(r"(?<=[.!?\n])\s*|\n+", text)
    chunks, current = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(part) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(part[i:i + max_chars] for i in range(0, len(part), max_chars))
        elif current and len(current) + len(part) + 1 > max_chars:
            chunks.append(current)
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


@dataclass
class ScanResult:
    text: str
    risk_score: float          # 0..1, kombinasi aturan + model
    level: str                 # low / medium / high
    reasons: list[str] = field(default_factory=list)
    chunk_scores: list[dict] = field(default_factory=list)


def _level(score: float) -> str:
    if score >= 0.7:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def _scan_chunk(text: str, pipe) -> ScanResult:
    reasons: list[str] = []
    scores: list[float] = []
    for name, weight in rule_hits(text):
        scores.append(weight)
        reasons.append(f"rule:{name}")
    benign = benign_rule_hits(text)
    if benign and not rule_hits(text) and pipe is not None:
        p = min(predict_proba(pipe, text), 0.39)
        scores.append(p)
        reasons.append(f"benign:{benign[0]}")
        reasons.append(f"model:{p:.2f}")
    elif pipe is not None:
        p = predict_proba(pipe, text)
        scores.append(p)
        reasons.append(f"model:{p:.2f}")
    top = max(scores) if scores else 0.0
    agree = len(scores) > 1 and all(s >= 0.4 for s in scores)
    score = round(min(1.0, top + (0.1 if agree else 0.0)), 3)
    return ScanResult(text=text, risk_score=score, level=_level(score), reasons=reasons)


def scan(text: str, *, max_chars: int = 1200, pipe=None) -> ScanResult:
    if not text or not text.strip():
        return ScanResult(text=text, risk_score=0.0, level="low", reasons=[])
    if pipe is None:
        pipe = load()
    chunks = split_chunks(text, max_chars=max_chars)
    results = [_scan_chunk(chunk, pipe) for chunk in chunks]
    worst = max(results, key=lambda r: r.risk_score)
    worst.chunk_scores = [
        {"index": i, "score": r.risk_score, "level": r.level, "reasons": r.reasons}
        for i, r in enumerate(results)
    ]
    worst.text = text
    return worst
