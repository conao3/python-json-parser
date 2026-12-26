# Parser audit

All seven modules under src/json_parser and both modules under tests at ad560ab767d30f9467782beb2d70e0cf1f85b0bd. Stage 1 findings require independent review before removal.

## 1. REPL output can end the session

`src/json_parser/__main__.py:25-32`

With PYTHONIOENCODING=ascii:strict, feed the two lines "\u6d77" and 1. The first result reaches print outside the UnicodeError handler. The process exits 1 with UnicodeEncodeError before reading 1. Test recovery with an escaped output fallback.

## 2. Identity evaluation

`src/json_parser/rep.py:43-44,56-57`

eval returns its argument unchanged. Only rep calls it internally. Check external compatibility before simplifying the call.

## 3. Single operation wrapper

`src/json_parser/lexer.py:42-43`

Lexer.consume delegates directly to next(self.chars). It is a public method and may serve as a subclass hook. Parser.consume separately handles EOF.

## 4. No internal caller for trap

`src/json_parser/subr.py:9-14`

No source or test calls trap. External usage is unknown because the helper is importable.

## 5. Blank document rejection

`src/json_parser/rep.py:37-39 and src/json_parser/__main__.py:54-55`

Both entry points check the result of read for None and raise the same ParserError. A shared required-document reader could preserve read's blank-input behavior and avoid native conversion in the CLI.

## 6. Repeated type checks

`tests/test_json_parser.py:179-183`

Each bare isinstance assertion follows a successful assertIsInstance for the same object and class. The bare checks may support static narrowing. The test also checks nested serialization and can fail.

## Other checks

All 28 tests have failure paths. No fixed sleeps, victim sleeps, or comments that merely restate code. The opening quote comment identifies the consumed delimiter. The CLI subprocess timeout bounds execution. Blank input support in read is documented and tested.

Ten runs passed 28 tests each. Median wall time was 5.583 s. See baseline.json for individual runs and api-surface.before.txt for project-defined public names.
