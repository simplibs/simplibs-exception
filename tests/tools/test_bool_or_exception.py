import pytest
from simplibs.exception.core.SimpleException import SimpleException
from simplibs.exception.tools.bool_or_exception import bool_or_exception


def test_return_bool_true_short_circuits_to_false():
    """Confirms short-circuit logic: immediately returns False without side effects."""
    result = bool_or_exception(True, message="should not matter")
    assert result is False


def test_return_bool_true_ignores_config():
    """Ensures extra arguments don't trigger exception logic when return_bool is active."""
    result = bool_or_exception(True, message="ignorable", label="ignored")
    assert result is False


def test_return_bool_false_raises_exception():
    """Validates that standard error flow constructs and raises the SimpleException."""
    with pytest.raises(SimpleException) as exc:
        bool_or_exception(False, message="boom", label="x")

    assert exc.value.message == "boom"
    assert exc.value.label == "x"


def test_get_location_is_passed_through_untouched():
    """
    The helper's own frame is always hidden from the location lookup, so no offset compensation is needed:
    an explicit depth reaches SimpleException exactly as given (earlier versions added +1, which was wrong).
    """
    with pytest.raises(SimpleException) as exc:
        bool_or_exception(False, get_location=1)

    assert exc.value.get_location == 1


def _raised_through_helper(**options):
    def user_validate():
        return bool_or_exception(False, label="x", **options)

    def user_caller():
        return user_validate()

    with pytest.raises(SimpleException) as info:
        user_caller()
    return info.value


def test_default_location_points_to_the_function_that_called_the_helper():
    """The helper behaves like a direct raise: the reported frame is the function that called it."""
    assert _raised_through_helper().caller_info["function"] == "user_validate"


def test_explicit_depth_one_equals_the_default():
    """Regression: an explicit 1 used to land one frame further than the default."""
    assert _raised_through_helper(get_location=1).caller_info["function"] == "user_validate"


def test_depth_two_moves_exactly_one_frame_further():
    """Depth 2 is the caller of the function that called the helper."""
    assert _raised_through_helper(get_location=2).caller_info["function"] == "user_caller"


def test_false_and_zero_keep_the_location_muted():
    """Regression: because bool is an int, False/0 used to become 1 and silently re-enable the location."""
    for muted in (False, 0):
        exc = _raised_through_helper(get_location=muted)
        assert exc.get_location == muted
        assert exc.caller_info is None


def test_oneline_flag_propagation():
    """Confirms that layout directives like oneline are passed through to the engine."""
    with pytest.raises(SimpleException) as exc:
        bool_or_exception(False, oneline=True)

    assert exc.value.oneline is True