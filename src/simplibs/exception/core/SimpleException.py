from typing import Any, Self, cast
from simplibs.sentinels import UNSET
# Inners
from .SimpleExceptionData import SimpleExceptionData
from ._helpers.lifecycle.pickling.reduce_exception import reduce_exception
from ._helpers.lifecycle.pickling.restore_exception_state import restore_exception_state
from ._helpers.lifecycle.init_utils import (
    find_caught_exception,
    normalize_string,
    normalize_strings,
    normalize_exception,
    normalize_bool,
    process_get_location,
    process_skip_locations,
    assemble_message
)
from ._helpers.lifecycle.init_subclass import check_children_attributes
from ._helpers.lifecycle.new_method import add_exception_type
from ._helpers.tracing import with_location_offset as _with_location_offset
from ._helpers.transformations import with_exception as _with_exception

class SimpleException(SimpleExceptionData, Exception):
    """Structured runtime exception engine optimized for the Simple ecosystem."""

    # -------------------------------------------------------------------------
    # __init__ — attribute assignment and message assembly
    # -------------------------------------------------------------------------

    def __init__(
        self,
        message: str | None = None,
        *,
        value: Any = UNSET,
        label: str | None = None,
        expected: str | None = None,
        problem: str | tuple[str, ...] | list[str] | None = None,
        context: str | tuple[str, ...] | list[str] | None = None,
        how_to_fix: str | tuple[str, ...] | list[str] | None = None,
        error_name: str | None = None,
        exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None = None,
        get_location: bool | int | None = None,
        skip_locations: tuple[str, ...] | str | None = None,
        oneline: bool | None = None,
    ) -> None:
        # --- Core metadata ---
        self.error_name = normalize_string(self, error_name, "error_name")
        self.exception = normalize_exception(self, exception)

        # --- Inspected value ---
        self.value = value
        self.label = normalize_string(self, label, "label")

        # --- Exception description ---
        self.expected = normalize_string(self, expected, "expected")
        self.message = normalize_string(self, message, "message")
        self.problem = normalize_strings(self, problem, "problem")
        self.context = normalize_strings(self, context, "context")

        # --- Actionable remediation ---
        self.how_to_fix = normalize_strings(self, how_to_fix, "how_to_fix")

        # --- Location metadata options ---
        self.get_location = process_get_location(self, get_location)
        self.skip_locations = process_skip_locations(self, skip_locations)

        # --- Layout overrides ---
        self.oneline = normalize_bool(self, oneline, "oneline")

        # --- Compile the visual terminal text footprint ---
        self.rendered_message = assemble_message(self, self.oneline)

        # --- Initialize Exception base class, bypassing dataclass __init__ in MRO ---
        Exception.__init__(self, self.rendered_message)

        # --- Link a caught exception as the direct cause (the effect of `raise ... from e`) ---
        # An explicit `raise ... from None` / `from other` at the raise site still overrides this link.
        caught = find_caught_exception(self.exception)
        if caught is not None:
            self.__cause__ = caught

    # -------------------------------------------------------------------------
    # Dunder methods
    # -------------------------------------------------------------------------

    def __new__(
        cls,
        *args: Any,
        exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None = None,
        **kwargs: Any
    ) -> Self:
        """
        Dynamically injects foreign exception types into the class ancestors (MRO) if provided.

        `exception` may be a class, a caught instance or a tuple of those; it is merged with the class-level
        default. Unusable values are ignored and incompatible combinations raise a clear internal error.

        The allocator is looked up in the MRO of the resolved (possibly dynamic) class, not of
        the original `cls`, so foreign types with their own C layout (e.g. OSError family)
        are allocated by their native `__new__`.
        """
        resolved_cls = add_exception_type(cls, exception)
        # noinspection PyTypeChecker
        return super(SimpleException, resolved_cls).__new__(resolved_cls)

    def __init_subclass__(
        cls,
        **kwargs: Any
    ) -> None:
        """
        Validates the contract of concrete subclasses during definition to catch syntax typos early.
        """
        super().__init_subclass__(**kwargs)
        check_children_attributes(SimpleExceptionData, cls)

    def __str__(self) -> str:
        """
        Returns the fully compiled visual layout string block representation of the exception.
        """
        return self.rendered_message

    def __repr__(self) -> str:
        """
        Returns an unambiguous engineering string representation containing the class identity.
        """
        return f"<{self.__class__.__name__}(error_name={self.error_name!r})>"

    # -------------------------------------------------------------------------
    # Pickle / copy support
    # -------------------------------------------------------------------------

    def __reduce__(self) -> tuple:
        """
        Pickle recipe: rebuilds the real class (merging injected types back in when possible) and restores the state.
        """
        return reduce_exception(self)

    def __setstate__(self, state: tuple) -> None:
        """
        Restores the attributes, `args` and the `__cause__` link captured by `__reduce__`.
        """
        restore_exception_state(self, state)

    # -------------------------------------------------------------------------
    # Transformators
    # -------------------------------------------------------------------------

    def with_location_offset(
        self, offset: int = 1
    ) -> Self:
        """
        Spawns a modified clone of this exception with an adjusted file-tracking stack lookup depth.
        """
        return cast(Self, _with_location_offset(self, offset))

    def with_exception(
        self,
        exception: type[Exception] | tuple[type[Exception], ...] | None,
    ) -> Self:
        """
        Spawns a copy of this exception that can also be caught as the given exception types.
        """
        return cast(Self, _with_exception(self, exception))


