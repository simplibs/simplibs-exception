from .rebuild_exception import rebuild_exception
from .reduce_exception import reduce_exception
from .restore_exception_state import restore_exception_state

__all__ = [
    "rebuild_exception",
    "reduce_exception",
    "restore_exception_state",
]


_DESIGN_NOTES = """
# Pickling Sub-Package

## Purpose
Lets the exceptions of the library cross process boundaries (`pickle`, `copy`, `deepcopy`) without losing their
message, fields, location, caught exception or, where possible, their dynamically injected types.

## Exported Registry

| Component                 | Type     | Description                                                                          |
| :------------------------ | :------- | :----------------------------------------------------------------------------------- |
| `reduce_exception`        | Function | Builds the pickle recipe (`__reduce__`): host class, importable extra types, state.   |
| `rebuild_exception`       | Function | Recreates a blank exception of the right class, with a fallback to the host class.    |
| `restore_exception_state` | Function | Fills the blank exception with the pickled state and re-links its `__cause__`.        |
"""
