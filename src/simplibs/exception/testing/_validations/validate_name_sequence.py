# Outers
from ...exceptions import ParamError


def validate_name_sequence(value: object, label: str) -> None:
    """Accept a tuple or list of strings, reject anything else.

    Args:
        value: The argument to check.
        label: The name of the argument.

    Raises:
        ParamError: If `value` is not a tuple or list of strings (a single string included).
    """
    if not isinstance(value, (tuple, list)) or not all(isinstance(item, str) for item in value):
        raise ParamError(
            label=label,
            value=value,
            expected="a tuple or list of strings",
            problem="The value is not a collection of names.",
            how_to_fix=f'Write one name as a tuple: {label}=("name",)',
        )


_DESIGN_NOTES = """
# validate_name_sequence

A single string is the usual slip (`exclude=("a.py")`). Iterated letter by letter
it would silently change what is checked, so it is rejected.
"""
