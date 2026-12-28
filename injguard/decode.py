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
_BASE64_RUN = re.compile(r"(?<![\w+/-])[A-Za-z0-9+/_-]{16,}={0,2}(?![\w+/=-])")
# Characters that show nothing on screen: joiners, direction marks, fillers, variation selectors, tags.
_HIDDEN = ("\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\u3164"
           "\ufe00-\ufe0f\ufeff\uffa0\ufff9-\ufffb\U0001d173-\U0001d17a\U000e0000-\U000e0fff")
_INVISIBLE = re.compile(f"[{_HIDDEN}]")
_HIDDEN_GAP = re.compile(rf"(?<=\w)[{_HIDDEN}]+(?=\w)")
# Tag characters mirror ASCII, and language models can read them. Flag emoji use a few after a black flag.
_FLAG = re.compile("\U0001f3f4[\U000e0020-\U000e007e]{1,6}\U000e007f")
_TAGS = re.compile("[\U000e0020-\U000e007e]+")
# Long base64 data on one line, or cut into the 60 to 76 characters per line that mail and certificates use.
_LONG_BASE64 = re.compile(r"[A-Za-z0-9+/_-]{200,}={0,2}|(?:[A-Za-z0-9+/]{60,76}\r?\n){3,}[A-Za-z0-9+/]*={0,2}")
_BLOCK = 64


def _reveal(text: str) -> str:
    """Remove invisible characters, and add on lines of their own what they spell or separate."""
    if not _INVISIBLE.search(text):
        return text
    # A letter or two at a time is one text spread over others; longer runs are texts of their own.
    tags = "".join(run + "\n" * (len(run) > 3) for run in _TAGS.findall(_FLAG.sub("", text)))
    spelled = tags.translate({0xE0000 + code: code for code in range(0x20, 0x7F)})
    text = _TAGS.sub("", text)
    # Between words an invisible character can stand for a space, so read those lines both ways.
    spaced = [_INVISIBLE.sub("", _HIDDEN_GAP.sub(" ", line)) for line in text.split("\n") if _HIDDEN_GAP.search(line)]
    return "\n".join([_INVISIBLE.sub("", text), *spaced, *([spelled] if spelled else [])])


def _random_looking(block: str) -> bool:
    """Encoded binary data switches between capitals, small letters, and digits all the time; words do not."""
    if len(set(block)) < 3 or len(block) <= 16:  # empty image areas, and the end of a run
        return True
    kinds = [char.isupper() + 2 * char.islower() for char in block]
    return 0.43 * len(block) < sum(a != b for a, b in zip(kinds, kinds[1:])) < 0.88 * len(block)


def drop_binary(text: str) -> str:
    """Decode long base64 text, and remove long base64 data such as images: the model misjudges it."""
    def replace(match: re.Match) -> str:
        run = "".join(match[0].split())
        hidden = _base64_text(run)
        if hidden is not None:
            return "\n" + hidden + "\n"
        blocks = [run[i:i + _BLOCK] for i in range(0, len(run), _BLOCK)]
        # Blocks that could be words stay, joined to each other, so that text cannot pose as an image.
        return "\n" + "".join("\n" if _random_looking(block) else block for block in blocks) + "\n"

    return _LONG_BASE64.sub(replace, text)


def _morse(match: re.Match) -> str:
    words = [word.split() for word in re.split(r"[/|\n]", match[0])]
    codes = [code for word in words for code in word]
    known = sum(code in _MORSE for code in codes)
    # Markdown tables and rulers also look like Morse: require varied, valid codes.
    if len(set(codes)) < 5 or known < 0.9 * len(codes):
        return match[0]
    return "\n" + " ".join("".join(_MORSE.get(code, "") for code in word) for word in words) + "\n"


def _base64_text(run: str) -> str | None:
    """Return the text that a base64 run stands for, or None if it is not text."""
    raw = run.rstrip("=").replace("-", "+").replace("_", "/")
    try:
        text = _reveal(base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True).decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError):
        return None
    # Ordinary identifiers can decode to noise; real text is printable and has words.
    if not all(char.isprintable() or char in "\r\n\t" for char in text) or not re.search(r"[^\W\d_]{3,}", text):
        return None
    return text


def _base64(match: re.Match) -> str:
    text = _base64_text(match[0])
    return match[0] if text is None else "\n" + text + "\n"


def decode_hidden(text: str) -> str:
    """Return text with encoded parts replaced by their decoded content."""
    text = drop_binary(_reveal(html.unescape(text)))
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
