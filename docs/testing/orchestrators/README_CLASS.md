# 🧩 `exception/testing` — `assert_exception_class`

**Audit an exception class in one call.**

`assert_exception_class` is the main orchestrator for exception classes. It runs four smaller checks
as one pipeline, and your own tests stay short.

---

## 🧭 Table of Contents

* [`assert_exception_class`](#assert_exception_class)
* [How the pipeline runs](#how-the-pipeline-runs)
* [Practical usage](#practical-usage)
* [Console output](#console-output)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `assert_exception_class`

Audits an exception class in one call: the hierarchy, the defaults, the constructor and the public
interface. It unifies four checks into one fixed pipeline (the *Facade* pattern) and returns the
instance that it built.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `exc_class` (*type[Any]*): The exception class to audit.
* `expected_parents` (*type | tuple[type, ...]*, keyword-only, default `UNSET`): Extra parents the
  class must derive from.
* `exact_match` (*bool*, keyword-only, default `False`): Compare text with `==` instead of
  "contains".
* `startswith` (*bool*, keyword-only, default `False`): Compare text with "starts with" instead of
  "contains".
* `verbose` (*bool*, keyword-only, default `True`): The master switch of the subtests. `False` runs
  every check directly and stops at the first failure.
* `verbose_constructor` (*bool*, keyword-only, default `False`): With `True` the constructor check
  expands into one subtest per field (it needs `verbose=True` as well).
* `intro` (*str*, keyword-only, default `""`): A prefix put in front of the names of the subtests.
* `deep_check` (*bool*, keyword-only, default `True`): With `False` only the hierarchy and the
  defaults are audited; the constructor and the public interface are skipped.

**Returns:**
* `BaseException`: The instance created without arguments during the defaults check, for your own
  assertions.

**Raises:**
* `AssertionError`: Any of the four checks fails.

**Example usage:**
```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_exception_class


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_standard(subtests):
    assert_exception_class(subtests, QuotaError)


def test_exact_match(subtests):
    assert_exception_class(subtests, QuotaError, exact_match=True)


def test_startswith(subtests):
    assert_exception_class(subtests, QuotaError, startswith=True)


def test_silent(subtests):
    assert_exception_class(subtests, QuotaError, verbose=False)


def test_fast_pass(subtests):
    assert_exception_class(subtests, QuotaError, deep_check=False)


def test_with_a_parent(subtests):
    exc = assert_exception_class(subtests, QuotaError, expected_parents=SimpleError)
    assert exc.label == "quota"
```

<details>
<summary>🔍 Under the hood</summary>

```python
def assert_exception_class(
    subtests: Any,
    exc_class: type[Any],
    *,
    expected_parents: type[Any] | tuple[type[Any], ...] | UnsetType = UNSET,
    exact_match: bool = False,
    startswith: bool = False,
    verbose: bool = True,
    verbose_constructor: bool = False,
    intro: str = "",
    deep_check: bool = True,
) -> BaseException:
    # 1. Verify inheritance hierarchy contract (Fail-Fast gate)
    assert_class_inheritance(
        subtests,
        exc_class,
        expected_parents=expected_parents,
        verbose=verbose,
        intro=intro
    )

    # 2. Verify class-level default values and grab a vanilla instance
    # Pass comparison control parameters; default behavior is substring inclusion
    exc = assert_class_defaults(
        subtests,
        exc_class,
        exact_match=exact_match,
        startswith=startswith,
        verbose=verbose,
        intro=intro
    )

    # Execute extended structural audits under deep checking conditions
    if deep_check:

        # 3. Verify explicit constructor propagation with dynamic telemetry payloads.
        assert_class_constructor(
            subtests,
            exc_class,
            verbose=verbose and verbose_constructor,
            intro=intro
        )

        # 4. Verify public object API, dunder formatting, and serializers type integrity
        assert_class_interface(
            subtests,
            exc_class,
            verbose=verbose,
            intro=intro
        )

    return exc
```

</details>

💡 The `verbose` switch has two gates: `verbose` decides about all subtests, and
`verbose_constructor` fine-tunes the constructor audit (it runs in subtests only when both are
`True`).

[▲ Back to top](#-table-of-contents)

---

### How the pipeline runs

The checks run in a fixed, dependency-ordered sequence:

1. **Inheritance**
   ([`assert_class_inheritance`](../asserts/README_ASSERTS_CLASS.md#assert_class_inheritance)). The
   class derives from `BaseException` and `SimpleExceptionData`, and from your `expected_parents`.
   It is a **fail-fast gate**: when the contract is broken the pipeline stops here, so the checks
   below never fail with an unreadable crash.
2. **Defaults**
   ([`assert_class_defaults`](../asserts/README_ASSERTS_CLASS.md#assert_class_defaults)). An
   instance built without arguments mirrors the metadata declared on the class body. This instance
   is what the orchestrator returns.
3. **Constructor**
   ([`assert_class_constructor`](../asserts/README_ASSERTS_CLASS.md#assert_class_constructor)).
   *Only with `deep_check=True`.* A full reference set goes into `__init__`, the instance has to
   hold exactly that, and the name and the message have to appear in `str(exc)`.
4. **Public interface**
   ([`assert_class_interface`](../asserts/README_ASSERTS_CLASS.md#assert_class_interface)). *Only
   with `deep_check=True`.* `str`, `repr`, `to_dict`, `to_debug_dict` and `to_json` give the right
   types.

The code of each step is in the card of the check, and the whole pipeline is the code under *Under
the hood* above.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

A test file for one exception class: one line audits the structure, and your own tests stay free for
what only you know,
such as how the message reads.

```python
from simplibs.exception import SimpleError
from simplibs.exception.testing import assert_exception_class


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def test_quota_error_contract(subtests):
    assert_exception_class(subtests, QuotaError, verbose=False)


def test_str_contains_the_rendered_message():
    err = QuotaError(problem="the quota is used up")
    text = str(err)
    assert "QUOTA_ERROR" in text
    assert "the quota is used up" in text
```

[▲ Back to top](#-table-of-contents)

---

### Console output

The `verbose` switch changes what pytest shows. With `verbose=True` (the default; best while you
write a new exception) every
check is a subtest and a failure points to the exact step:

```text
test_quota.py::test_quota_error_contract SUBPASSED[test_class_inheritance::test_base_exception_inheritance]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_inheritance::test_simple_exception_data_inheritance]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_defaults::test_error_name]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_defaults::test_label]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_interface::test_str]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_interface::test_repr]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_interface::test_to_dict]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_interface::test_to_debug_dict]
test_quota.py::test_quota_error_contract SUBPASSED[test_class_interface::test_to_json]
test_quota.py::test_quota_error_contract PASSED
test_quota.py::test_str_contains_the_rendered_message PASSED
```

With `verbose=False` (a quiet CI run) the same audit is one line:

```text
test_quota.py::test_quota_error_contract PASSED
test_quota.py::test_str_contains_the_rendered_message PASSED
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
