# Independent review of aa2a905ce32b0134c54ff024948e65ed89c56c65

Only finding 1 survives. The six audit findings yield 1 survived, 2 disproved and 3 vetoed. Including the two separate performance leads gives 1 survived, 3 disproved and 4 vetoed. A veto protects observable behavior even where the underlying observation is true.

I checked the seven modules, both test files, README, package entry points and workflow against the Stage 1 inventory. The package exports loads via __all__, but consumers can also import submodules. Both CLI entry points call main. No public names should change. There are no victim sleeps. The 10-second subprocess timeout in tests/test_cli.py:16 bounds execution and should stay.

On CPython 3.12.14 with poetry.lock versions, all 28 tests passed and mypy src passed. The extra test-file type checks below go beyond CI.

## Audit findings

### 1. REPL output encoding (survived)

__main__.py:25-32 catches errors from parsing, then prints outside the handler. With PYTHONIOENCODING=ascii:strict, the ASCII input shown below decodes to a printable non-ASCII character. The process printed only the prompt and exited 1 with UnicodeEncodeError at line 32. With utf-8:strict it printed both results including value=1 and exited 0. tests/test_cli.py covers invalid input bytes under UTF-8, leaving this output failure uncovered. Handle unencodable output locally and test escaped display, the next result and clean EOF. Preserve normal UTF-8 output.

Reproduce with the locked environment active. Change ascii to utf-8 for the control.

```sh
printf '%s\n' '"\u6d77"' '1' | PYTHONPATH=src PYTHONIOENCODING=ascii:strict python -m json_parser
```

### 2. Identity evaluation (vetoed)

rep.py:43-44,56-57 implements the README's Read-Eval-Print stages. Wrapping rep.eval with a spy recorded one call from rep.rep('1'). Removal breaks direct imports and bypassing it changes observable dispatch. No measured benefit.

### 3. Lexer.consume (vetoed)

lexer.py:42-43 exposes a method used by parse_string and next_token. An override counting calls saw four on an iterator over a space followed by [""] (space, brackets and opening quote). Inlining bypasses overrides. Parser.consume also translates EOF, so it is not interchangeable.

### 4. subr.trap (vetoed)

Only the definition occurs in source and tests, but subr.py:9-14 documents a public callable. Direct import produced (3, None) on success and (None, ZeroDivisionError(...)) on division by zero. Internal silence cannot establish downstream disuse.

### 5. Blank document checks (disproved)

rep.py:37-39 must reject blank input before conversion because JSON null also maps to Python None. __main__.py:54-55 validates the AST without conversion. The README and legacy and stdin tests distinguish blank input from null. Both guards work. Extracting a helper for two checks fixes no demonstrated defect.

### 6. AST type assertions (disproved)

tests/test_json_parser.py:179-183 uses unittest assertions that remain active under -O and bare assertions for narrowing. With MYPYPATH=src and mypy --check-untyped-defs the original test file has two unrelated errors at lines 12 and 74. Omitting both bare assertions in memory added three union attribute errors. Omitting only the array assertion added two Value attribute errors. The nested model_dump comparison also checks serialization.

## Additional leads

### 10wh. Outer whitespace (vetoed)

The large synthetic speedup is real, but stripping both ends before loads changes public LexerError diagnostics. For an opening quote, x and a literal newline, lexer.py reports Unescaped control character in string. Stripping produces Unterminated string. The incomplete keyword 'tru ' also loses the space in its diagnostic. Keep Lexer.next_token whitespace tokens and iterable support intact.

I timed loads versus loads after strip(" \t\r\n") using the 10wh.md payload [1,true,null], one warmup pair and 12 alternating AB/BA pairs with perf_counter_ns. Input construction was excluded. With 0 or 1 repetitions of the four characters per side, 1000 calls per timing gave median ratios of 0.9965x and 1.1716x. With 65536 repetitions per side, one call per timing gave 119.934x (minimum 113.707x). Blank input and non-JSON whitespace controls retained their errors.

### ci. Poetry startup (disproved)

The five A/B ratios from ci-wins.md have median 1.4764x, below 1.5x even for the proxy. A no-op and a version query on 3.12 do not measure unittest discovery and mypy src on the 3.11 and 3.14 matrix. The jobs cover distinct versions. Action tags match actions.lock and no cache benefit was measured. Leave both workflow and lock alone.
