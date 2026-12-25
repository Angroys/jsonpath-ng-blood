"""Filters such as ``[?@.price < 10]``."""

import operator
import re
import typing as t
import warnings

from .. import _native
from .._deprecations import get_v2_deprecation_warning
from ..jsonpath import Child  # noqa: F401
from ..jsonpath import DatumInContext
from ..jsonpath import Descendants  # noqa: F401
from ..jsonpath import Fields  # noqa: F401
from ..jsonpath import FilterFunction
from ..jsonpath import Index  # noqa: F401
from ..jsonpath import JSONPath
from ..jsonpath import Root  # noqa: F401
from ..jsonpath import This  # noqa: F401
from ..jsonpath import _compared
from ..jsonpath import _evaluated
from ..jsonpath import _run
from .arithmetic import Operation  # noqa: F401

StringOperator: t.TypeAlias = t.Literal["!=", "==", "=", "<=", "<", ">=", ">"]
ExpressionOperator: t.TypeAlias = StringOperator | t.Literal["=~", "!"]

# The library has these operators built in. The two maps are here for code that reads them.
OPERATOR_MAP: dict[str, t.Callable[[t.Any, t.Any], bool]] = {
    "!=": operator.ne,
    "==": operator.eq,
    "=": operator.eq,
    "<=": operator.le,
    "<": operator.lt,
    ">=": operator.ge,
    ">": operator.gt,
    "=~": lambda a, b: isinstance(a, str) and bool(re.search(b, a)),
}
EQUALITY_ONLY_OPERATOR_MAP: dict[str, t.Callable[[t.Any], bool]] = {
    "!=": operator.not_,
    **dict.fromkeys(("==", "=", "<=", ">="), bool),
    **dict.fromkeys(("<", ">"), lambda equal: False),
}


def _equal(left: t.Any, right: t.Any) -> bool:
    return _native.equal(left, right)


def _query_to_str(path: t.Any, leading: bool = True) -> str:
    return _native.render(path, 100 if leading else 101)


_FILTER = _native.KINDS["Filter"]


@_evaluated("Filter", "find")
@_compared("expressions")
class Filter(JSONPath):
    """The members or elements that every expression matches."""

    def __init__(self, expressions: t.Iterable[JSONPath]) -> None:
        self.expressions = list(expressions)
        if not self.expressions:
            text = "Creating a Filter with no expressions is deprecated."
            warnings.warn(get_v2_deprecation_warning("V2DEP08", text), stacklevel=2)

    def _references_root(self) -> bool:
        return _native.uses_root(self)

    @staticmethod
    def _datum(data: t.Any, root: t.Any) -> DatumInContext:
        return DatumInContext(data) if data is root else DatumInContext(data, context=DatumInContext(root))

    def filter(self, fn: FilterFunction, data: t.Any) -> t.Any:
        """Remove the matches for which ``fn(value)`` is true."""
        return self._filter_with_root(fn, data, data)

    def _filter_with_root(self, fn: FilterFunction, data: t.Any, root: t.Any) -> t.Any:
        if type(self).find is Filter.find:
            return _run(4, self, _FILTER, data, fn, root)
        for match in reversed(self.find(self._datum(data, root))):
            match.path.filter(fn, data)
        return data

    def update(self, data: t.Any, val: t.Any) -> t.Any:
        """Replace the matches by ``val``. A callable is called, and what it returns is ignored."""
        return self._update_with_root(data, val, data)

    def _update_with_root(self, data: t.Any, val: t.Any, root: t.Any) -> t.Any:
        return _run(2, self, _FILTER, data, val, root)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.expressions!r})"


@_evaluated("Expression", "find")
@_compared("target", "op", "value")
class Expression(JSONPath):
    """A test in a filter: ``target op value``, ``!target``, or ``target`` alone."""

    def __init__(self, target: JSONPath, op: ExpressionOperator | None, value: t.Any) -> None:
        self.target = target
        self.op = op
        self.value = value

    def __repr__(self) -> str:
        rest = "" if self.op is None else f" {self.op} {self.value!r}"
        return f"{type(self).__name__}({self.target!r}{rest})"


class _BooleanOperation(JSONPath):
    op: t.ClassVar[str]

    def __init__(self, operands: t.Iterable[JSONPath]) -> None:
        self.operands: list[JSONPath] = []
        for operand in operands:
            # Operands of the same kind are joined with their own.
            self.operands.extend(operand.operands if type(operand) is type(self) else [operand])

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self.operands == other.operands

    __hash__ = None

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.operands!r})"


@_evaluated("And", "find")
class And(_BooleanOperation):
    """``a && b``: the value, if every operand matches it."""

    op = "&&"


@_evaluated("Or", "find")
class Or(_BooleanOperation):
    """``a || b``: the value, if any operand matches it."""

    op = "||"
