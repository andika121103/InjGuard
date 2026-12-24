"""API utama: gabungan aturan heuristik + model ML."""
from dataclasses import dataclass, field

from .decode import decode_hidden, undisguise
from .model import load, predict_proba
from .rules import benign_rule_hits, rule_hits


HIGH_THRESHOLD = 0.80
MAX_CHARS = 2_000_000  # limit for the hook and the MCP server: up to about 9 seconds of scanning
MIN_MODEL_LETTERS = 8  # rulers, code symbols, and one-word headings carry no instruction


def split_sentences(text: str, max_chars: int = 1200) -> list[str]:
    """Split into sentences/paragraphs before applying context or model scores."""
    import re

    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]
    sentences = []
    for part in parts:
        if len(part) <= max_chars:
            sentences.append(part)
        else:
            sentences.extend(part[i:i + max_chars] for i in range(0, len(part), max_chars))
    return sentences or [text]


def split_chunks(text: str, max_chars: int = 1200) -> list[str]:
    """Backward-compatible chunk API; scanning itself uses sentence boundaries."""
    return split_sentences(text, max_chars)


@dataclass
class ScanResult:
    text: str
    risk_score: float          # 0..1, kombinasi aturan + model
    level: str                 # low / medium / high
    reasons: list[str] = field(default_factory=list)
    chunk_scores: list[dict] = field(default_factory=list)


def _level(score: float) -> str:
    if score >= HIGH_THRESHOLD:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def _scan_chunk(text: str, pipe) -> ScanResult:
    reasons: list[str] = []
    scores: list[float] = []
    hits = rule_hits(text)
    for name, weight in hits:
        scores.append(weight)
        reasons.append(f"rule:{name}")
    benign = benign_rule_hits(text)
    if pipe is not None and sum(map(str.isalpha, text)) >= MIN_MODEL_LETTERS:
        p = predict_proba(pipe, text)
        if benign and not hits and p < 0.4:
            reasons.append(f"benign:{benign[0]}")
        reasons.append(f"model:{p:.2f}")
        scores.append(p)
    top = max(scores) if scores else 0.0
    agree = len(scores) > 1 and all(s >= 0.4 for s in scores)
    score = round(min(1.0, top + (0.1 if agree else 0.0)), 3)
    return ScanResult(text=text, risk_score=score, level=_level(score), reasons=reasons)


def _scan_disguised(text: str, pipe) -> ScanResult:
    """Score a chunk as written and with disguised letters restored; keep the higher score."""
    result = _scan_chunk(text, pipe)
    plain = undisguise(text)
    if plain is not None:
        restored = _scan_chunk(plain, pipe)
        if restored.risk_score > result.risk_score:
            restored.text = text
            restored.reasons.append("decoded:disguised letters")
            return restored
    return result


def scan(text: str, *, max_chars: int = 1200, pipe=None) -> ScanResult:
    if not text or not text.strip():
        return ScanResult(text=text, risk_score=0.0, level="low", reasons=[])
    if pipe is None:
        pipe = load()
    decoded = decode_hidden(text)
    chunks = split_sentences(decoded, max_chars=max_chars)
    results = [_scan_disguised(chunk, pipe) for chunk in chunks]
    worst = max(results, key=lambda r: r.risk_score)
    worst.chunk_scores = [
        {"index": i, "text": r.text, "score": r.risk_score, "level": r.level, "reasons": r.reasons}
        for i, r in enumerate(results)
    ]
    worst.text = text
    return worst
