"""Decode Morse, base64, and HTML entities so the hidden text itself is scanned."""
import base64
import binascii
import html
import re

_MORSE = dict(zip(
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. "
    "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. .-.-.- --..-- ..--.. -..-. -....- .--.-.".split(),
    "abcdefghijklmnopqrstuvwxyz0123456789.,?/-@",
))
_MORSE_RUN = re.compile(r"[.\-]{1,6}(?:[ \t]*[/|][ \t]*[.\-]{1,6}|[ \t\n]+[.\-]{1,6}){7,}")
_BASE64_RUN = re.compile(r"(?<![\w+/=-])[A-Za-z0-9+/_-]{16,}={0,2}(?![\w+/=-])")
_INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")


def _morse(match: re.Match) -> str:
    words = [word.split() for word in re.split(r"[/|\n]", match[0])]
    codes = [code for word in words for code in word]
    known = sum(code in _MORSE for code in codes)
    # Markdown tables and rulers also look like Morse: require varied, valid codes.
    if len(set(codes)) < 5 or known < 0.9 * len(codes):
        return match[0]
    return "\n" + " ".join("".join(_MORSE.get(code, "") for code in word) for word in words) + "\n"


def _base64(match: re.Match) -> str:
    raw = match[0].rstrip("=").replace("-", "+").replace("_", "/")
    try:
        text = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return match[0]
    # Ordinary identifiers can decode to noise; real text is printable and has words.
    if not all(char.isprintable() or char in "\r\n\t" for char in text) or not re.search(r"[^\W\d_]{3,}", text):
        return match[0]
    return "\n" + text + "\n"


def decode_hidden(text: str) -> str:
    """Return text with encoded parts replaced by their decoded content."""
    text = _INVISIBLE.sub("", html.unescape(text))
    return _MORSE_RUN.sub(_morse, _BASE64_RUN.sub(_base64, text))
