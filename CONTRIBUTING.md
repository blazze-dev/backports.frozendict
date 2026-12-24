# Contributing

Bug reports, questions and pull requests are welcome. For anything bigger than a
small fix, please open an issue first so we can agree on the approach.

## The one rule

**The Python 3.15 built-in is always right.** This package copies it and adds nothing, so a
change is welcome when it brings the two closer, and new features belong in Python itself.

Every test in `tests/test_frozendict.py` runs against the backport, and on Python 3.15 also
against the real built-in. If you change behaviour, add a test there and run it on 3.15.

## Set up

Install [uv](https://docs.astral.sh/uv/), then:

```console
uv sync
uv run pytest
```

Before you open a pull request, run the same checks as CI:

```console
uv run ruff format
uv run ruff check
uv run mypy
uv run --isolated -p 3.10 pytest
uv run --isolated -p 3.15 pytest
```

## Find your way around

| File | Job |
| --- | --- |
| `src/backports/frozendict/__init__.py` | Picks the built-in on 3.15 and newer, and the backport otherwise |
| `src/backports/frozendict/_impl.py` | The backport itself |
| `src/backports/frozendict/*.pyi` | Type hints for editors and type checkers |
| `tests/test_frozendict.py` | Behaviour, checked against the real built-in |
| `tests/typing_examples.py` | Type hints, checked by mypy |

There is no `src/backports/__init__.py`, on purpose. Other packages also install into
`backports`, and adding that file could hide them.

## Releases (maintainer)

1. Change `version` in `pyproject.toml`, run `uv lock`, and merge that.
2. Tag the merged commit with the same version, such as `v0.2.0`, and push the tag.
3. Approve the `pypi` deployment on GitHub. Nothing is published until you do.
