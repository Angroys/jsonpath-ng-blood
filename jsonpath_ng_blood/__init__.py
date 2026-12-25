"""JSONPath for Python: jsonpath-ng 1.18.0, rebuilt in Blood."""

import warnings

from ._deprecations import _DEPRECATED_CLASS_NAMES
from ._deprecations import _deprecated_class_warning
from ._deprecations import get_v2_deprecation_warning
from .jsonpath import *  # noqa: F403
from .parser import parse  # noqa: F401


def __getattr__(name: str) -> object:
    if name in _DEPRECATED_CLASS_NAMES:
        from . import jsonpath

        warnings.warn(_deprecated_class_warning(name), stacklevel=2)
        return getattr(jsonpath, f"_{name}")
    if name == "__version__":
        text = 'The `__version__` attribute is deprecated. Use `importlib.metadata.version("jsonpath-ng")` instead.'
        warnings.warn(get_v2_deprecation_warning("V2DEP11", text), stacklevel=2)
        return "1.18.0"
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
