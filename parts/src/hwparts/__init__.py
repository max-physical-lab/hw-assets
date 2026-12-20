"""hwparts: parametric parts and a reference-model library."""

from .library import find as find_library
from .refs import resolve
from .selection import options

__all__ = ["PARTS", "make", "write", "find_library", "resolve", "options"]


def __getattr__(name):
    """Keep catalog-only operations independent of the CAD runtime."""
    if name in ("PARTS", "make", "write"):
        from . import core
        return getattr(core, name)
    raise AttributeError(name)
