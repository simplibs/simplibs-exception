from typing import TYPE_CHECKING
# Outers
from ..modes import PRETTY
# Inners
from ._helpers.settings_meta import SettingsMeta
from ._helpers.internal_exceptions import SimpleExceptionSettingsError
# Annotations
if TYPE_CHECKING:
    from ..protocols import ModeBaseProtocol


class SimpleExceptionSettings(metaclass=SettingsMeta):
    """Central configuration registry — the single source of truth for the entire exception ecosystem."""

    # --- System Blacklists (Read-Only) ---
    # Visible for maximum architectural transparency, but sealed at the metaclass layer.
    # Always applied: interpreter-internal frames and the exception machinery itself.
    _SYSTEM_BLACKLIST: tuple[str, ...] = ("<frozen", "module:simplibs.exception")
    # Hidden by default so end users see their own call site; skipped when SHOW_INTERNAL_FRAMES is True.
    _ECOSYSTEM_BLACKLIST: tuple[str, ...] = ("module:simplibs",)

    # --- Live Configuration Attributes ---
    GET_LOCATION: int | bool = 1
    LOCATION_BLACKLIST: tuple[str, ...] = ()
    MESSAGE_MODE: "ModeBaseProtocol" = PRETTY
    SHOW_INTERNAL_FRAMES: bool = False
    VALUE_TRUNCATION_LENGTH: int = 70

    # --- Internal Cache ---
    _dynamic_cls_cache: dict[
        tuple[type[BaseException], ...], type[BaseException]
    ] = {}

    # --- Prevent Instantiation ---
    def __init__(self) -> None:
        raise SimpleExceptionSettingsError(
            label="SimpleExceptionSettings",
            problem="This configuration registry class is not intended to be instantiated.",
            how_to_fix=(
                "Access or modify configuration attributes directly on the class: SimpleExceptionSettings.GET_LOCATION",
                "To restore factory defaults programmatically, call: SimpleExceptionSettings.reset()",
            ),
        )

    # --- Reset to Default Factory Values ---
    @classmethod
    def reset(cls) -> None:
        """Resets all operational settings and internal caches back to their factory default values."""
        cls.GET_LOCATION = 1
        cls.LOCATION_BLACKLIST = ()
        cls.SHOW_INTERNAL_FRAMES = False
        cls.VALUE_TRUNCATION_LENGTH = 70
        cls.MESSAGE_MODE = PRETTY
        cls._dynamic_cls_cache = {}


