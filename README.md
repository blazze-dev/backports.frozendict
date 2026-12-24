# backports.frozendict

Python 3.15 added [`frozendict`](https://peps.python.org/pep-0814/), a built-in dictionary
that cannot be changed. This package brings the same type to Python 3.10 to 3.14.

```python
from backports.frozendict import frozendict

defaults = frozendict(host="localhost", port=8080)

defaults["port"]  # 8080
defaults | {"port": 9000}  # frozendict({'host': 'localhost', 'port': 9000})
defaults["port"] = 9000  # TypeError: 'frozendict' object does not support item assignment
{defaults: "works as a key"}  # hashable, as long as its values are
```

It is one small pure Python module with type hints and no dependencies.

## Install

```console
pip install backports.frozendict
```

## Use it in a library

Ask for it only on the versions that need it:

```toml
dependencies = ['backports.frozendict; python_version < "3.15"']
```

```python
import sys

if sys.version_info >= (3, 15):
    from builtins import frozendict
else:
    from backports.frozendict import frozendict
```

When you drop Python 3.14, delete both. If you install the package on 3.15 or newer anyway,
`backports.frozendict.frozendict` is the built-in itself.

## How it differs from the built-in

The same tests run against the backport and the real built-in. These differences remain
because Python 3.14 and older do not know about the type:

- **`json.dumps`** rejects it. Use `json.dumps(value, default=dict)`.
- **C code and other checks that insist on a real `dict`**, such as `exec` with a
  frozendict as `globals`, reject it.
- **Speed:** reading a key takes a few times longer than with a `dict`, because it goes
  through a Python method.
- **Pickles** made with the backport can be opened on any version that has this package
  installed. Pickles of the built-in made on 3.15 cannot be opened on older versions.
- **`copy.copy`** returns an equal new object instead of the same one. `.copy()` returns the
  same one.
- **Error messages** are sometimes worded differently. The exception types are the same.

## How it differs from the `frozendict` package on PyPI

[`frozendict`](https://pypi.org/project/frozendict/) is an older, separate project. Its type is
a `dict` subclass on current Python versions and has extra methods such as `set` and `delete`.
The Python 3.15 built-in is not a `dict` subclass and has no such methods, so code written for
one may not work with the other. Choose that package if you want the extra methods, and this one
if you want to move to the built-in later without changes. Both can be installed together.

## Contributing

See [CONTRIBUTING.md](https://github.com/blazze-dev/backports.frozendict/blob/main/CONTRIBUTING.md). Licensed under the [MIT licence](https://github.com/blazze-dev/backports.frozendict/blob/main/LICENSE).
