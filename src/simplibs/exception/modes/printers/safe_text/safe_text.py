from typing import Any


def safe_text(value: Any, *, as_repr: bool = False) -> str:
    """Returns `str(value)` (or `repr(value)`), and never raises: a failing conversion becomes a short marker.

    An error report must not fail because of the thing it reports. The `__repr__` or `__str__` of a user object (or of
    a caught third-party exception) can raise or return a non-string, and the report is built inside the constructor
    of the exception, so such a failure would replace the real error with an unrelated one.

    Args:
        value:   Any object.
        as_repr: True for `repr(value)`, False (the default) for `str(value)`.

    Returns:
        The text, or `<repr() of TypeName failed: ErrorName>` / `<str() of TypeName failed: ErrorName>`.
    """
    try:
        return repr(value) if as_repr else str(value)
    except Exception as error:
        return f"<{'repr' if as_repr else 'str'}() of {type(value).__name__} failed: {type(error).__name__}>"


_DESIGN_NOTES = """
# safe_text

## Purpose
Turns any object into display text without ever raising. The printers call it wherever they show something that
belongs to the *user*: the inspected `value` (`repr`) and the message of a caught exception (`str`).

## Why It Exists
The message of an exception is built inside its constructor. A `__repr__` that raises (a half-initialized object, a
lazy proxy, a broken ORM row) or returns a non-string would make `ParamError(value=obj)` raise that unrelated error
instead of the real one, and the person debugging would never see the original problem. The marker names the type and
the error that was swallowed, so the cause of the missing text is still visible.

## Notes
- Only `Exception` is caught. `KeyboardInterrupt`, `SystemExit` and `GeneratorExit` must keep propagating.
- A `RecursionError` from a self-referencing structure is an `Exception` and is handled like the rest.
- `type(value).__name__` is used for the marker instead of `repr`, because the repr is exactly what just failed.
"""