_DESIGN_NOTES = """
# SimpleExceptionSettings

## Purpose
Acts as the global, central runtime configuration registry and the single source of truth for the 
behavioral characteristics of all exceptions within the ecosystem. Attributes are stateful and can 
be dynamically modified or reset at runtime. The class serves strictly as a monolithic static namespace 
and is intentionally locked against instantiation.

## Configuration Attributes Reference

### Blacklist entries: file paths and modules
Every entry is either a **path fragment** (a plain string matched against the frame's file path, with Windows and
POSIX slashes treated alike) or a **module prefix** (`"module:<name>"`, matched against the frame's `__name__`;
it matches the module and its sub-modules). Module prefixes describe what the code *is*, not where it is stored,
so user code is never hidden just because the project lives in a directory called `simplibs/`.

### _SYSTEM_BLACKLIST (System-Protected & Read-Only)
Always applied, in every mode:
- `"<frozen"`: Bypasses interpreter-internal frames (`<frozen importlib._bootstrap>`). Code run from `exec`,
  the REPL or `<string>` is *not* hidden, because it is the user's.
- `"module:simplibs.exception"`: Hides the exception machinery itself, so a location never points into the code
  that builds the error.

### _ECOSYSTEM_BLACKLIST (System-Protected & Read-Only)
- `"module:simplibs"`: Suppresses every other simplibs library, so the user sees their own call site. It is
  skipped when `SHOW_INTERNAL_FRAMES` is True.

Both attributes are fully exposed within the settings registry to maintain absolute design transparency 
for developers inspecting the ecosystem. However, they are omitted from factory reset routines 
and strictly blacklisted against manual modifications at the metaclass layer to guarantee system stability.

### GET_LOCATION
Controls the activation state and traversal depth behavior of the runtime call-site filesystem scanner.

| Value     | Behavioral Outcome                                                                     |
|-----------|-----------------------------------------------------------------------------------------|
| `False`   | Completely mutes location reporting; `caller_info` property evaluates to `None`.        |
| `True`    | Captures the immediate external user code frame that initialized the error (Depth: 1).  |
| `int`     | Selects the n-th relevant frame of the collected chain (1 = nearest, 2 = its caller...). |

*Note: Individual exception parameter overrides take absolute precedence over this global registry fallback value.*

### LOCATION_BLACKLIST
A customizable tuple (default: empty) of path fragments and/or `module:` prefixes matched against execution
traceback frames. If a frame matches any entry, the execution trace engine discards that frame.
```python
SimpleExceptionSettings.LOCATION_BLACKLIST = ("my_project/decorators", "module:my_project.wrappers")
# Dynamically drops all frames inside the user-defined path wrapper and the wrappers package.

```

*Note: This user blacklist works in tandem with the system blacklists. The runtime scanner automatically
merges all of them (without duplicates) before scanning.*

### SHOW_INTERNAL_FRAMES
A strict `bool` (default `False`) for developers of simplibs libraries. With `True`, frames of other simplibs
libraries are no longer hidden, so an error raised inside library A points to the line inside A. The exception
machinery (`simplibs.exception`) stays hidden either way.

### MESSAGE_MODE

An instance of a presentation strategy, i.e. of a class derived from `ModeBase` (the annotation uses
`ModeBaseProtocol`, the validator requires `isinstance(value, ModeBase)`). It governs the default layout
compilation matrix when generating terminal exception displays.

```python
SimpleExceptionSettings.MESSAGE_MODE = PRETTY   # Graphical double-line boxed framing panel (Default)
SimpleExceptionSettings.MESSAGE_MODE = SIMPLE   # Structured clean layout without border rules
SimpleExceptionSettings.MESSAGE_MODE = ONELINE  # Ultra-compact, horizontal pipe-delimited stream
SimpleExceptionSettings.MESSAGE_MODE = LOG      # Production logfmt key=value serialized line format

```

⚠️ **Architectural Guardrail**: A layout mode must never import `SimpleExceptionSettings` at module level.
The import direction at start-up stays one-way: settings import the modes (`PRETTY` is the default mode), the modes
do not import settings. A module-level import in the other direction closes a circular initialization loop.
The one accepted exception is `print_value_with_type`, which reads `VALUE_TRUNCATION_LENGTH` through a lazy import
*inside* the function, at render time, when the whole package is already loaded. `tests/test_architecture.py` lists
it (and the other upward import of the modes) in `ALLOWED_UPWARD`, so a new one fails the test.

### VALUE_TRUNCATION_LENGTH

An integer specifying the maximum acceptable string size boundary for objects inspected inside error structures.

| Bound | Behavioral Outcome |
| --- | --- |
| `int` | Maximum length of `repr(value)` allowed into the compiler stream before clipping (Default: 70) |

When an evaluation object exceeds this limit, the engine truncates the string text and appends a safe token counter
identifying omitted characters (e.g., `[truncated, 452 chars]`). This shields developer terminal interfaces from
being flooded by massive dict structures or database raw dumps.

### _dynamic_cls_cache

An internal private dictionary map backing the dynamic multi-inheritance interception layer. It is not intended
for client modification. It maps combination keys `(ExceptionClass, ForeignExceptionClass)` to synthetic virtual
types spawned on-the-fly during runtime execution cycles, saving significant compiler CPU overhead.

## Factory Resets

To wipe live state adjustments and rollback all parameters to baseline production defaults, execute:

```python
SimpleExceptionSettings.reset()

```

## Structural Validation Metaclass

The registry uses `SettingsMeta` as its metaclass. `SettingsMeta` intercepts all `__setattr__` operations
at runtime, running data type assertions and value constraints against incoming overrides to catch
invalid values immediately before they can corrupt downstream presentation components.
"""