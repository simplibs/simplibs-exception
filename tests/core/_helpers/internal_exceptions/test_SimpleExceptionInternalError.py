import pytest
from simplibs.exception.testing.assert_exception_class import assert_exception_class
from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionInternalError import (
    SimpleExceptionInternalError,
)


def test_internal_error_basic_contract(subtests):
    """Runs the universal validation suite for inheritance, defaults, constructor and interface."""
    assert_exception_class(
        subtests,
        SimpleExceptionInternalError,
    )


def test_str_contains_rendered_pretty_message():
    """Ensure PRETTY rendering is applied and contains all critical metadata."""
    err = SimpleExceptionInternalError(label="my-label", problem="something broke")
    text = str(err)
    assert "INTERNAL_ERROR" in text
    assert "my-label" in text
    assert "something broke" in text


def test_skips_validation_and_never_crashes_on_bad_types():
    """Verify internal errors bypass validation and survive invalid field types."""
    err = SimpleExceptionInternalError(label=12345)  # type: ignore
    assert "12345" in str(err)


def test_internal_errors_are_hashable_across_the_family():
    """Every internal error subclass keeps identity hashing (a subclass-level @dataclass must not reset it)."""
    from simplibs.exception.core._helpers.internal_exceptions import (
        SimpleExceptionModeError,
        SimpleExceptionSettingsError,
    )

    for cls in (SimpleExceptionInternalError, SimpleExceptionModeError, SimpleExceptionSettingsError):
        err = cls(label="x", get_location=False)
        assert len({err}) == 1


def test_internal_error_location_points_to_the_code_that_triggered_it():
    """
    Regression: internal errors never merged the system blacklists, so their location was a line inside the library
    (SimpleExceptionData.py: caller_info) instead of the user's code.
    """
    from simplibs.exception import SimpleExceptionSettings

    def user_code_assigning_a_bad_setting():
        try:
            SimpleExceptionSettings.GET_LOCATION = -1
        except SimpleExceptionInternalError as error:
            return error

    error = user_code_assigning_a_bad_setting()

    assert error.caller_info["function"] == "user_code_assigning_a_bad_setting"
    assert "SimpleExceptionData.py" not in str(error)


def test_internal_errors_survive_pickling_with_their_original_text():
    """
    Regression: the default recipe rebuilt the error with the rendered text as its first field, so the unpickled
    text differed from the original.
    """
    import pickle

    from simplibs.exception.core._helpers.internal_exceptions import (
        SimpleExceptionModeError,
        SimpleExceptionSettingsError,
    )

    for cls in (SimpleExceptionInternalError, SimpleExceptionModeError, SimpleExceptionSettingsError):
        original = cls(label="x", problem="p", how_to_fix="f", get_location=False)
        back = pickle.loads(pickle.dumps(original))

        assert type(back) is cls
        assert str(back) == str(original)
        assert (back.label, back.problem, back.how_to_fix) == ("x", "p", "f")


def test_a_failing_location_merge_never_masks_the_internal_error(monkeypatch):
    """The location is a nicety: when merging the skip rules fails, the real internal error still gets raised."""
    import sys

    def broken_merge(instance, value):
        raise RuntimeError("the merge itself failed")

    module = sys.modules["simplibs.exception.core._helpers.lifecycle.init_utils.process_skip_locations"]
    monkeypatch.setattr(module, "process_skip_locations", broken_merge)

    error = SimpleExceptionInternalError(message="the real problem")

    assert "the real problem" in str(error)
