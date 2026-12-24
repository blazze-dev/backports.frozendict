"""One set of tests for both the backport and the real built-in.

On Python 3.15 and later every test runs twice, once against each of them. That is what
keeps the expectations honest: a test that is wrong about the built-in fails there.
"""

import builtins
import copy
import pickle
import sys
from collections import ChainMap, Counter, OrderedDict, UserDict, defaultdict
from collections.abc import Hashable, Mapping, MutableMapping
from types import GenericAlias, MappingProxyType

import pytest

import backports.frozendict
from backports.frozendict import _impl

IMPLEMENTATIONS = [pytest.param(_impl.frozendict, id="backport")]
if sys.version_info >= (3, 15):
    IMPLEMENTATIONS.append(pytest.param(builtins.frozendict, id="builtin"))


@pytest.fixture(params=IMPLEMENTATIONS)
def fd(request):
    return request.param


# Pickle finds classes by name, so these subclasses have to live at module level.
class BackportChild(_impl.frozendict):
    pass


CHILDREN = {_impl.frozendict: BackportChild}
if sys.version_info >= (3, 15):

    class BuiltinChild(builtins.frozendict):
        pass

    CHILDREN[builtins.frozendict] = BuiltinChild


@pytest.fixture
def child(fd):
    return CHILDREN[fd]


def test_public_name_is_the_builtin_when_there_is_one():
    expected = getattr(builtins, "frozendict", _impl.frozendict)
    assert backports.frozendict.frozendict is expected


# Creating


def test_accepts_the_same_arguments_as_dict(fd):
    class KeysOnly:
        def keys(self):
            return ["k"]

        def __getitem__(self, key):
            return key * 2

    assert dict(fd()) == {}
    assert dict(fd({"a": 1})) == {"a": 1}
    assert dict(fd([("a", 1), ("a", 2)])) == {"a": 2}
    assert dict(fd(a=1)) == {"a": 1}
    assert dict(fd({"a": 1}, a=2, b=3)) == {"a": 2, "b": 3}
    assert dict(fd(KeysOnly())) == {"k": "kk"}
    assert dict(fd(cls=1, self=2, args=3)) == {"cls": 1, "self": 2, "args": 3}


@pytest.mark.parametrize("args", [(1,), (None,), ([1],), ({}, {})])
def test_rejects_bad_arguments(fd, args):
    with pytest.raises(TypeError):
        fd(*args)


def test_wrong_pair_length(fd):
    with pytest.raises(ValueError):
        fd([(1, 2, 3)])


def test_does_not_share_the_source_dict(fd):
    source = {"a": 1}
    d = fd(source)
    source["a"] = 2
    assert d["a"] == 1


def test_only_exact_instances_are_reused(fd, child):
    d, c = fd(a=1), child(a=1)
    assert fd(d) is d
    assert fd(d, b=2) == {"a": 1, "b": 2}
    assert type(fd(c)) is fd
    assert type(child(d)) is child
    assert child(c) is not c


def test_fromkeys(fd, child):
    assert fd.fromkeys("ab") == {"a": None, "b": None}
    assert fd.fromkeys("ab", 0) == {"a": 0, "b": 0}
    assert type(child.fromkeys("ab")) is child


def test_fromkeys_keeps_a_subclass_default(fd):
    class WithDefault(fd):
        def __new__(cls, *args):
            return super().__new__(cls, *(args or ({"x": 1},)))

    assert WithDefault.fromkeys("a") == {"x": 1, "a": None}


# Reading


def test_reading(fd):
    d = fd(b=1, a=2)
    assert d["a"] == 2
    assert d.get("a") == 2
    assert d.get("z") is None
    assert d.get("z", 5) == 5
    assert "a" in d and "z" not in d
    assert len(d) == 2
    assert bool(d) and not fd()
    assert list(d) == ["b", "a"]
    assert list(reversed(d)) == ["a", "b"]
    assert {**d} == dict(**d) == {"b": 1, "a": 2}


