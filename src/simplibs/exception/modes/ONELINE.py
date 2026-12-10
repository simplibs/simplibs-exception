from typing import TYPE_CHECKING
# Inners
from .base_class import ModeBase
from .printers import (
    print_message,
    print_intro,
    print_expected,
    print_value_with_type,
    print_problem,
    print_context,
    print_intercepted_exception,
    print_file_info,
    print_file_path
)
# Annotations
if TYPE_CHECKING:
    from ..protocols import ModeBaseProtocol
    from ..protocols import SimpleExceptionDataProtocol


class OnelineMessage(ModeBase):
    """Compact single-line output for terminal use and rapid debugging cycles."""

    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
        """
        Dynamically adapts and flattens all available exception fields into
        a single, pipe-separated string. Handles all data states automatically.

        The layout engine is fully elastic: it only renders segments for which data has
        been explicitly provided, automatically skipping missing attributes. Fields are
        joined horizontally in a strict chronological sequence, ensuring a dense layout
        without introducing line breaks.

        Field Order (when fully populated):
            1. Intro:        ⚠️ ERROR NAME: label
            2. Message:      Message: ...
            3. Expected:     Expected: ...
            4. Got:          Got: ... (type)
            5. Problem:      Problem: ...
            6. Context:      Context: ...
            7. File Info:    File info: ... | line: ... | function: ...
            8. File Path:    File path: ...
            9. Cause:        Intercepted exception (type): ...

        Output Layouts:

            1. Empty Call / Absolute Minimum:
            ⚠️ ERROR NAME | File info: ... | line: ... | function: ... | File path: ...

            2. Message-Only Layout:
            ⚠️ ERROR NAME | Message: ... | File info: ... | line: ... | function: ... | File path: ...

            3. Full Structured Layout:
            ⚠️ ERROR NAME: label | Message: ... | Expected: ... | Got: ... (type) | Problem: ... | Context: ... | File info: ... | line: ... | function: ... | File path: ... | Intercepted exception (type): ...
        """
        location = data.caller_info

        # Gather all formatted parts. The default prefixes of the printers are padded (`Message:   `) so that the
        # values of the multi-line modes line up in a column; a single line has no column, so ONELINE uses compact ones.
        parts = [
            print_intro(data.error_name, data.label),
            print_message(data.message, prefix="Message: "),
            print_expected(data.expected, prefix="Expected: "),
            print_value_with_type(data.value, prefix="Got: "),
            print_problem(data.problem, prefix="Problem: ", _oneline=True),
            print_context(data.context, prefix="Context: ", _oneline=True),
            print_file_info(location),
            print_file_path(location),
            print_intercepted_exception(data.exception, _oneline=True),
        ]

        # Join only existing segments with the pipe separator and strip trailing whitespace
        return " | ".join(part for part in parts if part).strip()


# Singleton mode instance
ONELINE = OnelineMessage()


_DESIGN_NOTES = """
# ONELINE

## Purpose
A highly compact, dense presentation mode that aggregates all available exception diagnostics 
into a single, uninterrupted horizontal text row using ` | ` as a delimiter field separator. 
It is explicitly optimized for local terminal execution environments where screen real estate 
is scarce or where developers want to grep through dense error stack outputs.

## Native Flattening Delegation
To guarantee a strict single-row design without performance penalties, the renderer does not 
perform post-processing or regex stripping on the final string. Instead, it natively delegates 
the flattening responsibility directly to multi-line sensitive printers (`print_problem`, `print_context`) 
by passing the `_oneline=True` control flag. This ensures that layout padding and vertical margins 
are suppressed at the source.

## Output Scenarios

### 1. Empty Call (Absolute Minimum Data)
When stripped of optional details, it compresses into a tight, location-focused string:
```text
⚠️ CORE_ERROR | File info: main.py | line: 12 | function: run_pipeline | File path: /usr/app/src/main.py

```

### 2. Message Only Pattern

```text
⚠️ DATABASE_ERROR | Message: Failed to establish a pool connection to the replica. | File info: db.py | line: 84 | function: connect | File path: /usr/app/src/db.py

```

### 3. Full Structured Layout

When fully populated, fields are strung together chronologically from high-level metadata
down to physical source code file hooks:

```text
⚠️ VALIDATION_ERROR: Request Payload Validation Failed | Message: The submitted account configuration contains illegal data blocks. | Expected: An active user payload containing a valid enterprise email layout. | Got: {'email': 'bad_mail', 'tier': 'premium'} (dict) | Problem: The provided email string does not contain an '@' sign symbol. Domain resolution check failed for host 'bad_mail'. | Context: Client IP: 192.168.1.55 Request ID: req-9942a-x | File info: validators.py | line: 204 | function: validate_email | File path: /usr/app/src/validators.py | Intercepted exception (ValueError): String validation failed during schema extraction.

```

## Omission Choices

* `how_to_fix` checklist steps are **intentionally omitted** from this mode. Actionable
remediation advice is inherently verbose and multi-line, which directly violates
the low-profile blueprint of horizontal dense streaming.

## The Cause Is Kept
A caught exception passed as `exception=e` is appended as the last segment, flattened to a single line:
`... | File path: ... | Intercepted exception (ValueError): invalid literal for int() with base 10: 'abc'`.
Multi-line messages of third-party exceptions are joined with spaces. Only the message is shown, never a traceback,
so the row stays one line. Without this segment the root cause would be invisible in this mode.

## Singleton Architecture

The class is completely stateless. It is instantiated exactly once as a module-level
immutable singleton (`ONELINE`). The entire ecosystem shares this instance to ensure
instant compilation speed with zero memory reallocations.
"""
