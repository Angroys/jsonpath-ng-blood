"""Functions for strings: ``sub()``, ``split()`` and ``str()``."""

import re
import typing as t  # noqa: F401

from .. import _native
from ..jsonpath import DatumInContext  # noqa: F401
from ..jsonpath import This
from ..jsonpath import _compared
from ..jsonpath import _evaluated


class DefintionInvalid(Exception):
    """The arguments of a function are not valid."""


def _parts(method, split):
    parts = _native.define(method, split)
    if parts is None:
        raise DefintionInvalid(f"{method} is not valid")
    return parts


class _Function(This):
    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.method!r})"


@_evaluated("Sub", "find")
@_compared("method")
class Sub(_Function):
    """```sub(/regex/, replacement)```. A string that stays the same is no match."""

    def __init__(self, method: str) -> None:
        self.expr, self.repl = _parts(method, False)
        self.regex = re.compile(self.expr)
        self.method = method


@_evaluated("Split", "find")
@_compared("method")
class Split(_Function):
    """```split(characters, segment or *, max_split)```."""

    def __init__(self, method: str) -> None:
        self.chars, self.segment, max_split = _parts(method, True)
        self.max_split = int(max_split)
        self.method = method


@_evaluated("Str", "find")
@_compared("method")
class Str(_Function):
    """```str()```: the value as text."""

    def __init__(self, method: str) -> None:
        if re.match(r"str\(\)", method) is None:
            raise DefintionInvalid(f"{method} is not valid")
        self.method = method
