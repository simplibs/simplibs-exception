from typing import TYPE_CHECKING
# Annotations
if TYPE_CHECKING:
    from ....protocols import SimpleExceptionProtocol


def with_location_offset(
    instance: "SimpleExceptionProtocol",
    offset: int = 1
) -> "SimpleExceptionProtocol":
    """
    Creates a new exception instance whose reported location is `offset` frames further along the stored chain.

    Use this when a helper raises on behalf of its caller and the report should point to the caller
    instead of the helper. The frame chain captured when the original exception was created is reused as-is,
    so the result does not depend on where this function is called from.
    """
    # 1. Make sure the chain exists on the original (it normally does: it is collected during creation)
    if instance.get_location:
        _ = instance.caller_info

    # 2. Compute the new depth: a muted location stays muted, otherwise move along the chain (never below 1)
    if not instance.get_location:
        new_get_location: int | bool = False
    else:
        new_get_location = max(1, int(instance.get_location) + offset)

    # 3. Use the current class type (supports dynamic MRO inheritance automatically).
    # The clone is built without a location first (no second stack walk) and re-rendered below.
    cls = type(instance)
    new_exc = cls(
        message=instance.message,
        value=instance.value,
        label=instance.label,
        expected=instance.expected,
        problem=instance.problem,
        context=instance.context,
        how_to_fix=instance.how_to_fix,
        error_name=instance.error_name,
        exception=instance.exception,
        get_location=False,
        skip_locations=instance.skip_locations,
        oneline=instance.oneline,
    )
    if not new_get_location:
        return new_exc

    # 4. Hand over the original frame chain, advance the depth and re-render the message at the new frame
    # Imported from the module itself: a package attribute named like its module can end up pointing at the module
    from ..lifecycle.init_utils.assemble_message import assemble_message

    new_exc.get_location = new_get_location
    new_exc._location_frames = instance._location_frames
    new_exc.rendered_message = assemble_message(new_exc, instance.oneline)
    new_exc.args = (new_exc.rendered_message,)
    return new_exc


_DESIGN_NOTES = """
# with_location_offset

## Purpose
Allows "re-targeting" or shifting the stack frame location context of an existing exception. 
This is a critical framework feature for library authors who catch an internal error and want to 
re-raise it so that the end-user sees the exact line in *their own application code* where they 
invoked the library, completely bypassing the internal wrapper function frames.

## Mechanical Execution Lifecycle
Instead of modifying the state of an active exception in-place (which would corrupt the message cache 
and break immutability contracts), the function spawns a fresh instance via `type(instance)`. 

The original exception already holds the chain of relevant frames, captured while it was created. The clone
does **not** walk the stack again. It is built without a location (no second stack walk), receives the
original chain, gets the advanced `get_location` and has its message re-rendered. Consequences:
- The result is independent of where `with_location_offset` is called from. A wrapper, a decorator that
  runs after the helper has already returned, or code far away from the original raise site all give the
  same answer: "`offset` frames further along the chain captured at creation".
- `offset=1` means "one relevant frame further out than the current one". For a helper living in user code
  that is the caller of the helper. For a helper inside a hidden library the helper's own frame is not part
  of the chain, so the current frame already is the caller and no offset is needed.

## Defensive Depth Computation Logic
The input field `get_location` supports a hybrid type interface (`int | bool`):
- **Boolean True (Active Default)**: Interpreted as baseline depth `1`. Adding an offset of `1` advances the
  depth to integer `2`.
- **False / 0 (Deactivated)**: If location tracing was disabled on the original exception, it stays disabled.
  An offset cannot activate tracing, because the stack that would be needed is long gone.
- **Integer Depth**: Plain addition. The result is never lower than `1` (a negative offset cannot mute the
  location by accident), and a depth beyond the end of the chain resolves to the outermost relevant frame.

## Decoupled Architecture Benefice
By transitioning this logic from a traditional class Mixin method into a decoupled standalone utility 
function operating on a clean `instance` parameter:
- **Zero Circular MRO Loops**: Shifting logic out of the core exception base inheritance tree prevents 
  complex multi-inheritance dependency hell.
- **Payload Pass-through**: State attributes are mapped transparently. `UNSET` tokens pass cleanly 
  into the new constructor without requiring verbose filter maps, perfectly preserving variable boundaries.
"""