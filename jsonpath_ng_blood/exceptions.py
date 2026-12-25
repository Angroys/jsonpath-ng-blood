"""The exceptions of jsonpath-ng."""


class JSONPathError(Exception):
    """The base class of this package's exceptions. Setting the value of an auto ID raises it directly."""


class JsonPathLexerError(JSONPathError):
    """The text has a part that is no token."""


class JsonPathParserError(JSONPathError):
    """The tokens do not form an expression."""
