# 📚 `exception/exceptions` — A shared tree of errors

Every simplibs library eventually needs the same general errors: a bad parameter, a missing resource, an
object used before it was initialized. This folder defines them once, as one categorized tree of classes that
every library imports instead of redefining its own, with slightly different names and shapes.

```python
from simplibs.exception import ParamError

def set_age(age):
    if age < 0:
        raise ParamError(label="age", expected="a non-negative integer", value=age)

set_age(-1)    # -> raises: a PARAM_ERROR card
```

Every class here is a `SimpleException`: it takes the same parameters, and its default `error_name` is the
`UPPER_SNAKE_CASE` name of the class, ending in `_ERROR`. A per-call `error_name=` still overrides it.

| You want to report … | Use |
|----------------------|-----|
| a value or input that is invalid | `ValidationError`, or `ParamError` for a parameter |
| an object or system in the wrong state | `StateError`, or `InitializationError` / `ConfigurationError` |
| a resource that is missing, taken or locked | `ResourceError`, or `NotFoundError` / `AlreadyExistsError` / `AccessError` |
| an operation that failed while running | `OperationError` |
| a value that cannot be converted | `ConversionError` |
| a dependency that is missing or incompatible | `DependencyError` |

## A note on the root, `SimpleError`

Every class in this folder inherits, directly or indirectly, from `SimpleError`, which itself inherits from
`SimpleException`. `SimpleError` is never raised directly and carries no logic: it exists so that code can tell
"one of the ecosystem's categorized exceptions" from a bare `raise SimpleException(...)` used as an ad-hoc marker.

## A note on categories and folders

Each failure domain has one general root class (`ValidationError`, `StateError`, `ResourceError`) and, where a
specific scenario recurs often enough, one or more subclasses of it (`ParamError` under `ValidationError`). Raise
the root only when no specialization fits. Each category lives in its own sub-package (`validations_errors/`,
`state_errors/`, `resource_errors/`, `operation_errors/`, `conversion_errors/`, `dependency_errors/`), so related
classes stay together. Some categories also ship a `builders/` sub-package with a factory function, but only where
the message needs logic beyond rearranging constructor arguments; see
[`build_validation_error`](README_BUILD_VALIDATION_ERROR.md). Most classes only declare their default `error_name`.

---

## 🧭 Table of Contents

* [The error tree](#the-error-tree)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../README.md#-exceptions--a-shared-tree-of-errors)

---

### The error tree

The thirteen classes, their parents and the default `error_name` that each one prints:

```text
SimpleException
└── SimpleError                               ERROR
    ├── ValidationError                       VALIDATION_ERROR
    │   └── ParamError                        PARAM_ERROR
    ├── StateError                            STATE_ERROR
    │   ├── InitializationError               INITIALIZATION_ERROR
    │   └── ConfigurationError                CONFIGURATION_ERROR
    ├── ResourceError                         RESOURCE_ERROR
    │   ├── NotFoundError                     NOT_FOUND_ERROR
    │   ├── AlreadyExistsError                ALREADY_EXISTS_ERROR
    │   └── AccessError                       ACCESS_ERROR
    ├── OperationError                        OPERATION_ERROR
    ├── ConversionError                       CONVERSION_ERROR
    └── DependencyError                       DEPENDENCY_ERROR
```

| Class | Parent | Default `error_name` | Description |
|-------|--------|----------------------|-------------|
| `SimpleError` | `SimpleException` | `ERROR` | Root of all named, categorized exceptions. Never raised directly. |
| `ValidationError` | `SimpleError` | `VALIDATION_ERROR` | A value or input failed to satisfy a required condition. |
| `ParamError` | `ValidationError` | `PARAM_ERROR` | A function or constructor parameter failed validation. |
| `StateError` | `SimpleError` | `STATE_ERROR` | An object or system is not in the state a given operation requires. |
| `InitializationError` | `StateError` | `INITIALIZATION_ERROR` | An object or system was used before it was properly initialized. |
| `ConfigurationError` | `StateError` | `CONFIGURATION_ERROR` | Required configuration is missing or invalid. |
| `ResourceError` | `SimpleError` | `RESOURCE_ERROR` | A problem occurred while working with an identifiable resource. |
| `NotFoundError` | `ResourceError` | `NOT_FOUND_ERROR` | A requested resource does not exist. |
| `AlreadyExistsError` | `ResourceError` | `ALREADY_EXISTS_ERROR` | A resource could not be created because it already exists. |
| `AccessError` | `ResourceError` | `ACCESS_ERROR` | A resource exists but cannot be accessed due to missing permissions or a lock. |
| `OperationError` | `SimpleError` | `OPERATION_ERROR` | A runtime operation or process failed while executing. |
| `ConversionError` | `SimpleError` | `CONVERSION_ERROR` | A value could not be converted from one type or format to another. |
| `DependencyError` | `SimpleError` | `DEPENDENCY_ERROR` | A required dependency is missing, incompatible, or failed to load. |

**Example usage:**
```python
from simplibs.exception import NotFoundError, ParamError, SimpleError

USERS = {1: "Ada"}

def get_user(user_id):
    if user_id < 0:
        raise ParamError(label="user_id", expected="a non-negative integer", value=user_id)
    if user_id not in USERS:
        raise NotFoundError(label="user", expected=f"a user with id {user_id}")
    return USERS[user_id]

get_user(1)                           # -> 'Ada'
get_user(-1)                          # -> raises: a PARAM_ERROR card
get_user(7)                           # -> raises: a NOT_FOUND_ERROR card
issubclass(NotFoundError, SimpleError)    # -> True
NotFoundError.error_name                  # -> 'NOT_FOUND_ERROR'
```

**Under the hood:**
```python
class ValidationError(SimpleError):
    error_name: str = "VALIDATION_ERROR"


class ParamError(ValidationError):
    error_name: str = "PARAM_ERROR"
```

> 💡 A class here is only a name and a default `error_name`; everything else is inherited from `SimpleException`.

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

These classes **are** the errors: raising them is their whole purpose, and the folder raises no cards of its own.
The errors that the library itself raises when it is misused are listed in the main README, in
[Exceptions](../../README.md#-exceptions).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-exceptions--a-shared-tree-of-errors)
