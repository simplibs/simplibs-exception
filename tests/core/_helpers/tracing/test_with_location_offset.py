from simplibs.exception.core._helpers.tracing.with_location_offset import (
    with_location_offset,
)
from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionInternalError import (
    SimpleExceptionInternalError,
)
from simplibs.exception.core.SimpleException import SimpleException


# NOTE: The first tests use SimpleExceptionInternalError as a small, self-contained subject; the tests at the end of
# the file use SimpleException itself (subclasses with their own `__init__`, notes, a caught exception).


def test_bool_true_get_location_advances_by_offset():
    """Confirms that a boolean True location trigger evaluates as baseline depth 1 and successfully increments by the offset."""
    original = SimpleExceptionInternalError(label="x", get_location=True)
    new = with_location_offset(original, offset=2)
    assert new.get_location == 3


def test_bool_false_get_location_stays_false():
    """Validates that if location tracing was explicitly disabled (False), it remains firmly False regardless of the offset."""
    original = SimpleExceptionInternalError(label="x", get_location=False)
    new = with_location_offset(original, offset=5)
    assert new.get_location is False


def test_int_get_location_advances_by_offset():
    """Ensures that an already specific integer depth is correctly shifted deeper into the runtime stack by standard arithmetic addition."""
    original = SimpleExceptionInternalError(label="x", get_location=4)
    new = with_location_offset(original, offset=2)
    assert new.get_location == 6


def test_default_offset_is_one():
    """Verifies that when no offset argument is provided, the advancement delta defaults strictly to 1 frame."""
    original = SimpleExceptionInternalError(label="x", get_location=1)
    new = with_location_offset(original)
    assert new.get_location == 2


def test_returns_new_instance_of_the_same_class():
    """
    Architectural Contract: Guarantees immutability and subclass preservation. The utility
    must spawn a brand-new distinct instance while perfectly preserving the exact concrete class type.
    """
    original = SimpleExceptionInternalError(label="x")
    new = with_location_offset(original)

    assert type(new) is type(original)
    assert new is not original


def test_preserves_all_other_payload_fields():
    """Validates full data integrity pass-through: all original exception metadata fields must map cleanly into the new instance."""
    original = SimpleExceptionInternalError(
        label="orig-label",
        message="orig-msg",
        problem="orig-problem",
        expected="orig-expected",
        context="orig-context",
        how_to_fix="orig-fix",
        error_name="ORIG ERROR",
    )
    new = with_location_offset(original, offset=1)

    assert new.label == "orig-label"
    assert new.message == "orig-msg"
    assert new.problem == "orig-problem"
    assert new.expected == "orig-expected"
    assert new.context == "orig-context"
    assert new.how_to_fix == "orig-fix"
    assert new.error_name == "ORIG ERROR"


def test_preserves_unset_sentinel_boundaries_during_cloning():
    """
    Architectural Integration Case: Verifies that fields holding the internal UNSET token
    pass through the instantiation factory completely unmodified, preserving filtration boundaries.
    """
    from simplibs.sentinels import UNSET

    # Instantiate an error with a mixture of explicit fields and UNSET fields
    original = SimpleExceptionInternalError(label="defined-label")

    # Value was not provided, so it should be UNSET internally
    assert original.value is UNSET

    # Execute the location offset shift operation
    new = with_location_offset(original, offset=1)

    # Assert that the UNSET token was preserved and did not coerce into None or a fallback string
    assert new.value is UNSET
    assert new.label == "defined-label"


# -----------------------------------------------------------------------------
# Real location behavior (the frame chain captured at creation, not mocks)
# -----------------------------------------------------------------------------

def _raise_site():
    return SimpleException("boom")


def _call_site():
    return _raise_site()


def test_offset_selects_the_next_frame_of_the_chain_captured_at_creation():
    """The original points to the raise site; one step further points to its caller."""
    exc = _call_site()
    assert exc.caller_info["function"] == "_raise_site"

    assert exc.with_location_offset(1).caller_info["function"] == "_call_site"


