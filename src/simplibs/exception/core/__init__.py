_DESIGN_NOTES = """
# Core Package

## Purpose
The three classes everything else is built on, and the private machinery behind them: `SimpleException` (the
exception itself), `SimpleExceptionData` (its state as a plain dataclass) and `SimpleExceptionSettings` (the global
defaults and their validation).

## Internal Components Registry

| Component                 | Type        | Description                                                                              |
| :------------------------ | :---------- | :--------------------------------------------------------------------------------------- |
| `SimpleException`         | Class       | The exception: builds the message, injects the extra types, links the caught exception.  |
| `SimpleExceptionData`     | Dataclass   | The state: fields, defaults, the location lookup and the serializers.                    |
| `SimpleExceptionSettings` | Class       | Global defaults (`MESSAGE_MODE`, `GET_LOCATION`, the blacklists, ...) behind a metaclass. |
| `_helpers/`               | Sub-package | Lifecycle, tracing, serialization, settings validation and the internal errors.          |

## Layers and the Two Upward Imports
The packages are layered `protocols` < `modes` < `core` < `exceptions` < `tools` < `testing`; a layer imports only from
the layers to its left. `core` builds its message through a mode, so `core` -> `modes` is the normal direction. Two imports
go the other way, from `modes` up into `core`: `ModeBase` raises the library's own `SimpleExceptionModeError` for invalid
data, and `print_value_with_type` reads `VALUE_TRUNCATION_LENGTH` from the settings (a lazy import inside the function).
That is a cycle between the two folders, not between files, and it works because this file exports nothing (below), the
module-level import order is fixed, and the second import is lazy. `tests/test_architecture.py` checks the layers and
lists exactly these two imports in `ALLOWED_UPWARD`, so a third one fails the test instead of silently growing the cycle.
Removing the cycle for real would change the public behavior of `ModeBase.render(validate=True)` or the error messages
(a 2.0 change), so it is deliberately left.

## Why This File Exports Nothing
A re-export here would turn the attribute `core.SimpleException` from the module into the class of the same name,
and the same for the other two. The classes are therefore imported from their files, and the root of the library
re-exports the public ones.
"""
