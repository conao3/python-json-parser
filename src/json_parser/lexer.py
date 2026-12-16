import re
from collections.abc import Iterable

import more_itertools

from . import subr, types

_WHITESPACE = " \t\n\r"
_NUMBER_CHARS = frozenset("0123456789.-+eE")
_DIGITS = frozenset("0123456789")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_ESCAPES = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}
_PUNCTUATION = {
    "{": types.const.TokenLeftBrace,
    "}": types.const.TokenRightBrace,
    "[": types.const.TokenLeftBracket,
    "]": types.const.TokenRightBracket,
    ",": types.const.TokenComma,
    ":": types.const.TokenColon,
}
_KEYWORDS = {
    "n": ("null", types.const.TokenNull),
    "t": ("true", types.const.TokenTrue),
    "f": ("false", types.const.TokenFalse),
}


class Lexer:
    def __init__(self, chars: Iterable[str]):
        self.chars = more_itertools.peekable(chars)

    def consume(self) -> str:
        return next(self.chars)

    def _parse_unicode_escape(self) -> int:
        digits = "".join(more_itertools.take(4, self.chars))
        if len(digits) != 4 or any(digit not in _HEX_DIGITS for digit in digits):
            raise types.LexerError("Expected four hexadecimal digits after \\u")
        return int(digits, 16)

    def parse_string(self) -> types.TokenString:
        self.consume()  # opening quote
        parts: list[str] = []
        previous_high: int | None = None
        for char in self.chars:
            if char == '"':
                return types.TokenString(value="".join(parts))

            if char == "\\":
                escape = next(self.chars, None)
                if escape == "u":
                    code = self._parse_unicode_escape()
                    if previous_high is not None and 0xDC00 <= code <= 0xDFFF:
                        code = (
                            0x10000 + ((previous_high - 0xD800) << 10) + code - 0xDC00
                        )
                        parts[-1] = chr(code)
                    else:
                        parts.append(chr(code))
                    previous_high = code if 0xD800 <= code <= 0xDBFF else None
                    continue
                if escape is None:
                    raise types.LexerError("Unterminated escape sequence")
                if escape not in _ESCAPES:
                    raise types.LexerError(f"Invalid string escape: {escape!r}")
                char = _ESCAPES[escape]
            elif ord(char) < 0x20:
                raise types.LexerError("Unescaped control character in string")
            parts.append(char)
            previous_high = None

        raise types.LexerError("Unterminated string")

    def parse_number(self) -> types.TokenInteger | types.TokenFloat:
        literal = "".join(
            subr.takewhile_inclusive(_NUMBER_CHARS.__contains__, self.chars)
        )
        if not _NUMBER.fullmatch(literal):
            raise types.LexerError(f"Invalid JSON number: {literal!r}")

        try:
            if any(marker in literal for marker in ".eE"):
                return types.TokenFloat(value=float(literal))
            return types.TokenInteger(value=int(literal))
        except (OverflowError, ValueError) as exc:
            raise types.LexerError(
                "JSON number exceeds Python's conversion limits"
            ) from exc

    def next_token(self) -> types.Token | None:
        char = self.chars.peek(None)
        if char is None:
            return None

        if char in _WHITESPACE:
            self.consume()
            return types.const.TokenWhiteSpace

        if char in _PUNCTUATION:
            self.consume()
            return _PUNCTUATION[char]

        if char in _KEYWORDS:
            keyword, token = _KEYWORDS[char]
            literal = "".join(more_itertools.take(len(keyword), self.chars))
            if literal != keyword:
                raise types.LexerError(f"Expected {keyword!r}, got {literal!r}")
            return token

        if char == "-" or char in _DIGITS:
            return self.parse_number()

        if char == '"':
            return self.parse_string()

        raise types.LexerError(f"Unexpected character: {char!r}")

    def tokenize(self) -> list[types.Token]:
        tokens: list[types.Token] = []
        while (token := self.next_token()) is not None:
            if token is not types.const.TokenWhiteSpace:
                tokens.append(token)
        return tokens
