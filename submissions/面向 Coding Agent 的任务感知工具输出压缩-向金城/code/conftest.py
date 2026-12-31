"""Exclude the intentionally failing cart sample from ordinary recursive discovery.

The experiment requests its test nodes explicitly, so it can still collect the sample.
"""

collect_ignore = ["test_cart.py", "booking"]