def test_missing_and_unhashable_keys(fd):
    with pytest.raises(KeyError, match="z"):
        fd()["z"]
    for use in (lambda d: d[[]], lambda d: d.get([]), lambda d: [] in d):
        with pytest.raises(TypeError, match="unhashable type: 'list'"):
            use(fd())


def test_views(fd):
    d = fd(a=1, b=2)
    assert repr(d.keys()) == "dict_keys(['a', 'b'])"
    assert repr(d.values()) == "dict_values([1, 2])"
    assert repr(d.items()) == "dict_items([('a', 1), ('b', 2)])"
    assert d.keys() & {"a"} == {"a"}
    with pytest.raises(TypeError):
        d.keys().mapping["a"] = 5


def test_subclass_missing_hook(fd):
    class Default(fd):
        def __missing__(self, key):
            return key * 2

    assert Default()["ab"] == "abab"
    assert Default().get("ab") is None


def test_pattern_matching(fd, child):
    for d in (fd(kind="x", n=1), child(kind="x", n=1)):
        match d:
            case {"kind": "x", **rest}:
                assert rest == {"n": 1}
            case _:
                pytest.fail("did not match as a mapping")


# Never changing


def test_has_no_way_to_change(fd):
    d = fd(a=1)
    with pytest.raises(TypeError, match="does not support item assignment"):
        d["a"] = 2
    with pytest.raises(TypeError, match="does not support item deletion"):
        del d["a"]
    with pytest.raises(AttributeError):
        d.anything = 1
    for name in ("clear", "pop", "popitem", "setdefault", "update", "__ior__"):
        assert not hasattr(d, name)
    d.__init__({"a": 2})
    assert d == {"a": 1}


def test_same_public_and_special_names_as_the_builtin():
    if sys.version_info < (3, 15):
        pytest.skip("needs the built-in")
    extra = {"__module__", "__slots__", "__firstlineno__", "__static_attributes__"}
    assert set(dir(_impl.frozendict)) - extra == set(dir(builtins.frozendict))


# Types


def test_is_a_mapping_but_not_a_dict(fd):
    d = fd(a=1)
    assert isinstance(d, Mapping)
    assert isinstance(d, Hashable)
    assert not isinstance(d, (dict, MutableMapping))
    assert fd.__mro__ == (fd, object)


def test_generic_alias(fd):
    alias = fd[str, int]
    assert isinstance(alias, GenericAlias)
    assert (alias.__origin__, alias.__args__) == (fd, (str, int))


# Comparing and hashing


def test_equality(fd, child):
    d = fd(a=1, b=2)
    for other in (fd(b=2, a=1), child(a=1, b=2)):
        assert d == other and other == d
    for kind in (dict, OrderedDict, UserDict, MappingProxyType, ChainMap):
        other = kind({"b": 2, "a": 1})
        assert d == other and other == d
        assert d != kind({"a": 1}) and kind({"a": 1}) != d
    assert d != [("a", 1), ("b", 2)]
    with pytest.raises(TypeError):
        d < d  # noqa: B015


def test_hash(fd, child):
    d = fd(a=1, b=2)
    assert hash(d) == hash(fd(b=2, a=1)) == hash(child(a=1, b=2))
    assert hash(d) == hash(frozenset(d.items()))
    assert {d: "found"}[fd(b=2, a=1)] == "found"
    unhashable = fd(a=[])
    for _ in range(2):
        with pytest.raises(TypeError, match="unhashable type: 'list'"):
            hash(unhashable)


def test_hash_is_worked_out_once(fd):
    calls = []

    class Value:
        def __hash__(self):
            calls.append(1)
            return 1

    d = fd(a=Value())
    assert hash(d) == hash(d)
    assert len(calls) == 1


# Combining


