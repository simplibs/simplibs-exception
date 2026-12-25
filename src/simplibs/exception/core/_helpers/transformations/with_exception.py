from typing import TYPE_CHECKING, Any
from inspect import isclass
# Inners
from ..lifecycle.new_method.add_exception_type import add_exception_type
from ..lifecycle.pickling.restore_exception_state import restore_exception_state
from ..lifecycle.init_utils.normalize_exception import normalize_exception
# Annotations
if TYPE_CHECKING:
    from ....protocols import SimpleExceptionProtocol


def with_exception(
    instance: Any,
    exception: type[Exception] | tuple[type[Exception], ...] | None,
) -> "SimpleExceptionProtocol":
    """
    Creates a new exception instance that can also be caught as the given exception types.

    Use this when the error was already created by someone else (a rule, another library) and needs one more
    parent, typically a library marker class. Text, fields, location, cause and traceback stay as they are.
    Only exception classes are taken; instances and other values are ignored.
    """
    # 1. Keep the usable classes only: a caught instance would change the cause and the report of a finished error
    items = exception if isinstance(exception, (tuple, list)) else (exception,)
    added = tuple(item for item in items if isclass(item) and issubclass(item, Exception))

    # 2. The class with the new parents (cached; the current class when there is nothing new to inherit)
    cls: Any = add_exception_type(type(instance), added)

    # 3. Copy of the state; the notes list is copied so the two errors do not share it
    attributes = dict(instance.__dict__)
    if "__notes__" in attributes:
        attributes["__notes__"] = list(attributes["__notes__"])

    # 4. Keep the `exception` attribute in step with the parents
    stored = attributes.get("exception")
    stored_items = stored if isinstance(stored, tuple) else (stored,)
    attributes["exception"] = normalize_exception(cls, (*stored_items, *added))

    # 5. Clone without calling the constructor (a subclass may declare its own `__init__`)
    new_exc = cls.__new__(cls)
    restore_exception_state(new_exc, (attributes, instance.args))

    # 6. Carry over what Python keeps outside `__dict__`: an explicit `raise ... from`, the handled context
    # and the traceback. Setting `__cause__` sets `__suppress_context__`, so that flag is restored last.
    new_exc.__cause__ = instance.__cause__
    new_exc.__context__ = instance.__context__
    new_exc.__suppress_context__ = instance.__suppress_context__
    new_exc.__traceback__ = instance.__traceback__
    return new_exc


_DESIGN_NOTES = """
# with_exception

## Purpose
The implementation behind `SimpleException.with_exception()`. `exception=` adds parents while an error is being
created; this function adds them to an error that already exists, for code that receives a finished error from
somewhere else (for example a validation decorator that runs rules of another library).

## Why a Clone and Not a Changed `__class__`
Assigning `error.__class__` to a class built on the spot would leave a class without the pickle recipe, so the
error could no longer cross a process boundary. Building the class through `add_exception_type` records the recipe,
and the original object stays as it was.

## What Travels
All attributes and `args` (so the rendered text and the location are identical), the notes (as an own list), and
the Python links `__cause__`, `__context__`, `__suppress_context__` and `__traceback__`. With the traceback kept,
raising the copy still shows the frames where the original error was created.

## Only Classes
A caught instance in `exception=` also supplies the `Intercepted exception` block and the cause. A finished error
already has its text and cause, so instances are ignored here, like every other unusable value.

## Limits
- A subclass that keeps data in `__slots__` does not get them copied (the same holds for `pickle` and
  `with_location_offset`).
- Types that cannot share one class hierarchy raise `SimpleExceptionInternalError`, as in the constructor.
"""
