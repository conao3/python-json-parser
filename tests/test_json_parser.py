import json
import math
import unittest

from json_parser import loads, rep, types
from json_parser.lexer import Lexer
from json_parser.parser import Parser


class JsonParserTests(unittest.TestCase):
    def test_scalar_and_container_types(self):
        cases = (
            ("true", True),
            ("false", False),
            ("null", None),
            ('""', ""),
            ('"hello"', "hello"),
            ("0", 0),
            ("-0", 0),
            ("-1234567890", -1234567890),
            ("1.0", 1.0),
            ("1e2", 100.0),
            ("1E+2", 100.0),
            ("-1.2e-3", -0.0012),
            ("[]", []),
            ("{}", {}),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                result = loads(source)
                self.assertEqual(result, expected)
                self.assertIs(type(result), type(expected))

    def test_nested_empty_containers_do_not_end_the_parent(self):
        source = '{"a": [[], {}, {"b": [], "c": {}}, 7], "ok": true}'
        self.assertEqual(
            loads(source), {"a": [[], {}, {"b": [], "c": {}}, 7], "ok": True}
        )

    def test_escaped_characters_and_unicode(self):
        cases = (
            r'["\"", "\\", "\/", "\b", "\f", "\n", "\r", "\t"]',
            r'["\u65e5\u672C", "\uD834\uDD1E", "\ud83d\ude00"]',
            r'["\ud800", "\udfff", "\ud800x\udfff", "\ud800\u0041\udfff"]',
            r'["\ud800\ud800\udc00", "\udc00\ud800"]',
            '["海", "🍁"]',
            r'{"\u0061": "first", "a": "last", "quoted\"key": "value"}',
        )
        for source in cases:
            with self.subTest(source=source):
                self.assertEqual(loads(source), json.loads(source))

    def test_clean_json_whitespace(self):
        self.assertEqual(
            loads(' \r\n\t{"a"\t:\r [ true , null ]}\n '), {"a": [True, None]}
        )

    def test_ordinary_structures_match_stdlib_for_both_unicode_encodings(self):
        fixture = {
            "values": [True, False, None, -154, 100.125, -0.0, "", 'line\nquote"🚀'],
            "nested": {"empty": {}, "items": [[]], "日本語": "書類"},
        }
        for ensure_ascii in (True, False):
            with self.subTest(ensure_ascii=ensure_ascii):
                document = json.dumps(fixture, ensure_ascii=ensure_ascii, indent=2)
                self.assertEqual(loads(document), fixture)

    def test_duplicate_keys_keep_the_last_value(self):
        self.assertEqual(loads('{"same": false, "same": 1}'), {"same": 1})

    def test_float_negative_zero(self):
        result = loads("-0e0")
        self.assertIsInstance(result, float)
        self.assertEqual(math.copysign(1.0, result), -1.0)

    def test_non_json_whitespace(self):
        for source in ("\v[1]", "[1,\f2]", "null\u00a0", "\ufeff{}"):
            with self.subTest(source=source), self.assertRaises(types.LexerError):
                loads(source)

    def test_bad_numbers(self):
        for source in (
            "+1",
            "-.5",
            ".5",
            "01",
            "-01",
            "2.",
            "2e",
            "2e+",
            "2e--1",
            "2e+3.5",
            "3-2",
            "0x12",
            "1_000",
            "１２",
            "[1, 02]",
            "NaN",
            "-Infinity",
            "Infinity",
        ):
            with self.subTest(source=source), self.assertRaises(types.LexerError):
                loads(source)

    def test_bad_strings(self):
        for source in (
            '"unterminated',
            '"ends in slash\\',
            r'"\x41"',
            r'"\u1"',
            r'"\u12g4"',
            r'"\u123',
            '"tab\tinside"',
            '"newline\ninside"',
            '"low control \x00 inside"',
        ):
            with self.subTest(source=source), self.assertRaises(types.LexerError):
                loads(source)

    def test_bad_keywords(self):
        for source in ("True", "tru", "falsey", "nul", "nulls"):
            with self.subTest(source=source), self.assertRaises(types.LexerError):
                loads(source)

    def test_expected_json_value(self):
        for source in ("[1,]", '{"a":}', "[,1]", '{"a":,}', "}", ",", ":"):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(types.ParserError, "Expected a JSON value"),
            ):
                loads(source)

    def test_object_and_array_separators(self):
        for source in ("[1 2]", '{"x" 1}', '{"x":1 "y":2}', '{"x":1,}', "{true:0}"):
            with self.subTest(source=source), self.assertRaises(types.ParserError):
                loads(source)

    def test_truncated_containers(self):
        for source in ("[", "[1", "[[],", "{", '{"k"', '{"k":', '{"k":{}', '{"k":{},'):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(types.ParserError, "end of input"),
            ):
                loads(source)

    def test_trailing_tokens_rejected_by_document_reader(self):
        for source in ("true false", "[]{}", '"a" []', "1 2", "null]", "{}:"):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(types.ParserError, "after JSON value"),
            ):
                rep.read(source)

    def test_nesting_beyond_the_recursion_limit_is_a_parser_error(self):
        for opening, scalar, closing in (("[", "", "]"), ('{"a":', "1", "}")):
            for function in (loads, rep.read, rep.rep):
                for depth in (*range(50, 400, 25), 10_000):
                    source = opening * depth + scalar + closing * depth
                    with self.subTest(
                        opening=opening, function=function.__name__, depth=depth
                    ):
                        try:
                            function(source)
                        except types.ParserError as exc:
                            self.assertIn("nested too deeply", str(exc))
                        else:
                            self.assertLess(depth, 10_000)

    def test_legacy_read_preserves_blank_input_and_json_null(self):
        self.assertIsNone(rep.read(""))
        self.assertIsNone(rep.read(" \t\n\r"))
        self.assertIsNone(rep.rep(" \t"))
        self.assertIsInstance(rep.read("null"), types.ValueNull)
        with self.assertRaises(types.ParserError):
            loads(" \t\n\r")

    def test_legacy_read_returns_typed_ast_and_serializes_children(self):
        tree = rep.read('{"key": [1, {"name": "日本語"}]}')
        self.assertIsInstance(tree, types.ValueObject)
        assert isinstance(tree, types.ValueObject)
        array = tree.value["key"]
        self.assertIsInstance(array, types.ValueArray)
        assert isinstance(array, types.ValueArray)
        self.assertIsInstance(array.value[0], types.ValueInteger)
        self.assertIsInstance(array.value[1], types.ValueObject)
        self.assertEqual(
            tree.model_dump(),
            {
                "value": {
                    "key": {
                        "value": [
                            {"value": 1},
                            {"value": {"name": {"value": "日本語"}}},
                        ]
                    }
                }
            },
        )

    def test_low_level_parser_can_still_parse_successive_values(self):
        parser = Parser(Lexer("[] {} false").tokenize())
        self.assertEqual(parser.parse(), types.ValueArray(value=[]))
        self.assertEqual(parser.parse(), types.ValueObject(value={}))
        self.assertEqual(parser.parse(), types.ValueFalse())
        self.assertIsNone(parser.parse())

    def test_parser_accepts_fresh_token_instances(self):
        tokens = [
            types.TokenLeftBracket(),
            types.TokenNull(),
            types.TokenRightBracket(),
        ]
        self.assertEqual(
            Parser(tokens).parse_document(), types.ValueArray(value=[types.ValueNull()])
        )
