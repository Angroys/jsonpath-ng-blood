"""Tokens of JSONPath text."""

from __future__ import annotations

import logging
import sys
import typing
import warnings

from . import _native
from ._deprecations import get_v2_deprecation_warning
from .exceptions import JsonPathLexerError  # noqa: F401

logger = logging.getLogger(__name__)


def _refuse_rules(cls, prefix, names):
    """Subclasses cannot change a grammar that is compiled into the library."""
    for name in vars(cls):
        if name.startswith(prefix) or name in names:
            raise NotImplementedError(
                f"{cls.__name__}.{name}: jsonpath-ng-blood has no PLY, so a subclass cannot change the grammar"
            )


class LexToken:
    """A token. ``quoted`` exists only on names in quotes."""

    def __init__(self, type, value, lineno, lexpos, col, quoted):
        self.type = type
        self.value = value
        self.lineno = lineno
        self.lexpos = lexpos
        self.col = col
        if quoted:
            self.quoted = True

    def __str__(self) -> str:
        return f"LexToken({self.type},{self.value!r},{self.lineno},{self.lexpos})"

    __repr__ = __str__


class JsonPathLexer:
    """Splits text into tokens."""

    _extended = False
    literals = ["*", ".", "[", "]", "(", ")", "$", ",", ":", "|", "&", "~"]
    reserved_words = {"where": "WHERE", "wherenot": "WHERENOT"}
    tokens = ["DOUBLEDOT", "NUMBER", "ID", "NAMED_OPERATOR", "WHERE", "WHERENOT"]
    states = [(name, "exclusive") for name in ("singlequote", "doublequote", "backquote")]

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not cls.__module__.startswith(__package__ + "."):
            _refuse_rules(cls, "t_", ("literals", "reserved_words", "tokens", "states"))

    def __init__(self, debug: bool | None = None) -> None:
        if debug is not None:
            text = "The `debug` parameter is deprecated. It no longer has any effect."
            warnings.warn(get_v2_deprecation_warning("V2DEP09", text), stacklevel=2)

    def tokenize(self, string: str) -> typing.Iterator[LexToken]:
        """Yield the tokens of a string. An error comes after the tokens before it."""
        found: list = []
        error = None
        try:
            _native.lex(string, self._extended, found)
        except Exception as e:
            error = e
        for token in found:
            yield LexToken(*token)
        if error is not None:
            raise error


if __name__ == "__main__":
    logging.basicConfig()
    for token in JsonPathLexer().tokenize(sys.stdin.read()):
        print(f"{token.value!s:<20}{token.type}")
