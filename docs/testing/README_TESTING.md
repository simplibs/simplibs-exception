# 🧪 `exception/testing` — Test your own errors

**A toolkit that tests your own exceptions.**

The `testing` package validates **exceptions** (structure, inheritance, constructors and the public
interface), **functions** that raise them, **scenarios** with many variations,
and **whole subsystems** in one matrix. It is the highest layer of the testing of
`simplibs-exception`, built so that a test says what to expect and carries no repeated boilerplate.

```python
from simplibs.exception import ParamError, SimpleError
from simplibs.exception.testing import assert_exception_class, assert_exception_function


class QuotaError(SimpleError):
    error_name = "QUOTA_ERROR"
    label = "quota"


def parse_age(text):
    if not text.isdigit():
        raise ParamError(label="age", value=text, expected="digits only", problem="the text has other characters")
    return int(text)


def test_quota_error(subtests):
    assert_exception_class(subtests, QuotaError)


def test_parse_age(subtests):
    assert_exception_function(
        subtests,
        parse_age,
        valid_params=("42",),
        invalid_params=("4x",),
        exception_type=ParamError,
        label="age",
        expected="digits only",
    )

```

```text
test_example.py::test_quota_error SUBPASSED[test_class_inheritance::test_base_exception_inheritance]
test_example.py::test_quota_error SUBPASSED[test_class_inheritance::test_simple_exception_data_inheritance]
test_example.py::test_quota_error SUBPASSED[test_class_defaults::test_error_name]
test_example.py::test_quota_error SUBPASSED[test_class_defaults::test_label]
test_example.py::test_quota_error SUBPASSED[test_class_interface::test_str]
test_example.py::test_quota_error SUBPASSED[test_class_interface::test_repr]
test_example.py::test_quota_error SUBPASSED[test_class_interface::test_to_dict]
test_example.py::test_quota_error SUBPASSED[test_class_interface::test_to_debug_dict]
test_example.py::test_quota_error SUBPASSED[test_class_interface::test_to_json]
test_example.py::test_quota_error PASSED
test_example.py::test_parse_age SUBPASSED[test_callable]
test_example.py::test_parse_age SUBPASSED[test_valid_input]
test_example.py::test_parse_age SUBPASSED[test_raises_exception]
test_example.py::test_parse_age SUBPASSED[test_label]
test_example.py::test_parse_age SUBPASSED[test_expected]
test_example.py::test_parse_age PASSED
```

## 📋 Requirements

* **pytest 9.0 or newer.** The helpers rely on the `subtests` fixture that is built into pytest 9+
  (no extra plugin needed).
* **pytest is an optional extra, not a runtime dependency.** Install it with
  `pip install "simplibs-exception[testing]"` (or `pip install "pytest>=9.0"`).
* **Fail-early guard.** Importing `simplibs.exception.testing` without a suitable pytest raises a
  `DependencyError` that states exactly what to install.
* **Building on top of this toolkit.** A simplibs library that ships its own `testing` helpers
  should declare `simplibs-exception[testing]` in its own `testing` extra, so the requirement is
  stated in one place only.
* **Failures are explicit.** The helpers raise `AssertionError` themselves instead of using plain
  `assert` statements, so they keep working under `python -O`.

## ⚙️ The layers

* **Atomic asserts** (`asserts/`): the basic validations everything is built from.
* **Orchestrators**: sequential, multi-phase pipelines behind one entry point (the *Facade*
  pattern).
* **Bulk test** (`bulk_test/`): a matrix that sweeps a whole component.
* **Tools** (`tools/`): the semantic wrappers and context managers that control subtests.


---

## 🧭 Table of Contents

* [The orchestrators (`testing`)](#the-orchestrators-testing)
* [`asserts/`](#asserts)
* [`bulk_test/`](#bulk_test)
* [`tools/`](#tools)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../README.md#-testing--test-your-own-errors)

---

### The orchestrators (`testing`)

**Complete audits in one call.** They join the atomic checks into one fixed pipeline (the *Facade*
pattern).

* `assert_exception_class`: the structure and the behaviour of an exception class.
* `assert_exception_function`: a function that raises, from its input to the fields of its
  exception.
* `assert_exception_origin`: the sources of a library, so that every error carries its marker class.

➡️ [README_CLASS](orchestrators/README_CLASS.md)

➡️ [README_FUNCTION](orchestrators/README_FUNCTION.md)

➡️ [README_ORIGIN](orchestrators/README_ORIGIN.md)

[▲ Back to top](#-table-of-contents)

---


### `asserts/`

**The atomic checks** that every higher layer is built from.

* `asserts/classes`: `assert_class_inheritance` (the hierarchy), `assert_class_defaults` (the
  metadata declared on the class), `assert_class_constructor` (the arguments of the constructor),
  `assert_class_interface` (the public interface and the serializers).
* `asserts/functions`: `assert_function_callable` (the target can be called),
  `assert_function_valid_input` (the happy path, which must complete without an exception),
  `assert_function_raises` (the failing call and the class of its exception).
* `asserts/fields`: `assert_exception_fields`, the detailed check of any subset of the fields of an
  exception.

➡️ [README_ASSERTS_CLASS](asserts/README_ASSERTS_CLASS.md)

➡️ [README_ASSERTS_FUNCTIONS](asserts/README_ASSERTS_FUNCTIONS.md)

➡️ [README_ASSERTS_FIELDS](asserts/README_ASSERTS_FIELDS.md)

[▲ Back to top](#-table-of-contents)

---


### `bulk_test/`

**A whole subsystem from one declarative matrix.** The highest layer.

* It reads the shape of each registered item and sends it to the right auditor.
* It supports a quick smoke pass and a deep audit.
* One master test can cover dozens of components.

It consists of `exceptions_bulk_test` (the engine and the router) and `FuncCase` (a container for
one scenario).

➡️ [README_BULK_TEST](orchestrators/README_BULK_TEST.md)

➡️ [README_FUNC_CASE](tools/README_FUNC_CASE.md)

[▲ Back to top](#-table-of-contents)

---


### `tools/`

**Small helpers** for the boundary of a subtest and for the type of the arguments.

* `Kwargs`: a semantic wrapper that tells packed keyword arguments from an ordinary dictionary.
* `maybe_subtest`: a context manager that runs a block in a subtest only when asked to.

➡️ [README_KWARGS](tools/README_KWARGS.md)

➡️ [README_MAYBE_SUBTEST](tools/README_MAYBE_SUBTEST.md)

[▲ Back to top](#-table-of-contents)

---


### Errors of this package

The checks raise a plain `AssertionError` with a message that names what was expected and what was
found; they do not use the `assert` statement, so they keep working under `python -O`. Importing
`simplibs.exception.testing` without pytest 9 raises a `DependencyError` that says what to install.

`assert_exception_origin` raises a `ParamError` for an argument it cannot use (see
[README_ORIGIN](orchestrators/README_ORIGIN.md#errors-of-this-package)). The wrapper `Kwargs` raises a `ParamError` for a wrong argument (see
[README_KWARGS](tools/README_KWARGS.md#errors-of-this-package)).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-testing--test-your-own-errors)
