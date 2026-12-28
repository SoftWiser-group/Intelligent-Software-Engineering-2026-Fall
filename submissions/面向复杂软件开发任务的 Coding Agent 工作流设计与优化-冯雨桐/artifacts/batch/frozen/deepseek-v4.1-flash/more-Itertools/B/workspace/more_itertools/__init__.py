"""More routines for operating on iterables, beyond :mod:`itertools`."""

from __future__ import annotations

from . import more, recipes
from .more import *  # noqa: F401,F403
from .more import __all__ as _more_all
from .recipes import (
    _factor_trial,
    _shift_to_odd,
    _sliding_window_deque,
    _sliding_window_islice,
    _strong_probable_prime,
    unfold,
)

__version__ = "10.8.0"
__author__ = "More Itertools contributors"

__all__ = list(
    dict.fromkeys(
        [name for name in _more_all if not name.startswith("_")]
        + ["more", "recipes", "unfold"]
    )
)

# Internal helpers are importable for advanced callers and compatibility, but
# are deliberately omitted from ``__all__``.
from .more import (  # noqa: E402,F401
    _SizedIterable,
    _SizedReversible,
    _SupportsLessThan,
    _SupportsLessThanT,
    _SupportsSlicing,
    _T,
    _T1,
    _T2,
    _T3,
    _T4,
    _T5,
    _T_co,
    _U,
    _V,
    _W,
    _factor_pollard,
    _factor_trial,
    _flatten_tensor,
    _full,
    _ichunk,
    _is_scalar,
    _islice_helper,
    _marker,
    _nth_prime_bounds,
    _nth_prime_ub,
    _partial,
    _sample_counted,
    _sample_unweighted,
    _sample_weighted,
)