def test_result_does_not_depend_on_where_the_offset_is_applied():
    """The chain was captured at creation, so applying the offset from a deep, unrelated stack changes nothing."""
    exc = _call_site()

    def apply_deep(levels):
        return exc.with_location_offset(1) if levels == 0 else apply_deep(levels - 1)

    assert apply_deep(15).caller_info["function"] == "_call_site"


def test_offset_beyond_the_chain_resolves_to_the_outermost_relevant_frame():
    """Shifting past the end of the chain clamps instead of failing or returning nothing."""
    exc = _call_site()
    shifted = exc.with_location_offset(10_000)

    assert shifted.caller_info == exc._location_frames[-1]


def test_muted_location_stays_muted():
    """An offset cannot re-enable a location that was switched off: the stack it would need is gone."""
    shifted = SimpleException("x", get_location=False).with_location_offset(3)

    assert shifted.get_location is False
    assert shifted.caller_info is None


def test_negative_offset_never_mutes_the_location():
    """A too-negative offset is clamped to depth 1 instead of producing 0 (which would mute the location)."""
    shifted = SimpleException("x", get_location=2).with_location_offset(-5)

    assert shifted.get_location == 1
    assert shifted.caller_info is not None


def test_clone_message_is_rendered_for_the_shifted_frame():
    """The clone's text shows the new location, and its args stay in sync with its rendered message."""
    shifted = _call_site().with_location_offset(1)

    assert "_call_site" in str(shifted)
    assert "_raise_site" not in str(shifted)
    assert shifted.args == (str(shifted),)


def test_skip_locations_do_not_grow_across_clones():
    """Regression: every clone used to append the blacklists again (4 -> 8 -> 12 entries)."""
    original = SimpleException("x")
    twice = original.with_location_offset(1).with_location_offset(1)

    assert twice.skip_locations == original.skip_locations


# -----------------------------------------------------------------------------
# The clone is a copy of the state, not a call of the constructor
# -----------------------------------------------------------------------------

def test_a_subclass_with_its_own_init_can_be_shifted():
    """Regression: the clone used to call `cls(message=..., ...)`, which failed for another `__init__` signature."""
    class Custom(SimpleException):
        def __init__(self, thing):
            super().__init__(message=f"thing {thing}")

    original = Custom("a")

    shifted = with_location_offset(original, 1)

    assert type(shifted) is Custom
    assert shifted is not original
    assert shifted.message == "thing a"
    assert shifted.get_location == original.get_location + 1


def test_the_notes_are_kept_and_the_list_is_independent():
    """`add_note` data travels with the clone; adding a note to the clone must not change the original."""
    original = SimpleException(message="m")
    original.add_note("first")

    shifted = with_location_offset(original, 1)
    shifted.add_note("second")

    assert shifted.__notes__ == ["first", "second"]
    assert original.__notes__ == ["first"]


def test_the_value_object_is_shared_not_copied_or_replaced():
    """Even an unpicklable value stays the very same object: the clone is not made through pickle."""
    import threading

    lock = threading.Lock()
    original = SimpleException(message="m", value=lock)

    assert with_location_offset(original, 1).value is lock


def test_the_caught_exception_is_still_the_direct_cause():
    """The clone links the caught instance exactly as the original does."""
    caught = ValueError("low level")
    original = SimpleException(message="m", exception=caught)

    shifted = with_location_offset(original, 1)

    assert shifted.__cause__ is caught
    assert shifted.exception is original.exception


def test_a_muted_exception_stays_muted_and_is_still_a_clone():
    """No location, no re-render, but still a separate object with the same state."""
    original = SimpleException(message="m", get_location=False)

    shifted = with_location_offset(original, 3)

    assert shifted is not original
    assert shifted.get_location is False
    assert shifted.caller_info is None
    assert str(shifted) == str(original)
