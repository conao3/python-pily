from collections.abc import Callable

import more_itertools

from . import subr, types

TERMINATING_MACRO_CHARS = " \"'(),;`"
NON_TERMINATING_MACRO_CHARS = "#"
_DEFAULT_EOF = types.ValueSymbol(name="nil")


def consume(chars: more_itertools.peekable[str]) -> str:
    return next(chars)


def consume_space(chars: more_itertools.peekable[str]) -> None:
    while (peek := chars.peek(None)) is not None and peek.isspace():
        consume(chars)


def consume_expect(chars: more_itertools.peekable[str], expected: str) -> None:
    """Check the next non-space character without consuming it."""
    consume_space(chars)
    if chars.peek(None) != expected:
        raise ValueError(f"Expected {expected}")


def _skip_line(chars: more_itertools.peekable[str]) -> None:
    for char in chars:
        if char in "\r\n":
            break


def _peek_form(chars: more_itertools.peekable[str]) -> str | None:
    """Skip whitespace and comments, then return the next character."""
    consume_space(chars)
    while chars.peek(None) == ";":
        _skip_line(chars)
        consume_space(chars)
    return chars.peek(None)


def _is_token_boundary(char: str) -> bool:
    return char.isspace() or char in TERMINATING_MACRO_CHARS


def _is_standalone_dot(chars: more_itertools.peekable[str]) -> bool:
    # Only called when the current character is a dot.
    try:
        return _is_token_boundary(chars[1])
    except IndexError:
        return True


def read_double_quote(chars: more_itertools.peekable[str]) -> types.Value:
    consume(chars)
    string = "".join(subr.takewhile_inclusive(lambda char: char != '"', chars))
    if chars.peek(None) is None:
        raise types.ReaderError("unexpected EOF in string")
    consume(chars)
    return types.ValueString(value=string)


def read_single_quote(chars: more_itertools.peekable[str]) -> types.Value:
    consume(chars)
    value = read(chars, recursive_p=True)
    return types.ValueCons(
        car=types.ValueSymbol(name="quote"),
        cdr=types.ValueCons(car=value, cdr=types.ValueSymbol(name="nil")),
    )


def read_left_paren(chars: more_itertools.peekable[str]) -> types.Value:
    consume(chars)
    items: list[types.Value] = []
    tail: types.Value = types.ValueSymbol(name="nil")

    while (peek := _peek_form(chars)) is not None:
        if peek == ")":
            consume(chars)
            break
        if peek == "." and _is_standalone_dot(chars):
            if not items:
                raise types.ReaderError("unexpected dot before the first list element")
            consume(chars)
            peek = _peek_form(chars)
            if peek is None:
                raise types.ReaderError("unexpected EOF after dot")
            if peek == ")" or (peek == "." and _is_standalone_dot(chars)):
                raise types.ReaderError("expected an expression after dot")
            tail = _read_form(chars, peek)
            if _peek_form(chars) != ")":
                raise types.ReaderError("expected ')' after dotted tail")
            consume(chars)
            break
        items.append(_read_form(chars, peek))
    else:
        raise types.ReaderError("unexpected EOF in list")

    for item in reversed(items):
        tail = types.ValueCons(car=item, cdr=tail)
    return tail


def read_right_paren(chars: more_itertools.peekable[str]) -> types.Value:
    consume(chars)
    raise types.ReaderError("unexpected )")


def read_semicolon(chars: more_itertools.peekable[str]) -> types.Value:
    _skip_line(chars)
    return types.ValueMultiple(values=[])


macro_handler: dict[
    str, Callable[[more_itertools.peekable[str]], types.Value] | NotImplementedError
] = {
    '"': read_double_quote,
    "'": read_single_quote,
    "(": read_left_paren,
    ")": read_right_paren,
    ",": NotImplementedError(),
    ";": read_semicolon,
    "`": NotImplementedError(),
    "#": NotImplementedError(),
}


def read_atom(chars: more_itertools.peekable[str]) -> types.Value:
    token = "".join(
        subr.takewhile_inclusive(lambda char: not _is_token_boundary(char), chars)
    )
    consume_space(chars)

    try:
        return types.ValueInteger(value=int(token))
    except ValueError:
        pass

    try:
        return types.ValueFloat(value=float(token))
    except ValueError:
        return types.ValueSymbol(name=token)


def _read_form(chars: more_itertools.peekable[str], first: str) -> types.Value:
    if first in TERMINATING_MACRO_CHARS or first in NON_TERMINATING_MACRO_CHARS:
        handler = macro_handler.get(first)
        if handler is not None and not isinstance(handler, NotImplementedError):
            return handler(chars)
    elif first not in "\\|":
        return read_atom(chars)
    raise NotImplementedError(f"unsupported reader syntax: {first!r}")


def _at_eof(eof_error_p: bool, eof_value: types.Value) -> types.Value:
    if eof_error_p:
        raise types.ReaderError("unexpected EOF")
    return types.ValueSymbol(name="nil") if eof_value is _DEFAULT_EOF else eof_value


def read_char(
    chars: more_itertools.peekable[str],
    eof_error_p: bool = True,
    eof_value: types.Value = _DEFAULT_EOF,
    recursive_p: bool = False,
) -> types.Value:
    if chars.peek(None) is None:
        return _at_eof(eof_error_p, eof_value)
    return types.ValueChar(value=consume(chars))


def read(
    chars: more_itertools.peekable[str],
    eof_error_p: bool = True,
    eof_value: types.Value = _DEFAULT_EOF,
    recursive_p: bool = False,
) -> types.Value:
    """Read one form, using the requested EOF behavior when none remains."""
    if (peek := _peek_form(chars)) is None:
        return _at_eof(eof_error_p, eof_value)
    return _read_form(chars, peek)


def read_all(chars: more_itertools.peekable[str]) -> list[types.Value]:
    """Read every form in order, retaining explicit nil values."""
    values: list[types.Value] = []
    while (peek := _peek_form(chars)) is not None:
        values.append(_read_form(chars, peek))
    return values
