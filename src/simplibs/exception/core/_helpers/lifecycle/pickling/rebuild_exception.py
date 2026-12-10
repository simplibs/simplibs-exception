from typing import Any


def rebuild_exception(host: type, types: tuple[type, ...] = ()) -> Any:
    """Recreates an empty exception of the right runtime class; its state is restored right afterwards.

    The extra types are merged back into a dynamic class (the same cached class as in the original process when
    it already exists). When that is impossible, the host class itself is used.

    Args:
        host:  The real, importable exception class.
        types: Foreign exception types that were injected into the original dynamic class.

    Returns:
        A blank instance (no constructor call, nothing rendered): `__setstate__` fills it in.
    """
    runtime_cls = host
    if types:
        from ..new_method.add_exception_type import add_exception_type

        try:
            runtime_cls = add_exception_type(host, types)
        except Exception:
            # Fallback: the types cannot be combined here. The error stays complete (message, fields, location)
            # and keeps its host class; only catchability by the extra types is lost.
            runtime_cls = host

    return runtime_cls.__new__(runtime_cls)


_DESIGN_NOTES = """
# rebuild_exception

## Purpose
The callable named in the pickle recipe (see `reduce_exception`). It decides which class the unpickled exception
has, and allocates it *without* calling `__init__`: rendering, location lookup and normalization already happened
in the original process, and their results travel in the state.

## Full restore, with a safety net
1. **Preferred:** the injected types are merged back into a dynamic class through `add_exception_type`, so the
   unpickled error is still catchable by every type the original was (`except SimplibsValidationError`,
   `except ValueError`, ...). The class is cached, so repeated unpickling costs nothing.
2. **Fallback:** if the combination fails in this process, the host class is used. Message, fields, location and the
   caught exception are all preserved; only catchability by the extra types is lost. Failing to rebuild must never
   turn a useful error into a crash in the receiving process.

## Requirements
The host class and the extra types must be importable in the receiving process (module-level classes, which is how
libraries declare them). The recipe only ever contains types that were importable when pickling.
"""
