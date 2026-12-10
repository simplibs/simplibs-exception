from typing import Any


def find_caught_exception(value: Any) -> Exception | None:
    """Returns the caught exception instance held by a normalized `exception` value, or None.

    Args:
        value: A normalized `exception` value: None, a class, an instance or a tuple of those.

    Returns:
        The first exception instance found, or None when only classes (or nothing) are present.
    """
    items = value if isinstance(value, (tuple, list)) else (value,)
    return next((item for item in items if isinstance(item, Exception)), None)


_DESIGN_NOTES = """
# find_caught_exception

## Purpose
`exception` can hold nothing, a class, a caught instance or a tuple mixing classes with one instance.
Several places need only "the caught instance, if any" (the `__cause__` link, the debug snapshot).
This tiny helper answers that question in one place, so none of them has to know the storage shape.

## Notes
- Never raises; returns None when there is no instance.
- A bare class is not a "caught" exception: it carries no message and only drives MRO injection.
"""
