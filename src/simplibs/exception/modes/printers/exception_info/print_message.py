from ..logfmt import logfmt_value


def print_message(
    message: str | None,
    *,
    prefix: str = "Message:   ",
    _log_mode: bool = False
) -> str | None:
    """
    Renders the primary human-readable message string explaining the exception context.

    If the input value is empty or omitted, the function gracefully returns None.

    Output Formats:
        Standard Mode:
            Structure: <PREFIX><MESSAGE>
            Example:   Message:   The requested user ID was not found in the database.

        Log Mode (_log_mode=True):
            Structure: message=<MESSAGE>   (double-quoted when it contains spaces or special characters)
            Example:   message="The requested user ID was not found in the database."
    """
    if not message:
        return None

    # 1. LOG MODE: Valid logfmt token for log aggregators
    if _log_mode:
        return f"message={logfmt_value(message)}"

    # 2. STANDARD MODE: Human-friendly literal message rendering with a fixed prefix margin
    return prefix + message


_DESIGN_NOTES = """
# print_message

## Purpose
Renders the foundational, core text sentence (`message`) that describes the high-level 
nature of what failed at runtime.

## Layout Simplicity
Unlike `print_problem` or `print_context` which manage complex multi-line string tuples 
using `EMPTY_PREFIX` alignment columns, `print_message` processes a single, flat string. 
It aligns perfectly with the standard fixed-width layout margin strategy by prepending 
the standard 11-character `prefix` (`"Message:   "`), maintaining visual uniformity 
across the entire rendering panel.

## Log Mode: one logfmt token
When `_log_mode=True`, the text goes through `logfmt_value`: it is written bare when it is a simple word and
double-quoted, with JSON-style escaping, otherwise (`message="..."`). Quoting happens once, in `logfmt_value`, so the
printer needs no escaping of its own.

## Usage
Acts as the very first core body item inside the formatting structure:
```python
lines = [
    # ...
    DOUBLE_LINE if has_details else None,
    print_message(data.message),
    print_expected(data.expected),
    # ...
]
"""
