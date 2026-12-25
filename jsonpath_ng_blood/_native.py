"""Loads the Blood library and gives it the parts of Python's C API that it calls."""

import ctypes
import functools
import operator
import pathlib
import re
import sys
import sysconfig
from collections import defaultdict

if sys.implementation.name != "cpython" or ctypes.sizeof(ctypes.c_void_p) != 8:
    raise ImportError("jsonpath-ng-blood needs a 64-bit CPython")
if sysconfig.get_config_var("Py_GIL_DISABLED"):
    raise ImportError("jsonpath-ng-blood does not support free-threaded builds of Python")

_suffix = {"darwin": "dylib", "win32": "dll"}.get(sys.platform, "so")
_path = pathlib.Path(__file__).with_name(f"libjpng.{_suffix}")
if not _path.exists():
    raise ImportError(f"{_path.name} is missing: build it as the README describes")
_lib = ctypes.PyDLL(str(_path))
if _lib.jp_abi() != 3:
    raise ImportError(f"{_path.name} does not belong to this version of the package: build it again")

# The two lists below have the order of tools/api_names.txt.
FUNCTIONS = """
Py_IncRef Py_DecRef PyType_IsSubtype PyObject_GetAttr PyObject_SetAttr PyType_GenericNew
PyObject_Call PyObject_Vectorcall PyObject_VectorcallMethod
PyDict_New PyDict_GetItemWithError PyDict_SetItem PyDict_Next PyDict_DelItem
PyList_New PyList_Size PyList_GetItem PyList_Append PyList_SetSlice PyList_AsTuple PyList_SetItem
PySequence_List PySequence_Tuple PyTuple_New PyTuple_Size PyTuple_GetItem PyTuple_SetItem
PyObject_GetItem PyObject_SetItem PyObject_DelItem PySequence_Contains PyObject_Size
PyObject_RichCompare PyObject_IsTrue PyObject_Str PyObject_Repr
PyNumber_Add PyNumber_Subtract PyNumber_Multiply PyNumber_TrueDivide PyNumber_InPlaceAdd
PyLong_FromLongLong PyLong_AsLongLongAndOverflow PyLong_FromUnicodeObject PyFloat_FromString
PyUnicode_GetLength PyUnicode_AsUCS4 PyUnicode_FromKindAndData
_PyUnicode_IsDecimalDigit _PyUnicode_IsWhitespace
PyErr_Occurred PyErr_Clear PyErr_ExceptionMatches PyErr_SetObject PyErr_SetNone
PySlice_New PySlice_Unpack PySlice_AdjustIndices
PyObject_GetIter PyIter_Next PyCallable_Check Py_GetRecursionLimit PyCFunction_NewEx
PyBytes_FromStringAndSize
""".split()
NAMES = """
left right fields _deprecated_wildcard_use indices start end step
expressions target op value operands op_symbol
regex repl chars segment max_split method expr
path context find find_or_create update update_or_create
filter _update_with_root _filter_with_root get keys items pop
sub split child sort full_path id_pseudopath key __value__
type lineno col lexpos quoted auto_id_field len extend
""".split()
TERMINALS = tuple(
    "! $ $end & ( ) * + , - . / : ? @ AND BOOL DOUBLEDOT FILTER_OP FLOAT ID "
    "NAMED_OPERATOR NULL NUMBER OR SORT_DIRECTION WHERE WHERENOT [ ] | ~".split()
)
KINDS = {
    name: kind
    for kind, name in enumerate(
        "JSONPath Root This Child Fields Index Wildcard Slice Descendants Where WhereNot Parent "
        "_Union _Intersect Filter Expression And Or Operation SortedThis Len Keys Path Sub Split Str".split()
    )
}


class _Def(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char_p),
        ("function", ctypes.c_void_p),
        ("flags", ctypes.c_int),
        ("doc", ctypes.c_char_p),
    ]


class _GetSet(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char_p),
        ("get", ctypes.c_void_p),
        ("set", ctypes.c_void_p),
        ("doc", ctypes.c_char_p),
        ("closure", ctypes.c_void_p),
    ]


def _address(name, lib=_lib):
    return ctypes.cast(getattr(lib, name), ctypes.c_void_p).value


_SIZE = len(FUNCTIONS) + 170
_table = (ctypes.c_uint64 * _SIZE)()
_bound = ctypes.addressof(_table).to_bytes(8, sys.byteorder)
# Everything the library has the address of stays alive here.
_kept = [_bound]

