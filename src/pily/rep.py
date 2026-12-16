import more_itertools

from . import reader, types


def read(arg: str) -> types.Value | None:
    """Read the first form, mapping a top-level nil or empty input to None."""
    chars = more_itertools.peekable(arg)
    res = reader.read(chars, eof_error_p=False)
    if isinstance(res, types.ValueSymbol) and res.name == "nil":
        return None
    return res


def read_all(arg: str) -> list[types.Value]:
    """Read an entire string, returning all forms including top-level nil."""
    return reader.read_all(more_itertools.peekable(arg))


def eval(arg: types.Value | None) -> types.Value | None:
    return arg if arg else None


def print(arg: types.Value | None) -> str | None:
    return str(arg) if arg else None


def rep(arg: str) -> str | None:
    return print(eval(read(arg)))
