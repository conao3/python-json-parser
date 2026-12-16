from collections.abc import Iterable
from typing import TypeVar

import more_itertools

from . import types

T = TypeVar("T", bound=types.Token)


class Parser:
    def __init__(self, tokens: Iterable[types.Token]):
        self.tokens = more_itertools.peekable(tokens)

    def consume(self) -> types.Token:
        token = next(self.tokens, None)
        if token is None:
            raise types.ParserError("Unexpected end of input")
        return token

    def expect(self, token: type[T]) -> T:
        actual = next(self.tokens, None)
        if actual is None:
            raise types.ParserError(f"Expected {token.__name__}, got end of input")
        if not isinstance(actual, token):
            raise types.ParserError(
                f"Expected {token.__name__}, got {type(actual).__name__}"
            )
        return actual

    def _take_if(self, token: type[types.Token]) -> bool:
        if not isinstance(self.tokens.peek(None), token):
            return False
        self.consume()
        return True

    def _require_value(self) -> types.Value:
        value = self.parse()
        if value is None:
            raise types.ParserError("Expected a JSON value, got end of input")
        return value

    def parse_object(self) -> types.ValueObject:
        self.expect(types.TokenLeftBrace)
        members: dict[str, types.Value] = {}
        if not self._take_if(types.TokenRightBrace):
            while True:
                key = self.expect(types.TokenString)
                self.expect(types.TokenColon)
                members[key.value] = self._require_value()
                if self._take_if(types.TokenRightBrace):
                    break
                self.expect(types.TokenComma)
        return types.ValueObject(value=members)

    def parse_array(self) -> types.ValueArray:
        self.expect(types.TokenLeftBracket)
        values: list[types.Value] = []
        if not self._take_if(types.TokenRightBracket):
            while True:
                values.append(self._require_value())
                if self._take_if(types.TokenRightBracket):
                    break
                self.expect(types.TokenComma)
        return types.ValueArray(value=values)

    def parse(self) -> types.Value | None:
        """Parse one value, leaving later tokens available to the caller."""
        token = self.tokens.peek(None)
        if token is None:
            return None
        if isinstance(token, types.TokenLeftBrace):
            return self.parse_object()
        if isinstance(token, types.TokenLeftBracket):
            return self.parse_array()

        self.consume()
        if isinstance(token, types.TokenTrue):
            return types.const.ValueTrue
        if isinstance(token, types.TokenFalse):
            return types.const.ValueFalse
        if isinstance(token, types.TokenNull):
            return types.const.ValueNull
        if isinstance(token, types.TokenString):
            return types.ValueString(value=token.value)
        if isinstance(token, types.TokenInteger):
            return types.ValueInteger(value=token.value)
        if isinstance(token, types.TokenFloat):
            return types.ValueFloat(value=token.value)
        raise types.ParserError(f"Expected a JSON value, got {type(token).__name__}")

    def parse_document(self) -> types.Value | None:
        """Parse one complete document, returning None only for empty input."""
        value = self.parse()
        token = self.tokens.peek(None)
        if token is not None:
            raise types.ParserError(
                f"Unexpected token after JSON value: {type(token).__name__}"
            )
        return value
