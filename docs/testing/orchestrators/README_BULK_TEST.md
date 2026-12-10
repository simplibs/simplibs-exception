# 🌋 `exception/testing/bulk_test` — `exceptions_bulk_test`

**Test a subsystem with one matrix.**

The highest layer of the toolkit: one test that audits classes, functions and complex scenarios of a
whole subsystem.

---

## 🧭 Table of Contents

* [`exceptions_bulk_test`](#exceptions_bulk_test)
* [The three formats of an item](#the-three-formats-of-an-item)
* [Why one matrix](#why-one-matrix)
* [Console output](#console-output)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `exceptions_bulk_test`

Runs a whole subsystem as **one** test: a list of classes, functions and scenarios, each sent to the
auditor that suits its shape.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `items` (*list[Any]*): The targets. Each item is one of the three formats below.
* `exact_match` (*bool*, keyword-only, default `False`): Compare text with `==` instead of
  "contains".
* `startswith` (*bool*, keyword-only, default `False`): Compare text with "starts with" instead of
  "contains".
* `verbose` (*bool*, keyword-only, default `True`): Every audit in its own named subtest. `False`
  runs every check directly and stops at the first failure.
* `deep_check` (*bool*, keyword-only, default `False`): With `True`, a naked class goes through the
  constructor and serializer checks too, and `FuncCase` checks all its fields. A tuple item always
  runs with `deep_check=False`.

**Returns:**
* `None`: it is an assertion gate.

**Raises:**
* `AssertionError`: An audit fails, or an item has none of the supported shapes.

**Example usage:**
```python
from simplibs.exception import ParamError, SimpleError
from simplibs.exception.testing import FuncCase, Kwargs, exceptions_bulk_test


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def connect(host, *, timeout=5):
    if timeout <= 0:
        raise ParamError(label="timeout", value=timeout, expected="a positive number")
    return host


AGE_CASE = FuncCase(
    func=parse_age,
    valid_params=("42",),
    invalid_params=("4x",),
    exception_type=ParamError,
    label="age",
    expected="digits only",
    value="4x",
)

ITEMS = [
    QuotaError,                                           # 1. a naked class
    (ParamError, parse_age, "4x"),                        # 2. a function, positional arguments
    (ParamError, connect, Kwargs(host="db", timeout=0)),  # 2. a function, keyword arguments
    AGE_CASE,                                             # 3. a FuncCase
]


def test_age_subsystem(subtests):
    exceptions_bulk_test(subtests, ITEMS, verbose=False)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def exceptions_bulk_test(
    subtests: Any,
    items: list[Any],
    *,
    exact_match: bool = False,
    startswith: bool = False,
    verbose: bool = True,
    deep_check: bool = False,
) -> None:
    for item in items:

        # 1. Process explicit composite testing contexts encapsulated as FuncCase objects
        if isinstance(item, FuncCase):
            intro = f"test_{_name_of(item.func)}::"

            item.run_test(
                subtests,
                exact_match=exact_match,
                startswith=startswith,
                verbose=verbose,
                intro=intro,
                deep_check=deep_check,
            )

        # 2. Process raw naked exception classes (Structural blueprint audits)
        elif is_exception_class(item):
            exc_class = item
            intro = f"test_{exc_class.__name__}::"

            assert_exception_class(
                subtests,
                exc_class,
                exact_match=exact_match,
                startswith=startswith,
                verbose=verbose,
                intro=intro,
                deep_check=deep_check,
            )

        # 3. Process raw parametric inline sequences wrapped in basic tuples
        elif is_exception_function(item):
            exc_class = item[0]
            func = item[1]
            raw_params = item[2:]  # an empty tuple when the function is called without arguments
            intro = f"test_{_name_of(func)}::"

            assert_exception_function(
                subtests,
                func,
                invalid_params=raw_params,
                exception_type=exc_class,
                exact_match=exact_match,
                startswith=startswith,
                verbose=verbose,
                intro=intro,
                deep_check=False,
            )

        # 4. Fallback gate throwing strict alerts on invalid format tokens
        else:
            with maybe_subtest(subtests, name="unknown_item", verbose=verbose):
                raise AssertionError(f"Unsupported item signature footprint: {item!r}")
```

</details>

[▲ Back to top](#-table-of-contents)

---

### The three formats of an item

The engine reads the shape of each item and sends it to the right auditor:

1. **A naked exception class** (`QuotaError`). Goes to
   [`assert_exception_class`](README_CLASS.md#assert_exception_class): the hierarchy, the defaults
   and, with `deep_check=True`, the constructor and the interface.
2. **An inline sequence** `(ExceptionClass, callable, *parameters)`. Goes to
   [`assert_exception_function`](README_FUNCTION.md#assert_exception_function) with the field check
   switched off, so it is a compact check of a failing call.
   Without parameters, `(ExceptionClass, func)`, the function is called with no arguments. A
trailing `Kwargs` is expanded into keyword arguments, while a plain `dict` is one positional value.
A tuple item always runs with `deep_check=False`: the `deep_check` of the bulk test applies to naked
classes and to `FuncCase`. The callable needs no `__name__`, because a `partial` or an instance is
named by its type.
3. **A scenario** ([`FuncCase`](../tools/README_FUNC_CASE.md)). A declarative container that runs
   the whole function pipeline, fields included.

Anything else is reported as `Unsupported item signature footprint`.

[▲ Back to top](#-table-of-contents)

---

### Why one matrix

* **Dynamic routing.** The engine inspects the shape of every item at run time and sends it to the
  matching auditor.
* **No duplication.** The integrity of a whole subsystem is asserted by one clean list of `ITEMS`.
* **Shallow or deep.** A quick smoke pass for a fast CI run, or an exhaustive audit, with one switch
  (`deep_check`).

[▲ Back to top](#-table-of-contents)

---

### Console output

With `verbose=True` every component gets a namespace built from the name of its class or callable,
so a failure names its owner:

<details>
<summary>Console output</summary>

```text
test_age.py::test_age_subsystem SUBPASSED[test_QuotaError::test_class_inheritance::test_base_exception_inheritance]
test_age.py::test_age_subsystem SUBPASSED[test_QuotaError::test_class_inheritance::test_simple_exception_data_inheritance]
test_age.py::test_age_subsystem SUBPASSED[test_QuotaError::test_class_defaults::test_error_name]
test_age.py::test_age_subsystem SUBPASSED[test_QuotaError::test_class_defaults::test_label]
test_age.py::test_age_subsystem SUBPASSED[test_parse_age::test_callable]
test_age.py::test_age_subsystem SUBPASSED[test_parse_age::test_raises_exception]
test_age.py::test_age_subsystem SUBPASSED[test_connect::test_callable]
test_age.py::test_age_subsystem SUBPASSED[test_connect::test_raises_exception]
test_age.py::test_age_subsystem SUBPASSED[test_parse_age::test_callable]
test_age.py::test_age_subsystem SUBPASSED[test_parse_age::test_valid_input]
test_age.py::test_age_subsystem SUBPASSED[test_parse_age::test_raises_exception]
test_age.py::test_age_subsystem PASSED
```

</details>

With `verbose=False` the whole sweep is one line:

```text
test_age.py::test_age_subsystem PASSED
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

The checks raise a plain `AssertionError` with a message that names what was expected and what was
found; they do not use the `assert` statement, so they keep working under `python -O`. Importing
`simplibs.exception.testing` without pytest 9 raises a `DependencyError` that says what to install.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)
