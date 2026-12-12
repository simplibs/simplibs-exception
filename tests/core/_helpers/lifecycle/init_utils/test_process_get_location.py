from simplibs.exception.core._helpers.lifecycle.init_utils.process_get_location import (
    process_get_location,
)
from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings


class Plain:
    """An instance whose class declares no `get_location` default."""


class Declared:
    """An instance whose class declares its own `get_location` default."""
    get_location = 4


class DeclaredNone:
    """The state of the library's own base class: the attribute exists and means "not set"."""
    get_location = None


class DeclaredInvalid:
    """A class-level value that is not usable must not win over the settings."""
    get_location = -3


def test_bool_true_is_passed_through():
    """Ensures that a raw True boolean flag is passed through completely un-mutated."""
    assert process_get_location(Plain(), True) is True


def test_bool_false_is_passed_through():
    """Ensures that a raw False boolean flag is passed through completely un-mutated."""
    assert process_get_location(Plain(), False) is False


def test_int_is_passed_through():
    """Validates that a explicit custom stack depth integer is retained as-is."""
    assert process_get_location(Plain(), 3) == 3


def test_invalid_value_falls_back_to_settings_default():
    """Guarantees that supplying an invalid data type triggers a silent fallback to the global settings state."""
    assert process_get_location(Plain(), "not-valid") == SimpleExceptionSettings.GET_LOCATION


def test_none_falls_back_to_settings_default():
    """Confirms that explicit None states are treated as unconfigured triggers, reverting to global settings."""
    assert process_get_location(Plain(), None) == SimpleExceptionSettings.GET_LOCATION


def test_reflects_changed_settings_default():
    """
    Verifies dynamic runtime tracking: modifying the central SimpleExceptionSettings.GET_LOCATION
    value on the fly must immediately reflect inside downstream resolution flows.
    """
    SimpleExceptionSettings.GET_LOCATION = 5

    assert process_get_location(Plain(), None) == 5
    assert process_get_location(DeclaredNone(), None) == 5


def test_boundary_integer_values_pass_through_successfully():
    """
    Architectural Edge Case: Verifies that zero (a valid "muted" marker) passes through un-mutated.
    """
    assert process_get_location(Plain(), 0) == 0


def test_negative_integers_fall_back_to_the_configured_default():
    """A negative depth has no meaning for the frame chain: like any other invalid value it falls back."""
    assert process_get_location(Plain(), -1) == SimpleExceptionSettings.GET_LOCATION
    assert process_get_location(Plain(), -2) == SimpleExceptionSettings.GET_LOCATION

    SimpleExceptionSettings.GET_LOCATION = 3
    assert process_get_location(Plain(), -1) == 3


def test_a_class_level_default_is_used_when_nothing_is_passed():
    """A subclass that declares `get_location` keeps its default; before, it was validated and then ignored."""
    assert process_get_location(Declared(), None) == 4


def test_a_value_passed_in_the_call_beats_the_class_level_default():
    """Level 1 (the call) wins over level 2 (the class), including the explicit mute."""
    assert process_get_location(Declared(), 2) == 2
    assert process_get_location(Declared(), False) is False


def test_the_class_level_default_beats_the_settings():
    """Level 2 (the class) wins over level 3 (the settings)."""
    SimpleExceptionSettings.GET_LOCATION = 7

    assert process_get_location(Declared(), None) == 4


def test_an_unusable_class_level_default_falls_through_to_the_settings():
    """A negative class-level number is as invalid as a negative per-call number."""
    SimpleExceptionSettings.GET_LOCATION = 6

    assert process_get_location(DeclaredInvalid(), None) == 6
