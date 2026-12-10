import sys
from typing import Any


def reduce_exception(instance: Any) -> tuple:
    """Builds the pickle recipe of an exception: what to rebuild it from, and the state to restore afterwards.

    Returns:
        `(rebuild_exception, (host_class, extra_types), (attributes, args))` as expected from `__reduce__`.
        `extra_types` are the foreign exception types injected into a dynamic class; only types importable by
        name are kept, so the recipe never contains something that cannot be pickled or rebuilt elsewhere.
    """
    from .rebuild_exception import rebuild_exception

    runtime_cls = type(instance)

    # 1. A dynamic class cannot be pickled by name; its recipe (host class + injected types) is recorded on it.
    # `__dict__` is read on purpose: an inherited attribute would belong to a different class.
    host = runtime_cls.__dict__.get("_dynamic_host", runtime_cls)
    types = runtime_cls.__dict__.get("_dynamic_types", ())

    # 2. Keep only types that the receiving process can import by name (never local or dynamically created ones)
    def is_importable(candidate: type) -> bool:
        module = sys.modules.get(getattr(candidate, "__module__", ""))
        qualname = getattr(candidate, "__qualname__", "")
        if module is None or "<locals>" in qualname:
            return False
        found: Any = module
        for part in qualname.split("."):
            found = getattr(found, part, None)
            if found is None:
                return False
        return found is candidate

    kept_types = tuple(item for item in types if is_importable(item))

    # 3. The stored `exception` attribute can hold the same classes: filter it the same way. A caught instance is
    # always kept (its message and cause travel with it).
    attributes = dict(instance.__dict__)
    stored = attributes.get("exception")
    if stored is not None:
        entries = stored if isinstance(stored, tuple) else (stored,)
        kept = tuple(item for item in entries if isinstance(item, BaseException) or is_importable(item))
        attributes["exception"] = None if not kept else (kept[0] if len(kept) == 1 else kept)

    # 4. State: the attributes and the native `args` (they are not part of `__dict__`)
    return rebuild_exception, (host, kept_types), (attributes, instance.args)


_DESIGN_NOTES = """
# reduce_exception

## Purpose
Implements `__reduce__` for the exceptions of the library, so they survive `pickle`, `copy` and `deepcopy`.
This matters wherever an error crosses a process boundary: `multiprocessing`, `ProcessPoolExecutor`, joblib,
Celery, Dask. Without it, an error raised in a worker would be replaced in the parent process by a generic
`PicklingError`, hiding the very information the library exists to provide.

## Why the default mechanism was not enough
- **Dynamic classes:** an exception built with `exception=...` has a class created at runtime. It carries the same
  name as its host class but is a different object, so Python cannot find it by name and refuses to pickle it.
- **Wrong reconstruction:** the default recipe calls `cls(*args)` with `args == (rendered_message,)`. For the
  internal (dataclass) errors that put the rendered text into the first field, and the restored text differed
  from the original. For `SimpleException` it rendered the message a second time on the way.

## The recipe
`(rebuild_exception, (host_class, extra_types), (attributes, args))`:
1. the **host class** is the real, importable class (for a dynamic class it is recorded on the class itself);
2. the **extra types** are the foreign exception types that were injected (`ValueError`, a library marker, ...);
3. the **state** is a copy of `__dict__` (all fields, rendered message, stored frame chain, the caught
   exception instance) plus `args`. Nothing is recomputed on the other side: text and location are exactly
   the ones of the original.

## Safety filter
Only extra types that can be found again by their qualified name are kept (in the recipe and in the stored
`exception` attribute alike). A marker class defined inside a
function (`<locals>`) or created dynamically cannot be pickled by reference, so it is dropped from the recipe
instead of making the whole error unpicklable. The error then arrives as its host class (see `rebuild_exception`).
A caught exception *instance* is carried as it is, so it must itself be picklable, as for any exception chain.
"""
