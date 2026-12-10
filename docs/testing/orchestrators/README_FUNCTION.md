# 🧩 `exception/testing` — `assert_exception_function`

**Audit a function that raises, in one call.**

`assert_exception_function` is the main orchestrator for functions. It unifies the checks of the
valid and of the invalid input into one fixed pipeline (the *Facade* pattern).

The comparison is opt-in: by default a text field only has to contain what you expect, and
`exact_match` or `startswith` make it stricter. The exception that was caught is returned, so you
can keep asserting on it (a *fluid* API).

---

## 🧭 Table of Contents

* [`assert_exception_function`](#assert_exception_function)
* [How the pipeline runs](#how-the-pipeline-runs)
* [Practical usage](#practical-usage)
* [Console output](#console-output)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_exception_function`

Audits a function that raises: it is callable, it accepts a good input, it raises the expected class
for a bad input, and the exception it raises has the expected fields. Four checks in one fixed
pipeline.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `func` (*Callable*): The function under test.
* `exception_type` (*type[BaseException]*, keyword-only): The class the function must raise.
* `invalid_params` (*tuple | Kwargs*, keyword-only): The arguments that make the call fail. A tuple
  is positional, a `Kwargs` is keyword, a plain `dict` is one positional value.
* `valid_params` (*tuple | Kwargs*, keyword-only, default `UNSET`): The arguments of a call that
  must succeed. Given, the happy path is audited first.
* `error_name`, `label`, `message`, `expected`, `value`, `problem`, `context`, `how_to_fix`,
  `exception`, `get_location`, `skip_locations`, `oneline` (keyword-only, default `UNSET`): The
  expected value of that field of the caught exception; see
  [`assert_exception_fields`](../asserts/README_ASSERTS_FIELDS.md#assert_exception_fields). `UNSET`
  means "do not check".
* `exact_match` (*bool*, keyword-only, default `False`): Compare text with `==` instead of
  "contains".
* `startswith` (*bool*, keyword-only, default `False`): Compare text with "starts with" instead of
  "contains".
* `verbose` (*bool*, keyword-only, default `True`): The master switch of the subtests. `False` runs
  every check directly and stops at the first failure.
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.
* `deep_check` (*bool*, keyword-only, default `True`): With `False` only the callable, the happy
  path and the class of the exception are checked; the fields are skipped.

**Returns:**
* `BaseException`: The exception that was caught, for your own assertions.

**Raises:**
* `AssertionError`: A check fails. A call that raises nothing is reported by a `[Framework Guard]`
  message.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only")
    return int(text)


def test_deep_check_off(subtests):
    exc = assert_exception_function(subtests, parse_age, invalid_params=("4x",), exception_type=ParamError, deep_check=False)
    assert exc.label == "age"
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_exception_function(
    # Required parameters:
    subtests: Any,
    func: Callable[..., Any],
    *,
    exception_type: type[BaseException],
    invalid_params: tuple[Any, ...] | Kwargs,
    # Optional parameters:
    valid_params: tuple[Any, ...] | Kwargs | UnsetType = UNSET,
    error_name: str | UnsetType = UNSET,
    label: str | None | UnsetType = UNSET,
    message: str | None | UnsetType = UNSET,
    expected: str | None | UnsetType = UNSET,
    value: Any = UNSET,
    problem: str | tuple[str, ...] | None | UnsetType = UNSET,
    context: str | tuple[str, ...] | None | UnsetType = UNSET,
    how_to_fix: str | tuple[str, ...] | None | UnsetType = UNSET,
    exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None | UnsetType = UNSET,
    get_location: bool | int | UnsetType = UNSET,
    skip_locations: tuple[str, ...] | UnsetType = UNSET,
    oneline: bool | UnsetType = UNSET,
    # Setting parameters:
    exact_match: bool = False,
    startswith: bool = False,
    verbose: bool = True,
    intro: str = "",
    deep_check: bool = True,
) -> BaseException:
    # 1. Verify that the target under audit is an executable object
    assert_function_callable(
        subtests,
        func,
        verbose=verbose,
        intro=intro
    )

    # 2. Sanity check: Execute positive pipeline if valid_params is provided
    if valid_params is not UNSET:
        # noinspection PyTypeChecker
        assert_function_valid_input(
            subtests,
            func,
            valid_params=valid_params,
            verbose=verbose,
            intro=intro
        )

    # 3. Intercept execution failure and capture the triggered framework exception
    exc = assert_function_raises(
        subtests,
        func,
        invalid_params=invalid_params,
        exception_type=exception_type,
        verbose=verbose,
        intro=intro
    )

    # 4. Perform localized granular telemetry deep checking if enabled
    if deep_check:
        assert_exception_fields(
            subtests,
            exc,
            error_name=error_name,
            label=label,
            message=message,
            expected=expected,
            value=value,
            problem=problem,
            context=context,
            how_to_fix=how_to_fix,
            exception=exception,
            get_location=get_location,
            skip_locations=skip_locations,
            oneline=oneline,
            exact_match=exact_match,
            startswith=startswith,
            verbose=verbose,
            intro=intro
        )

    return exc
```

</details>

💡 Text fields are compared leniently by default (contains). Use `exact_match=True` or
`startswith=True` when you need more.

[▲ Back to top](#-table-of-contents)

---

### How the pipeline runs

1. **Callable gate**
   ([`assert_function_callable`](../asserts/README_ASSERTS_FUNCTIONS.md#assert_function_callable)).
   The object can be called. If it cannot, the pipeline stops at once, so the later steps do not
   fail with an unreadable Python error.
2. **Happy path**
   ([`assert_function_valid_input`](../asserts/README_ASSERTS_FUNCTIONS.md#assert_function_valid_input)).
   *Only when `valid_params` is given.* A clean call runs to the end, which shows that the function
   is not broken for everything.
3. **Negative boundary**
   ([`assert_function_raises`](../asserts/README_ASSERTS_FUNCTIONS.md#assert_function_raises)). The
   function is called with `invalid_params` inside a `pytest.raises` block. A call that raises
   nothing, or that raises a different class (a raw `TypeError` from a wrong signature, say), is
   stopped by the **Framework Guard** with an explicit message.
4. **Fields**
   ([`assert_exception_fields`](../asserts/README_ASSERTS_FIELDS.md#assert_exception_fields)). *Only
   with `deep_check=True`.* Every field you passed is compared with the caught exception, by default
   with "contains", so a small change of wording does not break the test.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Case 1: one negative scenario.** One test states the whole contract of a function: what it raises
and what the exception says.

```python
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_parse_age_rejects_letters(subtests):
    assert_exception_function(
        subtests,
        parse_age,
        invalid_params=("4x",),
        exception_type=ParamError,
        label="age",
        value="4x",
        expected="digits only",
        problem="the text has other characters",
        verbose=True,
    )
```

**Case 2: a sweep with the happy path.** Parametrize the bad inputs and keep passing `valid_params`,
so a valid call can never break unnoticed.

```python
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


@pytest.mark.parametrize("invalid_value", ["4x", "abc", "-1", "1.5"])
def test_parse_age_sweep(subtests, invalid_value):
    assert_exception_function(
        subtests,
        parse_age,
        invalid_params=(invalid_value,),
        valid_params=("42",),                 # the happy path is audited first
        exception_type=ParamError,
        label="age",
        value=invalid_value,
    )
```

**Case 3: sweeps of the valid and the invalid input apart.** When a function guards two things (here
the container and its items), test the good inputs with
`assert_function_valid_input` and each kind of bad input with `assert_exception_function`.

```python
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function, assert_function_valid_input


def validate_blacklist(value):
    if not isinstance(value, tuple):
        raise ParamError(label="blacklist", value=value, expected="a tuple of strings", problem="value is not a tuple")
    bad = [item for item in value if not isinstance(item, str)]
    if bad:
        raise ParamError(label="blacklist", value=bad, expected="only strings", problem="the tuple has items that are not strings")


@pytest.mark.parametrize("valid_input", [(), ("a.py", "b.py"), ("single.py",)])
def test_valid_blacklists(subtests, valid_input):
    assert_function_valid_input(subtests, validate_blacklist, valid_params=(valid_input,), verbose=False)


@pytest.mark.parametrize("bad_container", [["a.py"], "a.py", 123, {"a.py"}])
def test_bad_container(subtests, bad_container):
    assert_exception_function(
        subtests,
        validate_blacklist,
        invalid_params=(bad_container,),
        valid_params=((),),
        exception_type=ParamError,
        value=bad_container,
        expected="a tuple of strings",
        problem="value is not a tuple",
    )
```

[▲ Back to top](#-table-of-contents)

---

### Console output

The console output of Case 1. With `verbose=True` every check is a subtest:

```text
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_callable]
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_raises_exception]
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_label]
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_expected]
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_value]
test_age.py::test_parse_age_rejects_letters SUBPASSED[test_problem]
test_age.py::test_parse_age_rejects_letters PASSED
```

With `verbose=False` the same audit is one line:

```text
test_age.py::test_parse_age_rejects_letters PASSED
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
