"""More routines for operating on iterables, beyond itertools."""

from .more import *  # noqa: F401,F403
from .recipes import *  # noqa: F401,F403
from . import more as _more, recipes as _recipes

__version__ = '10.8.0'
__all__ = list(_more.__all__) + [
    n for n in _recipes.__all__ if n not in _more.__all__
]
