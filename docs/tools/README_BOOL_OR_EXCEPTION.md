# 🧩 `exception/tools/bool_or_exception`

**A validation shortcut that either answers `False` or raises, chosen by one flag.**

A validator can fail in two ways, and different callers want different ones. Some want a quiet `False` for an
inline `if` or a form check, others want the error to stop the program with a full report. Supporting both
usually puts an `if return_bool: ... raise ...` block into every validation function. `bool_or_exception` is
that block in one line: it returns `False` when `return_bool` is true and raises a `SimpleException` built from
the fields you give it otherwise.

```python
from simplibs.exception.tools import bool_or_exception

def is_adult(age, *, return_bool=False):
    return age >= 18 or bool_or_exception(return_bool, label="age", expected="18 or more", value=age)

is_adult(20)                      # -> True
is_adult(10, return_bool=True)    # -> False
is_adult(10)                      # -> raises: a card that names the age and what was expected
```

## A note on `get_location`

The helper's own frame is part of the exception machinery and is always hidden from the location lookup, so
`get_location` is passed to `SimpleException` **untouched** and means exactly what it means for a direct
`raise SimpleException(...)`: `None`, `True` or `1` point to the function that called the helper, `2` to its
caller, and `False` or `0` mute the location. (Earlier versions added `+1` to explicit integers, which landed one
frame too far and, because `bool` is an `int`, silently turned a muted location back on.)

---

## 🧭 Table of Contents

* [`bool_or_exception`](#bool_or_exception)
* [Why it is built this way](#why-it-is-built-this-way)
* [Under the hood](#under-the-hood)
* [Practical usage](#practical-usage)
* [Errors of this function](#errors-of-this-function)

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)

---

### `bool_or_exception`

Returns `False` when a boolean answer is requested and raises a structured exception otherwise: the failure
branch of a validator, in one line.

**Parameters:**
* `return_bool` (*bool*): `True` to get a quiet `False`, `False` to raise.
* Every other parameter is keyword-only and has the meaning it has in
  [`SimpleException`](../README_EXCEPTION.md): `message`, `value`, `label`, `expected`, `problem`, `context`,
  `how_to_fix`, `error_name`, `exception`, `get_location`, `skip_locations` and `oneline`.

**Returns:**
* `Literal[False]`: `False`, when `return_bool` is true.

**Raises:**
* `SimpleException`, built from the given fields, when `return_bool` is false.

**Example usage:**
```python
from simplibs.exception.tools import bool_or_exception

bool_or_exception(True)                    # -> False
bool_or_exception(False, label="age")      # -> raises: a SimpleException that names the label
```

[▲ Back to top](#-table-of-contents)

---

### Why it is built this way

* **No boilerplate.** Nested `if/else` blocks that raise in one branch and return in the other become one
  self-documenting call.
* **No circular import.** `SimpleException` is imported lazily, inside the failure branch, so the helper never
  triggers a package-initialization loop.
* **The location is the caller's.** See the note on `get_location` above: the helper hides its own frame and the
  setting means what it always means.
* **A strict contract.** Keyword-only parameters (`*`) force explicit data passing, which prevents misaligned
  arguments and gives editors a complete signature to complete.

[▲ Back to top](#-table-of-contents)

---

### Under the hood

```python
def bool_or_exception(
    return_bool: bool,
    *,
    message: str | None = None,
    value: Any = UNSET,
    label: str | None = None,
    expected: str | None = None,
    problem: str | tuple[str, ...] | list[str] | None = None,
    context: str | tuple[str, ...] | list[str] | None = None,
    how_to_fix: str | tuple[str, ...] | list[str] | None = None,
    error_name: str | None = None,
    exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None = None,
    get_location: bool | int | None = None,
    skip_locations: tuple[str, ...] | str | None = None,
    oneline: bool = False,
) -> Literal[False]:
    # 1. Short-circuit and return False if a boolean fallback is explicitly requested
    if return_bool:
        return False

    # 2. Lazy-load SimpleException inside the execution block to dismantle package circular dependencies
    from ..core.SimpleException import SimpleException

    # 3. Fire the structured exception down the execution stream. This helper's own frame is part of the
    # exception machinery and therefore always hidden from the location lookup, so `get_location` is passed
    # through untouched and means exactly what it means for a direct `raise SimpleException(...)`.
    raise SimpleException(
        message=message,
        value=value,
        label=label,
        expected=expected,
        problem=problem,
        context=context,
        how_to_fix=how_to_fix,
        error_name=error_name,
        exception=exception,
        get_location=get_location,
        skip_locations=skip_locations,
        oneline=oneline,
    )
```

> 💡 The check itself stays yours: `bool_or_exception` only decides what a **failed** check does.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Without `bool_or_exception`**, every validator repeats the branch:

```python
from simplibs.exception import SimpleException

def validate_age(age, *, return_bool=False):
    if age < 0:
        if return_bool:
            return False
        raise SimpleException(value=age, label="user_age", expected="a positive integer (>= 0)",
                              problem="age cannot be negative")
    return True

validate_age(25)                          # -> True
validate_age(-1, return_bool=True)        # -> False
validate_age(-1)                          # -> raises: a card for user_age
```

**With `bool_or_exception`**, it is one line:

```python
from simplibs.exception.tools import bool_or_exception

def validate_age(age, *, return_bool=False):
    if age < 0:
        return bool_or_exception(return_bool, value=age, label="user_age", expected="a positive integer (>= 0)",
                                 problem="age cannot be negative")
    return True

validate_age(25)                          # -> True
validate_age(-1, return_bool=True)        # -> False
validate_age(-1)                          # -> raises: a card for user_age
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this function

| Error name | Card | Wraps | When |
|------------|------|-------|------|
| `ERROR` | `SimpleException` | whatever you give as `exception=` | `return_bool` is false |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)
