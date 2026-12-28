"""More routines for operating on iterables, beyond itertools"""

from .more import *  # noqa: F401,F403
from .more import __all__ as _more_all
from .more import __version__ as __version__
from .recipes import *  # noqa: F401,F403
from .recipes import __all__ as _recipes_all

__all__ = ['__version__'] + list(_more_all) + list(_recipes_all)
