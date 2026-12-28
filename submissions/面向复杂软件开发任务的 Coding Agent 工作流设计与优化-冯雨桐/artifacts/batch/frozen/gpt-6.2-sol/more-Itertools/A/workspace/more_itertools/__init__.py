"""Iterator utilities for grouping, lookahead, transformation, and analysis."""

from . import more, recipes
from .recipes import *  # noqa: F403
from .more import *  # noqa: F403

__version__ = '10.8.0'
__all__ = [*dict.fromkeys((*recipes.__all__, *more.__all__)), 'more', 'recipes', '__version__']
