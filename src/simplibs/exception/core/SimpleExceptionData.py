from typing import Any, TYPE_CHECKING
from dataclasses import dataclass
from simplibs.sentinels import UNSET, UnsetType
# Inners
from ._helpers.tracing import collect_frames
from ._helpers.serializations import to_dict as _to_dict
from ._helpers.serializations import to_debug_dict as _to_debug_dict
from ._helpers.serializations import to_json as _to_json
# Annotations
if TYPE_CHECKING:
    from ..protocols import SimpleExceptionDataProtocol


# eq=False keeps the identity-based __eq__/__hash__ that every exception is expected to have.
# The default eq=True would generate value-based equality and set __hash__ to None, which makes
# exceptions unusable as set members, dict keys or lru_cache arguments.
@dataclass(eq=False)
class SimpleExceptionData:
    """Pure state data class defining the attributes, boundaries, and defaults of SimpleException."""

    # --- Core exception info ---
    error_name: str = "ERROR"
    # The class-level default: one exception class or a tuple of classes. The attribute of an instance can also
    # hold a caught instance (`exception=e`); see `normalize_exception`.
    exception: type[Exception] | tuple[type[Exception], ...] | None = None

    # --- Info about the inspected value ---
    # The sentinel MUST remain here because the value can literally be anything (including None)
    value: Any = UNSET

    # --- Exception description ---
    label: str | None = None
    expected: str | None = None
    message: str | None = None
    problem: str | tuple[str, ...] | None = None
    context: str | tuple[str, ...] | None = None

    # --- How to fix ---
    how_to_fix: str | tuple[str, ...] | None = None

    # --- Location info ---
    # `None` = "not set": resolved in `__post_init__` (or in `SimpleException.__init__`) from the class-level default
    # of a subclass, and then from `SimpleExceptionSettings.GET_LOCATION`. After creation it is always an `int | bool`.
    get_location: int | bool | None = None
    skip_locations: tuple[str, ...] = ()
    _location_frames: tuple[dict[str, Any], ...] | UnsetType = UNSET

    # --- Single-line output ---
    oneline: bool = False

    # -------------------------------------------------------------------------
    # Initialization
    # -------------------------------------------------------------------------

    def __post_init__(self) -> None:
        """
        Resolves the location options and captures the frame chain NOW, while the creator is still on the stack.

        An exception does the same in `SimpleException.__init__`, so bare data and exceptions behave alike: the
        location is where the object was created, whoever reads `caller_info` later and from wherever.
        """
        # Imported at call time: a top-level import would close an import cycle (the settings import the modes)
        from ._helpers.lifecycle.init_utils.process_get_location import process_get_location
        from ._helpers.lifecycle.init_utils.process_skip_locations import process_skip_locations

        self.get_location = process_get_location(self, self.get_location)
        self.skip_locations = process_skip_locations(self, self.skip_locations)
        if self.get_location and self._location_frames is UNSET:
            self._location_frames = collect_frames(
                excluded_patterns=self.skip_locations,
                depth=int(self.get_location),
            )

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

    @property
    def caller_info(self) -> dict[str, Any] | None:
        """
        Filesystem call site metadata of the frame selected by `get_location`.

        Returns:
            Dictionary containing structured keys: file, path, line, function.
            Returns None if location reporting is disabled or no frame could be resolved.

        Caching Strategy:
            The chain of relevant frames is collected exactly once, while the object is being created (an
            exception in `__init__`, bare data in `__post_init__`) and stored in _location_frames. `get_location`
            then simply indexes into that chain, so the chosen frame never depends on the stack of whoever reads
            the property later. A value beyond the end of the chain resolves to the outermost relevant frame.
        """
        # 1. Immediately short-circuit if the consumer explicitly muted tracking
        if not self.get_location:
            return None

        # 2. Collect the frame chain only if it has never been collected
        if self._location_frames is UNSET:
            self._location_frames = collect_frames(
                excluded_patterns=self.skip_locations,
                depth=int(self.get_location),
            )

        # 3. Pick the requested frame (1 = nearest relevant frame), clamped to the chain
        # noinspection PyTypeChecker
        frames: tuple[dict[str, Any], ...] = self._location_frames
        if not frames:
            return None
        index = max(1, min(int(self.get_location), len(frames))) - 1
        return dict(frames[index])

    # -------------------------------------------------------------------------
    # Serializers
    # -------------------------------------------------------------------------

    def to_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        """Serializes core public exception attributes into a clean dictionary — UNSET values are omitted."""
        return _to_dict(self)

    def to_debug_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        """Compiles a comprehensive diagnostic snapshot dictionary including computed metadata."""
        return _to_debug_dict(self)

    def to_json(self: "SimpleExceptionDataProtocol") -> str:
        """Serializes the public fields into an un-indented, always valid JSON string; an unwritable `value` becomes its `repr()`."""
        return _to_json(self)


