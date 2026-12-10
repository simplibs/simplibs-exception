# 🧰 `exception/testing/tools` — `Kwargs`

**Mark a dictionary as keyword arguments.**

A small wrapper that tells the testing tools to expand a mapping into named parameters.

---

## 🧭 Table of Contents

* [`Kwargs`](#kwargs)
* [Why it exists](#why-it-exists)
* [Principles](#principles)
* [Practical usage](#practical-usage)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `Kwargs`

A frozen mapping that marks a `dict` as *keyword arguments* of a call. The tools of the toolkit
expand it into `**kwargs`; a plain `dict` they pass as one positional value.

**Parameters:**
* `*args` (*Mapping*): At most one mapping, copied into the instance.
* `**kwargs` (*Any*): Named parameters, taken the same way. Both forms can be given together.

**Returns:**
* `Kwargs`: An immutable `Mapping` (`frozen=True`, `slots=True`).

**Raises:**
* `ParamError` (`PARAM_ERROR`): More than one positional argument, or a single one that is not a
  `Mapping`.

**Example usage:**
```python
from simplibs.exception.testing import Kwargs

params = Kwargs(timeout=10, strict=True)               # inline named parameters
Kwargs({'timeout': 10, 'strict': True}) == params   # -> True
dict(params)   # -> {'timeout': 10, 'strict': True}
params['timeout']   # -> 10

def connect(**kwargs):
    return kwargs

connect(**params)   # -> {'timeout': 10, 'strict': True}

Kwargs({'a': 1}, {'b': 2})                             # -> raises: ParamError, more than one positional argument
Kwargs([('a', 1)])                                     # -> raises: ParamError, the argument is not a Mapping
params.timeout = 5                                     # -> raises: TypeError, the instance is frozen
```

<details>
<summary>🔍 Under the hood</summary>

```python
@dataclass(slots=True, frozen=True, init=False)
class Kwargs(Mapping[str, Any]):
    _values: dict[str, Any]

    def __init__(
        self,
        *args: Mapping[str, Any],
        **kwargs: Any
    ) -> None:
        if args and (len(args) > 1 or not isinstance(args[0], Mapping)):
            raise_unsupported_kwargs_parameter(self, args)

        base = dict(args[0]) if args else {}
        base.update(kwargs)
        object.__setattr__(self, "_values", base)

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __getitem__(self, key: str) -> Any:
        return self._values[key]

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._values!r})"
```

</details>

💡 `Kwargs` is not a `dict` (`isinstance(params, dict)` is `False`); it is a
`collections.abc.Mapping`, which is all that `**` needs.

[▲ Back to top](#-table-of-contents)

---

### Why it exists

When a function is tested in bulk (`exceptions_bulk_test`, `FuncCase`), a `dict` can mean two
things: **one data value** (a dictionary passed as a single positional argument)
or **a set of named parameters** (to be expanded into the signature as `kwargs`). Python cannot tell
them apart, so `Kwargs` is an explicit label: whatever is wrapped
in it is expanded into keyword arguments at the call, and whatever is not is a plain value.

[▲ Back to top](#-table-of-contents)

---

### Principles

* **No ambiguity.** The engine cannot take a block of parameters for a raw data value.
* **Immutable.** The instance is frozen on creation (`frozen=True` with `slots=True`), so no later
  step of a test can change the payload.
* **Native unpacking.** The class is a `collections.abc.Mapping`, so `func(**Kwargs(a=1))` works
  anywhere in Python.
* **Guarded initialization.** Several positional arguments, or one that is not a mapping, raise a
  `ParamError` at once, before a confusing failure further on.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

A function that takes keyword arguments, and a test of its failure path. The `Kwargs` is expanded
into the call:

```python
from simplibs.exception import ParamError
from simplibs.exception.testing import Kwargs, assert_exception_function


def validate_connection(**kwargs):
    if kwargs.get("timeout", 0) > 60:
        raise ParamError(value=kwargs["timeout"], label="timeout", problem="The timeout cannot exceed 60 seconds.")


def test_validate_connection(subtests):
    assert_exception_function(
        subtests,
        validate_connection,
        invalid_params=Kwargs(timeout=99, strict=True),   # unpacked as **kwargs
        exception_type=ParamError,
        value=99,
        label="timeout",
        problem="The timeout cannot exceed 60 seconds.",
    )
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

| Error name | Card | Wraps | Raised by | When |
|------------|------|-------|-----------|------|
| `PARAM_ERROR` | `ParamError` | | `Kwargs(...)` | More than one positional argument, or one that is not a `Mapping`. |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)
