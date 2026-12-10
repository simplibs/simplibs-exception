from simplibs.exception.core._helpers.tracing.with_location_offset import (
    with_location_offset,
)
from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionInternalError import (
    SimpleExceptionInternalError,
)
from simplibs.exception.core.SimpleException import SimpleException


# NOTE: We deliberately use SimpleExceptionInternalError (not SimpleException)
# as the subject here. with_location_offset() builds a new instance via
# `type(instance)(...)`, and SimpleException.__new__ currently has a known
# separate lifecycle constraint that makes constructing SimpleException directly raise.
# SimpleExceptionInternalError does not override __new__, allowing isolated testing.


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