def test_union_type_follows_the_left_side(fd, child):
    d = fd(a=1, b=1)
    for result, kind in [
        (d | {"b": 2}, fd),
        (d | fd(b=2), fd),
        (d | OrderedDict(b=2), fd),
        (d | child(b=2), fd),
        (child(d) | {"b": 2}, fd),
        ({"a": 1} | fd(b=2), dict),
        ({"a": 1} | child(b=2), dict),
        (OrderedDict(a=1) | fd(b=2), OrderedDict),
        (defaultdict(int, a=1) | fd(b=2), defaultdict),
        (UserDict(a=1) | fd(b=2), UserDict),
        (d | UserDict(b=2), UserDict),
        (ChainMap({"a": 1}) | fd(b=2), ChainMap),
        (d | ChainMap({"b": 2}), ChainMap),
        (Counter(a=1) | fd(b=2), dict),
        (d | MappingProxyType({"b": 2}), fd),
        (MappingProxyType({"a": 1}) | fd(b=2), dict),
    ]:
        assert type(result) is kind
        assert dict(result) == {"a": 1, "b": 2}
    assert d == {"a": 1, "b": 1}
    assert (defaultdict(int) | d).default_factory is int


def test_union_with_nothing_reuses_the_object(fd, child):
    d = fd(a=1)
    assert d | {} is d
    assert d | fd() is d
    assert fd() | d is d
    assert type(child(d) | {}) is fd
    assert type(fd() | child(d)) is fd


def test_union_rejects_other_types(fd):
    for other in ([("b", 2)], None, 5):
        with pytest.raises(TypeError):
            fd(a=1) | other
        with pytest.raises(TypeError):
            other | fd(a=1)


def test_in_place_union(fd):
    d = original = fd(a=1)
    d |= {"b": 2}
    assert d == {"a": 1, "b": 2}
    assert original == {"a": 1}
    for target in ({"b": 2}, OrderedDict(b=2), UserDict(b=2)):
        same = target
        target |= original
        assert target is same
        assert target == {"a": 1, "b": 2}


def test_subclass_that_overrides_reading(fd):
    class Doubled(fd):
        def __getitem__(self, key):
            return super().__getitem__(key) * 2

    class DoubledWithIter(Doubled):
        def __iter__(self):
            return super().__iter__()

    # Copies read the stored items, unless __iter__ is overridden as well.
    for cls, value in [(Doubled, 1), (DoubledWithIter, 2)]:
        d = cls(a=1)
        assert d["a"] == 2
        assert fd(d) == d.copy() == d | {} == {"a": value}
        assert fd(b=1) | d == {"b": 1} | d == {"a": value, "b": 1}
        assert d == {"a": 1}


# Copying, pickling and printing


def test_copy(fd, child):
    d, c = fd(a=[1]), child(a=[1])
    c.note = "kept"
    assert d.copy() is d
    assert type(c.copy()) is fd
    assert copy.copy(d) == d
    assert type(copy.copy(c)) is child
    assert copy.copy(c).note == "kept"
    for original in (d, c):
        deep = copy.deepcopy(original)
        assert deep == original and type(deep) is type(original)
        assert deep["a"] is not original["a"]


@pytest.mark.parametrize("protocol", range(2, pickle.HIGHEST_PROTOCOL + 1))
def test_pickle(child, protocol):
    d = child(b=1, a=[2])
    d.note = "kept"
    loaded = pickle.loads(pickle.dumps(d, protocol))
    assert type(loaded) is child
    assert list(loaded.items()) == [("b", 1), ("a", [2])]
    assert loaded.note == "kept"


def test_pickle_uses_the_public_name():
    public = backports.frozendict.frozendict
    assert pickle.loads(pickle.dumps(public(a=1))) == {"a": 1}
    # A pickle made with the backport has to open on 3.15, where this name is the built-in.
    assert _impl.frozendict.__module__ == "backports.frozendict"


def test_repr(fd, child):
    assert repr(fd()) == "frozendict()"
    assert repr(fd(b=1, a=2)) == "frozendict({'b': 1, 'a': 2})"
    assert repr(child(a=1)) == f"{child.__name__}({{'a': 1}})"
    loop = []
    d = fd(k=loop)
    loop.append(d)
    assert repr(d) == "frozendict({'k': [frozendict({...})]})"
