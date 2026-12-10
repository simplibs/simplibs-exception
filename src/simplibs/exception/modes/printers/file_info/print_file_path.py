from ..logfmt import logfmt_value


def print_file_path(
    caller_info: dict | None,
    *,
    prefix: str = "File path: ",
    _log_mode: bool = False
) -> str | None:
    """
    Renders the absolute or full filesystem path of the file where the exception was raised.

    If the input value is empty or omitted, the function gracefully returns None.

    Output Formats:
        Standard Mode:
            Structure: <PREFIX><PATH>
            Example:   File path: /home/user/project/src/auth/service.py

        Log Mode (_log_mode=True):
            Structure: path=<PATH>   (double-quoted when it contains spaces, backslashes or special characters)
            Example:   path=/home/user/project/src/auth/service.py
    """
    if not caller_info:
        return None

    path = caller_info["path"]

    # 1. LOG MODE: Valid logfmt token (Windows paths contain backslashes and are therefore quoted)
    if _log_mode:
        return f"path={logfmt_value(path)}"

    # 2. STANDARD MODE: Human-friendly literal file path rendering
    return prefix + path


_DESIGN_NOTES = """
# print_file_path

## Purpose
Renders the complete filesystem path pointing to the source file where the exception 
was generated, enabling developers to jump directly to the root cause.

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
dynamic paths, maintaining a zero-redundancy, high-performance rendering path.

## Cross-Platform Log Safety
When `_log_mode=True`, the path goes through `logfmt_value`: it is bare when it has no space, `=`, quote or backslash,
and otherwise double-quoted with JSON-style escaping. A Windows path (it has backslashes) is therefore always quoted and
escaped, so it round-trips through any logfmt parser.

## Usage
Positioned within the metadata phase of the layout generation chain:
```python
lines = [
    # ...
    print_file_info(location),
    print_file_path(location),
    # ...
]
"""