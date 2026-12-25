"""The expression classes and the matches. Evaluating and printing them happens in Blood."""

from __future__ import annotations

import itertools  # noqa: F401  (a star import of the original exports these modules)
import logging
import re  # noqa: F401
import typing
import warnings

from . import _native
from . import exceptions as _exceptions
from ._deprecations import _DEPRECATED_CLASS_NAMES
from ._deprecations import _deprecated_class_warning
from ._deprecations import _warn_about_deprecated_syntax
from ._deprecations import get_v2_deprecation_warning
from .exceptions import JSONPathError

logger = logging.getLogger(__name__)

#: The field name that stands for generated IDs, or ``None`` for no such IDs. It affects every query.
auto_id_field: str | None = None

NOT_SET = object()
LIST_KEY = object()

Container: typing.TypeAlias = dict[typing.Any, typing.Any] | list[typing.Any]
FilterFunction: typing.TypeAlias = typing.Callable[[typing.Any], bool]

_run = _native.run
_render = _native.render


def _method(cls, name, function):
    function.__name__ = name
    function.__qualname__ = f"{cls.__qualname__}.{name}"
    function.__module__ = cls.__module__
    function.__doc__ = getattr(JSONPath, name).__doc__
    setattr(cls, name, function)


def _evaluated(kind_name, methods, data="datum"):
    """Give a class the methods that run in Blood, under the parameter names of the original."""
    kind = _native.KINDS[kind_name]

    def decorate(cls):
        def finder(operation):
            if data == "datum":
                return lambda self, datum: _run(operation, self, kind, datum, None, None)
            return lambda self, data: _run(operation, self, kind, data, None, None)

        def update(self, data, val):
            if redefined(self, "Where", "WhereNot", "Slice"):
                for match in self.find(data):
                    match.path.update(data, val)
                return data
            return _run(2, self, kind, data, val, data)

        def filter(self, fn, data):
            if redefined(self, "Where", "WhereNot"):
                for match in self.find(data):
                    match.path.filter(fn, match.value)
                return data
            return _run(4, self, kind, data, fn, data)

        # These classes go by `find`, which a subclass may define anew.
        def redefined(self, *names):
            return kind_name in names and type(self).find is not cls.find

        for name in methods.split():
            _method(cls, name, {
                "find": finder(0),
                "find_or_create": finder(1),
                "update": update,
                "update_or_create": lambda self, data, val: _run(3, self, kind, data, val, None),
                "filter": filter,
                "_update_with_root": lambda self, data, val, root: _run(2, self, kind, data, val, root),
                "_filter_with_root": lambda self, fn, data, root: _run(4, self, kind, data, fn, root),
            }[name])  # fmt: skip
        _method(cls, "__str__", lambda self: _render(self, kind))
        return cls

    return decorate


def _compared(*names, key=None):
    """Compare by class and attributes, and hash by them too if ``key`` says how."""

    def decorate(cls):
        def __eq__(self, other):
            return isinstance(other, cls) and all(getattr(self, n) == getattr(other, n) for n in names)

        _method(cls, "__eq__", __eq__)
        if key is None:
            cls.__hash__ = None
        else:
            _method(cls, "__hash__", lambda self: hash(key(self)))
        return cls

    return decorate


def _pair(self):
    return self.left, self.right


class JSONPath:
    """The base class of every expression.

    ``parse()`` returns expressions, and they can be built from the subclasses. Two expressions are
    equal if they have the same structure, and ``str()`` gives the text of one.
    """

    def find(self, data: typing.Any) -> list[DatumInContext]:
        """Return the matches in ``data``, which may be a match itself. It is not changed."""
        raise NotImplementedError()

    def find_or_create(self, data: typing.Any) -> list[DatumInContext]:
        """Return the matches in ``data`` and create the fields and elements that are missing."""
        return self.find(data)

    def update(self, data: typing.Any, val: typing.Any) -> typing.Any:
        """Replace every match in ``data`` by ``val`` and return the result.

        A callable ``val`` gets the old value, its container and its key, and returns the new value.
        """
        raise NotImplementedError()

    def update_or_create(self, data: typing.Any, val: typing.Any) -> typing.Any:
        """Like :meth:`update`, and create the fields and elements that are missing."""
        return self.update(data, val)

    def _update_with_root(self, data: typing.Any, val: typing.Any, root: typing.Any) -> typing.Any:
        return self.update(data, val)

    def _filter_with_root(self, fn: FilterFunction, data: typing.Any, root: typing.Any) -> typing.Any:
        return self.filter(fn, data)

    def filter(self, fn: FilterFunction, data: typing.Any) -> typing.Any:
        """Remove the matches in ``data`` for which ``fn(value)`` is true, and return the result."""
        raise NotImplementedError()

    def child(self, child: JSONPath) -> JSONPath:
        """Join two paths, leaving out needless ``$`` and ```this```."""
        return _native.join(self, child)

    def make_datum(self, value: DatumInContext | typing.Any) -> DatumInContext:
        if isinstance(value, DatumInContext):
            return value
        return DatumInContext(value, path=Root(), context=None)


