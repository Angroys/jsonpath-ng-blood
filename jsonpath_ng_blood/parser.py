"""The parser for JSONPath without extensions."""

from __future__ import annotations

import logging
import sys
import typing

from . import _native
from ._deprecations import _warn_about_deprecated_syntax
from .exceptions import JsonPathParserError  # noqa: F401
from .jsonpath import Child  # noqa: F401
from .jsonpath import Descendants  # noqa: F401
from .jsonpath import Fields  # noqa: F401
from .jsonpath import Index  # noqa: F401
from .jsonpath import JSONPath
from .jsonpath import Parent  # noqa: F401
from .jsonpath import Root  # noqa: F401
from .jsonpath import Slice  # noqa: F401
from .jsonpath import This  # noqa: F401
from .jsonpath import Where  # noqa: F401
from .jsonpath import WhereNot  # noqa: F401
from .jsonpath import Wildcard  # noqa: F401
from .jsonpath import _Intersect  # noqa: F401
from .jsonpath import _Union  # noqa: F401
from .lexer import JsonPathLexer
from .lexer import _refuse_rules

logger = logging.getLogger(__name__)


def parse(string: str) -> JSONPath:
    """Parse a JSONPath string into an expression.

    Filters, arithmetic and the other extensions need ``jsonpath_ng_blood.ext.parse``.
    Raises ``JsonPathLexerError`` or ``JsonPathParserError`` for text that is not valid.
    """
    return JsonPathParser().parse(string)


class JsonPathParser:
    """Builds expressions from text."""

    _extended = False
    tokens = JsonPathLexer.tokens
    precedence: list[tuple[str, ...]] = [
        ("left", name) for name in (",", "DOUBLEDOT", ".", "|", "&", "WHERE", "WHERENOT")
    ]

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not cls.__module__.startswith(__package__ + "."):
            _refuse_rules(cls, "p_", ("tokens", "precedence"))

    def __init__(self, debug: bool | None = None, lexer_class: type[JsonPathLexer] | None = None) -> None:
        if debug is not None:
            _warn_about_deprecated_syntax(
                "V2DEP09", "The `debug` parameter is deprecated. It no longer has any effect."
            )
        self.lexer_class = lexer_class or JsonPathLexer

    def parse(self, string: str, lexer: JsonPathLexer | None = None) -> JSONPath:
        lexer = lexer or self.lexer_class()
        # Without code of the user's in between, no Python tokens are needed.
        if (
            getattr(type(lexer), "tokenize", None) is JsonPathLexer.tokenize
            and lexer._extended == self._extended
            and type(self).parse_token_stream is JsonPathParser.parse_token_stream
            and "tokenize" not in vars(lexer)
        ):
            return _native.parse(string, self._extended, None)
        return self.parse_token_stream(lexer.tokenize(string))

    def parse_token_stream(self, token_iterator: typing.Iterator[typing.Any]) -> JSONPath:
        return _native.parse(None, self._extended, token_iterator)


class IteratorToTokenStream:
    """Gives the items of an iterator, then ``None``."""

    def __init__(self, iterator: typing.Iterator[typing.Any]) -> None:
        self.iterator = iterator

    def token(self) -> typing.Any:
        return next(self.iterator, None)


if __name__ == "__main__":
    logging.basicConfig()
    print(JsonPathParser().parse(sys.stdin.read()))
