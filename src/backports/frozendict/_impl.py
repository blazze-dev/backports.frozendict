"""Pure Python version of the ``frozendict`` built-in (PEP 814).

The items live in an ordinary ``dict`` inside each instance. Everything here either reads
from that dict or builds a new one, so an instance never changes after ``__new__``.
"""

from collections import OrderedDict, UserDict, defaultdict
from collections.abc import Mapping
from types import GenericAlias

__all__ = ["frozendict"]


class frozendict:
    """An immutable dictionary, hashable when all of its values are hashable.

    Accepts the same arguments as ``dict``. It is a ``collections.abc.Mapping``, but
    deliberately not a ``dict`` subclass, exactly like the Python 3.15 built-in.
    """

    # Both slots are removed from the class below, so instances expose no way to reach them.
    __slots__ = ("_data", "_hash")

    # The methods are positional-only (the "/") because the built-in's are too. In __new__
    # it also lets "cls" and "args" be used as keys: frozendict(cls=1).
    def __new__(cls, /, *args, **kwargs):
        if len(args) > 1:
            raise TypeError(f"{cls.__name__} expected at most 1 argument, got {len(args)}")
        if cls is frozendict and args and not kwargs and type(args[0]) is frozendict:
            return args[0]  # already immutable, so there is no need for a copy
        self = object.__new__(cls)
        _set_data(self, dict(*map(_plain, args), **kwargs))
        _set_hash(self, None)
        return self

    @classmethod
    def fromkeys(cls, iterable, value=None, /):
        # Start from cls() because a subclass may have default items.
        return cls(_merge(cls(), dict.fromkeys(iterable, value)))

    __class_getitem__ = classmethod(GenericAlias)

    # Reading

    def __getitem__(self, key, /):
        try:
            return _get_data(self)[key]
        except KeyError:
            # As with dict, a subclass can supply missing values.
            if not hasattr(type(self), "__missing__"):
                raise
        return type(self).__missing__(self, key)

    def get(self, key, default=None, /):
        return _get_data(self).get(key, default)

    def __contains__(self, key, /):
        return key in _get_data(self)

    def __len__(self, /):
        return len(_get_data(self))

    def __iter__(self, /):
        return iter(_get_data(self))

    def __reversed__(self, /):
        return reversed(_get_data(self))

    # dict's own views are safe to hand out: they are read-only.
    def keys(self, /):
        return _get_data(self).keys()

    def values(self, /):
        return _get_data(self).values()

    def items(self, /):
        return _get_data(self).items()

    # Comparing and hashing

    def __eq__(self, other, /):
        if isinstance(other, frozendict):
            return _get_data(self) == _get_data(other)
        if isinstance(other, dict):
            return _get_data(self) == other
        return NotImplemented

    def __hash__(self, /):
        result = _get_hash(self)
        if result is None:  # not worked out yet
            result = hash(frozenset(_get_data(self).items()))
            _set_hash(self, result)
        return result

    # Combining. There is no __ior__, so "a |= b" builds a new object and rebinds "a".

    def __or__(self, other, /):
        if isinstance(other, UserDict):
            return type(other)(_merge(self, other.data))
        if not isinstance(other, (dict, frozendict)):
            return NotImplemented
        if type(self) is frozendict and not other:
            return self
        if type(other) is frozendict and type(self) is frozendict and not self:
            return other
        return frozendict(_merge(self, other))

    def __ror__(self, other, /):
        if isinstance(other, frozendict):
            return frozendict.__or__(other, self)
        if isinstance(other, (OrderedDict, defaultdict, UserDict)):
            # Before 3.15 these only merge with a dict, so do for them what they do in 3.15.
            result = other.copy()
            result.update(_plain(self))
            return result
        if isinstance(other, dict):
            return _merge(other, self)
        return NotImplemented

    # Copying, pickling and printing

    def copy(self, /):
        return self if type(self) is frozendict else frozendict(self)

    def __getnewargs__(self, /):
        return (dict(_get_data(self)),)

    def __repr__(self, /):
        data = _get_data(self)
        return f"{type(self).__name__}({data if data else ''})"


# Keep the slot accessors here and delete them from the class. Without this,
# "d._data[key] = value" would change a frozendict that is already a dictionary key.
_get_data, _set_data = frozendict._data.__get__, frozendict._data.__set__
_get_hash, _set_hash = frozendict._hash.__get__, frozendict._hash.__set__
del frozendict._data, frozendict._hash


def _plain(value):
    """Swap a frozendict for its inner dict, which dict() copies much faster.

    The built-in reads the stored items directly too, unless a subclass overrides __iter__.
    """
    if isinstance(value, frozendict) and type(value).__iter__ is frozendict.__iter__:
        return _get_data(value)
    return value


def _merge(left, right):
    result = dict(_plain(left))
    result.update(_plain(right))
    return result


# Registering, rather than inheriting, keeps the class hierarchy the same as the built-in's.
Mapping.register(frozendict)

# Pickles then refer to the public name, which is the built-in on Python 3.15 and later.
frozendict.__module__ = "backports.frozendict"
