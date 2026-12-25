"""Warnings for what the original plans to remove in its version 2."""

import sys
import warnings

_PACKAGE = __name__.rpartition(".")[0]
_DEPRECATED_CLASS_NAMES = frozenset({"Union", "Intersect"})
_UPGRADE_PAGE_URL = "https://jsonpath-ng.rtfd.io/en/latest/how-to/upgrade-to-v2/"


def get_v2_deprecation_warning(dep_id: str, message: str) -> DeprecationWarning:
    """The warning for the entry ``dep_id`` of the original's upgrade page."""
    return DeprecationWarning(
        f"{dep_id}: {message} See {_UPGRADE_PAGE_URL}#{dep_id.lower()} for more information. "
        "It will be removed in version 2.0.0."
    )


def _deprecated_class_warning(name: str) -> DeprecationWarning:
    return get_v2_deprecation_warning(
        "V2DEP03", f"`{name}` is deprecated, along with the operator that creates it."
    )


def _warn_about_deprecated_syntax(dep_id: str, message: str) -> None:
    """Warn on behalf of the nearest caller outside of this package."""
    level, frame = 1, sys._getframe()
    while frame and (frame.f_globals.get("__name__", "") + ".").startswith(_PACKAGE + "."):
        level, frame = level + 1, frame.f_back
    warnings.warn(get_v2_deprecation_warning(dep_id, message), stacklevel=level)
