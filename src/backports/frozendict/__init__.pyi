import sys

if sys.version_info >= (3, 15):
    from builtins import frozendict as frozendict
else:
    from ._impl import frozendict as frozendict

__all__ = ["frozendict"]
