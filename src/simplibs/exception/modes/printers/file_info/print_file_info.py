from ..logfmt import logfmt_value


def print_file_info(
    caller_info: dict | None,
    *,
    prefix: str = "File info: ",
    _log_mode: bool = False
) -> str | None:
    """
    Renders standard file metadata including filename, line number, and function name.

    If the input value is empty or omitted, the function gracefully returns None.

    Output Formats:
        Standard Mode:
            Structure: <PREFIX><FILE> | line: <LINE> | function: <FUNCTION>
            Example:   File info: src/auth/service.py | line: 42 | function: login_user

        Log Mode (_log_mode=True):
            Structure: file=<FILE> line=<LINE> function=<FUNCTION>   (text values are double-quoted only when needed)
            Example:   file=service.py line=42 function=login_user
    """
    if not caller_info:
        return None

    file = caller_info["file"]
    line = caller_info["line"]
    function = caller_info["function"]

    # 1. LOG MODE: Structured, space-separated attributes for logging frameworks
    if _log_mode:
        return f"file={logfmt_value(str(file))} line={line} function={logfmt_value(str(function))}"

    # 2. STANDARD MODE: Clean, human-readable layout separated by vertical pipes
    return f"{prefix}{file} | line: {line} | function: {function}"


_DESIGN_NOTES = """
# print_file_info

## Purpose
Renders essential location metadata (filename, line number, and function name) 
stating exactly where the error materialized, acting as the primary navigation 
anchor for debugging.

## Data Lifecycle & Frame Trust
This function operates under the architectural assumption that the incoming 
`caller_info` dictionary originates exclusively from the standard `SimpleException` 
processing pipeline. 

During that lifecycle, `process_skip_locations` forcefully merges any user-defined 
`LOCATION_BLACKLIST` or `skip_locations` parameters with the system blacklists of `SimpleExceptionSettings`. 
Because those permanently contain `"<frozen"` and `"module:simplibs.exception"` (and, unless the developer switch
`SHOW_INTERNAL_FRAMES` is on, `"module:simplibs"`), interpreter internals and the framework's own frames are
guaranteed to be stripped out *before* reaching this formatting layer. 

As a result, this printer contains no defensive filtering or validation logic for 
dynamic frames, maintaining a zero-redundancy, high-performance rendering path.

## Log Mode Structural Integrity
When `_log_mode=True`, the function generates one token per part: `file=utils.py line=42 function=parse_data`.
`file` and `function` go through `logfmt_value`, so a name with a space is double-quoted (`file="my utils.py"`),
and `line` is a guaranteed integer, so it is written bare.

## Usage
Used hand-in-hand with the full path printer to provide a comprehensive location footprint:
```python
lines = [
    # ...
    print_file_info(location),
    print_file_path(location),
    # ...
]
"""

