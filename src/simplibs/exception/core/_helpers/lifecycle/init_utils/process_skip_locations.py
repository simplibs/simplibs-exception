from typing import TYPE_CHECKING, Any
# Outers
from ....SimpleExceptionSettings import SimpleExceptionSettings as S
# Inners
from .normalize_strings import normalize_strings
# Annotations
if TYPE_CHECKING:
    from .....protocols import SimpleExceptionDataProtocol


def process_skip_locations(
    instance: "SimpleExceptionDataProtocol",
    value: Any,
) -> tuple[str, ...]:
    """Processes the skip_locations parameter, normalizes it via normalize_strings,

    and merges it sequentially with the global user blacklist and the system protected frames.
    The result is free of duplicates, so merging an already merged tuple again changes nothing.
    """
    # 1. Normalize local input using our standard string collection normalizer
    normalized = normalize_strings(instance, value, "skip_locations") or ()
    if isinstance(normalized, str):
        normalized = (normalized,)

    # 2. Frames of the exception machinery are always hidden; the rest of the simplibs ecosystem is hidden
    # unless the library developer asked to see it (SHOW_INTERNAL_FRAMES)
    # noinspection PyProtectedMember
    system = S._SYSTEM_BLACKLIST if S.SHOW_INTERNAL_FRAMES else S._SYSTEM_BLACKLIST + S._ECOSYSTEM_BLACKLIST

    # 3. Merge sequentially: local overrides + user global blacklist + system filters, order-preserving and unique
    return tuple(dict.fromkeys(normalized + S.LOCATION_BLACKLIST + system))


_DESIGN_NOTES = """
# process_skip_locations

## Purpose
Processes and consolidates the `skip_locations` instance attribute into a single, comprehensive, 
and authoritative blacklist matrix used during stack trace traversal.

## Sequential Compilation Strategy
The function serves as the definitive architecture point where all framework filtering layers 
converge. It merges the array sequences in a specific order designed to optimize short-circuit 
evaluation during stack traversal:

1. **Instance-Level Noise (`normalized`)**: Local configurations passed directly to the exception 
   constructor. These represent the most context-specific filters.
2. **Global User Blacklist (`S.LOCATION_BLACKLIST`)**: Application-wide shared architectural filters 
   defined by the developer inside the settings registry.
3. **System Protected Frames**: Immutable, core-level boundaries, in two layers:
   - `S._SYSTEM_BLACKLIST` is always applied: interpreter-internal frames (`<frozen ...>`) and the exception
     machinery itself (`module:simplibs.exception`), so a location never points into the code that builds the
     error.
   - `S._ECOSYSTEM_BLACKLIST` (`module:simplibs`) hides every other simplibs library, so the end user sees
     their own call site. It is skipped when `S.SHOW_INTERNAL_FRAMES` is True (library developers).

## Idempotent merge
The result is de-duplicated while keeping the order (local entries first). Merging an already merged tuple
again returns the same tuple, which matters because `with_location_offset` feeds the stored `skip_locations`
of an existing exception back into the constructor of its clone.

## Architectural Value
By embedding the system layers directly into the computed instance attribute, the downstream 
trace engine (`collect_frames`) is completely decoupled from the settings layer. It treats 
`skip_locations` as the single, fully compiled source of truth, optimizing execution speed and 
simplifying package interaction boundaries.
"""