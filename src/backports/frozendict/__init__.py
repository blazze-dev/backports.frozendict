"""Python 3.15's built-in ``frozendict`` for older Python versions."""

import sys

if sys.version_info >= (3, 15):
    from builtins import frozendict
else:
    from ._impl import frozendict

__all__ = ["frozendict"]
