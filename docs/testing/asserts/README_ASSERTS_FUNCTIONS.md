# 🏛️ `exception/testing/asserts/functions` — Check a function that raises

Three checks for a **function** that takes a variety of arguments, raises a chosen exception for bad
ones and accepts good ones without side effects. `assert_exception_function` and
`exceptions_bulk_test` are built from them, and you can use them in a test pipeline of your own.

```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_function_callable, assert_function_raises, assert_function_valid_input


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_parse_age(subtests):
    assert_function_callable(subtests, parse_age)
    assert_function_valid_input(subtests, parse_age, valid_params=("42",))
    assert_function_raises(subtests, parse_age, invalid_params=("4x",), exception_type=ParamError)
```


---

## 🧭 Table of Contents

* [`assert_function_callable`](#assert_function_callable)
* [`assert_function_raises`](#assert_function_raises)
* [`assert_function_valid_input`](#assert_function_valid_input)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_function_callable`

Validates that the object you are about to test can be called.

**What it checks:**
* The object is a function, a method or anything else Python can call.
* A clear message appears first, instead of a bare `TypeError: '...' object is not callable` in the
  middle of a later check.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `func` (*Callable*): The object under test.
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* `Callable`: The object that was checked.

**Raises:**
* `AssertionError`: The object is not callable.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_function_callable


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_parse_age(subtests):
    assert_function_callable(subtests, parse_age)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_function_callable(
    subtests: Any,
    func: Callable[..., Any],
    *,
    verbose: bool = True,
    intro: str = "",
) -> Callable[..., Any]:
    with maybe_subtest(
        subtests,
        name=f"{intro}test_callable",
        verbose=verbose,
    ):
        if not callable(func):
            raise AssertionError(f"Expected a callable, got {type(func).__name__}: {func!r}.")

    return func
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `assert_function_raises`

Validates a failing call: the function has to raise, and it has to raise the expected class.

**What it checks:**
* A call with `invalid_params` raises an exception, caught with `pytest.raises`.
* The exception is of `exception_type`, when you give one.
* A call that raises nothing is reported at once with a `[Framework Guard]` message that names the
  arguments (with `verbose=True` the failed subtest is recorded first).
* The caught exception is returned, so you can go on checking its fields.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `func` (*Callable*): The function under test.
* `invalid_params` (*tuple | Kwargs*, keyword-only): The arguments that make the call fail. A tuple
  is passed as positional arguments, a `Kwargs` as keyword arguments, a plain `dict` as one
  positional value; a scalar is one argument.
* `exception_type` (*type | tuple[type, ...]*, keyword-only, default `UNSET`): The expected class
  (or classes).
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* `BaseException`: The exception that was caught.

**Raises:**
* `AssertionError`: Nothing was raised, or the exception is not of the expected class.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_function_raises


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_parse_age(subtests):
    exc = assert_function_raises(subtests, parse_age, invalid_params=("4x",), exception_type=ParamError)
    assert exc.label == "age"
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_function_raises(
    subtests: Any,
    func: Callable[..., Any],
    *,
    invalid_params: tuple[Any, ...] | Kwargs,
    exception_type: (
        type[BaseException]
        | tuple[type[BaseException], ...]
        | UnsetType
    ) = UNSET,
    verbose: bool = True,
    intro: str = "",
) -> BaseException:
    # Extract standard execution components (*args, **kwargs) from the input wrapper
    args, kwargs = process_params(invalid_params)

    # 1. Verify that the function boundary execution successfully forces an exception drop
    caught: BaseException | None = None
    with maybe_subtest(
        subtests,
        name=f"{intro}test_raises_exception",
        verbose=verbose,
    ):
        with pytest.raises(BaseException) as exc_info:
            func(*args, **kwargs)
        caught = exc_info.value

    # Framework Guard: in verbose mode a failed subtest does not stop the test, but without an
    # exception there is nothing to inspect or to return. Stop here with a clear message
    # instead of a confusing error from `exc_info.value` on an empty context.
    if caught is None:
        pytest.fail(
            f"\n[Framework Guard] Target function did not raise any exception!\n"
            f"Called with args={args!r}, kwargs={kwargs!r}.\n\n"
            f"💡 Tip: If the call was meant to fail, check that the invalid payload really is invalid "
            f"and that it is wrapped as invalid_params=(value,) or a Kwargs instance."
        )
    exc = caught

    # 2. Verify that the triggered exception matches the specific expected type mapping
    if exception_type is not UNSET:
        # Framework Guard: If the raised error type is fundamentally unexpected (e.g., a native TypeError
        # caused by bad signature mapping), we must issue a hard-fail immediately. Continuing into
        # downstream telemetry checks would trigger misleading AttributeError chains on the native error object.
        if not isinstance(exc, exception_type):
            expected_names = (
                exception_type.__name__
                if isinstance(exception_type, type)
                else ", ".join(t.__name__ for t in exception_type)
            )
            pytest.fail(
                f"\n[Framework Guard] Target function raised an unexpected exception type!\n"
                f"Expected: {expected_names}\n"
                f"Actual:   {type(exc).__name__} ({exc})\n\n"
                f"💡 Tip: If you received an unexpected TypeError or failure, verify your signatures. "
                f"Remember that all operational payloads must be strictly wrapped inside a tuple: "
                f"invalid_params=(value,) or Kwargs instance."
            )

    return exc
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `assert_function_valid_input`

Validates the happy path: a correct input is accepted and the call finishes without an exception.

**What it checks:**
* The function runs to the end for `valid_params`.
* A good input is really accepted, so that the function is not "broken for everything", which would
  make every later negative test meaningless.
* The arguments are prepared exactly as in `assert_function_raises` (the same `process_params`), so
  both calls are comparable.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `func` (*Callable*): The function under test.
* `valid_params` (*tuple | Kwargs*, keyword-only): The arguments of a call that must succeed.
* `verbose` (*bool*, keyword-only, default `True`): Run every check in its own subtest. `False` runs
  them directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.

**Returns:**
* `None`.

**Raises:**
* `AssertionError`: The call raised an exception.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_function_valid_input


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_parse_age(subtests):
    assert_function_valid_input(subtests, parse_age, valid_params=("42",))
```

With keyword arguments, wrap them in `Kwargs` (see [README_KWARGS](../tools/README_KWARGS.md)):

```python
from simplibs.exception import ParamError
from simplibs.exception.testing import Kwargs, assert_function_valid_input


def connect(host, *, timeout=5):
    if timeout <= 0:
        raise ParamError(label="timeout", value=timeout, expected="a positive number")
    return host


def test_connect(subtests):
    assert_function_valid_input(subtests, connect, valid_params=Kwargs(host="db", timeout=5))
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_function_valid_input(
    subtests: Any,
    func: Callable[..., Any],
    *,
    valid_params: tuple[Any, ...] | Kwargs,
    verbose: bool = True,
    intro: str = "",
) -> None:
    # Normalize input variation data into strict execution components (*args, **kwargs)
    args, kwargs = process_params(valid_params)

    # Verify that the execution pipeline completes natively without any side-effect drops
    with maybe_subtest(
        subtests,
        name=f"{intro}test_valid_input",
        verbose=verbose,
    ):
        func(*args, **kwargs)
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
