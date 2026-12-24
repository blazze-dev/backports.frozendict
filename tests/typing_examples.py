"""Checked by mypy, not run by pytest: each assert_type is a promise about the type hints."""

from collections.abc import Hashable, Mapping

from typing_extensions import assert_type

from backports.frozendict import frozendict

ages = frozendict({"ann": 30, "bob": 25})
assert_type(ages, frozendict[str, int])
assert_type(frozendict(ann=30), frozendict[str, int])
assert_type(frozendict([(1, "a")]), frozendict[int, str])

assert_type(ages["ann"], int)
assert_type(ages.get("ann"), int | None)
assert_type(ages | {"cat": 9}, frozendict[str, int])
assert_type({"cat": 9} | ages, dict[str, int])

as_mapping: Mapping[str, int] = ages
as_key: Hashable = ages
wider: frozendict[str, float] = ages

ages["ann"] = 31  # type: ignore[index]
not_a_dict: dict[str, int] = ages  # type: ignore[assignment]
