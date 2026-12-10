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

## Why This File Exports Nothing
A re-export here would turn the attribute `core.SimpleException` from the module into the class of the same name,
and the same for the other two. The classes are therefore imported from their files, and the root of the library
re-exports the public ones.
"""
