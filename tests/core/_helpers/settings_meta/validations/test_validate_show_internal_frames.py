import pytest

from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionSettingsError import (
    SimpleExceptionSettingsError,
)
from simplibs.exception.core._helpers.settings_meta.validations.validate_show_internal_frames import (
    validate_show_internal_frames,
)


@pytest.mark.parametrize("value", [True, False])
def test_accepts_real_booleans(value):
    """Both boolean values are valid."""
    validate_show_internal_frames(value)


@pytest.mark.parametrize("value", [1, 0, 1.0, "True", None, [True]])
def test_rejects_everything_that_is_not_a_bool(value):
    """Integers and truthy look-alikes are rejected on purpose."""
    with pytest.raises(SimpleExceptionSettingsError):
        validate_show_internal_frames(value)