_new_function = ctypes.pythonapi.PyCFunction_NewEx
_new_function.argtypes = [ctypes.c_void_p, ctypes.py_object, ctypes.c_void_p]
_new_function.restype = ctypes.py_object
_new_descriptor = ctypes.pythonapi.PyDescr_NewGetSet
_new_descriptor.argtypes = [ctypes.py_object, ctypes.c_void_p]
_new_descriptor.restype = ctypes.py_object
_METH_FASTCALL = 0x80


def _definition(name):
    d = _Def(name.encode(), _address(f"jp_{name}"), _METH_FASTCALL, None)
    _kept.append(d)
    return ctypes.addressof(d)


def _function(name):
    return _new_function(_definition(name), _bound, None)


#: run(operation, expression, kind, data, value or function, root)
run = _function("run")
#: parse(text, extended, iterator of tokens or None)
parse = _function("parse")
#: lex(text, extended, list that gets the tokens)
lex = _function("lex")
#: render(expression, kind)
render = _function("render")
#: path(match, whether to use IDs)
path = _function("path")
join = _function("join")
uses_root = _function("uses_root")
equal = _function("equal")
#: define(text, whether it is a split)
define = _function("define")

FIND, FIND_OR_CREATE, UPDATE, UPDATE_OR_CREATE, FILTER = range(5)


def descriptor(cls, name, doc):
    """An attribute of a match that the library reads and writes."""
    d = _GetSet(
        name.encode(),
        _address(f"jp_get_{name}"),
        _address(f"jp_set_{name}"),
        doc.encode(),
        ctypes.addressof(_table),
    )
    _kept.append(d)
    return _new_descriptor(cls, ctypes.addressof(d))


def _offsets(cls, names):
    """Where the slots lie in an instance."""
    probe = cls.__new__(cls)
    marks = [object() for _ in names]
    for name, mark in zip(names, marks):
        cls.__dict__[name].__set__(probe, mark)
    words = (ctypes.c_uint64 * (cls.__basicsize__ // 8)).from_address(id(probe))
    memory = list(words)
    return [memory.index(id(mark)) * 8 for mark in marks]


def connect(module, warn, exceptions, datum, auto_datum, classes, not_set, list_key):
    """Fills the table. Nothing can be called before."""
    kinds = [None] * len(KINDS)
    for name, kind in KINDS.items():
        kinds[kind] = classes[name]

    def instance(name):
        return classes[name].__new__(classes[name])

    objects = [
        None, True, False, not_set, list_key, object(),
        dict, list, str, int, float, bool, tuple, defaultdict, bytes,
        TypeError, AttributeError, KeyError, ValueError, IndexError, AssertionError, NotImplementedError,
        RecursionError, Exception, exceptions.JsonPathLexerError, exceptions.JsonPathParserError,
        *map(sys.intern, NAMES),
    ]  # fmt: skip
    functions = [_address(name, ctypes.pythonapi) for name in FUNCTIONS]
    # `object.__new__`. PyType_GenericNew would make instances whose attributes take a dict each.
    get_slot = ctypes.pythonapi.PyType_GetSlot
    get_slot.argtypes, get_slot.restype = [ctypes.py_object, ctypes.c_int], ctypes.c_void_p
    functions[FUNCTIONS.index("PyType_GenericNew")] = get_slot(object, 65)
    libc = ctypes.CDLL(None)
    functions.append(_address("memmove", libc))
    if sys.platform == "darwin":
        functions += [_address(f"pthread_{n}", libc) for n in ("self", "get_stackaddr_np", "get_stacksize_np")]
    else:
        functions += [0, 0, 0]
    rest = [
        module, warn, re.search, re.match, functools.cmp_to_key, TERMINALS,
        _definition("compare"),
        object(), object(), (), "*", "^@?[A-Za-z_][A-Za-z0-9_@-]*$",
        *map(instance, ("This", "Root", "Len", "Keys", "Path")),
        datum, auto_datum,
    ]  # fmt: skip
    _kept.extend((objects, rest))
    numbers = [n if type(n) is int else id(n) for n in rest]
    numbers += _offsets(datum, ("__value__", "_p", "_k", "_c"))
    words = functions + [id(o) for o in objects] + [ctypes.addressof(_table)] + numbers + [id(k) for k in kinds]
    _kept.append(kinds)
    if len(words) > _SIZE:
        raise ImportError("the function table is too small")
    _table[: len(words)] = words


OPERATORS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
