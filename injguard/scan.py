"""API utama: gabungan aturan heuristik + model ML."""
import re
import time
from dataclasses import dataclass, field

from .decode import decode_hidden, undisguise
from .model import load, predict_proba
from .rules import benign_rule_hits, rule_hits, rule_starts


HIGH_THRESHOLD = 0.80
MAX_CHARS = 2_000_000  # limit for the hook and the MCP server: see TIME_LIMIT for how long that may take
TIME_LIMIT = 40  # seconds, for the hook and the MCP server: hosts stop a hook after 60 without telling the AI
MIN_MODEL_LETTERS = 8  # rulers, code symbols, and one-word headings carry no instruction
# The model scores a whole piece at once, so ordinary words around a sentence dilute it. Long lines without
# full stops (web pages on one line, tables, lists) are therefore also scored in short overlapping windows.
WINDOW = 120
OVERLAP = 60
_CELL = re.compile(r"\s*\|\s*|\t+")
_TAG = re.compile(r"<(?:!--.{0,1000}?-->|/?([a-zA-Z][\w-]{0,20})[^<>]{0,1000}>)", re.DOTALL)
_INLINE_TAGS = {"a", "abbr", "b", "bdi", "cite", "code", "em", "font", "i", "ins", "mark", "s", "small", "span", "strong",
                "sub", "sup", "u"}


def split_sentences(text: str, max_chars: int = 1200) -> list[str]:
    """Split into sentences/paragraphs before applying context or model scores."""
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


def split_windows(text: str) -> list[str]:
    """Cut a long piece at HTML tags and table cells, then into overlapping windows of whole words."""
    extra = []

    def tag(match: re.Match) -> str:
        if match[0].count(" ") > 2:  # attributes and comments can hold a sentence too
            extra.append(match[0])
        return "" if (match[1] or "").lower() in _INLINE_TAGS else "\n"

    pieces = [cell.strip() for line in _TAG.sub(tag, text).split("\n") for cell in _CELL.split(line)] + extra
    windows = []
    for piece in pieces:
        if len(piece) > WINDOW:  # judge the words from a rule match on, without the ordinary words before it
            windows += [piece[start:start + WINDOW].rpartition(" ")[0].strip() for start in rule_starts(piece)]
        start = 0
        while len(piece) - start > WINDOW + OVERLAP:
            end = piece.rfind(" ", start + WINDOW // 2, start + WINDOW)
            if end < 0:
                end = start + WINDOW
            windows.append(piece[start:end])
            back = max(end - OVERLAP, start + WINDOW // 4)  # always moves forward
            space = piece.find(" ", back, end)
            start = space + 1 if space >= 0 else back
        windows.append(piece[start:])
    # A menu entry or a table heading of one or two words carries no instruction, and the model misjudges it.
    return [window for window in windows if window.count(" ") > 1 or len(window) > OVERLAP]


@dataclass
class ScanResult:
    text: str
    risk_score: float          # 0..1, kombinasi aturan + model
    level: str                 # low / medium / high
    reasons: list[str] = field(default_factory=list)
    chunk_scores: list[dict] = field(default_factory=list)
    unscanned: int = 0         # pieces left out because time_limit ran out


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


def _scan_part(text: str, pipe) -> tuple[ScanResult, str]:
    """Score a piece and its windows. Returns the highest result and the words it comes from."""
    result, match = _scan_disguised(text, pipe), text
    if len(text) > WINDOW:
        for window in split_windows(text):
            part = _scan_disguised(window, pipe)
            # On equal high scores the window wins, because it shows the reader which words are meant.
            if part.risk_score > result.risk_score or part.risk_score == result.risk_score >= HIGH_THRESHOLD:
                result, match = part, window
        result.text = text
    return result, match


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


def scan(text: str, *, max_chars: int = 1200, pipe=None, time_limit: float | None = None) -> ScanResult:
    """Score a text. After time_limit seconds the rest is left out, and `unscanned` counts those pieces."""
    started = time.monotonic()
    if not text or not text.strip():
        return ScanResult(text=text, risk_score=0.0, level="low", reasons=[])
    if pipe is None:
        pipe = load()
    decoded = decode_hidden(text)
    chunks = split_sentences(decoded, max_chars=max_chars)
    results = []
    for chunk in chunks:
        if results and time_limit is not None and time.monotonic() - started > time_limit:
            break
        results.append(_scan_part(chunk, pipe))
    worst = max((result for result, _ in results), key=lambda r: r.risk_score)
    worst.chunk_scores = [
        {"index": i, "text": r.text, "score": r.risk_score, "level": r.level, "reasons": r.reasons, "match": match}
        for i, (r, match) in enumerate(results)
    ]
    worst.text = text
    worst.unscanned = len(chunks) - len(results)
    if pipe is None:
        worst.reasons.append("model:missing")
    return worst
