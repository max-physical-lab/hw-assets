"""hwparts: parametric parts + reference-model library for max-physical-lab hardware projects."""

from . import bearing, electronics, fastener, gear, standoff  # noqa: F401 - register parts
from .core import PARTS, make, write
from .library import find as find_library
from .refs import resolve
from .selection import options

__all__ = ["PARTS", "make", "write", "find_library", "resolve", "options"]
