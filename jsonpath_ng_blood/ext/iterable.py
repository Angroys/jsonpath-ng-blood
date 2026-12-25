"""Sorting, lengths, keys and paths."""

import functools  # noqa: F401
import typing as t

from ..jsonpath import DatumInContext  # noqa: F401
from ..jsonpath import JSONPath
from ..jsonpath import This
from ..jsonpath import _compared
from ..jsonpath import _evaluated


@_evaluated("SortedThis", "find")
@_compared("expressions")
class SortedThis(This):
    """```sorted```, or ``[/field, \\field]`` to sort objects by fields, up or down."""

    def __init__(self, expressions: list[tuple[JSONPath, bool]] | None = None) -> None:
        self.expressions = expressions

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.expressions!r})"


@_evaluated("Len", "find")
@_compared()
class Len(JSONPath):
    """```len```: the length of the value."""

    def __repr__(self) -> str:
        return "Len()"


@_evaluated("Keys", "find")
@_compared()
class Keys(JSONPath):
    """```keys```: the names of the members."""

    def __repr__(self) -> str:
        return "Keys()"


@_evaluated("Path", "find")
@_compared()
class Path(JSONPath):
    """```path```: the step that led to the value, as text."""

    def __repr__(self) -> str:
        return "Path()"
