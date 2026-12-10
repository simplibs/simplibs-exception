from ..logfmt import logfmt_value


def print_expected(
    expected: str | None,
    *,
    prefix: str = "Expected:  ",
    _log_mode: bool = False
) -> str | None:
    """
    Renders the descriptive expectation threshold (what the system actually anticipated).

    If the input value is empty or omitted, the function gracefully returns None.

    Output Formats:
        Standard Mode:
            Structure: <PREFIX><EXPECTED>
            Example:   Expected:  a positive integer greater than 0

        Log Mode (_log_mode=True):
            Structure: expected=<EXPECTED>   (double-quoted when it contains spaces or special characters)
            Example:   expected="a positive integer greater than 0"
    """
    if not expected:
        return None

    # 1. LOG MODE: Valid logfmt token for centralized logging
    if _log_mode:
        return f"expected={logfmt_value(expected)}"

    # 2. STANDARD MODE: Human-friendly literal rendering with a fixed prefix margin
    return prefix + expected


_DESIGN_NOTES = """
# print_expected

## Purpose
Renders the strict specification constraint or condition (`expected`) that the 
runtime environment was anticipating before the violation occurred.

## Visual Symmetry
In pair with `print_value_with_type` (the "Got:" line), `print_expected` helps build 
a classic assertion-style comparison layout inside the exception body. It utilizes 
a precision-padded 11-character `prefix` (`"Expected:  "`) to ensure that both the 
anticipated condition and the actual faulty payload line up perfectly on the left margin, 
making visual diffing effortless for a human operator.

## Log Mode: one logfmt token
When `_log_mode=True`, the text goes through `logfmt_value`: it is written bare when it is a simple word and
double-quoted, with JSON-style escaping, otherwise (`expected="..."`). Quoting happens once, in `logfmt_value`, so the
printer needs no escaping of its own.

## Usage
Placed immediately prior to the runtime value observer token inside the layout matrix:
```python
lines = [
    # ...
    print_message(data.message),
    print_expected(data.expected),
    print_value_with_type(data.value),
    # ...
]
"""