class DatumInContext:
    """A match: a value, the path to it, and the match that contains it."""

    # `_p` may stand for a path that the library makes from the key `_k` when it is asked for.
    __slots__ = ("__value__", "_p", "_k", "_c", "_extra", "__weakref__")

    @classmethod
    def wrap(cls, data: typing.Any) -> DatumInContext:
        return data if isinstance(data, cls) else cls(data)

    def __init__(
        self,
        value: typing.Any,
        path: JSONPath | None = None,
        context: DatumInContext | typing.Any | None = None,
    ) -> None:
        if context is not None and not isinstance(context, DatumInContext):
            context = DatumInContext(context)
        _set_value(self, value)
        _set_path(self, path or This())
        _set_context(self, context)

    def in_context(self, context: typing.Any, path: JSONPath) -> DatumInContext:
        context = DatumInContext.wrap(context)
        if not self.context:
            return DatumInContext(self.value, path, context)
        return DatumInContext(self.value, self.path, context.in_context(path=path, context=context))

    @property
    def full_path(self) -> JSONPath:
        """The path from the root to this match."""
        return _native.path(self, False)

    @property
    def id_pseudopath(self) -> JSONPath:
        """The full path, with the IDs of the objects on it where they have one."""
        return _native.path(self, True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(value={self.value!r}, path={self.path!r}, context={self.context!r})"

    def __eq__(self, other: typing.Any) -> bool:
        return (
            isinstance(other, DatumInContext)
            and other.value == self.value
            and other.path == self.path
            and self.context == other.context
        )

    __hash__ = None

    # Attributes of the user's own, and what the original's instances have in their `__dict__`.
    def __getattr__(self, name):
        if name != "_extra":
            extra = getattr(self, "_extra", None)
            if extra and name in extra:
                return extra[name]
            if hasattr(type(self), name):
                # A property failed: fail with its own message.
                return object.__getattribute__(self, name)
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    def __setattr__(self, name, value):
        if hasattr(type(self), name):
            object.__setattr__(self, name, value)
        else:
            if getattr(self, "_extra", None) is None:
                object.__setattr__(self, "_extra", {})
            self._extra[name] = value

    def __delattr__(self, name):
        extra = getattr(self, "_extra", None)
        if extra and name in extra:
            del extra[name]
        else:
            object.__delattr__(self, name)

    @property
    def __dict__(self):
        own = {"__value__": self.__value__, "path": self.path, "context": self.context}
        return own | (getattr(self, "_extra", None) or {})

    def __getstate__(self):
        return self.__dict__

    def __setstate__(self, state):
        for name, value in state.items():
            {"__value__": _set_value, "path": _set_path, "context": _set_context}.get(
                name, lambda self, value, name=name: setattr(self, name, value)
            )(self, value)


_set_value = DatumInContext.__dict__["__value__"].__set__
_set_path = DatumInContext.__dict__["_p"].__set__
_set_context = DatumInContext.__dict__["_c"].__set__
for _name, _doc in (
    ("value", "The value. Setting it also changes the data that it was found in."),
    ("path", "The step that leads from the context to this value."),
    ("context", "The match that contains this one, or None."),
):
    setattr(DatumInContext, _name, _native.descriptor(DatumInContext, _name, _doc))
del _name, _doc


class AutoIdForDatum(DatumInContext):
    """A match whose value is the ID generated for another match."""

    __slots__ = ()

    def __init__(self, datum: DatumInContext, id_field: str | None = None) -> None:
        self.datum = datum
        self.id_field = id_field or auto_id_field

    @property
    def value(self) -> str:
        return str(self.datum.id_pseudopath)

    @value.setter
    def value(self, value: typing.Any) -> typing.Never:
        raise JSONPathError("The value of an auto ID cannot be set.")

    @property
    def path(self) -> str | None:
        return self.id_field

    @property
    def context(self) -> DatumInContext:
        return self.datum

    @property
    def __dict__(self):
        return dict(getattr(self, "_extra", None) or {})

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.datum!r})"

    def in_context(self, context: typing.Any, path: JSONPath) -> AutoIdForDatum:
        return AutoIdForDatum(self.datum.in_context(context=context, path=path))

    def __eq__(self, other: typing.Any) -> bool:
        return isinstance(other, AutoIdForDatum) and (other.datum, other.id_field) == (self.datum, self.id_field)

    __hash__ = None


