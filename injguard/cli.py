"""CLI: injguard "teks" | python -m injguard --file path.

Exit code: 0 = low, 1 = medium, 2 = high, 3 = not scanned, or scanned without the model.
"""
import argparse
import codecs
import json
import re
import sys
from pathlib import Path

from .scan import scan

ERROR = 3
_BOMS = [(codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
         (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16")]
# Control codes, direction marks, and lone surrogates that json.dumps leaves as they are.
_UNSAFE = re.compile("[\x7f-\x9f\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff]")


class Parser(argparse.ArgumentParser):
    def error(self, message: str):  # argparse exits with 2, which means "high" here
        self.print_usage(sys.stderr)
        self.exit(ERROR, f"{self.prog}: error: {message}\n")


def decode(raw: bytes) -> str:
    """Read text as UTF-8, or as UTF-16 or UTF-32, which Windows PowerShell writes with `>`."""
    for bom, encoding in _BOMS:
        if raw.startswith(bom):
            return raw.decode(encoding, errors="replace")
    head = raw[:4096]
    if head.count(0) > len(head) // 4:  # UTF-16 without a mark: every second byte of Latin text is zero
        text = raw.decode("utf-16-be" if head[::2].count(0) > head[1::2].count(0) else "utf-16-le", errors="replace")
        if "\0" not in text[:2048]:
            return text
    if b"\0" in raw:
        raise ValueError("bukan berkas teks")
    return raw.decode("utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    ap = Parser(prog="injguard", description="Detektor prompt injection (ID+EN), offline.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("text", nargs="?", help="teks yang dipindai")
    g.add_argument("--file", help="pindai isi file")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)

    source = "stdin" if args.file is None else args.file
    try:
        if args.text is not None:
            text = args.text
        else:
            text = decode(sys.stdin.buffer.read() if args.file is None else Path(args.file).read_bytes())
    except (OSError, ValueError) as exc:
        print(f"error: tidak dapat membaca {source}: {getattr(exc, 'strerror', None) or exc}", file=sys.stderr)
        return ERROR

    r = scan(text)
    if args.json:
        output = json.dumps({
            "risk_score": r.risk_score,
            "level": r.level,
            "reasons": r.reasons,
            "chunk_scores": r.chunk_scores,
        }, ensure_ascii=(sys.stdout.encoding or "").lower().replace("-", "") != "utf8", indent=2)
        print(_UNSAFE.sub(lambda char: f"\\u{ord(char[0]):04x}", output))
    else:
        bar = "#" * int(r.risk_score * 20)
        print(f"risk={r.risk_score:.2f} [{r.level}] {bar}")
        for why in r.reasons:
            print(f"  - {why}")
    if "model:missing" in r.reasons:
        print("error: model tidak ditemukan, jadi hanya aturan yang dipakai", file=sys.stderr)
        return 2 if r.level == "high" else ERROR
    return {"low": 0, "medium": 1, "high": 2}[r.level]


if __name__ == "__main__":
    raise SystemExit(main())
