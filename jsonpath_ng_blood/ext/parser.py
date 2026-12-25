"""The parser for JSONPath with filters, arithmetic, sorting and string functions."""

from __future__ import annotations

import warnings

from .. import lexer
from .. import parser
from .._deprecations import get_v2_deprecation_warning
from ..exceptions import JsonPathParserError  # noqa: F401
from ..jsonpath import Child  # noqa: F401
from ..jsonpath import Descendants  # noqa: F401
from ..jsonpath import Fields  # noqa: F401
from ..jsonpath import Index  # noqa: F401
from ..jsonpath import JSONPath
from ..jsonpath import Root  # noqa: F401
from ..jsonpath import This  # noqa: F401


class ExtendedJsonPathLexer(lexer.JsonPathLexer):
    """Splits text with extensions into tokens."""

    _extended = True
    literals = lexer.JsonPathLexer.literals + ["?", "@", "+", "*", "/", "-", "!"]
    tokens = ["BOOL", "NULL", *lexer.JsonPathLexer.tokens, "FILTER_OP", "SORT_DIRECTION", "FLOAT", "AND", "OR"]


class ExtendedJsonPathParser(parser.JsonPathParser):
    """Builds expressions from text with extensions."""

    _extended = True
    tokens = ExtendedJsonPathLexer.tokens
    precedence = [
        ("left", "+", "-"),
        ("left", "*", "/"),
        *parser.JsonPathParser.precedence,
        ("nonassoc", "ID"),
    ]

    def __init__(self, debug: bool | None = None, lexer_class: type[lexer.JsonPathLexer] | None = None) -> None:
        super().__init__(debug, lexer_class or ExtendedJsonPathLexer)


def parse(path: str, debug: bool | None = None) -> JSONPath:
    """Parse a JSONPath string that may use the extensions into an expression."""
    return ExtendedJsonPathParser(debug=debug).parse(path)


def __getattr__(name: str) -> object:
    if name == "ExtentedJsonPathParser":
        text = "ExtentedJsonPathParser is a deprecated name. Please use 'ExtendedJsonPathParser' instead."
        warnings.warn(get_v2_deprecation_warning("V2DEP10", text), stacklevel=2)
        return ExtendedJsonPathParser
    raise AttributeError(f"Module {__name__!r} has no attribute {name}")
