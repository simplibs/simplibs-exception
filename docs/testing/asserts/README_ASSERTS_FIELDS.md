# 🔬 `exception/testing/asserts/fields` — Check the fields of an exception

`assert_exception_fields` is the building block under the whole toolkit: the granular check of the
fields of one exception. Every higher layer (`assert_exception_class`, `assert_exception_function`,
`exceptions_bulk_test`) is built on it.

### A note on selecting fields

Every exception carries the same set of fields (`error_name`, `label`, `message`, `expected`,
`value`, `problem`, `context`, `how_to_fix`,
`exception`, `get_location`, `skip_locations`, `oneline`), and `assert_exception_fields` checks
**any subset** of them. That is
needed because some tests isolate one field, some audit the whole object, some only compare a
changed value with the default,
and some look only at behaviour that appears at run time.

### A note on the three ways to compare text

Text fields (`message`, `problem`, `context`, ...) are often dynamic, of several lines, produced by
a layout or full of detail, so a test
that demands equality breaks on a small change of wording. The check has three levels:

* **Default:** the expected text only has to be *contained* in the real one.
* **`startswith=True`:** the real text has to *begin* with it.
* **`exact_match=True`:** the two have to be *equal*.

> ℹ️ **Empty expectations.** `None`, `""` and an empty tuple all become an empty text, which every
text contains and starts with.
> In the default and the `startswith` mode they therefore always pass. To assert that a field *is
empty*, use `exact_match=True`
> (the last test above). To skip a field, leave it `UNSET`, which is the default.

### A note on subtests

With `verbose=True` every field is checked inside its own native pytest subtest, so the failures of
different fields are
reported separately. With `verbose=False` the checks run without that overhead and stop at the first
failure, which suits a CI run.

### A note on what is compared

Before the comparison the expected value and the real one are normalized, so that `None`, the
`UNSET` sentinel, a tuple of lines and
a plain string compare in the same way and a text is never compared with a type that cannot be
searched. Every failure reports the
name of the field, the expected and the actual value, because a bare `assert` in an installed
package would fail with an empty
message.

---

## 🧭 Table of Contents

* [`assert_exception_fields`](#assert_exception_fields)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_exception_fields`

Validates any subset of the fields of an exception, one field per subtest. It is the lowest layer of
the testing toolkit: `assert_exception_class`, `assert_exception_function` and
`exceptions_bulk_test` all end here.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `subtests` | *Any* | The `subtests` fixture of pytest 9. |
| `exc` | *Any* | The exception (or any object with the same attributes) to check. |
| `error_name`, `label`, `message`, `expected` | *str \| None* | The expected text. |
| `value` | *Any* | The expected value. |
| `problem`, `context`, `how_to_fix` | *str \| tuple[str, ...] \| None* | The expected text; a tuple is one text of several lines. |
| `exception` | *Exception \| type \| tuple \| None* | The expected standard exception. |
| `get_location` | *bool \| int* | The expected value of `exc.get_location`. |
| `skip_locations` | *tuple[str, ...]* | The expected value of `exc.skip_locations`. |
| `oneline` | *bool* | The expected value of `exc.oneline`. |
| `exact_match` | *bool*, default `False` | Compare text with `==`. |
| `startswith` | *bool*, default `False` | Compare text with "starts with". |
| `verbose` | *bool*, default `True` | Every field in its own subtest. |
| `intro` | *str*, default `""` | A prefix for the names of the subtests. |

Every field except `subtests`, `exc` and the four settings is keyword-only and defaults to `UNSET`,
which means "do not check this field".

**Returns:**
* The exception that was checked.

**Raises:**
* `AssertionError`: A field differs. The message names the field, the expected and the actual value.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_fields

EXC = ParamError(label="user_id", message="Boom: token expired", expected="non-empty", problem="token", get_location=False)


def test_single_field(subtests):
    assert_exception_fields(subtests, EXC, message="Boom")


def test_several_fields_exact(subtests):
    assert_exception_fields(subtests, EXC, error_name="PARAM_ERROR", label="user_id", expected="non-empty", exact_match=True)


def test_prefix(subtests):
    assert_exception_fields(subtests, EXC, message="Boom", startswith=True)


def test_fuzzy(subtests):
    assert_exception_fields(subtests, EXC, problem="tok")


def test_silent(subtests):
    assert_exception_fields(subtests, EXC, message="Boom", verbose=False)


def test_an_empty_field(subtests):
    assert_exception_fields(subtests, EXC, context=None, exact_match=True)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_exception_fields(
    subtests: Any,
    exc: Any,
    *,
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
    # Comparison control
    exact_match: bool = False,
    startswith: bool = False,
    verbose: bool = True,
    intro: str = "",
) -> Any:
    if error_name is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_error_name", verbose=verbose):
            compare_strings(error_name, exc.error_name, exact_match=exact_match, startswith=startswith, field="error_name")

    if label is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_label", verbose=verbose):
            compare_strings(label, exc.label, exact_match=exact_match, startswith=startswith, field="label")

    if message is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_message", verbose=verbose):
            compare_strings(message, exc.message, exact_match=exact_match, startswith=startswith, field="message")

    if expected is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_expected", verbose=verbose):
            compare_strings(expected, exc.expected, exact_match=exact_match, startswith=startswith, field="expected")

    if value is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_value", verbose=verbose):
            compare_values(value, exc.value, field="value")

    if problem is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_problem", verbose=verbose):
            compare_strings(problem, exc.problem, exact_match=exact_match, startswith=startswith, field="problem")

    if context is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_context", verbose=verbose):
            compare_strings(context, exc.context, exact_match=exact_match, startswith=startswith, field="context")

    if how_to_fix is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_how_to_fix", verbose=verbose):
            compare_strings(how_to_fix, exc.how_to_fix, exact_match=exact_match, startswith=startswith, field="how_to_fix")

    if exception is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_exception", verbose=verbose):
            if not (exception == exc.exception):
                raise AssertionError(
                    f"Expected exception to equal {exception!r}, got {exc.exception!r}."
                )

    if get_location is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_get_location", verbose=verbose):
            if not (get_location == exc.get_location):
                raise AssertionError(
                    f"Expected get_location to equal {get_location!r}, got {exc.get_location!r}."
                )

    if skip_locations is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_skip_locations", verbose=verbose):
            actual = exc.skip_locations
            expected_prefix = skip_locations if isinstance(skip_locations, tuple) else (skip_locations,)
            if not (tuple(actual[:len(expected_prefix)]) == expected_prefix):
                raise AssertionError(
                    f"Expected skip_locations to start with {expected_prefix!r}, got {tuple(actual)!r}."
                )

    if oneline is not UNSET:
        with maybe_subtest(subtests, name=f"{intro}test_oneline", verbose=verbose):
            if not (oneline == exc.oneline):
                raise AssertionError(f"Expected oneline to equal {oneline!r}, got {exc.oneline!r}.")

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
