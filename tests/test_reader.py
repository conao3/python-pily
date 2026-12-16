import unittest

from more_itertools import peekable

from pily import reader, rep, types


def symbol(name: str) -> types.ValueSymbol:
    return types.ValueSymbol(name=name)


def proper_list(*items: types.Value) -> types.Value:
    tail: types.Value = symbol("nil")
    for item in reversed(items):
        tail = types.ValueCons(car=item, cdr=tail)
    return tail


class ReaderTests(unittest.TestCase):
    def test_atoms_and_lisp_symbol_punctuation(self) -> None:
        self.assertEqual(
            rep.read_all("12\t-3\n.5\r\n1e2\u2003*value* foo#bar foo*bar +"),
            [
                types.ValueInteger(value=12),
                types.ValueInteger(value=-3),
                types.ValueFloat(value=0.5),
                types.ValueFloat(value=100.0),
                symbol("*value*"),
                symbol("foo#bar"),
                symbol("foo*bar"),
                symbol("+"),
            ],
        )

    def test_strings_keep_literal_characters(self) -> None:
        self.assertEqual(
            rep.read_all('"" "a; b (c)" "line\nbreak" "a\\b"'),
            [
                types.ValueString(value=""),
                types.ValueString(value="a; b (c)"),
                types.ValueString(value="line\nbreak"),
                types.ValueString(value="a\\b"),
            ],
        )

    def test_nested_proper_lists_and_serialization(self) -> None:
        [form] = rep.read_all("(a (2) ())")
        self.assertEqual(
            form,
            proper_list(
                symbol("a"), proper_list(types.ValueInteger(value=2)), symbol("nil")
            ),
        )
        self.assertEqual(
            form.model_dump(),
            {
                "car": {"name": "a"},
                "cdr": {
                    "car": {"car": {"value": 2}, "cdr": {"name": "nil"}},
                    "cdr": {"car": {"name": "nil"}, "cdr": {"name": "nil"}},
                },
            },
        )

    def test_dotted_pairs_consume_their_closing_parentheses(self) -> None:
        [form, next_form] = rep.read_all("((a . b) . (c . d))after")
        self.assertEqual(
            form,
            types.ValueCons(
                car=types.ValueCons(car=symbol("a"), cdr=symbol("b")),
                cdr=types.ValueCons(car=symbol("c"), cdr=symbol("d")),
            ),
        )
        self.assertEqual(next_form, symbol("after"))
        self.assertEqual(rep.read("(a b . nil)"), proper_list(symbol("a"), symbol("b")))

    def test_only_a_standalone_dot_marks_a_dotted_tail(self) -> None:
        self.assertEqual(
            rep.read("(a .foo .5 x.y)"),
            proper_list(
                symbol("a"), symbol(".foo"), types.ValueFloat(value=0.5), symbol("x.y")
            ),
        )
        self.assertEqual(rep.read("(a .(b))"), proper_list(symbol("a"), symbol("b")))
        self.assertEqual(rep.read("."), symbol("."))

    def test_comments_are_layout_in_all_reader_positions(self) -> None:
        self.assertEqual(
            rep.read_all(
                "; intro\r\n(; empty\n) (a; middle\r b ; before close\n) ; EOF"
            ),
            [symbol("nil"), proper_list(symbol("a"), symbol("b"))],
        )
        self.assertEqual(
            rep.read("' ; between quote and form\n a"),
            proper_list(symbol("quote"), symbol("a")),
        )
        self.assertEqual(
            rep.read("(a . ; before tail\n b ; before close\n)"),
            types.ValueCons(car=symbol("a"), cdr=symbol("b")),
        )

    def test_many_consecutive_comments_do_not_recurse(self) -> None:
        self.assertEqual(rep.read_all("; ignore\n" * 2000 + "a"), [symbol("a")])

    def test_malformed_forms_raise_reader_errors(self) -> None:
        cases = {
            ")": r"unexpected \)",
            "(a": "unexpected EOF in list",
            "(a ; unterminated": "unexpected EOF in list",
            '"a': "unexpected EOF in string",
            "'; missing operand": "unexpected EOF",
            "(. a)": "unexpected dot",
            "(a .": "unexpected EOF after dot",
            "(a . )": "expected an expression after dot",
            "(a . .)": "expected an expression after dot",
            "(a . b c)": "after dotted tail",
            "(a . b": "after dotted tail",
        }
        for source, message in cases.items():
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(types.ReaderError, message),
            ):
                rep.read_all(source)

    def test_unsupported_macros_raise_instead_of_hanging(self) -> None:
        for source in ("#a", ",a", "`a", "|a", "\\a"):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(
                    NotImplementedError, "unsupported reader syntax"
                ),
            ):
                rep.read(source)

    def test_read_all_retains_nil_and_consumes_the_full_input(self) -> None:
        self.assertEqual(
            rep.read_all("nil () ; skip\n 'nil"),
            [symbol("nil"), symbol("nil"), proper_list(symbol("quote"), symbol("nil"))],
        )
        self.assertEqual(rep.read_all("; no forms"), [])
        with self.assertRaises(types.ReaderError):
            rep.read_all("a )")

    def test_legacy_single_form_and_nil_behavior(self) -> None:
        self.assertEqual(rep.read("a )"), symbol("a"))
        self.assertEqual(rep.rep("42 73"), "value=42")
        for source in ("", "  \t\n", "nil", "()", "; no forms"):
            with self.subTest(source=source):
                self.assertIsNone(rep.read(source))
                self.assertIsNone(rep.rep(source))

    def test_stream_reader_eof_and_cursor_behavior(self) -> None:
        chars = peekable("(a . b) ; skip\n nil")
        self.assertEqual(
            reader.read(chars, recursive_p=True),
            types.ValueCons(car=symbol("a"), cdr=symbol("b")),
        )
        self.assertEqual(reader.read(chars), symbol("nil"))
        fallback = symbol("end")
        self.assertIs(
            reader.read(chars, eof_error_p=False, eof_value=fallback), fallback
        )
        self.assertIs(
            reader.read_char(chars, eof_error_p=False, eof_value=fallback), fallback
        )
        self.assertEqual(reader.read(chars, eof_error_p=False), symbol("nil"))
        with self.assertRaisesRegex(types.ReaderError, "unexpected EOF"):
            reader.read(chars)

        self.assertEqual(reader.read_char(peekable(" ")), types.ValueChar(value=" "))
