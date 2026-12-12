from dataclasses import dataclass
# Outers
from ...SimpleExceptionData import SimpleExceptionData


@dataclass(eq=False)
class SimpleExceptionInternalError(SimpleExceptionData, Exception):
    """Internal library exception — no validation, direct output only."""

    # Core identification override
    error_name: str = "INTERNAL_ERROR"

    # --- REFERENCE PAYLOAD MATRIX (Quick declarative reference) ---
    # The attributes below are inherited from SimpleExceptionData.
    # Included as comments for instant developer visibility into available fields:
    #
    # value: Any = UNSET
    # label: str | None = None
    # expected: str | None = None
    # problem: tuple[str, ...] | str | None = None
    # context: tuple[str, ...] | str | None = None
    # how_to_fix: tuple[str, ...] | str | None = None

    def __reduce__(self) -> tuple:
        """Pickle recipe shared with SimpleException (the default one rebuilt the error with the wrong fields)."""
        # Imported at call time: the lifecycle package imports this module, so a top-level import would be circular.
        from ..lifecycle.pickling.reduce_exception import reduce_exception

        return reduce_exception(self)

    def __setstate__(self, state: tuple) -> None:
        """Restores the attributes and `args` captured by `__reduce__`."""
        from ..lifecycle.pickling.restore_exception_state import restore_exception_state

        restore_exception_state(self, state)

    def __post_init__(self):
        # An internal error always shows where the library was misused, so it does not follow the user's mute
        # (`S.GET_LOCATION = False`): an unset `get_location` becomes True instead of the settings value.
        if self.get_location is None:
            self.get_location = True

        # 1. Hide the library's own frames from the location lookup (same merge as for SimpleException), so the
        # reported location is the user's code that triggered the error, not a line inside the library.
        # Imported at call time: a top-level import would close an import cycle.
        # The location is a nicety: if the merge itself ever fails, it must not mask the real internal failure.
        from ..lifecycle.init_utils.process_skip_locations import process_skip_locations

        try:
            self.skip_locations = process_skip_locations(self, self.skip_locations)
        except Exception:
            pass

        # 2. Render the message via PRETTY mode singleton
        from ....modes import PRETTY

        rendered_message = PRETTY.render(self, validate=False)

        # 3. Pass the formatted message to the native Exception layer.
        # Calling Exception.__init__ directly guarantees that even with dynamic
        # multi-inheritance shifts, the core string remains uncorrupted.
        Exception.__init__(self, rendered_message)


_DESIGN_NOTES = """
# SimpleExceptionInternalError

## Purpose
The base internal exception of the library — completely isolated from public `SimpleException` 
execution lifecycles. It inherits directly from `SimpleExceptionData` and Python's native `Exception`, 
relying only on the core `PRETTY` mode singleton for formatting.

## Isolation and Lazy Injection Pipeline
The `PRETTY` mode engine is imported lazily inside `__post_init__` to cut off circular dependency chains. 
Because `SimpleExceptionInternalError` resides inside the core internal logic block, a top-level import 
of the public mode matrix would trigger an infinite initialization loop.

The renderer is explicitly executed via `.render(self, validate=False)`:
- **Performance & Safety**: Internal errors are constructed by core library logic where data attributes 
  are structurally trusted. Skipping validation eliminates redundant overhead.
- **Loop Breaking**: Active validation would attempt to trigger protocol checks, re-importing internal 
  dependencies and causing a circular loop even through lazy evaluation layers.

The `PRETTY` mode layout is hardcoded by design. Internal subsystems must generate a predictable, 
bulletproof rich text matrix regardless of the active global configuration settings. During initialization 
or configuration faults, the global settings state may be corrupted, partial, or unstable.

## Location of internal errors
Before rendering, `skip_locations` is merged with the system blacklists (the same step `SimpleException` performs
in its constructor). Without it the location lookup would start inside the library itself and every internal error
would report a line such as `SimpleExceptionData.py: caller_info`. With it, the report points to the user's
code that triggered the error (for example the line that assigned an invalid setting). Should the merge ever fail,
it is skipped silently: a location must never hide the real failure.

## Group Base Class Architecture
Acts as the central operational boundary for all library-specific internal failures:
```python
class SimpleExceptionSettingsError(SimpleExceptionInternalError):
    error_name: str = "SETTINGS_ERROR"

```

This enables seamless, grouped exception trapping across the application lifecycle:

```python
try:
    # ... boot library settings ...
except SimpleExceptionInternalError:
    # ... handle any internal framework initialization failure ...

```

## Declarative Attribute Blueprint

The commented-out attributes inside the class scope function as a high-visibility structural blueprint.
Without forcing developers to parse parent schemas or external specification documents, it highlights the
exact subset of descriptive properties that are contextually meaningful to supply during internal fault emission.
"""
