"""hwparts: parametric parts + reference-model library for max-physical-lab hardware projects."""

from . import bearing, fastener, gear, standoff  # noqa: F401 - register parts
from .core import PARTS, make, write
from .library import find as find_library
from .refs import resolve

__all__ = ["PARTS", "make", "write", "find_library", "resolve"]