_DESIGN_NOTES = """
# SimpleExceptionData

## Purpose
Acts as the decoupled, pure state storage layer for the `SimpleException` architecture. 
It defines the baseline data attribute constraints, defaults, and serializations, 
serving as the absolute single source of truth across the entire application ecosystem. 
It completely isolates error data parameters from text formatting, layout engines, or runtime MRO shifts.

## Location Awareness & Clean Delegations
Rather than spreading frame extraction mixins throughout the library, `SimpleExceptionData` 
encapsulates call-site tracing inside a `@property def caller_info`:
1. **On-Demand Evaluation**: Stack tracing is a computationally intensive action. The internal slot 
   (`_location_frames`) remains `UNSET` until somebody reads `caller_info`. For a `SimpleException` that is the
   active mode while the message is rendered, i.e. during construction, so the stack is inspected exactly
   once, when the exception is created.
2. **Stored Frame Chain**: The first read stores the whole chain of relevant frames (nearest first). 
   `get_location` is then just an index into that chain, so the chosen frame never depends on the stack of 
   whoever reads the property later, and `with_location_offset` can pick another frame without a second scan.
3. **Standalone Extraction**: The property orchestrates state and picks the frame, but delegates raw frame
   inspection to the decoupled `collect_frames()` utility function.

## Identity Semantics
The dataclass is declared with `eq=False`. Exceptions are identity objects: two raised errors are
never "the same error" just because their payloads match. Value-based equality would also drop
`__hash__` (making exceptions unhashable) and would drag the stored location chain into every comparison.
With `eq=False`, `SimpleException` keeps the standard `BaseException` identity equality and hashing.

## Naming Conventions
- **Public Attributes (No Underscore Prefix)**: Diagnostic payload data fields intended for end-user view, 
  rendering presentation strategies, and public analytics dictionary exporters.
- **Private Attributes (Underscore Prefix)**: Internal library mechanics managed completely automatically 
  by the core engine (such as the performance caching field).

## Attribute Matrix Reference

### Core Metadata
| Attribute               | Default   | Description                                                           |
|-------------------------|-----------|-----------------------------------------------------------------------|
| `error_name`            | `"ERROR"` | High-level string category tag emitted in the visual header banner    |
| `exception`             | `None`    | Exception class used for dynamic MRO injection; at runtime it may also hold a caught exception instance (its class is injected and its message is rendered as the `Intercepted exception` block) |

### Inspected Payload Value
| Attribute | Default | Description                                                                         |
|-----------|---------|-------------------------------------------------------------------------------------|
| `value`   | `UNSET` | The live dynamic runtime object inspected; handles `None` natively via `UNSET` token|

### Diagnostic Descriptions
| Attribute  | Default | Description                                                                       |
|------------|---------|-----------------------------------------------------------------------------------|
| `label`    | `None`  | Explanatory context identifier tag for the inspected value (e.g., `"user_id"`)     |
| `expected` | `None`  | Specification constraint description detailing what state was anticipated         |
| `problem`  | `None`  | Hybrid tuple or flat string tracking exactly what validation boundary broke       |
| `context`  | `None`  | Supplementary environment metadata matrix string blocks (IPs, hashes, query IDs)  |
| `message`  | `None`  | Flat human narrative block that overrides structural layout fields if populated   |

### Actionable Remediation
| Attribute    | Default | Description                                                                     |
|--------------|---------|---------------------------------------------------------------------------------|
| `how_to_fix` | `None`  | Hybrid tuple or flat string instructions formatted into actionable bullet lists |

### Location Trace Options
| Attribute             | Default | Description                                                                        |
|-----------------------|---------|------------------------------------------------------------------------------------|
| `get_location`        | `True`  | Activation flag or custom depth offset integer guiding the stack frame lookup loop|
| `skip_locations`      | `()`    | Filepath patterns or framework modules to filter out during execution traceback scanning|
| `_location_frames`    | `UNSET` | Low-level slot holding the chain of relevant frames (nearest first) behind `caller_info` |

### Layout Overrides
| Attribute | Default | Description                                                                    |
|-----------|---------|--------------------------------------------------------------------------------|
| `oneline` | `False` | Formatting hint signal directing the exception to output a single dense row   |

## Interface Specifications
This dataclass structurally satisfies `SimpleExceptionDataProtocol`. By shifting standard `to_dict()`, 
`to_debug_dict()`, and `to_json()` pipelines here, the business data remains completely isolated 
and testable independent of active Python control-flow execution structures.
"""