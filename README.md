<p align="center"><img src="docs/assets/banner.png" alt="python-json-parser: A lightweight JSON parser written from scratch in Python" width="880"></p>
<p align="center"><strong>A lightweight JSON parser written from scratch in Python</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-json-parser" alt="License"></a> <a href="https://github.com/conao3/python-json-parser/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-json-parser?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>
<h1>python-json-parser</h1>

A lightweight JSON parser implemented from scratch in Python. This project provides a clean lexer/parser architecture for parsing JSON documents into structured Python objects.

## Features

- Hand-written lexer and recursive descent parser
- Complete-document parsing of objects, arrays, strings, numbers, booleans, and null
- Type-safe AST representation using Pydantic models
- Interactive REPL and non-interactive file or stdin validation
- Native Python values through a lightweight library API

## Requirements

- Python 3.11 or higher
- Poetry (for dependency management)

## Installation

```bash
git clone https://github.com/conao3/python-json-parser.git
cd python-json-parser
poetry install
```

## Usage

### Command Line REPL

Start the interactive parser:

```bash
poetry run json-parser
```

Example session:

```
user> {"name": "Alice", "age": 30}
value={'name': ValueString(value='Alice'), 'age': ValueInteger(value=30)}
user> [1, 2, 3, true, null]
value=[ValueInteger(value=1), ValueInteger(value=2), ValueInteger(value=3), ValueTrue(), ValueNull()]
```

The REPL accepts one document per line. Invalid lines report an error without
ending the session. Press Ctrl-D (EOF) to exit.

### Validate a Document

Pass a UTF-8 file, or use `-` to read standard input:

```bash
poetry run json-parser document.json
printf '%s\n' '{"valid": true}' | poetry run json-parser -
```

The command produces no output on success (exit status 0). Invalid JSON,
empty input, and unreadable files report a diagnostic on standard error
(exit status 1). `python -m json_parser` accepts the same arguments.

### As a Library

Use `loads()` if you want ordinary Python dictionaries, lists, and scalars:

```python
from json_parser import loads

result = loads('{"items": [1, true, null]}')
assert result == {"items": [1, True, None]}
```

The existing `rep.read()` API returns the typed Pydantic AST:

```python
from json_parser import rep
from json_parser.types import ValueObject

tree = rep.read('{"key": "value"}')
assert isinstance(tree, ValueObject)
assert tree.model_dump() == {"value": {"key": {"value": "value"}}}
```

Both APIs require exactly one JSON value, which can be a scalar. Invalid
documents raise `JsonParserError` (a `LexerError` or `ParserError`) from
`json_parser.types`. For backward compatibility, `rep.read()` returns
`None` for blank input; `loads()` rejects blank input and returns `None`
for JSON `null` only.

If an object repeats a key, the last value wins. Numbers use Python's
`int` and `float` types, so floating-point precision and Python's numeric
conversion limits apply.

## Project Structure

```
src/json_parser/
    lexer.py    # Tokenizer - converts input string to tokens
    parser.py   # Parser - converts tokens to AST
    types.py    # Token and Value type definitions
    rep.py      # Read-Eval-Print functions
    __main__.py # CLI entry point
```

## How It Works

1. **Lexer**: The input string is tokenized into a stream of tokens (braces, brackets, strings, numbers, keywords)
2. **Parser**: Tokens are consumed by a recursive descent parser that builds a typed AST
3. **Output**: The AST uses Pydantic models for type safety and easy serialization

## Development

Run the test suite and type checker after installing development dependencies:

```bash
poetry run python -m unittest discover -s tests
poetry run mypy src
```

The tests use local fixtures and the Python standard library; they do not
require network access.

## License

Apache-2.0
