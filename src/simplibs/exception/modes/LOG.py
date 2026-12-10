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


class LogMessage(ModeBase):
    """Machine-readable key-value output adhering to the logfmt specification."""

    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
        """
        Dynamically adapts and flattens all available exception fields into
        a single space-separated logfmt string.

        The layout engine is fully elastic: it only renders key=value pairs for which
        data has been explicitly provided, automatically skipping missing attributes. Fields
        are structured into machine-readable tokens, eliminating vertical layouts and multi-line
        stack traces for seamless log ingestion. A value is written bare when that is unambiguous and
        double-quoted (with escaping) otherwise, exactly as logfmt parsers expect.

        Field Order (when fully populated):
            1. Intro:        error=... label=...
            2. Message:      message=...
            3. Expected:     expected=...
            4. Got & Type:   value=... type=...
            5. Problem:      problem=...
            6. Context:      context=...
            7. File Info:    file=... line=... function=...
            8. File Path:    path=...
            9. Cause:        intercepted_exception=... intercepted_message=...

        Output Layouts:

            1. Empty Call / Absolute Minimum:
            error=... file=... line=... function=... path=...

            2. Message-Only Layout:
            error=... message="..." file=... line=... function=... path=...

            3. Full Structured Layout:
            error=... label="..." message="..." expected="..." value="..." type=... problem="..." context="..." file=... line=... function=... path=... intercepted_exception=... intercepted_message="..."
        """
        location = data.caller_info

        parts = [
            # 1. Primary identification header (error=... or error=... label=...)
            print_intro(data.error_name, data.label, _log_mode=True),

            # 2. Structured core attributes (Printers apply valid logfmt quoting natively)
            print_message(data.message, _log_mode=True),
            print_expected(data.expected, _log_mode=True),
            print_value_with_type(data.value, _log_mode=True),
            print_problem(data.problem, _log_mode=True),
            print_context(data.context, _log_mode=True),

            # 3. Location tracing metadata
            print_file_info(location, _log_mode=True),
            print_file_path(location, _log_mode=True),

            # 4. Root cause: the class and the flattened message of a caught exception, when one was passed
            print_intercepted_exception(data.exception, _log_mode=True),
        ]

        # Join only active tokens into a perfectly flat, single-line log stream token row
        return " ".join(part for part in parts if part)


# Singleton mode instance
LOG = LogMessage()


_DESIGN_NOTES = """
# LOG

## Purpose
A machine-readable execution mode that formats all active exception properties 
into standard `key=value` serialization (logfmt). It is explicitly engineered 
for production container injection streams, centralized log aggregators (Elasticsearch, 
Datadog, AWS CloudWatch, Loki), and index-heavy routing engines.

## Token Serialization Integrity
Every value goes through one routine (`logfmt_value`): it is written **bare** when it is non-empty and
free of whitespace, `=`, `"`, backslashes and control characters, and **double-quoted with escaping**
otherwise (`json.dumps`-style: `\\"`, `\\\\`, `\\n`). A real logfmt parser therefore reads every property as one
bounded value without line splitting.

Earlier versions used Python's `repr()` (single quotes). Logfmt does not treat single quotes as quoting, so any
value with a space (`message='Cannot parse age'`) was split into several bogus tokens, lists had no quotes at
all, and truncated values were wrapped twice. Quoting happens exactly once, after truncation.

A `str` value is written as its raw text, any other value as `repr(value)`; the `type=` token tells which.

## Output Scenarios

### 1. Empty Call (Absolute Minimum Data)
When called with zero optional parameters, it maps down to structural tracing data:
```text
error=CORE_ERROR file=main.py line=12 function=run_pipeline path=/usr/app/src/main.py

```

### 2. Message Only Pattern

```text
error=DATABASE_ERROR message="Failed to establish a pool connection to the replica." file=db.py line=84 function=connect path=/usr/app/src/db.py

```

### 3. Full Structured Layout

When fully populated, all complex types are flattened and space-separated chronologically:

```text
error=VALIDATION_ERROR label="Request Payload Validation Failed" message="The submitted account configuration contains illegal data blocks." expected="An active user payload containing a valid enterprise email layout." value="{'email': 'bad_mail', 'tier': 'premium'}" type=dict problem="The provided email string does not contain an '@' sign symbol. Domain resolution check failed for host 'bad_mail'." context="Client IP: 192.168.1.55 Request ID: req-9942a-x" file=validators.py line=204 function=validate_email path=/usr/app/src/validators.py intercepted_exception=ValueError intercepted_message="String validation failed during schema extraction."

```

## Structural Constraints & Pruning Choices

* **Strictest Single-Line Policy**: Newline characters are forbidden (multi-line values are flattened with spaces, and any
  remaining control character is escaped inside the quotes).
* `how_to_fix` checklists are **omitted entirely**. Remediation advice is static, human-oriented guidance that
  would repeat in every log record and only bloat log indexes.
* The **root cause is kept**: a caught exception passed as `exception=e` appears as `intercepted_exception=<class>`
  and, when it has one, `intercepted_message=<message flattened to one line>`. Without it a log record would lose the
  most useful fact about a failure (the traceback chain is not part of a single logfmt row).
* If `data.caller_info` is unallocated, location keys (`file`, `line`, `function`, `path`) completely dissolve from the generated row.

## Singleton Architecture

The class is completely stateless. It is instantiated exactly once as a module-level
immutable singleton (`LOG`). All components utilize this single reference to prevent allocation overhead.
"""
