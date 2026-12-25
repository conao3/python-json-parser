from typing import TypeAlias

from . import lexer, parser, types

JsonValue: TypeAlias = (
    "None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]"
)


def read(arg: str) -> types.Value | None:
    """Read a single JSON document as an AST, or None for blank input."""
    tokens = lexer.Lexer(arg).tokenize()
    try:
        return parser.Parser(tokens).parse_document()
    except RecursionError as exc:
        raise types.ParserError("JSON document is nested too deeply") from exc


def _to_python(value: types.Value) -> JsonValue:
    if isinstance(value, types.ValueObject):
        return {key: _to_python(member) for key, member in value.value.items()}
    if isinstance(value, types.ValueArray):
        return [_to_python(item) for item in value.value]
    if isinstance(value, (types.ValueString, types.ValueInteger, types.ValueFloat)):
        return value.value
    if isinstance(value, types.ValueTrue):
        return True
    if isinstance(value, types.ValueFalse):
        return False
    if isinstance(value, types.ValueNull):
        return None
    raise TypeError(f"Unsupported AST value: {type(value).__name__}")


def loads(arg: str) -> JsonValue:
    """Decode one JSON document to native Python values."""
    value = read(arg)
    if value is None:
        raise types.ParserError("Expected a JSON value, got end of input")
    return _to_python(value)


def eval(arg: types.Value | None) -> types.Value | None:
    return arg


def print(arg: types.Value | None) -> str | None:
    if arg is None:
        return None
    try:
        return str(arg)
    except RecursionError as exc:
        raise types.ParserError("JSON document is nested too deeply") from exc


def rep(arg: str) -> str | None:
    return print(eval(read(arg)))
