# 🧪 `exception/testing` — `assert_exception_origin`

**One test that keeps the promise of your marker class.**

A library can mix its own marker into every error, so that one `except` catches everything it
raises. This check reads the sources and finds every place where the marker was forgotten.

---

## 🧭 Table of Contents

* [`assert_exception_origin`](#assert_exception_origin)
* [What is checked](#what-is-checked)
* [Limits](#limits)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_exception_origin`

**The convention it checks:**

```python
# mylib/exceptions/SimplibsMylibError.py
class SimplibsMylibError(Exception):
    """Marks every exception raised by mylib."""

# any module of mylib
raise ParamError(
    error_name="INVALID_SIZE_ERROR",
    exception=(SimplibsMylibError, ValueError),
)
```

**The whole test:**

```python
from simplibs.exception.testing import assert_exception_origin


def test_every_card_names_the_library_as_its_origin():
    assert_exception_origin("mylib")
```

**Parameters:**
* `package` (*str*): The full name of the package, e.g. `"simplibs.rules"`.
* `marker` (*str | None*, keyword-only): The name of the marker class. By default `"Simplibs"` + the
  CamelCase form of the last part of `package` + `"Error"`.
* `prefix` (*str | None*, keyword-only): A required start of every `error_name`, e.g. `"RULES_"`.
  Not checked by default: a name should say what went wrong, and only you know whether a prefix helps.
* `exceptions_folder` (*str*, keyword-only): The folder that holds `<marker>.py`, `"exceptions"` by default.
* `decorators` (*Sequence[str]*, keyword-only): Decorators whose every use must pass `exception=` with
  the marker, `("validate_call", "validate_dataclass")` by default. `()` turns the check off.
* `exclude` (*Sequence[str]*, keyword-only): Files left out of **all** checks, relative to the package.

[▲ Back to top](#-table-of-contents)

---

### What is checked

* `exceptions/<marker>.py` defines an empty class inheriting only from `Exception`.
* Every error card has `exception=` with the marker, alone or first in a tuple.
* Every file with a card imports the marker.
* Every written `error_name` is a string literal in `UPPER_SNAKE` ending with `_ERROR`.
* Every listed decorator passes the marker.
* Every entry of `exclude` names an existing file, and there is at least one thing to check.

All problems are reported at once, each with its file and line:

```text
simplibs.demo: 2 problem(s) with the origin of errors:
  tools/load.py:12 has no exception= (expected (SimplibsDemoError, <builtin>))
  tools/save.py:8 error_name must end with '_ERROR': 'SAVE_FAILED'
```

[▲ Back to top](#-table-of-contents)

---

### Limits

The check is static. A card is a call of an error class of `simplibs-exception`, or of another
`...Error` / `...Exception` class (not a builtin) given at least one card field. It does not see an
import alias (`ParamError as PE`), a class whose name ends otherwise, or a card built by a helper
that returns it. Whatever is written dynamically (`**kwargs`, a variable as `error_name`) is
reported as not checkable. A marker set as a default on your own card class is not followed:
pass `exception=` at the call, or leave the file out with `exclude`.

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

A failed check raises a plain `AssertionError`. An argument that cannot be used (no such package, a
single string as `exclude` or `decorators`) raises a `ParamError`.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
