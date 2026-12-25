# 🧠 `exception/core/SimpleException`

**The exception you raise: it carries the report, and it can also be any standard exception.**

`SimpleException` is the executable half of the error framework. [`SimpleExceptionData`](README_DATA.md) holds the
state as a plain data model; `SimpleException` merges that state with Python's `Exception`, builds the report from
it, injects extra types into its own class hierarchy, audits subclasses when they are defined, and compiles the
text that `str(error)` returns.

```python
from simplibs.exception import SimpleException

error = SimpleException("Cannot parse age", label="age", exception=ValueError)

isinstance(error, ValueError)    # -> True
error.label                      # -> 'age'
```

## A note on the initialization

Standard Python `dataclasses` generate an `__init__` that resets class-level overrides back to their defaults.
`SimpleException` overrides this entirely and runs its own pipeline (see *Lifecycle and initialization*), so the
defaults a subclass declares are never lost.

---

## 🧭 Table of Contents

* [`SimpleException`](#simpleexception)
* [Lifecycle and initialization](#lifecycle-and-initialization)
* [Attribute normalization in `__init__`](#attribute-normalization-in-__init__)
* [Dynamic type injection (MRO mutation)](#dynamic-type-injection-mro-mutation)
* [Subclass contract verification (`__init_subclass__`)](#subclass-contract-verification-__init_subclass__)
* [`with_location_offset`](#with_location_offset)
* [`with_exception`](#with_exception)
* [`__str__` and `__repr__`](#__str__-and-__repr__)
* [Errors of this class](#errors-of-this-class)

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)

---

### `SimpleException`

Creates the exception: normalizes the parameters, resolves the extra types, and compiles the report.

**Parameters:**
* `message` (*str | None*, default `None`): The free-text message. The only parameter that can be passed by
  position.
* Every other parameter is keyword-only and is a field of [`SimpleExceptionData`](README_DATA.md), described in its
  attribute matrix: `value` (default `UNSET`), `label`, `expected`, `problem`, `context`, `how_to_fix`,
  `error_name`, `exception`, `get_location`, `skip_locations` and `oneline`.

**Returns:**
* `SimpleException`: An instance whose `str()` is the compiled report. It is also an instance of every type
  passed in `exception=`.

**Raises:**
* `SimpleExceptionInternalError` (`INTERNAL_ERROR`): `exception=` holds a combination that cannot be built (see
  *What can be passed to `exception=`*). A subclass with an unknown or mistyped attribute raises it when the class
  is defined. An invalid value of any other parameter never raises: it falls back to the class default.

**Example usage:**
```python
from simplibs.exception import SimpleException

error = SimpleException("Cannot parse age", label="age", exception=ValueError)

"Cannot parse age" in str(error)      # -> True
SimpleException("x", label=5).label   # -> None
```

[▲ Back to top](#-table-of-contents)

---

### Lifecycle and initialization

Creating a `SimpleException` is a strict validation, sanitization and normalization pipeline:

```
[User raises SimpleException]
             │
             ▼
     1. __new__(cls) ──► Calls add_exception_type() (Resolves MRO & dynamic inheritance)
             │
             ▼
     2. __init__(self)
             │
             ├──► 2.1 Parameter normalization (string, bool, exception)
             │
             ├──► 2.2 Parse skip_locations (Merges local, global, and system blacklists)
             │
             ├──► 2.3 Visual compilation (assemble_message -> dispatches to active ModeBase)
             │
             ▼
     3. Exception.__init__(self, rendered_message) (Binds finalized text to interpreter core)
```

[▲ Back to top](#-table-of-contents)

---

### Attribute normalization in `__init__`

Every incoming argument is processed by a specialized function, so that the types are safe and the behavior is
predictable:

* **`normalize_string` and `normalize_bool`:** Validate that the argument has the expected primitive type (`str`
  or `bool`). If it does not (including `None`, which is what `oneline` defaults to), they fall back to the default
  class-level attribute value. So `class Flat(SimpleException): oneline = True` renders every `Flat` in one row
  unless a call says `oneline=False`.
* **`process_get_location`:** `get_location` is resolved in three levels: the value of the call, then the default
  declared on the class (`class Shallow(SimpleException): get_location = 2`), then
  `SimpleExceptionSettings.GET_LOCATION`. A subclass default is no longer ignored.
* **`normalize_strings` (for `problem`, `context`, `how_to_fix`):** Accepts a raw string or a collection (`list`,
  `tuple`) and filters out empty strings and non-string items. **Optimization:** a collection that is left with a
  single line is flattened to a plain `str`; several lines become a sanitized `tuple[str, ...]`.
* **`normalize_exception`:** Accepts the `exception` parameter as a caught instance (for example from `except
  Exception as e`), a class reference (`ValueError`) or a tuple of those. It merges it with the class-level
  default, ignores unusable values and removes redundant entries. `__new__` uses it too, so both phases agree.
* **`find_caught_exception`:** Extracts the caught instance from the normalized value; `__init__` links it as
  the `__cause__`.
* **`process_skip_locations`:** Makes sure that the patterns ignored during one raise do not override the global
  settings. It merges the local patterns, `SimpleExceptionSettings.LOCATION_BLACKLIST` and the system blacklists
  (`_SYSTEM_BLACKLIST`, plus `_ECOSYSTEM_BLACKLIST` unless `SHOW_INTERNAL_FRAMES` is on) into the final,
  de-duplicated blacklist.
* **`assemble_message`:** Evaluates the `oneline` flag. If it is on, the `ONELINE` mode is forced; otherwise the
  message is compiled by the mode in `SimpleExceptionSettings.MESSAGE_MODE`. The result is written to
  `self.rendered_message` and handed to the native `Exception.__init__`.

[▲ Back to top](#-table-of-contents)

---

### Dynamic type injection (MRO mutation)

`SimpleException` can change its own Method Resolution Order at runtime. The `add_exception_type` utility does it
during the `__new__` allocation.

#### Why it is needed

When you integrate the library into existing code, or catch a third-party error (`requests.exceptions.HTTPError`,
Python's own `ValueError`), you want to raise a well-formed `SimpleException` and still let the upstream
`except` blocks catch it by the original class.

#### How it works

When a foreign exception class or instance is passed in `exception`:

1. **Normalization.** `normalize_exception` accepts a class, a caught instance or a tuple of those, merges them
   with the class-level default (default first), ignores unusable values and removes redundant entries.
2. **Flattening.** Every entry is reduced to its class (`type(exception)` for an instance).
3. **Redundancy guard.** Classes that the host class already inherits (checked with `issubclass`) are skipped. If
   nothing new is left, the mutation is bypassed.
4. **Synthetic class generation.** The `type(name, bases, dict)` constructor creates a hybrid class that inherits
   from your `SimpleException` subclass and from every requested foreign class. The hybrid copies `__module__`
   and `__qualname__` of the host class, so tracebacks and logs name the real class.
5. **Caching.** Creating types at runtime is expensive, so the hybrids are cached in a private dictionary
   (`_dynamic_cls_cache`) in the settings, keyed by `(host class, *types)`. The same combination resolves
   instantly the next time.
6. **Allocation through the resolved class.** The instance is allocated with
   `super(SimpleException, resolved_cls).__new__(resolved_cls)`, so the allocator is looked up in the MRO of the
   hybrid. That is what lets foreign types with their own C-level layout (`OSError`, `FileNotFoundError`,
   `PermissionError`, ...) be injected just like `ValueError`.

```python
from simplibs.exception import ParamError, SimpleException

def convert(text):
    try:
        return int(text)
    except ValueError as err:
        raise SimpleException("Failed to convert value", exception=err)

try:
    convert("non_numeric_text")
except ValueError:                      # the upstream block catches our SimpleException
    handled = True

handled                                 # -> True
type(ParamError("x", exception=ValueError)).__name__       # -> 'ParamError'
type(ParamError("x", exception=ValueError)).__module__ == ParamError.__module__    # -> True
```

```python
from simplibs.exception import SimpleException

try:
    raise SimpleException("Access denied", exception=PermissionError)
except PermissionError as error:
    caught = error

isinstance(caught, PermissionError)     # -> True
caught.errno                            # -> None
```

> ℹ️ **Note on the `OSError` family:** only `except` and `isinstance()` compatibility is guaranteed. The attributes
> `errno`, `strerror` and `filename` stay `None`, because the instance is initialized by
> `SimpleException.__init__`, not by `OSError.__init__`. The original values are still available on the caught
> instance (`error.__cause__` / `error.exception`).

#### What can be passed to `exception=`

| Value | Effect |
| :---- | :----- |
| a class (`ValueError`) | The error can also be caught as that type. |
| a caught instance (`e`) | Same, and its message is rendered as the `Intercepted exception` block; it becomes the `__cause__`. |
| a tuple/list (`(LibraryError, e)`) | Several types at once: every class is injected, at most one instance keeps its message. |
| anything else (string, number, `None`) | Ignored (like every other invalid parameter); the class-level default applies. |

* **Merge with the class default:** a subclass that declares `exception = ValueError` (or a tuple of classes,
  `exception = (LibraryError, ValueError)`) stays catchable as all of them even when a call adds more types (the
  default comes first). Earlier versions replaced the default. A caught *instance* cannot be a class-level default.
* **Redundant entries disappear:** `(Exception, ValueError)` becomes `ValueError`; an instance makes its own class
  redundant; a second instance contributes only its class. This also removes Python's MRO-order trap.
* **Stored form:** one value stays one value (class or instance), several become a tuple in `error.exception`.
* **Impossible combinations fail clearly:** builtin exceptions with different C-level layouts (`OSError` with
  `UnicodeDecodeError`), or a type derived from the raised class itself, raise a `SimpleExceptionInternalError`
  naming the class and the types.

```python
from simplibs.exception import ParamError

ParamError("x", exception=ValueError).exception                  # -> <class 'ValueError'>
ParamError("x", exception=(Exception, ValueError)).exception     # -> <class 'ValueError'>
ParamError("x", exception="text").exception                      # -> None
ParamError("x", exception=(OSError, UnicodeDecodeError))         # -> raises: two incompatible C-level layouts
```

#### The caught exception becomes the cause

Passing a caught instance has the effect of `raise ... from e` without writing it: the instance is set as
`__cause__`, so Python prints *"The above exception was the direct cause of the following exception"* with the
original traceback, and the rendered message adds the `Intercepted exception` block at its end.

```python
from simplibs.exception import ParamError

try:
    int("abc")
except ValueError as caught:
    error = ParamError("Cannot parse age", label="age", exception=caught)
    original = caught

error.__cause__ is original             # -> True
isinstance(error, ValueError)           # -> True
```

An explicit `raise ... from None` (or `from other`) at the raise site still wins, so the caller keeps control.
Compared with a plain `from e`, the benefit is that the new error is also *catchable* as `ValueError`.

#### Catching everything a library raises (marker classes)

A library does not need its own tree of exception classes. It declares **one tiny marker class** and passes it with
every error it raises, next to the shared, categorized classes:

```python
from simplibs.exception import ParamError

class SimplibsValidationError(Exception):    # in the library, exported
    pass

error = ParamError("age must be positive", label="age", exception=SimplibsValidationError)

isinstance(error, SimplibsValidationError)   # -> True
isinstance(error, ParamError)                # -> True
```

The first check lets a caller catch the whole library, the second one a category.

* The marker should derive from plain `Exception`: it is importable, documented and visible to IDEs and type
  checkers, unlike a class created from a string at runtime.
* To avoid repeating the argument, wrap it once per library:
  `def param_error(**kw): return ParamError(exception=SimplibsValidationError, **kw)`.
* To also keep a caught instance: `exception=(SimplibsValidationError, caught)`.
* Or declare the marker **once on a base class** instead of at every raise. The class-level default may be a class
  or a tuple of classes:

```python
from simplibs.exception import ParamError

class SimplibsValidationError(Exception):
    pass

class SimplibsParamError(ParamError):
    error_name = "SIMPLIBS_PARAM_ERROR"
    exception = (SimplibsValidationError, ValueError)

error = SimplibsParamError("age must be positive", label="age")

isinstance(error, SimplibsValidationError)   # -> True
isinstance(error, ValueError)                # -> True
isinstance(error, ParamError)                # -> True
```

#### Crossing process boundaries (`pickle`, `copy`)

Exceptions travel between processes whenever an error is raised in a worker and caught in the parent
(`multiprocessing`, `ProcessPoolExecutor`, joblib, Celery, Dask). Python serializes them with `pickle`. Every
exception of the library supports this, including those built with `exception=...`:

* The unpickled error keeps its **message, fields, rendered text, location and caught exception** exactly as they
  were. Nothing is rendered or looked up again on the other side, and the caught instance is the `__cause__` again.
* The injected types are **restored**: in the parent you can still write `except SimplibsValidationError`. A
  dynamic class cannot be pickled by name, so the error is pickled as a recipe (the real class plus the injected
  types) and the hybrid class is rebuilt on the other side.
* **Safety net:** only types that can be found again by their qualified name are part of the recipe. A marker class
  declared inside a function is dropped instead of making the whole error unpicklable; the error then arrives as
  its real class (for example `ParamError`) with all its data, but without being catchable by that one type.
* `copy.copy` and `copy.deepcopy` use the same mechanism.

```python
import pickle
from simplibs.exception import ParamError

class Marker(Exception):    # at module level, so that the receiving process can import it
    pass

error = ParamError("bad", label="age", exception=Marker)
restored = pickle.loads(pickle.dumps(error))

isinstance(restored, Marker)        # -> True
str(restored) == str(error)         # -> True
```

**Requirements and limits**

* The real class and the marker classes must be importable in the worker and in the parent. Declare markers at
  module level, as you would anyway.
* A caught exception *instance* passed as `exception=e` is carried along, so it must itself be picklable, as for
  any exception chain. (`concurrent.futures` additionally replaces `__cause__` with the worker's traceback; the
  original instance remains available as `error.exception`.)
* `__traceback__` is never pickled (a Python rule for all exceptions).
* The inspected `value` is arbitrary data, so it may be unpicklable (a lock, a lambda, an open file, a connection).
  Such a value does not break the error: it travels as its `repr()` text, and the rendered message, which already
  shows it, is carried unchanged. On the receiving side `error.value` is then that text instead of the original
  object. A picklable value is never touched. `copy.copy()` and `copy.deepcopy()` follow the same rule.

Without this support, an error with an injected type raised in a worker would have been replaced in the parent by
a generic `PicklingError`, hiding the actual problem.

[▲ Back to top](#-table-of-contents)

---

### Subclass contract verification (`__init_subclass__`)

When you write your own exceptions (`class DatabaseConnectionError(SimpleException)`), a typo in a class-level
setting is easy to make, and ordinary Python classes show it only when that line runs. `SimpleException`
overrides the `__init_subclass__` hook and runs the `check_children_attributes` audit **when the class is
defined**, usually at import. An invalid subclass makes the application refuse to start, with precise remediation
steps.

#### The audits

1. **Anti-typo guard (strict whitelist):** Compares all public attributes defined on the subclass with the
   annotations of `SimpleExceptionData`. An unrecognized attribute (`contextt = ...` instead of `context = ...`)
   stops the import with the list of permitted attributes.
2. **Strict default value types:** Every class-level default must match the annotation of the parent. The check is
   done by the recursive evaluator `_type_matches`, which:
   * supports type unions (`str | UnsetType`, `str | tuple[str, ...] | None`),
   * checks a tuple together with its elements (`tuple[str, ...]` accepts only tuples of strings, so
     `problem = ("ok", 1)` is rejected when the class is defined, not at the first instantiation),
   * checks other parameterized generics (`list[int]`, `type[Exception]`) against their origin container only,
   * treats `Any` as an absolute match.

A mismatch raises a `SimpleExceptionInternalError` that names the offending attribute, the invalid type, the
expected type and how to resolve it.

```python
from simplibs.exception import SimpleException

class DatabaseConnectionError(SimpleException):
    contextt = "typo"                  # -> raises: an unknown attribute, `context` was meant

class BadLocation(SimpleException):
    get_location = "yes"               # -> raises: the default has the wrong type
```

[▲ Back to top](#-table-of-contents)

---

### `with_location_offset`

In modular code, middleware layers or API routers you often catch an exception in one place and raise it again in
another. Raised directly, the location lookup would point at your wrapper, which does not help the people who use
the application. `with_location_offset(offset=1)` moves the reported location further along the chain of relevant
frames that the exception captured when it was created.

**Parameters:**
* `offset` (*int*, default `1`): The number of relevant frames to move the reported location.

**Returns:**
* `SimpleException`: A **new** exception, identical to the original but with the moved location. The original is
  not changed.

**Raises:**
* Nothing of its own.

**Example usage:**
```python
from simplibs.exception import SimpleException

def safe_db_execute(query):
    try:
        raise ConnectionError("connection lost")        # stands for db.execute(query)
    except ConnectionError as err:
        exc = SimpleException("Database transaction failed", exception=err)
        raise exc.with_location_offset(1)               # one frame out, past this wrapper

def handler():
    safe_db_execute("SELECT 1")

try:
    handler()
except SimpleException as error:
    caught = error

caught.caller_info["function"]    # -> 'handler'
```

#### Offset calculation and immutability

The method does not change the active exception: it creates a clean, identical clone with an adjusted
`get_location` depth. The clone is a copy of the state, **not** a new call of the constructor, so it also works for
a subclass that declares its own `__init__` with another signature. It shares `value` and the other fields with the
original (nothing is copied or pickled), keeps the `add_note` notes (as an independent list) and links the same caught
exception as its `__cause__`.

* **`get_location` is disabled (`False` or `0`):** It stays disabled. Shifting is ignored, because the stack that
  would be needed no longer exists.
* **`get_location` is the default flag (`True` or `1`):** The offset is added to the baseline:
  `new_depth = 1 + offset`.
* **`get_location` is a custom integer depth:** `new_depth = current_depth + offset`.
* **Bounds:** the new depth is never lower than `1` (a negative offset cannot mute the location by accident), and
  a depth beyond the end of the chain resolves to the outermost relevant frame.

The clone does **not** scan the stack again. It receives the frame chain captured when the original exception was
created, selects the frame at the new depth (the real caller's source file and line), and compiles its report
again. Because the chain is fixed at creation, the result is the same wherever the offset is applied from.

[▲ Back to top](#-table-of-contents)

---

### `with_exception`

`exception=` adds parent types while an error is being created. `with_exception()` adds them to an error that already
exists, for example one raised by another library that should also be caught as your marker class.

**Parameters:**
* `exception` (*exception class or tuple of classes*): The types the error should also be caught as. Instances and
  other values are ignored.

**Returns:**
* `SimpleException`: A **new** exception. The original is not changed.

**Raises:**
* `SimpleExceptionInternalError`: When the types cannot share one class hierarchy with the error (for example
  `OSError` and `UnicodeDecodeError`).

**Example usage:**
```python
from simplibs.exception import ParamError

class MyLibraryError(Exception):
    pass

def check_age(age):
    if age < 0:
        raise ParamError("age must be positive", label="age", value=age)

try:
    try:
        check_age(-1)
    except ParamError as err:
        raise err.with_exception(MyLibraryError) from err.__cause__
except MyLibraryError as error:
    caught = error

isinstance(caught, ParamError)    # -> True
```

The copy has the same text, fields, reported location, `add_note` notes, `__cause__` and traceback, and it survives
`pickle` and `copy` like any other error of the library. Its `exception` attribute lists the added classes too.

[▲ Back to top](#-table-of-contents)

---

### `__str__` and `__repr__`

For standard logging frameworks, consoles and testing tools, `SimpleException` implements two magic methods.

* **`__str__(self) -> str`** returns the compiled text of the report (`self.rendered_message`). Whatever prints the
  exception (the interpreter, a testing framework, a log aggregator) shows the card or the log line.
* **`__repr__(self) -> str`** returns an unambiguous signature with the class name and the category key. It reads
  `self.__class__.__name__`, so it names the real class also for the runtime hybrids.

```python
from simplibs.exception import ParamError, SimpleException

class DatabaseConnectionError(SimpleException):
    error_name = "DB_CONNECTION_FAILED"

repr(DatabaseConnectionError())              # -> "<DatabaseConnectionError(error_name='DB_CONNECTION_FAILED')>"
repr(ParamError("x", exception=ValueError))  # -> "<ParamError(error_name='PARAM_ERROR')>"
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this class

| Error name | Card | Wraps | When |
|------------|------|-------|------|
| `INTERNAL_ERROR` | `SimpleExceptionInternalError` | | A subclass declares an unknown attribute or a default of the wrong type (at class definition), or `exception=` holds a combination that cannot be built. |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)
