from typing import TYPE_CHECKING, Any
from inspect import isclass
# Annotations
if TYPE_CHECKING:
    from .....protocols import SimpleExceptionDataProtocol


def normalize_exception(
    instance: "SimpleExceptionDataProtocol | type",
    value: Any,
    attr: str = "exception"
) -> Any:
    """
    Normalizes the `exception` parameter into one canonical, minimal form.

    Accepts an exception class, a caught exception instance, or a tuple/list of those. Everything usable is merged
    with the class-level default (a class or a tuple of classes, which comes first), de-duplicated and reduced to
    the smallest set that still describes the same hierarchy. Unusable values are ignored (defensive fallback to
    what remains).

    Args:
        instance: The exception instance whose class provides the default, or the class itself.
        value:    The per-call value (class, instance, tuple/list of those, or anything else).
        attr:     Name of the class-level default attribute.

    Returns:
        None when nothing usable remains; the single item (class or instance) when exactly one remains;
        otherwise a tuple of items (classes plus at most one caught instance).
    """
    owner = instance if isclass(instance) else instance.__class__

    # 1. Collect the usable items: the class-level default first, then the per-call value(s)
    # The class-level default may be one class or a tuple of classes: flatten it so it merges like the per-call value
    default = getattr(owner, attr, None)
    candidates: list[Any] = list(default) if isinstance(default, (tuple, list)) else [default]
    candidates.extend(value if isinstance(value, (tuple, list)) else [value])
    usable = [
        item for item in candidates
        if isinstance(item, Exception) or (isclass(item) and issubclass(item, Exception))
    ]

    # 2. Only the first caught instance keeps its message; later instances contribute their class only.
    # Identical entries are kept once.
    flat: list[Any] = []
    has_instance = False
    for item in usable:
        if isinstance(item, Exception):
            if has_instance:
                item = type(item)
            else:
                has_instance = True
        if not any(item is known for known in flat):
            flat.append(item)

    # 3. Drop classes that are redundant: a class that is the same as, or a superclass of, any other entry's class
    # adds nothing (catching the more specific entry already catches it)
    def class_of(entry: Any) -> type:
        return type(entry) if isinstance(entry, Exception) else entry

    reduced = [
        item for index, item in enumerate(flat)
        if not (
            isclass(item)
            and any(position != index and issubclass(class_of(other), item) for position, other in enumerate(flat))
        )
    ]

    # 4. Canonical output form
    if not reduced:
        return None
    if len(reduced) == 1:
        return reduced[0]
    return tuple(reduced)


_DESIGN_NOTES = """
# normalize_exception

## Purpose
Turns whatever the caller passed as `exception=` into one canonical form, so that every consumer (the class
factory in `__new__`, the attribute stored in `__init__`, the renderers) sees exactly the same thing.

## Accepted input
- an exception **class** (`ValueError`): drives MRO injection so the new error can also be caught as that type;
- a caught exception **instance** (`except ValueError as e:` -> `exception=e`): same, and additionally its message
  is rendered as the `Intercepted exception` block and it becomes the `__cause__`;
- a **tuple/list** of the above (`exception=(MyLibraryError, e)`): the way to make one error catchable by
  several types at once (for example a per-library marker class plus a standard type).
Anything else (strings, numbers, non-exception classes) is ignored, as for every other parameter of the library.

## Merge with the class-level default
The class default is no longer replaced by a per-call value: both are combined, default first. A subclass that
declares `exception = ValueError` therefore stays catchable as `ValueError` even when a call adds a marker class.
The class-level default may also be a **tuple of classes** (`exception = (MyLibraryError, ValueError)`): it is
flattened and merged like a per-call tuple, so a library can declare its marker once on a base class. A caught
instance is not accepted there (every error of the class would share it); the subclass check rejects it.
Feeding an already merged value back in (what `with_location_offset` does) changes nothing: entries are unique.

## Reduction rules
1. Identical entries are kept once.
2. At most one caught instance keeps its message and acts as the cause. Further instances contribute only their
   class.
3. A class that equals or is a superclass of another entry's class is dropped (`Exception` + `ValueError` ->
   `ValueError`; an instance `ValueError("x")` makes the class `ValueError` redundant). This also removes the
   inheritance-order trap that Python's MRO linearization would otherwise raise.

## Output form
`None` (nothing), the single entry (unchanged from the original single-value behavior), or a tuple. Callers that
need the caught instance use `find_caught_exception`.
"""
