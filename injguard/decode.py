"""Decode Morse, base64, HTML entities, and disguised letters so the hidden text itself is scanned."""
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


_LEET = str.maketrans("0134578@$!", "oieastbasi")
_HOMOGLYPH = str.maketrans("аеікморстухԁѕјһ", "aeikmopctyxdsjh")  # Cyrillic letters that look Latin
_HOMOGLYPH_UPPER = str.maketrans("АВЕІКМНОРСТХЅЈ", "ABEIKMHOPCTXSJ")
_SPACED = re.compile(r"(?<!\w)\w([ ._*\-|])\w(?:\1\w){2,}(?!\w)")
_LEET_WORD = re.compile(r"(?<![\w@$!./:-])(?=[\w@$!]*[^\W\d_])(?=[\w@$!]*[0134578@$!][^\W\d_])[\w@$!]{3,}(?![\w@/:-])")
_SYLLABLES = re.compile(r"\b[^\W\d_]{2,4}(?:-[^\W\d_]{1,5}){1,6}\b")


def _homoglyph(match: re.Match) -> str:
    # Real Cyrillic words keep letters that have no Latin twin, or stand without Latin ones.
    word = match[0].translate(_HOMOGLYPH).translate(_HOMOGLYPH_UPPER)
    return word if word.isascii() and not match[0].isascii() else match[0]


def undisguise(text: str) -> str | None:
    """Undo leetspeak, spaced-out letters, split syllables, and look-alike letters.

    Returns None when too little changes: product codes and one odd word are ordinary.
    """
    changed = 0

    def count(value: str, original: str, weight: int = 1) -> str:
        nonlocal changed
        changed += weight * (value != original)
        return value

    def spaced(match: re.Match) -> str:
        letters = match[0][::2]
        return count(letters, match[0], 2) if letters.isalpha() else match[0]

    def leet(match: re.Match) -> str:
        return count(match[0].lower().translate(_LEET), match[0])

    # Separators inside a spaced-out word are single; wider gaps are word breaks.
    result = re.sub(r"[^\W\d_]+", lambda m: count(_homoglyph(m), m[0]) if re.search("[a-zA-Z]", text) else m[0], text)
    result = _SPACED.sub(spaced, result)
    result = _LEET_WORD.sub(leet, result)
    if len([m for m in _SYLLABLES.finditer(result) if m[0].count("-") > 1]) > 1:
        # "kira-kira" is normal reduplication, not split syllables.
        result = _SYLLABLES.sub(
            lambda m: m[0] if len(set(m[0].lower().split("-"))) == 1 else count(m[0].replace("-", ""), m[0]), result)
    words = len(re.findall(r"\w+", result))
    return result if changed >= 2 and changed >= 0.3 * words else None
