# 🧰 `exception/testing/bulk_test` — `FuncCase`

**A functional audit as data.**

A container that describes one scenario of a function that raises, so that it can be run alone or
inside a bulk test.

---

## 🧭 Table of Contents

* [`FuncCase`](#funccase)
* [Principles](#principles)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `FuncCase`

A declarative container for one functional scenario: **what** is tested and **which** fields the
exception must have, not the steps to check it.

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `func` | *Callable* | The function under test. Required. |
| `exception_type` | *type[BaseException]* | The class it must raise. Required. |
| `invalid_params` | *tuple \| Kwargs* | The arguments that make the call fail. Required. |
| `valid_params` | *tuple \| Kwargs* | The arguments of a call that must succeed; default `UNSET`. |
| `error_name`, `label`, `message`, `expected`, `value`, `problem`, `context`, `how_to_fix`, `exception`, `get_location`, `skip_locations`, `oneline` | the types of the fields | The expected value of that field of the exception; default `UNSET`, which means "do not check". |

All attributes are keyword-only.

**Methods:**
* `run_test(subtests, *, exact_match=False, startswith=False, verbose=True, intro="", deep_check=True) -> BaseException`:
  Runs the scenario through
  [`assert_exception_function`](../orchestrators/README_FUNCTION.md#assert_exception_function) and
  returns the exception that was caught.
  * `exact_match`, `startswith`: how text is compared (the default is "contains").
  * `verbose`: every field check in its own subtest.
  * `intro`: a prefix for the names of the subtests.
  * `deep_check`: with `False` only the class of the exception is checked, not its fields.

**Example usage:**
```python
from simplibs.exception import ParamError
from simplibs.exception.testing import FuncCase


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


AGE_CASE = FuncCase(
    func=parse_age,                  # the function under test
    valid_params=("42",),            # a call that must succeed (optional)
    invalid_params=("4x",),          # a call that must fail
    exception_type=ParamError,       # what it must raise
    label="age",                     # what the exception must say
    expected="digits only",
    value="4x",
)


def test_age_standalone(subtests):
    exc = AGE_CASE.run_test(subtests, verbose=True, deep_check=True)
    assert exc.label == "age"
```

<details>
<summary>🔍 Under the hood</summary>

```python
@dataclass(slots=True, kw_only=True)
class FuncCase:
    func: Callable[..., Any]
    exception_type: type[BaseException]

    invalid_params: tuple[Any, ...] | Kwargs
    valid_params: tuple[Any, ...] | Kwargs | UnsetType = UNSET

    error_name: str | UnsetType = UNSET
    label: str | None | UnsetType = UNSET
    message: str | None | UnsetType = UNSET
    expected: str | None | UnsetType = UNSET
    value: Any = UNSET
    problem: str | tuple[str, ...] | None | UnsetType = UNSET
    context: str | tuple[str, ...] | None | UnsetType = UNSET
    how_to_fix: str | tuple[str, ...] | None | UnsetType = UNSET
    exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None | UnsetType = UNSET
    get_location: bool | int | UnsetType = UNSET
    skip_locations: tuple[str, ...] | UnsetType = UNSET
    oneline: bool | UnsetType = UNSET

    def run_test(
        self,
        subtests: Any,
        *,
        exact_match: bool = False,
        startswith: bool = False,
        verbose: bool = True,
        intro: str = "",
        deep_check: bool = True,
    ) -> BaseException:
        return assert_exception_function(
            subtests,
            self.func,
            valid_params=self.valid_params,
            invalid_params=self.invalid_params,
            exception_type=self.exception_type,
            error_name=self.error_name,
            label=self.label,
            message=self.message,
            expected=self.expected,
            value=self.value,
            problem=self.problem,
            context=self.context,
            how_to_fix=self.how_to_fix,
            exception=self.exception,
            get_location=self.get_location,
            skip_locations=self.skip_locations,
            oneline=self.oneline,
            exact_match=exact_match,
            startswith=startswith,
            verbose=verbose,
            intro=intro,
            deep_check=deep_check,
        )
```

</details>

💡 The settings of a run (`verbose`, `exact_match`, ...) are not attributes: they are given to
`run_test`, or by `exceptions_bulk_test` when the case is part of a matrix.

[▲ Back to top](#-table-of-contents)

---

### Principles

* **Declarative.** Instead of the imperative steps ("how"), the case states a mapping ("what"),
  which reads well and is easy to maintain.
* **Typed like the library.** Every attribute has the type of the matching field of
  `SimpleException`, so a case reads like the exception it expects.
* **Decoupled.** The static expectations are kept apart from the variables of a run (`verbose`,
  `exact_match`), which are set at the moment of the call, by `run_test` or by the orchestrator.

Use a `FuncCase` alone, as above, or as an item of the matrix of
[`exceptions_bulk_test`](../orchestrators/README_BULK_TEST.md).

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

It raises nothing of its own: a failed check surfaces as the `AssertionError` of
[`assert_exception_function`](../orchestrators/README_FUNCTION.md).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)
