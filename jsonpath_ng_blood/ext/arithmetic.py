"""Arithmetic between paths and constants."""

import operator  # noqa: F401
import typing as t

from .. import _native
from ..jsonpath import DatumInContext  # noqa: F401
from ..jsonpath import JSONPath
from ..jsonpath import _compared
from ..jsonpath import _evaluated

OPERATOR_MAP: dict[str, t.Callable[[t.Any, t.Any], t.Any]] = _native.OPERATORS


@_evaluated("Operation", "find")
@_compared("left", "op_symbol", "right")
class Operation(JSONPath):
    """``left op right``. Two paths need the same number of matches; operands of a wrong type match nothing."""

    def __init__(self, left: t.Any, op: str, right: t.Any) -> None:
        self.left = left
        self.op_symbol = op
        self.op = OPERATOR_MAP[op]
        self.right = right

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.left!r}{self.op_symbol}{self.right!r})"