@_evaluated("Root", "find update filter", "data")
@_compared(key=lambda self: "$")
class Root(JSONPath):
    """``$``: the whole data."""

    def __repr__(self) -> str:
        return "Root()"


@_evaluated("This", "find update filter")
@_compared(key=lambda self: "this")
class This(JSONPath):
    """```this```: the value itself."""

    def __repr__(self) -> str:
        return "This()"


class _Pair(JSONPath):
    def __init__(self, left: JSONPath, right: JSONPath) -> None:
        self.left = left
        self.right = right


def _pair_repr(self) -> str:
    return f"{type(self).__name__}({self.left!r}, {self.right!r})"


@_evaluated(
    "Child", "find find_or_create update update_or_create filter _update_with_root _filter_with_root"
)
@_compared("left", "right", key=_pair)
class Child(_Pair):
    """``left.right``: the matches of ``right`` in those of ``left``."""

    __repr__ = _pair_repr


@_evaluated("Parent", "find")
@_compared(key=lambda self: "parent")
class Parent(JSONPath):
    """```parent```: what contains the value. It fails at the root."""

    def __repr__(self) -> str:
        return "Parent()"


@_evaluated("Where", "find update filter", "data")
@_compared("left", "right", key=_pair)
class Where(_Pair):
    """``left where right``: the matches of ``left`` in which ``right`` matches."""


@_evaluated("WhereNot", "find update filter", "data")
@_compared("left", "right", key=_pair)
class WhereNot(Where):
    """``left wherenot right``: the matches of ``left`` in which ``right`` does not match."""


@_evaluated("Descendants", "find update filter _update_with_root _filter_with_root")
@_compared("left", "right", key=_pair)
class Descendants(_Pair):
    """``left..right``: the matches of ``right`` in those of ``left`` and at any depth below."""

    __repr__ = _pair_repr

    def is_singular(self) -> typing.Literal[False]:
        return False


@_evaluated("_Union", "find", "data")
@_compared("left", "right", key=_pair)
class _Union(_Pair):
    """``left | right``: the matches of both. Deprecated."""

    def is_singular(self) -> typing.Literal[False]:
        return False

    def __repr__(self) -> str:
        return f"Union({self})"


@_evaluated("_Intersect", "find", "data")
@_compared("left", "right", key=_pair)
class _Intersect(_Pair):
    """``left & right``: can be written but not evaluated. Deprecated."""

    def is_singular(self) -> typing.Literal[False]:
        return False

    def __repr__(self) -> str:
        return f"Intersect({self})"


