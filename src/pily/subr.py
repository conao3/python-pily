from collections.abc import Callable, Iterable
from typing import TypeVar

import more_itertools

T = TypeVar("T")


def trap(fn: Callable[[], T]) -> tuple[T, None] | tuple[None, Exception]:
    """Run a callable, returning the exception instead of raising it."""
    try:
        return fn(), None
    except Exception as error:  # noqa: BLE001
        return None, error


def takewhile_inclusive(
    pred: Callable[[T], bool], peekable: more_itertools.peekable[T]
) -> Iterable[T]:
    """Read matching items, leaving the first nonmatching item in the input."""
    while True:
        try:
            item = peekable.peek()
        except StopIteration:
            break

        if not pred(item):
            break
        yield next(peekable)
