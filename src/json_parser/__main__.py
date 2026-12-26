import argparse
import io
import sys
from collections.abc import Sequence
from pathlib import Path

from . import rep, types


def _repl() -> int:
    # A strict decoding error discards buffered lines, so detect bad bytes per line.
    if isinstance(sys.stdin, io.TextIOWrapper):
        sys.stdin.reconfigure(errors="surrogateescape")

    while True:
        try:
            line = input("user> ")
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print()
            return 130

        try:
            line.encode("utf-8")
            result = rep.rep(line)
        except (UnicodeError, types.JsonParserError) as exc:
            print(f"json-parser: {exc}", file=sys.stderr)
            continue
        if result is not None:
            try:
                print(result)
            except UnicodeEncodeError:
                encoding = sys.stdout.encoding
                print(result.encode(encoding, "backslashreplace").decode(encoding))


def main(argv: Sequence[str] | None = None) -> int:
    arguments = argparse.ArgumentParser(
        description="Validate a JSON document or start a REPL."
    )
    arguments.add_argument(
        "file",
        nargs="?",
        metavar="FILE",
        help="UTF-8 JSON file to validate, or - for standard input",
    )
    args = arguments.parse_args(argv)
    if args.file is None:
        return _repl()

    try:
        if args.file == "-":
            document = sys.stdin.buffer.read().decode("utf-8")
        else:
            document = Path(args.file).read_text(encoding="utf-8")
        if rep.read(document) is None:
            raise types.ParserError("Expected a JSON value, got end of input")
    except (OSError, UnicodeError, types.JsonParserError) as exc:
        print(f"json-parser: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
