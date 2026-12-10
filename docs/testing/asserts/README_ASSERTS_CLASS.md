# 🏛️ `exception/testing/asserts/classes` — Check the shape of an exception class

Four checks that together audit the **structure** of an exception class: its hierarchy, its
**defaults**, its **constructor** and its **public interface**. Each one tests one boundary and can
be used alone; `assert_exception_class` runs all four in order.

```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_class_defaults, assert_class_inheritance


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error(subtests):
    assert_class_inheritance(subtests, QuotaError)
    assert_class_defaults(subtests, QuotaError)
```


---

## 🧭 Table of Contents

* [`assert_class_inheritance`](#assert_class_inheritance)
* [`assert_class_defaults`](#assert_class_defaults)
* [`assert_class_constructor`](#assert_class_constructor)
* [`assert_class_interface`](#assert_class_interface)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_class_inheritance`

Validates the class hierarchy of an exception.

**What it checks:**
* It derives from `BaseException`. If it does not, the check stops at once, before any later check
  can fail in a confusing way.
* It derives from `SimpleExceptionData`, so the class carries the framework's data and layout.
* It derives from every class in `expected_parents`, when you pass some.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `exc_class` (*type[Any]*): The exception class under test.
* `expected_parents` (*type | tuple[type, ...]*, keyword-only, default `UNSET`): Extra parents that
  the class must have.
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* `type`: The class that was checked.

**Raises:**
* `AssertionError`: A required parent is missing.

**Example usage:**
```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_class_inheritance


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error(subtests):
    assert assert_class_inheritance(subtests, QuotaError, expected_parents=SimpleError) is QuotaError
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_class_inheritance(
    subtests: Any,
    exc_class: type[Any],
    *,
    expected_parents: type[Any] | tuple[type[Any], ...] | UnsetType = UNSET,
    verbose: bool = True,
    intro: str = "",
) -> type[Any]:
    subintro = "test_class_inheritance::"

    # 1. Verify that the target is a valid Python exception type
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_base_exception_inheritance",
        verbose=verbose,
    ):
        if not (isinstance(exc_class, type) and issubclass(exc_class, BaseException)):
            raise AssertionError(
                f"Expected an exception class derived from BaseException, got {exc_class!r}."
            )

    # 2. Verify that the target incorporates the core framework data layout layer
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_simple_exception_data_inheritance",
        verbose=verbose,
    ):
        if not (isinstance(exc_class, type) and issubclass(exc_class, SimpleExceptionData)):
            raise AssertionError(
                f"Expected {getattr(exc_class, '__name__', exc_class)!r} to derive from SimpleExceptionData."
            )

    # 3. Verify customized polymorphic architectural constraints if provided
    if expected_parents is not UNSET:
        with maybe_subtest(
            subtests,
            name=f"{intro}{subintro}test_custom_polymorphic_parents",
            verbose=verbose,
        ):
            # noinspection PyTypeChecker
            if not (isinstance(exc_class, type) and issubclass(exc_class, expected_parents)):
                raise AssertionError(
                    f"Expected {getattr(exc_class, '__name__', exc_class)!r} to derive from {expected_parents!r}."
                )

    return exc_class
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `assert_class_defaults`

Validates that the defaults written on the class are the values of an instance built without
arguments.

**What it checks:**
* An instance created with no arguments has the values that the class body declares (`error_name`,
  `label`, ...).
* The constructor does not change or wipe the declared defaults.
* Only attributes declared directly in the class body are tested (`exc_class.__dict__`); inherited
  defaults are not.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `exc_class` (*type[Any]*): The exception class under test.
* `exact_match` (*bool*, keyword-only, default `False`): Compare text with `==` instead of
  "contains".
* `startswith` (*bool*, keyword-only, default `False`): Compare text with "starts with" instead of
  "contains".
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* The instance that was created without arguments, so you can go on asserting on it.

**Raises:**
* `AssertionError`: A declared default is not found on the instance.

**Example usage:**
```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_class_defaults


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error(subtests):
    exc = assert_class_defaults(subtests, QuotaError)
    assert exc.label == "quota"
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_class_defaults(
    subtests: Any,
    exc_class: type[Any],
    *,
    exact_match: bool = False,
    startswith: bool = False,
    verbose: bool = True,
    intro: str = "",
) -> Any:
    subintro = "test_class_defaults::"

    class_dict = exc_class.__dict__

    # Instantiate via raw parameterless initialization to capture the vanilla state
    exc = exc_class()

    return assert_exception_fields(
        subtests,
        exc,
        error_name=class_dict.get("error_name", UNSET),
        label=class_dict.get("label", UNSET),
        message=class_dict.get("message", UNSET),
        expected=class_dict.get("expected", UNSET),
        value=class_dict.get("value", UNSET),
        problem=class_dict.get("problem", UNSET),
        context=class_dict.get("context", UNSET),
        how_to_fix=class_dict.get("how_to_fix", UNSET),
        exception=class_dict.get("exception", UNSET),
        get_location=class_dict.get("get_location", UNSET),
        skip_locations=class_dict.get("skip_locations", UNSET),
        oneline=class_dict.get("oneline", UNSET),
        exact_match=exact_match,
        startswith=startswith,
        verbose=verbose,
        intro=intro + subintro,
    )
```

</details>

💡 The comparison is lenient by default (`exact_match=False`: the class default only has to be
contained in the instance value). A class-level `exception` given as a tuple of classes is compared
as a tuple, so write it without redundant entries (`(Exception, ValueError)` is stored as
`ValueError` and would not match).

[▲ Back to top](#-table-of-contents)

---

### `assert_class_constructor`

Validates that the constructor accepts and stores every field of the framework.

**What it checks:**
* It builds an instance with a full, unique reference set: `message`, `value`, `label`, `expected`,
  `problem`, `context`, `how_to_fix`, `error_name`, `exception`, `get_location`, `skip_locations`
  and `oneline`.
* The instance holds exactly what was passed. An argument that is changed, lost or not bound is
  reported.
* The error name and the message appear in `str(exc)`.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `exc_class` (*type[Any]*): The exception class under test.
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* The instance that was built from the reference set.

**Raises:**
* `AssertionError`: A field does not hold what was passed, or `str(exc)` lacks the name or the
  message.

**Example usage:**
```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_class_constructor


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error(subtests):
    assert_class_constructor(subtests, QuotaError)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_class_constructor(
    subtests: Any,
    exc_class: type[Any],
    *,
    verbose: bool = True,
    intro: str = "",
) -> Any:
    subintro = "test_class_constructor::"

    # Single Source of Truth: Define reference parameter matrix
    _message = "<message>"
    _value = "<value>"
    _label = "<label>"
    _expected = "<expected>"
    _problem = "<problem>"
    _context = "<context>"
    _how_to_fix = "<how_to_fix>"
    _error_name = "<ERROR_NAME>"
    _exception = ValueError("test exception")
    _get_location = False
    _skip_locations = ("<skip_locations>",)
    _oneline = True

    # Pass the matrix directly into the class constructor gate (create a dummy test stub)
    dummy_exc = exc_class(
        message=_message,
        value=_value,
        label=_label,
        expected=_expected,
        problem=_problem,
        context=_context,
        how_to_fix=_how_to_fix,
        error_name=_error_name,
        exception=_exception,
        get_location=_get_location,
        skip_locations=_skip_locations,
        oneline=_oneline,
    )

    # 1. Validate that the instance layout perfectly mirrors the original reference data
    assert_exception_fields(
        subtests,
        dummy_exc,
        message=_message,
        value=_value,
        label=_label,
        expected=_expected,
        problem=_problem,
        context=_context,
        how_to_fix=_how_to_fix,
        error_name=_error_name,
        exception=_exception,
        get_location=_get_location,
        skip_locations=_skip_locations,
        oneline=_oneline,
        exact_match=True,
        verbose=verbose,
        intro=intro + subintro,
    )

    # 2. String Smoke Check: Verify core diagnostic identities leak into str() representation.
    # We use resilient substring checks ('in') to avoid breaking when layout presentation or styles change.
    exc_str = str(dummy_exc)

    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_str_contains_error_name",
        verbose=verbose,
    ):
        if not (_error_name in exc_str):
            raise AssertionError(
                f"Constructor failed to propagate error_name into str().\n"
                f"Expected substring: {_error_name!r}\n"
                f"Actual string output: {exc_str!r}"
            )

    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_str_contains_message",
        verbose=verbose,
    ):
        if not (_message in exc_str):
            raise AssertionError(
                f"Constructor failed to propagate message into str().\n"
                f"Expected substring: {_message!r}\n"
                f"Actual string output: {exc_str!r}"
            )

    return dummy_exc
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `assert_class_interface`

Validates the public interface of the exception: the text and the serializers.

**What it checks:**
* `__str__()` and `__repr__()` exist and give a `str`.
* `to_dict()` and `to_debug_dict()` give a `dict`, and `to_json()` gives a `str`.
* The exception is therefore safe for loggers, `print` and anything that stores it.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `exc_class` (*type[Any]*): The exception class under test.
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* The instance that was used for the check.

**Raises:**
* `AssertionError`: A serializer gives the wrong type.

**Example usage:**
```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_class_interface


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error(subtests):
    assert_class_interface(subtests, QuotaError)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_class_interface(
    subtests: Any,
    exc_class: type[Any],
    *,
    verbose: bool = True,
    intro: str = "",
) -> Any:
    subintro = "test_class_interface::"

    # Instantiate via raw parameterless initialization to test interface defaults
    exc = exc_class()

    # 1. Verify standard string representation
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_str",
        verbose=verbose,
    ):
        # `str()` itself refuses a result that is not a str (TypeError), so this step proves that the call works.
        str(exc)

    # 2. Verify developer-focused string representation
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_repr",
        verbose=verbose,
    ):
        # Same for `repr()`: a non-str result would already raise TypeError here.
        repr(exc)

    # 3. Verify core telemetry dictionary export
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_to_dict",
        verbose=verbose,
    ):
        if not isinstance(exc.to_dict(), dict):
            raise AssertionError(f"to_dict() of {exc_class.__name__} did not return a dict.")

    # 4. Verify enriched debug dictionary export
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_to_debug_dict",
        verbose=verbose,
    ):
        if not isinstance(exc.to_debug_dict(), dict):
            raise AssertionError(f"to_debug_dict() of {exc_class.__name__} did not return a dict.")

    # 5. Verify string-serialized JSON export payload
    with maybe_subtest(
        subtests,
        name=f"{intro}{subintro}test_to_json",
        verbose=verbose,
    ):
        if not isinstance(exc.to_json(), str):
            raise AssertionError(f"to_json() of {exc_class.__name__} did not return a str.")

    return exc
```

</details>

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

The checks raise a plain `AssertionError` with a message that names the class (or the function),
what was expected and what was
found; they do not use the `assert` statement, so they keep working under `python -O`. A cause
outside the check, such as
a wrong type of argument, surfaces unchanged.


[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)
