from typing import Any
# Outers
from ...._helpers.internal_exceptions import SimpleExceptionSettingsError


def validate_show_internal_frames(
    value: Any
) -> None:
    """Verifies that the value is a real bool."""
    if not isinstance(value, bool):
        raise SimpleExceptionSettingsError(
            value=value,
            label="SHOW_INTERNAL_FRAMES",
            expected="bool (True or False)",
            problem="value is not a boolean",
            how_to_fix=(
                "Pass True to include frames of other simplibs libraries in the location lookup.",
                "Pass False (the default) to hide them, so the location points to your own code.",
            ),
        )


_DESIGN_NOTES = """
# validate_show_internal_frames

## Purpose
Validates the `SHOW_INTERNAL_FRAMES` attribute of `SimpleExceptionSettings`.

## Why a strict bool
The switch is a plain on/off flag. Integers such as `1` or `0` are rejected on purpose (unlike `GET_LOCATION`,
where `bool` and `int` are both meaningful), so a typo like `SHOW_INTERNAL_FRAMES = 2` cannot silently pass.

## Meaning of the setting
`False` (default): frames of the whole simplibs ecosystem are hidden, so a location points to the user's code.
`True`: frames of other simplibs libraries become visible (useful when developing those libraries). The
exception machinery itself (`simplibs.exception`) stays hidden either way.
"""