@_evaluated("Fields", "find find_or_create update update_or_create filter")
class Fields(JSONPath):
    """Members of an object by name. ``Fields("*")`` is a deprecated wildcard."""

    _deprecated_wildcard_use: bool

    def __init__(self, *fields: str) -> None:
        self._deprecated_wildcard_use = "*" in fields
        if self._deprecated_wildcard_use:
            text = "Using `Fields('*')` as a wildcard is deprecated. Use `Wildcard()` to select every child."
            warnings.warn(get_v2_deprecation_warning("V2DEP06", text), stacklevel=2)
        self.fields = fields

    @classmethod
    def _compliant_constructor(cls, *fields: str) -> Fields:
        """``*`` is a name like any other here."""
        node = cls.__new__(cls)
        node.fields = fields
        node._deprecated_wildcard_use = False
        return node

    def _is_wildcard_on_array(self, value: typing.Any) -> bool:
        return self._deprecated_wildcard_use and isinstance(value, (list, tuple))

    @staticmethod
    def get_field_datum(datum: DatumInContext, field: str, create: bool) -> DatumInContext | None:
        """The member ``field`` of a match, or ``None``."""
        one = Fields._compliant_constructor(field)
        found = one.find_or_create(datum) if create else one.find(datum)
        return found[0] if found else None

    def reified_fields(self, datum: DatumInContext) -> tuple[str, ...]:
        """The names, or all that the match has if this is a wildcard."""
        if not self._deprecated_wildcard_use:
            return self.fields
        names = Wildcard._keys(datum.value)
        return names if auto_id_field is None or not hasattr(datum.value, "keys") else (*names, auto_id_field)

    def __repr__(self) -> str:
        name = type(self).__name__
        if "*" in self.fields and not self._deprecated_wildcard_use:
            name += "._compliant_constructor"
        return f"{name}({','.join(map(repr, self.fields))})"

    def _key(self):
        return tuple(self.fields), self._deprecated_wildcard_use

    def __eq__(self, other: typing.Any) -> bool:
        return isinstance(other, Fields) and self._key() == other._key()

    def __hash__(self) -> int:
        return hash(self._key())


@_evaluated("Wildcard", "find update update_or_create filter")
@_compared(key=lambda self: Wildcard)
class Wildcard(JSONPath):
    """``*``: every member or element."""

    @staticmethod
    def _keys(value: typing.Any) -> tuple[typing.Any, ...]:
        try:
            return tuple(value.keys())
        except AttributeError:
            return ()

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"


@_evaluated("Index", "find find_or_create update update_or_create filter")
class Index(JSONPath):
    """Elements of an array by position. Negative ones count from the end."""

    def __init__(self, *indices: int) -> None:
        self.indices = indices

    def __eq__(self, other: typing.Any) -> bool:
        return isinstance(other, Index) and sorted(self.indices) == sorted(other.indices)

    def __hash__(self) -> int:
        return hash(self.indices)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(indices={self.indices!r})"


@_evaluated("Slice", "find update filter")
@_compared(
    "start", "end", "step", "_deprecated_wildcard_use",
    key=lambda self: (self.start, self.end, self.step, self._deprecated_wildcard_use),
)  # fmt: skip
class Slice(JSONPath):
    """``[start:end:step]``, as Python slices. ``Slice()`` is a deprecated wildcard."""

    _deprecated_wildcard_use: bool

    def __init__(self, start: int | None = None, end: int | None = None, step: int | None = None) -> None:
        self._deprecated_wildcard_use = start is end is step is None
        if self._deprecated_wildcard_use:
            text = "A `Slice()` with no parameters is deprecated. Use `Wildcard()` to select every child."
            warnings.warn(get_v2_deprecation_warning("V2DEP07", text), stacklevel=2)
        self.start = start
        self.end = end
        self.step = step

    @classmethod
    def _compliant_constructor(
        cls, start: int | None = None, end: int | None = None, step: int | None = None
    ) -> Slice:
        """Without parameters this selects from arrays only."""
        node = cls.__new__(cls)
        node.start, node.end, node.step = start, end, step
        node._deprecated_wildcard_use = False
        return node

    def __repr__(self) -> str:
        name = type(self).__name__
        if not self._deprecated_wildcard_use and self.start is self.end is self.step is None:
            name += "._compliant_constructor"
        return f"{name}(start={self.start!r},end={self.end!r},step={self.step!r})"


def __getattr__(name: str) -> typing.Any:
    if name in _DEPRECATED_CLASS_NAMES:
        warnings.warn(_deprecated_class_warning(name), stacklevel=2)
        return globals()[f"_{name}"]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _connect():
    from .ext import arithmetic, filter, iterable, string

    classes = {}
    for module in (globals(), *(m.__dict__ for m in (arithmetic, filter, iterable, string))):
        classes.update((name, module[name]) for name in _native.KINDS if name in module)
    _native.connect(
        globals(), _warn_about_deprecated_syntax, _exceptions, DatumInContext, AutoIdForDatum, classes, NOT_SET, LIST_KEY
    )


_connect()
