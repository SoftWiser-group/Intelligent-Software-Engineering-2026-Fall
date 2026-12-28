"""More-Itertools: enhanced iterator utilities.

The package re-exports its public API from :mod:`more_itertools.more` and
:mod:`more_itertools.recipes` so that users can simply write::

    import more_itertools as mi
    from more_itertools import chunked, windowed

"""

from .more import *  # noqa: F401,F403
from .more import __all__ as _more_all
from .more import __version__
from .recipes import *  # noqa: F401,F403
from .recipes import __all__ as _recipes_all

__author__ = 'More-Itertools contributors'
__license__ = 'MIT'

# Preserve deterministic order and remove duplicates.
__all__ = []
for _name in list(_more_all) + list(_recipes_all):
    if _name not in __all__:
        __all__.append(_name)

del _more_all, _recipes_all, _name
