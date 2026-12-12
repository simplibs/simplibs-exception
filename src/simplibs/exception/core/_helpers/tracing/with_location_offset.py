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

    # 3. Clone the state WITHOUT calling the constructor: a subclass may declare its own `__init__` with another
    # signature (the keyword arguments of `SimpleException.__init__` would not fit it). The clone is built the way
    # `copy.copy` and the pickle round trip build one: a blank instance of the current class (which supports the
    # dynamic MRO classes automatically) plus a shallow copy of the state. `value` and every other field are shared
    # with the original, exactly as the constructor path shared them; the notes list is copied, the rest is immutable.
    # Imported from the modules themselves: a package attribute named like its module can end up pointing at the module
    from ..lifecycle.pickling.restore_exception_state import restore_exception_state
    from ..lifecycle.init_utils.assemble_message import assemble_message

    cls = type(instance)
    attributes = dict(instance.__dict__)
    if "__notes__" in attributes:
        attributes["__notes__"] = list(attributes["__notes__"])
    new_exc = cls.__new__(cls)
    restore_exception_state(new_exc, (attributes, instance.args))
    if not new_get_location:
        return new_exc
    # 4. Advance the depth over the SAME frame chain and re-render the message at the new frame
    new_exc.get_location = new_get_location
    new_exc.rendered_message = assemble_message(new_exc, new_exc.oneline)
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
and break immutability contracts), the function builds a fresh instance of `type(instance)`. 

The clone is made **without calling the constructor**: a blank instance of the same (possibly dynamic) class plus
a shallow copy of the state, the recipe `copy.copy` and the pickle round trip use (`restore_exception_state`).
Calling `cls(message=..., value=..., ...)` used to fail for a subclass that declares its own `__init__` with
another signature, which `__init_subclass__` allows. The state copy has no such dependency, keeps `__notes__`
(the list is copied), and shares `value` and the other fields with the original, as the constructor path did.

The original exception already holds the chain of relevant frames, captured while it was created. The clone
does **not** walk the stack again. It is built without a location (no second stack walk), receives the
original chain (it is part of the copied state), gets the advanced `get_location` and has its message
re-rendered. Consequences:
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
- **Payload Pass-through**: State attributes are copied transparently, so `UNSET` tokens and every other field
  keep their exact identity without a verbose field-by-field map.
"""