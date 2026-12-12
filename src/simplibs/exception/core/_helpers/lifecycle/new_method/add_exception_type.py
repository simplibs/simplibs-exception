from typing import TypeVar, cast
# Outers
from ....SimpleExceptionSettings import SimpleExceptionSettings as S
from ...internal_exceptions import SimpleExceptionInternalError
# Inners
from ..init_utils.normalize_exception import normalize_exception
# Annotations
T = TypeVar("T", bound=BaseException)


def add_exception_type(
    cls: type[T],
    exception: object = None,
) -> type[T]:
    """
    Resolves the runtime class layout that should be instantiated.

    If additional foreign exception types are requested (one class, one instance or several of them, merged with
    the class-level default), a cached dynamic subclass combining all inheritance trees (MRO) is returned to
    support native language constructs like isinstance() or try/except blocks. Otherwise, the original class
    blueprint is returned unchanged.

    Raises:
        SimpleExceptionInternalError: If the requested types cannot share one class hierarchy
            (for example two builtin exceptions with different C-level layouts, like OSError and UnicodeDecodeError).
    """
    # 1. Normalize: merges the class-level default with the per-call value, drops unusable and redundant entries
    normalized = normalize_exception(cls, exception)
    if normalized is None:
        return cls
    items = normalized if isinstance(normalized, tuple) else (normalized,)

    # 2. Reduce every entry to its class; skip what the host class already inherits
    types: list[type] = []
    for item in items:
        item_type = type(item) if isinstance(item, BaseException) else item
        # noinspection PyTypeChecker
        if issubclass(cls, item_type) or item_type in types:
            continue
        types.append(item_type)

    # 3. Nothing new to inherit -> keep the original class blueprint
    if not types:
        return cls

    # 4. High-performance class memory cache execution
    cache_key = (cls, *types)
    # noinspection PyProtectedMember
    dynamic_cls_cache = S._dynamic_cls_cache

    if cache_key not in dynamic_cls_cache:
        # A dynamic class is never importable by name, so it records how it was built (host + injected types).
        # Pickling uses this recipe. Building on top of an already dynamic class keeps pointing at the real host.
        # `__dict__` is read on purpose: an inherited attribute would describe a different class.
        host = cls.__dict__.get("_dynamic_host", cls)
        recipe_types = cls.__dict__.get("_dynamic_types", ()) + tuple(types)
        try:
            dynamic_cls_cache[cache_key] = cast(
                type[T],
                type(
                    cls.__name__,
                    (cls, *types),
                    {
                        # Keep the identity of the host class, so tracebacks and logs name the real class and module
                        "__module__": cls.__module__,
                        "__qualname__": cls.__qualname__,
                        "_dynamic_host": host,
                        "_dynamic_types": recipe_types,
                    },
                )
            )
        except TypeError as error:
            raise SimpleExceptionInternalError(
                label="exception",
                value=tuple(types),
                expected="exception types that can share one class hierarchy with the raised class",
                problem=(
                    f"{cls.__name__} cannot be combined with "
                    f"{', '.join(item.__name__ for item in types)}."
                ),
                how_to_fix=(
                    "Pass fewer exception types, or only types that derive from plain Exception.",
                    "Builtin exceptions with their own C-level layout (e.g. OSError and UnicodeDecodeError) "
                    "cannot be mixed in one class.",
                    "Per-library marker classes should be declared as: class MyLibraryError(Exception): pass",
                ),
                # The original `TypeError` is shown as the intercepted exception in the message ...
                exception=error,
            ) from error  # ... and is the explicit `__cause__`, so tracebacks say "direct cause", not "during handling"

    # 5. Return the finalized runtime class from the cache
    # noinspection PyTypeChecker
    return dynamic_cls_cache[cache_key]


_DESIGN_NOTES = """
# add_exception_type

## Purpose
The class factory behind `exception=`. It lets one raised error be caught by several unrelated types at the same
time, using only native Python constructs (`isinstance`, `except`), by building a small cached subclass whose
bases are the host class plus the requested exception types.

## Flow
1. `normalize_exception` produces the canonical set (class-level default merged with the per-call value,
   unusable entries ignored, redundant classes removed).
2. Each entry is reduced to its class; classes the host already inherits are skipped.
3. If nothing new is left, the host class is returned unchanged (no dynamic class, no cache entry).
4. Otherwise a dynamic subclass `type(cls.__name__, (cls, *types), ...)` is created once and cached under the key
   `(cls, *types)`. Because the host class comes first, its methods and attributes always win.

## Identity of the dynamic class
The dynamic class copies `__module__` and `__qualname__` of the host class. Without that, `type()` records the
module that *called* it, and every traceback shows the class as
`simplibs.exception.core._helpers.lifecycle.new_method.add_exception_type.ParamError`.
(Pickling such classes is a separate topic: they are not importable by name.)

## Use case: catching by library
A library defines one tiny marker class (`class SimplibsValidationError(Exception): pass`) and passes it with every
error it raises: `ParamError(..., exception=SimplibsValidationError)`. Callers can then catch the whole library
with `except SimplibsValidationError`, while the shared, categorized classes (`ParamError`, ...) still work. One
marker per library replaces a whole parallel tree of exception classes.

## Failure mode
Some combinations cannot exist: two builtin exceptions with different C-level layouts (`OSError` with
`UnicodeDecodeError`) or a requested type that is a subclass of the host class itself. Python reports this as a
bare `TypeError` from `type()`. It is converted into a `SimpleExceptionInternalError` that names the host class,
the types and what to do. Nothing is cached for a failed combination.

## Pickle recipe
Each dynamic class stores `_dynamic_host` (the real class it was built from) and `_dynamic_types` (the injected
types) in its own namespace. Python cannot pickle the dynamic class by name, so `reduce_exception` uses this recipe
and `rebuild_exception` rebuilds the class on the other side. Building on top of an already dynamic class keeps
the recipe pointing at the real host with all types accumulated.

## Caching
The cache lives in `SimpleExceptionSettings._dynamic_cls_cache` (a class-level dictionary that
`SimpleExceptionSettings.reset()` empties). The key is the tuple `(cls, *types)`, so every distinct combination,
in the given order, is built once.
"""
