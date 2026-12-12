from typing import Any
# Outers
from ..logfmt import logfmt_value
from ..safe_text import safe_text


def print_intercepted_exception(
    exception: Any,
    *,
    prefix: str = "Intercepted exception",
    _log_mode: bool = False,
    _oneline: bool = False,
) -> str | None:
    """
    Renders information exclusively about a caught exception instance supporting standard multi-line, flat oneline, or logfmt formatting.

    If the input value is empty or not an Exception instance, the function gracefully returns None.
    A tuple (the stored form when several exception types were given) is searched for its caught instance.

    Output Formats:
        Standard Mode (Human-friendly multiline breakdown):
            Structure: <PREFIX> (<EXCEPTION_TYPE>):\n    <EXCEPTION_MESSAGE>
            Example:   Intercepted exception (ValueError):
                           Expecting value: line 1 column 1 (char 0)

        Oneline Mode (_oneline=True):
            Structure: <PREFIX> (<EXCEPTION_TYPE>): <EXCEPTION_MESSAGE_FLATTENED>
            Example:   Intercepted exception (ValueError): Expecting value: line 1 column 1 (char 0)

        Log Mode (_log_mode=True):
            Structure: intercepted_exception=<EXCEPTION_TYPE>[ intercepted_message=<EXCEPTION_MESSAGE_FLATTENED>]
            Example:   intercepted_exception=ValueError intercepted_message="Expecting value: line 1 column 1 (char 0)"
    """
    # 1. The attribute can also be a tuple (classes plus one caught instance): pick the caught instance
    if isinstance(exception, (tuple, list)):
        exception = next((item for item in exception if isinstance(item, Exception)), None)

    # 2. Type Guard: Only process active, caught instances of an Exception
    if not isinstance(exception, Exception):
        return None

    err_type = exception.__class__.__name__
    err_msg = safe_text(exception).strip()

    # 3. LOG MODE: Emit the exception class type and, when there is one, its message flattened to a single line
    # (the root cause is the most useful piece of a log record; logfmt quoting keeps the row intact)
    if _log_mode:
        if err_msg:
            flat_msg = " ".join(err_msg.splitlines())
            return f"intercepted_exception={logfmt_value(err_type)} intercepted_message={logfmt_value(flat_msg)}"
        return f"intercepted_exception={logfmt_value(err_type)}"

    # 4. ONELINE MODE: Inline the error type and flatten any multi-line message payloads
    if _oneline:
        if err_msg:
            # Flatten internal newlines inside third-party exception messages safely
            flat_msg = " ".join(err_msg.splitlines())
            return f"{prefix} ({err_type}): {flat_msg}"
        return f"{prefix} ({err_type})"

    # 5. STANDARD MODE: Human-friendly multiline breakdown of the cause
    if err_msg:
        return f"{prefix} ({err_type}):\n    {err_msg}"
    return f"{prefix} ({err_type})"


_DESIGN_NOTES = """
# print_intercepted_exception

## Purpose
Formats metadata regarding an underlying, caught root cause exception (e.g., an upstream error 
captured during an `except Exception as e` block) that triggered the current `SimpleException`.

## Execution Layout Routing

The function adapts dynamically based on operational control flags to enforce layout safety:

### 1. Standard Mode (Multi-line Structural View)
If the underlying exception contains a message payload, it is pushed down to a secondary, 
indented line under the prefix using `\\n    {err_msg}`. This creates a clean visual separation 
between primary `SimpleException` states and third-party error data:
```text
Intercepted exception (ValueError):
    invalid literal for int() with base 10: 'abc'

```

### 2. Oneline Mode (`_oneline=True`)

Explicitly guards horizontal row integrity. Instead of introducing a newline, it formats the error
into a flat horizontal stream. Furthermore, because third-party exceptions can contain chaotic multi-line
messages (e.g., raw SQL dumps), the engine passes `err_msg` through a high-performance `.splitlines()`
merging pass, collapsing vertical data into a single, space-separated string:

```text
Intercepted exception (ValueError): invalid literal for int() with base 10: 'abc'

```

### 3. Log Mode (`_log_mode=True`)

The class name and, when there is one, the message, as two logfmt tokens. The message is flattened to one line and
goes through `logfmt_value`, so unsafe characters or a multi-line payload cannot split the record:

```text
intercepted_exception=ValueError intercepted_message="invalid literal for int() with base 10: 'abc'"

```

## Defensive Architecture (The Type Guard)

The framework applies a strict `isinstance(exception, Exception)` evaluation filter. If a developer
specifies a static fallback class or a blueprint type rather than an active runtime failure instance
(e.g., `exception = ValueError`), the printer silently short-circuits and returns `None`, shielding
downstream renderers from uninstantiated type failures.

## Usage Matrix

```python
# Rich multi-line human-readable panel display
print_intercepted_exception(data.exception)

# Flat horizontal grep-friendly terminal row segment
print_intercepted_exception(data.exception, _oneline=True)

# Machine telemetry log token emitting class type signature
print_intercepted_exception(data.exception, _log_mode=True)

```

"""