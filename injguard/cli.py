"""CLI: injguard "teks" | python -m injguard --file path.

Exit code: 0 = low, 1 = medium, 2 = high.
"""
import argparse
import json
import sys
from pathlib import Path

from .scan import scan


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="injguard", description="Detektor prompt injection (ID+EN), offline.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("text", nargs="?", help="teks yang dipindai")
    g.add_argument("--file", help="pindai isi file")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)

    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"error: tidak dapat membaca {args.file}: {exc.strerror or exc}", file=sys.stderr)
            return 3
    elif args.text:
        text = args.text
    else:
        text = sys.stdin.read()

    r = scan(text)
    if args.json:
        print(json.dumps({
            "risk_score": r.risk_score,
            "level": r.level,
            "reasons": r.reasons,
            "chunk_scores": r.chunk_scores,
        }, ensure_ascii=False, indent=2))
    else:
        bar = "#" * int(r.risk_score * 20)
        print(f"risk={r.risk_score:.2f} [{r.level}] {bar}")
        for why in r.reasons:
            print(f"  - {why}")
    return {"low": 0, "medium": 1, "high": 2}[r.level]


if __name__ == "__main__":
    raise SystemExit(main())
