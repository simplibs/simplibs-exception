from typing import Any, TYPE_CHECKING
# Outers
from ....SimpleExceptionSettings import SimpleExceptionSettings as S
# Annotations
if TYPE_CHECKING:
    from .....protocols import SimpleExceptionDataProtocol


def _is_valid(value: Any) -> bool:
    # A bool or a non-negative int; `bool` is an `int` subtype, so `True` / `False` pass as well
    return isinstance(value, (int, bool)) and value >= 0


def process_get_location(
    instance: "SimpleExceptionDataProtocol",
    value: Any,
) -> int | bool:
    """
    Processes the get_location parameter — returns the value, the class-level default, or the settings default.

    Args:
        instance: The instance being initialized (its class may declare a `get_location` default).
        value:    The provided value of the get_location parameter.

    Returns:
        int or bool — the provided value; otherwise the valid class-level default of the instance's class;
        otherwise S.GET_LOCATION.
    """
    if _is_valid(value):
        return value
    class_default = getattr(instance.__class__, "get_location", None)
    if _is_valid(class_default):
        return class_default
    return S.GET_LOCATION


_DESIGN_NOTES = """
# process_get_location

## Purpose
Processes the `get_location` parameter, which controls how deep in the call
stack to search for a relevant frame when reporting the exception location.

## Logic
Three levels, the first valid one wins (a valid value is a `bool` or a non-negative `int`):
1. the value passed in the call (`get_location=2`);
2. the default declared on the instance's class (`class MyError(SimpleException): get_location = 2`);
3. `S.GET_LOCATION` from the settings.
Everything else (`None`, `UNSET`, strings, negative numbers) counts as "not given" and moves on to the next level.
A negative depth has no meaningful frame; the settings validator rejects it, and a per-call value is treated like
every other invalid per-call value: it falls back instead of silently selecting an arbitrary frame.

## Why the dataclass default is `None`
`SimpleExceptionData.get_location` is `None` ("not set"), not `True`. With `True` here, level 2 could not tell a
subclass that declares a default from the library's own default, and a global `S.GET_LOCATION = False` could never
reach exceptions or data that did not pass the value. `None` at the base makes level 3 reachable.
The same pipeline serves exceptions (`SimpleException.__init__`) and bare data (`SimpleExceptionData.__post_init__`).

## Why a class-level default is allowed
`__init_subclass__` already validates a class-level `get_location` against the annotation, and the README promises
that the defaults a subclass declares are never lost. Before this function took the instance, the class-level value
was validated and then silently ignored.

## Notes
- `bool` is a subtype of `int` in Python, so `isinstance(True, int)` returns `True`. `(int, bool)` makes the intent
  more explicit.
- The function never raises an exception — see the general principle of normalisation methods.
"""
