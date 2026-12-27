<p align="center"><img src="docs/assets/banner.png" alt="json-parser: A lightweight JSON parser written from scratch in Python" width="880"></p>
<p align="center"><strong>A lightweight JSON parser written from scratch in Python</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-json-parser" alt="License"></a> <a href="https://github.com/conao3/python-json-parser/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-json-parser?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#capabilities">Capabilities</a> | <a href="#license">License</a></p>

Standard library JSON parsers hide tokenization and grammar rules behind C extensions, making it hard to inspect syntax trees or study how recursive descent parsing works. `json-parser` implements a hand-written lexer and recursive descent parser in pure Python that builds typed Pydantic AST models. You can run it as a CLI tool or import it directly to inspect parsed JSON structures and structured parse errors.

## Installation

Clone the repository and install dependencies with Poetry:

```bash
git clone https://github.com/conao3/python-json-parser.git
cd python-json-parser
poetry install
```

## Usage

Run the interactive REPL, pass a JSON file, or pipe JSON through standard input:

```bash
poetry run json-parser
poetry run json-parser sample.json
echo '{"name": "conao3", "tags": [1, 2]}' | poetry run json-parser
```

Example output from parsing a JSON object:

```python
from json_parser import loads, rep
from json_parser.exceptions import LexerError, ParserError

data = loads('{"name": "conao3", "active": true, "scores": [10, 20]}')
print(data)
# {'name': 'conao3', 'active': True, 'scores': [10, 20]}

ast = rep.read('{"count": 3}')
print(ast)
# Object(pairs=[Pair(key=String(value='count'), value=Number(value=3))])
```

Invalid tokens raise `LexerError`, and grammar violations raise `ParserError`:

```python
try:
    loads('{"unterminated": [1, 2}')
except (LexerError, ParserError) as err:
    print(err)
```

## Capabilities

- Hand-written lexer covering JSON strings, escape sequences, numbers, booleans, `null`, and structural delimiters.
- Recursive descent parser returning Pydantic AST models via `rep.read` or native Python values via `loads`.
- Dedicated `LexerError` and `ParserError` exception types for syntax diagnostics.
- Command-line interface supporting interactive REPL mode, file paths, and standard input.

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright (c) conao3.
