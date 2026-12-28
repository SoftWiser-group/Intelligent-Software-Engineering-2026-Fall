"""Composable helpers for working with Python iterables."""

from . import more, recipes
from .more import *  # noqa: F403
from .recipes import *  # noqa: F403

__version__ = '10.8.0'
__all__ = list(dict.fromkeys([*more.__all__, *recipes.__all__]))
