from typing import Any
from simplibs.sentinels import UNSET
# Outers
from ..logfmt import logfmt_value
from ..safe_text import safe_text


def print_value_with_type(
    value: Any,
    max_length: int | None = None,
    *,
    prefix: str = "Got:       ",
    _log_mode: bool = False
) -> str | None:
    """
    Renders the runtime value along with its data type wrapper.
    Handles data truncation gracefully based on global or local length constraints.

    If the input value is omitted (UNSET), the function gracefully returns None.

    Output Formats:
        Standard Mode:
            Structure: <PREFIX><REPR_STR> (<TYPE_NAME>)
            Examples:
                       Got:       'short string' (str)
                       Got:       'this is a very long string that will be... [truncated, 15 chars] (str)

        Log Mode (_log_mode=True):
            Structure: value=<TEXT> type=<TYPE_NAME>
                       (TEXT is the raw text of a str, otherwise repr(value); double-quoted when it contains
                       spaces or special characters; `type` tells which one it is)
            Examples:
                       value=hello type=str
                       value="[1, 2]" type=list
                       value="this is a very long string that will be... [truncated, 15 chars]" type=str
    """
    # 1. Short-circuit if the value was never supplied
    if value is UNSET:
        return None

    # 2. Extract the display text: standard mode shows repr (with quotes); log mode shows the raw text of a str
    # (the quotes would be a second layer on top of logfmt quoting) and repr for everything else
    # A `__repr__` that raises must not replace the real error, so the conversion is the safe one
    repr_str = value if (_log_mode and isinstance(value, str)) else safe_text(value, as_repr=True)

    # 3. Fallback to global application configuration if local override is omitted
    if max_length is None:
        from ....core.SimpleExceptionSettings import SimpleExceptionSettings as S
        max_length = S.VALUE_TRUNCATION_LENGTH

    # 4. Truncation engine execution
    is_truncated = len(repr_str) > max_length
    if is_truncated:
        truncated_chars = len(repr_str) - max_length
        repr_str = (
            repr_str[:max_length] +
            f"... [truncated, {truncated_chars} chars]"
        )

    # 5. LOG MODE: Build safe key-value attributes for indexers (quoted exactly once, truncation marker included)
    if _log_mode:
        return f"value={logfmt_value(repr_str)} type={type(value).__name__}"

    # 6. STANDARD MODE: Human-focused presentation string containing explicit type markers
    return f"{prefix}{repr_str} ({type(value).__name__})"


_DESIGN_NOTES = """
# print_value_with_type

## Purpose
Inspects and prints the actual dynamic value received at runtime that triggered 
the exception boundary, decorated with its primitive or complex native Python class type name.

## Guarding Against Infinite Payload Bloat (Truncation)
Exceptions often intercept large payloads (e.g., massive JSON strings, database query buffers, 
or binary dumps). Printing these fully would flood stdout or log infrastructure. 
The function calculates character boundaries and truncates excessive data, appending a 
clear structural footprint marker showing exactly how many characters were sliced away:
`'this is a very long... [truncated, 25 chars]`.

## Log Mode: one logfmt token per field
In log mode a `str` value is taken as its raw text and any other value as its `repr()`; the text is truncated if needed and then
goes through `logfmt_value` once, so the truncation marker is part of the text and is never quoted twice. The type follows
as a second token:
```text
value=hello type=str
value="[1, 2]" type=list
```

## Usage
Interposed as a fundamental observation layer inside rendering matrices:
```python
lines = [
    # ...
    print_expected(data.expected),
    print_value_with_type(data.value),
    # ...
]
"""
