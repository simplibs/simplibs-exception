# 🎯 `simplibs-exception`

[![PyPI](https://img.shields.io/pypi/v/simplibs-exception)](https://pypi.org/project/simplibs-exception/)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![Licence](https://img.shields.io/badge/licence-MIT-green)](https://github.com/simplibs/simplibs-exception/blob/main/LICENSE)
[![tests](https://github.com/simplibs/simplibs-exception/actions/workflows/tests.yml/badge.svg)](https://github.com/simplibs/simplibs-exception/actions)

**An exception that tries to be a friend.**

`simplibs-exception` is a Python exception that answers the three questions every error report has to
answer: what went wrong, what it got, and how to fix it. Every field is optional and the report shows only
the fields that were given: as a framed card, a plain list, a single line, or logfmt for log aggregators.
It points at the line that *called* your code and not at a line inside a helper, and it can be raised as
any standard exception, so your existing `except ValueError` keeps working. The same report is available as
data with `to_dict()` and `to_json()`.

```python
from simplibs.exception import ParamError

def set_age(age):
    raise ParamError(label="age", expected="a positive integer", value=age,
                     how_to_fix="Pass a number greater than 0.")

set_age(-5)    # -> raises ParamError, the report below
```

```text
═════════════════════════════════════════════════════════════════
⚠️ PARAM_ERROR: age
═════════════════════════════════════════════════════════════════
Expected:  a positive integer
Got:       -5 (int)
File info: main.py | line: 4 | function: set_age
File path: main.py
─────────────────────────────────────────────────────────────────
🔧 How to fix:
     • Pass a number greater than 0.
═════════════════════════════════════════════════════════════════
```

---

## 🧭 The Core Philosophy

A plain Python exception tells you *that* something failed and leaves the rest to you. `ValueError("invalid
input")` does not say which input, what was expected, what arrived or what to do about it, and the traceback
usually ends on a line inside a helper that you never wrote. So every project invents its own message
formats, its own error classes and its own `print` statements, and every library does it differently.
`simplibs-exception` takes those traps seriously:

* **Say what, why and how to fix it.** Besides the message, an error carries `label`, `expected`, `value`
  (shown with its type), `problem`, `context` and `how_to_fix`, and the report shows the ones that were given.
* **All parameters are optional.** `raise SimpleException()` is valid; add detail as you learn it.
* **The location is the caller's, not the library's.** Frames inside the simplibs ecosystem are skipped, and
  `raise_location_offset` moves the report to the line that called a helper (also for `async def`).
* **Your standard exceptions keep working.** `exception=ValueError`, a caught `e` or `(MyLibraryError, e)`
  makes the error an instance of those types too, so `except ValueError` still catches it, and a caught
  error becomes the `__cause__`.
* **One look, four modes.** `PRETTY`, `SIMPLE`, `ONELINE` and `LOG` are switched with one setting, and your
  own mode inherits `ModeBase`.
* **Fail loudly at definition time.** A subclass with a misspelled or mistyped attribute is rejected when the
  class is created, and a bad setting is rejected when it is assigned.
* **Never crash the crash report.** A failing location lookup or a broken skip rule gives a shorter report
  instead of hiding the error you were trying to report.
* **Testable from the start.** `simplibs.exception.testing` audits your own exception classes and functions
  in a few lines (pytest 9+).

```python
from simplibs.exception import SimpleException

class AppError(SimpleException):
    erorr_name = "APP_ERROR"    # -> raises SimpleExceptionInternalError: class contains unknown attributes
```

---

## 📦 Installation

```bash
pip install simplibs-exception
```

Requires Python 3.11+. Runtime dependency (installed automatically):
[`simplibs-sentinels`](https://pypi.org/project/simplibs-sentinels/) (`UNSET`, the marker for "no value
given"). The testing toolkit also needs **pytest 9+**, an optional extra:

```bash
pip install "simplibs-exception[testing]"
```

> ⚠️ **Migration note (v1.2.x → v1.3.0):** every change is a fix (the full list is in the
> [CHANGELOG](https://github.com/simplibs/simplibs-exception/blob/main/CHANGELOG.md)), and a few are visible.
> `ONELINE` is now really one line: line breaks inside a message, label, expected text or value are replaced by a
> space. A bare `SimpleExceptionData` captures its location when it is created (like an exception), so it points at the
> creating code and follows `GET_LOCATION`. A `get_location` or `oneline` declared on a subclass is now used instead of
> being ignored. A `value` that cannot be pickled or written as JSON no longer breaks the error: it travels, or is
> written, as its `repr()` text.

> ⚠️ **Migration note (v1.1.x → v1.2.0):** every change is a fix of earlier behaviour (the full list is in
> the [CHANGELOG](https://github.com/simplibs/simplibs-exception/blob/main/CHANGELOG.md)), but a few are
> visible. The shared exceptions print their own error names (`VALIDATION_ERROR` instead of `ERROR`) and the
> internal ones use underscores (`SETTINGS_ERROR`). `LOG` is valid logfmt (double-quoted values), `ONELINE` and
> `LOG` now show a caught `exception=e`, and `ONELINE` labels are single-spaced. Exceptions are compared by
> identity and are hashable. `exception=` is merged with the class default instead of replacing it.

> ⚠️ **Migration note (v0.2.x → v1.0.0):** the parameter `value_label` of `SimpleException` and
> `SimpleExceptionData` was renamed to `label`. Update your code when you upgrade from an older version.

---

## 🚀 Quick Start in 60 Seconds

### Level 1: A bare marker

Everything is optional. Even an empty `SimpleException()` tells you where it was raised.

```python
from simplibs.exception import SimpleException

def process():
    raise SimpleException()

try:
    process()
except SimpleException as error:
    print(error)
```

```text
═════════════════════════════════════════════════════════════════
⚠️ ERROR
File info: main.py | line: 4 | function: process
File path: main.py
═════════════════════════════════════════════════════════════════
```

### Level 2: A message

```python
from simplibs.exception import SimpleException

def connect():
    raise SimpleException("Database connection timed out after 30s")

try:
    connect()
except SimpleException as error:
    print(error)
```

```text
═════════════════════════════════════════════════════════════════
⚠️ ERROR
Message:   Database connection timed out after 30s
File info: main.py | line: 4 | function: connect
File path: main.py
═════════════════════════════════════════════════════════════════
```

### Level 3: The full report

A category class such as `ValidationError` brings its own error name, and every field you add gets a line.

```python
from simplibs.exception import ValidationError

def check_age(age):
    raise ValidationError(
        label="parameter age",
        expected="a positive integer",
        value=age,
        problem="value is negative",
        how_to_fix="Provide a value greater than 0.",
    )

try:
    check_age(-5)
except ValidationError as error:
    print(error)
```

```text
═════════════════════════════════════════════════════════════════
⚠️ VALIDATION_ERROR: parameter age
═════════════════════════════════════════════════════════════════
Expected:  a positive integer
Got:       -5 (int)
Problem:   value is negative
File info: main.py | line: 4 | function: check_age
File path: main.py
─────────────────────────────────────────────────────────────────
🔧 How to fix:
     • Provide a value greater than 0.
═════════════════════════════════════════════════════════════════
```

### Level 4: Be a `ValueError` too

`exception=` takes a class, a caught instance, or a tuple of them. The error becomes an instance of all of
them, so the `except` clauses that already exist keep working.

```python
from simplibs.exception import ParamError

class LibraryError(Exception): ...    # the marker class of your own library

try:
    int("abc")
except ValueError as caught:
    by_class = ParamError("not a number", exception=ValueError)
    by_instance = ParamError("not a number", exception=caught)
    by_both = ParamError("not a number", exception=(LibraryError, caught))
    original = caught

isinstance(by_class, ValueError)       # -> True
by_instance.__cause__ is original      # -> True
isinstance(by_both, LibraryError)      # -> True
```

---

## 🛠️ Architecture & Package Structure

```
src/simplibs/exception/
├── core/          ◄── SimpleException, its data and its settings
├── exceptions/    ◄── the shared tree of categorized errors
├── modes/         ◄── the four output modes and their base class
├── protocols/     ◄── the type contracts of the classes
├── testing/       ◄── the toolkit that audits your own exceptions (pytest 9+)
└── tools/         ◄── helpers that move the reported location
```

The root of the package exports everything you need to raise and configure errors: the classes, the four
modes, the protocols, the tools and `build_validation_error`. Only the testing toolkit is imported from its
folder, because it needs pytest and is not loaded unless you ask for it.

```python
from simplibs.exception import SimpleException, ParamError, PRETTY       # classes and modes
from simplibs.exception import bool_or_exception, raise_location_offset  # tools
from simplibs.exception.testing import assert_exception_class            # the toolkit (pytest 9+)
```

---

## 🏛️ `core/` — The exception, its data and its settings

Three classes carry everything; the rest of the package builds the report from them.

| Class | Description / Parameters |
|-------|--------------------------|
| `SimpleException` | The exception: builds the report from the fields it was given and can also be a `ValueError`, a caught error or your own type; `with_exception()` adds such a type to a finished error. (`message`; keyword-only: `value`, `label`, `expected`, `problem`, `context`, `how_to_fix`, `error_name`, `exception`, `get_location`, `skip_locations`, `oneline`) |
| `SimpleExceptionData` | The state of an exception as a dataclass: the fields, the location lookup `caller_info` and the serializers `to_dict()`, `to_debug_dict()` and `to_json()`. |
| `SimpleExceptionSettings` | The global defaults, validated when assigned. (`MESSAGE_MODE`, `GET_LOCATION`, `LOCATION_BLACKLIST`, `VALUE_TRUNCATION_LENGTH`, `SHOW_INTERNAL_FRAMES`, `reset()`) |

➡️ [README_EXCEPTION](https://github.com/simplibs/simplibs-exception/blob/main/docs/README_EXCEPTION.md)

➡️ [README_DATA](https://github.com/simplibs/simplibs-exception/blob/main/docs/README_DATA.md)

➡️ [README_SETTINGS](https://github.com/simplibs/simplibs-exception/blob/main/docs/README_SETTINGS.md)

---

## 📚 `exceptions/` — A shared tree of errors

Every simplibs library raises these, grouped by what failed. Raise the root of a category only when no
specialization fits.

| Class | Description |
|-------|-------------|
| `SimpleError` | Root of all named, categorized exceptions. Never raised directly. (parent: `SimpleException`) |
| `ValidationError` | A value or input failed to satisfy a required condition. (parent: `SimpleError`) |
| `ParamError` | A function or constructor parameter failed validation. (parent: `ValidationError`) |
| `StateError` | An object or system is not in the state a given operation requires. (parent: `SimpleError`) |
| `InitializationError` | An object or system was used before it was properly initialized. (parent: `StateError`) |
| `ConfigurationError` | Required configuration is missing or invalid. (parent: `StateError`) |
| `ResourceError` | A problem occurred while working with an identifiable resource. (parent: `SimpleError`) |
| `NotFoundError` | A requested resource does not exist. (parent: `ResourceError`) |
| `AlreadyExistsError` | A resource could not be created because it already exists. (parent: `ResourceError`) |
| `AccessError` | A resource exists but cannot be accessed due to missing permissions or a lock. (parent: `ResourceError`) |
| `OperationError` | A runtime operation or process failed while executing. (parent: `SimpleError`) |
| `ConversionError` | A value could not be converted from one type or format to another. (parent: `SimpleError`) |
| `DependencyError` | A required dependency is missing, incompatible, or failed to load. (parent: `SimpleError`) |
| `build_validation_error` | A function that builds a `ValidationError` naming the rule a value broke. (`rule`, `value`, `value_name=None`, `context=None`) |

➡️ [README_EXCEPTIONS](https://github.com/simplibs/simplibs-exception/blob/main/docs/exceptions/README_EXCEPTIONS.md)

➡️ [README_BUILD_VALIDATION_ERROR](https://github.com/simplibs/simplibs-exception/blob/main/docs/exceptions/README_BUILD_VALIDATION_ERROR.md)

---

## 🎨 `modes/` — How an error looks

One setting, `SimpleExceptionSettings.MESSAGE_MODE`, decides how every error in the process is shown.

| Mode | Description |
|------|-------------|
| `PRETTY` | The framed card with each given field on its own line (the default). |
| `SIMPLE` | The same content without the frame lines. |
| `ONELINE` | Everything on one line, separated by `|`. |
| `LOG` | `key="value"` pairs in valid logfmt, for log aggregators. |
| `ModeBase` | The base class of your own mode; `_render(data)` is the one method to write. |

➡️ [README_MODES](https://github.com/simplibs/simplibs-exception/blob/main/docs/modes/README_MODES.md)

➡️ [README_CUSTOM_MODES](https://github.com/simplibs/simplibs-exception/blob/main/docs/modes/README_CUSTOM_MODES.md)

---

## 📜 `protocols/` — The shape of the classes

Type contracts for your annotations. The settings still accept only modes that inherit `ModeBase`.

| Protocol | Description |
|----------|-------------|
| `SimpleExceptionDataProtocol` | The shape of the state: every field, `caller_info` and the serializers. |
| `SimpleExceptionProtocol` | The shape of a whole exception: the data protocol plus `rendered_message`, `with_location_offset` and `with_exception`. |
| `ModeBaseProtocol` | The shape of an output mode: `render`, `_render` and `__repr__`. |

➡️ [README_PROTOCOLS](https://github.com/simplibs/simplibs-exception/blob/main/docs/protocols/README_PROTOCOLS.md)

---

## 🧰 `tools/` — Small helpers for errors

Helpers that decide *where* an error is reported from, or whether a check answers or fails.

| Function | Description / Parameters |
|----------|--------------------------|
| `raise_location_offset` | A decorator that makes an error point at the caller of a helper and not at the helper. (`offset=1`) |
| `raise_with_location_offset` | Raises an exception with its reported location moved. (`exc`, `offset=1`) |
| `bool_or_exception` | Returns `False` when `return_bool` is true and raises the configured exception otherwise. (`return_bool`; keyword-only: the fields of `SimpleException`) |

➡️ [README_BOOL_OR_EXCEPTION](https://github.com/simplibs/simplibs-exception/blob/main/docs/tools/README_BOOL_OR_EXCEPTION.md)

➡️ [README_RAISE_LOCATION_OFFSET](https://github.com/simplibs/simplibs-exception/blob/main/docs/tools/README_RAISE_LOCATION_OFFSET.md)

➡️ [README_RAISE_WITH_LOCATION_OFFSET](https://github.com/simplibs/simplibs-exception/blob/main/docs/tools/README_RAISE_WITH_LOCATION_OFFSET.md)

---

## 🧪 `testing/` — Test your own errors

Needs pytest 9+. Every helper except `assert_exception_origin` takes the `subtests` fixture first, and the
class and function checks run all their steps and report each failing one.

| Function / Class | Description |
|------------------|-------------|
| `assert_exception_class` | Audits an exception class: inheritance, defaults, constructor and interface in one call. |
| `assert_exception_function` | Runs a function through its checks: callable, valid input, raises, fields. |
| `assert_exception_origin` | Checks from the sources that every error of a library carries its marker class (no `subtests` needed). |
| `exceptions_bulk_test` | Runs a whole list of class and function cases as one matrix. |
| `FuncCase` | Describes one function case for the bulk test. |
| `Kwargs` | Marks a dictionary as keyword arguments, not as a single value. |
| `maybe_subtest` | Runs a block as a pytest subtest or plainly, by one flag. |
| `assert_class_inheritance` | Verifies the inheritance of a class. |
| `assert_class_defaults` | Validates the class-level defaults. |
| `assert_class_constructor` | Audits instantiation, keyword propagation and fallbacks. |
| `assert_class_interface` | Checks the public interface, the serializers and `str`/`repr`. |
| `assert_exception_fields` | Compares the fields of an exception with the expected values. |
| `assert_function_callable` | Checks that the target is callable. |
| `assert_function_valid_input` | Runs a happy path that must not raise. |
| `assert_function_raises` | Checks that a call raises the expected exception class. |

➡️ [README_TESTING](https://github.com/simplibs/simplibs-exception/blob/main/docs/testing/README_TESTING.md)

---

## ⚠️ Exceptions

The library defines a shared tree of 13 categorized errors, used by every simplibs library, and three internal
ones for its own misuse. Every error is a card of this library; the names are `UPPER_SNAKE_CASE`.

| Error name | Class | Raised when |
|------------|-------|-------------|
| `ERROR` | `SimpleError` | Root of all named, categorized exceptions. Never raised directly. |
| `VALIDATION_ERROR` | `ValidationError` | A value or input failed to satisfy a required condition. |
| `PARAM_ERROR` | `ParamError` | A function or constructor parameter failed validation. Also raised by the testing toolkit for a malformed `Kwargs(...)`. |
| `STATE_ERROR` | `StateError` | An object or system is not in the state a given operation requires. |
| `INITIALIZATION_ERROR` | `InitializationError` | An object or system was used before it was properly initialized. |
| `CONFIGURATION_ERROR` | `ConfigurationError` | Required configuration is missing or invalid. |
| `RESOURCE_ERROR` | `ResourceError` | A problem occurred while working with an identifiable resource. |
| `NOT_FOUND_ERROR` | `NotFoundError` | A requested resource does not exist. |
| `ALREADY_EXISTS_ERROR` | `AlreadyExistsError` | A resource could not be created because it already exists. |
| `ACCESS_ERROR` | `AccessError` | A resource exists but cannot be accessed due to missing permissions or a lock. |
| `OPERATION_ERROR` | `OperationError` | A runtime operation or process failed while executing. |
| `CONVERSION_ERROR` | `ConversionError` | A value could not be converted from one type or format to another. |
| `DEPENDENCY_ERROR` | `DependencyError` | A required dependency is missing, incompatible, or failed to load. Also raised when `simplibs.exception.testing` is imported without pytest 9+. |
| `INTERNAL_ERROR` | `SimpleExceptionInternalError` | A subclass of `SimpleException` declares an unknown attribute or one of the wrong type, or an `exception=` value cannot be combined (for example two built-in types with different layouts). |
| `SETTINGS_ERROR` | `SimpleExceptionSettingsError` | A setting gets an invalid value or an unknown name, a protected blacklist is changed, or `SimpleExceptionSettings` is instantiated. |
| `MODE_ERROR` | `SimpleExceptionModeError` | A mode is asked to render an object that is not exception data. |

Failures that are not cards:

| Situation | Reported as |
|-----------|-------------|
| A check of the testing toolkit fails | `AssertionError` with a message naming the field, step or source line |
| `assert_function_raises` gets another exception type than expected | pytest's `Failed`, raised by `pytest.fail` |

Each helper README ends with the errors of its own package.

---

## 🔗 Related libraries

* **[`simplibs-sentinels`](https://pypi.org/project/simplibs-sentinels/)** — provides `UNSET`, the marker for
  "no value given", so that `None` stays a valid `value`.

---

## ☯️ About simplibs

All libraries in the **simplibs** (Simple Libraries) ecosystem share a common
engineering philosophy:

* **Dyslexia-friendly:**
We actively minimize cognitive load. Code is atomized into small, self-contained units,
files are named directly after the logical task they perform, and explanations describe
*why* something is designed, not just *what* it is.
* **Programmer's Zen:**
Nothing should be missing, and nothing should be superfluous. We value clean execution
paths and robust, understandable code architectures over rushed, messy feature sets.
* **Defensive Style:**
We actively anticipate edge cases and failure modes so that only safe operational paths
remain. Our code is built to degrade gracefully rather than crash unexpectedly.
* **Minimalism:**
Find the most direct path to the goal in as few operational steps as possible without
taking shortcuts on safety, readability, or completeness.
* **Code as Craft:**
Code should be pleasant to look at, readable at a glance, and evoke structural harmony.
We treat software engineering as a precision trade.

---

### 🤝 Contributing & Community

This is an **open-source project** built with love and care. We strongly believe in
community collaboration and welcome any feedback, bug reports, or feature ideas!

* **Want to contribute?** Feel free to open an Issue or submit a Pull Request.
* **Want to get in touch?** If you'd like to discuss the project further, collaborate,
  or just say hello, feel free to open a GitHub Issue or start a Discussion.

---

### 📝 License

This library is released under the **MIT License**. Build great things!

---
