from collections.abc import Callable, Iterable
from typing import TypeVar

import more_itertools

T = TypeVar("T")


def trap(fn: Callable[[], T]) -> tuple[T, None] | tuple[None, Exception]:
    """Return either the callable's result or its exception."""
    try:
        return fn(), None
    except Exception as exc:  # noqa: BLE001 - the exception is the result
        return None, exc


def takewhile_inclusive(
    pred: Callable[[T], bool], peekable: more_itertools.peekable[T]
) -> Iterable[T]:
    """Yield matching items while leaving the first non-match unconsumed."""
    while True:
        try:
            item = peekable.peek()
        except StopIteration:
            break

        if not pred(item):
            break
        yield next(peekable)