_DESIGN_NOTES = """
# SimpleException

## Purpose
The primary, executable operational component of the error framework. It merges the pure 
data state storage of `SimpleExceptionData` with the native python control-flow capabilities 
of `Exception`. It orchestrates dynamic type interception, subclass safety audits, 
and text output generation.

## Separation of Concerns (Role Architecture)
- **Data & Serialization (`SimpleExceptionData`)**: Acts as the passive data model. It owns the parameters, 
  lazy property caching, and public analytics state exporters (`to_dict()`, `to_json()`).
- **Runtime & Execution (`SimpleException`)**: Acts as the active execution manager. It normalizes inputs, 
  assembles the final rendering block layout, controls inheritance, and provides runtime mutation tools.

## Initialization Lifecycle & MRO Management
1. **Dynamic MRO Mutation (`__new__`)**: Before allocation occurs, `__new__` checks for intercepted exception signatures. 
   If one exists, it mutates the class graph dynamically so that standard `except CapturedError:` hooks trigger seamlessly.
2. **Subclass Typos Guard (`__init_subclass__`)**: Runs at compile/import time to prevent developers from defining illegal 
   properties on custom sub-exceptions, catching naming errors before production execution.
3. **MRO Intercept Bypass**: Dataclasses automatically generate an `__init__` that resets fields. `SimpleException.__init__` 
   explicitly overrides this, normalizes properties via `init_utils`, and bypasses dataclass initialization by 
   directly invoking `Exception.__init__(self, self.rendered_message)`.

## Allocation via the Resolved Class (`__new__`)
`__new__` looks up the next allocator with `super(SimpleException, resolved_cls)`, not with the
zero-argument `super()`. The zero-argument form searches the MRO of the original `cls`, where the
injected foreign type is not present, and ends up at `Exception.__new__`. For types sharing the
plain `BaseException` layout (`ValueError`, `KeyError`, ...) that is harmless. For types with their
own C layout (`OSError`, `FileNotFoundError`, `PermissionError`, ...) CPython rejects it with
"Exception.__new__(X) is not safe, use OSError.__new__()". Searching the MRO of `resolved_cls`
selects the allocator that matches the layout of the instance actually being created.
Without an injected type (`resolved_cls is cls`) the behaviour is identical to before.
Note: `errno`, `strerror` and `filename` stay `None` — the constructor is `SimpleException.__init__`,
not `OSError.__init__`.

## Return Types (`Self`)
`__new__`, `with_location_offset()` and `with_exception()` are annotated with `Self`. A type checker takes the type of
`ParamError(...)` from the annotation of `__new__` (Pyright does, mypy does not at the call), so a protocol there made
every `raise` of the library an "invalid exception class": a protocol does not derive from `BaseException`. The same
held for the two transformators, in both checkers. The classes built by `add_exception_type` are subclasses of the
called class, so `Self` is true at run time too. The two helpers are typed with the protocol, hence the `cast`.

## Environment Magic Hooks
- **`__str__`**: Controls the text stream interface. It maps directly to `self.rendered_message`, causing terminals, 
  test frameworks, and traceback loggers to print the cleanly structured formatting panel natively.
- **`__repr__`**: Delivers a concise developer signature. It references `self.__class__.__name__` ensuring that 
  even dynamically generated virtual class paths reveal their runtime categories accurately during inspection.

## Transformative Re-raising
The `with_location_offset()` method allows wrappers or catch-and-raise middleware patterns to offset the 
file lookup boundary. It clones the current error structure with increased inspection depth, ensuring that the 
rendered output points directly to the real application layer code rather than internal routing blocks.

The `with_exception()` method serves the same kind of middleware: it returns a copy of a finished error with further
parent types (usually a library marker class), with the same text, location and traceback.
"""