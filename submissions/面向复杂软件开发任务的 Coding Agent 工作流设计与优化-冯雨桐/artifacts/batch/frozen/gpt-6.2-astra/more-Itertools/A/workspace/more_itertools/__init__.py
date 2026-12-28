"""Composable tools for working with Python iterators."""
from . import more, recipes
from .more import *
from .recipes import *

__version__ = '10.8.0'
__all__ = [*more.__all__, *recipes.__all__]
