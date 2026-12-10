# 🎨 `exception/modes` — How an error looks

A mode turns the data of an error into the text that is shown. The data (`SimpleExceptionData`)
knows nothing of how it
will look, so one setting, `SimpleExceptionSettings.MESSAGE_MODE`, changes the look of every error
in the process.
Four modes are built in; [README_CUSTOM_MODES](README_CUSTOM_MODES.md) shows how to write your own.

```python
from simplibs.exception import ParamError, SimpleExceptionSettings, ONELINE

SimpleExceptionSettings.MESSAGE_MODE = ONELINE
str(ParamError(label="age", message="Must be positive", get_location=False))   # -> '⚠️ PARAM_ERROR: age | Message: Must be positive'
```

Every mode reads only the unified `SimpleExceptionData` interface, and every mode shows only the
fields that were given.

## Which mode for what

| You want to … | Use |
|---|---|
| read errors in a console while you develop | `PRETTY` (the default) |
| the same lines without the frame | `SIMPLE` |
| one row per error | `ONELINE` |
| fields that a log system parses | `LOG` |
| a layout of your own | `ModeBase` ([README_CUSTOM_MODES](README_CUSTOM_MODES.md)) |

## A note on the elastic layout

The renderer draws only the lines for which data was given. When the optional fields (`problem`,
`context`,
`how_to_fix`) are left out, the layout shrinks: no empty lines and no dividers around nothing.

## A note on zero arguments

An error raised without any argument (`raise MyError()`) is still readable. The mode falls back to
the one fact it always
has, the file, the line and the function where the error was raised, so a first draft needs no text.

## A note on the fixed columns

Every field has its own visual role: the labels have a fixed width (`Message:   `, `Problem:   `), a
second line of a field is
indented to the same column (`EMPTY_PREFIX`), and the steps of `how_to_fix` are bullets
(`DOT_PREFIX`). Any combination of
given fields therefore lines up in the same columns.

---

## 🧭 Table of Contents

* [`PRETTY`](#pretty)
* [`SIMPLE`](#simple)
* [`ONELINE`](#oneline)
* [`LOG`](#log)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../README.md#-modes--how-an-error-looks)

---

### `PRETTY`

The framed card with every given field on its own line, and the default mode. Reach for it while you
develop: the double lines make an error stand out in a long stream of terminal output, and the
`🔧 How to fix:` checklist sits under a single line of its own.

**Type:** `PrettyMessage`, an instance of `ModeBase` (the object you assign to `MESSAGE_MODE`). This
is the default.

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings, PRETTY

SimpleExceptionSettings.MESSAGE_MODE = PRETTY
```

The same three errors in this mode: nothing given, a message only, and every field given.

```text
1. Empty call (the minimum):
═════════════════════════════════════════════════════════════════
⚠️ ERROR
File info: main.py | line: 12 | function: run_pipeline
File path: /usr/app/src/main.py
═════════════════════════════════════════════════════════════════

2. Message only:
═════════════════════════════════════════════════════════════════
⚠️ ERROR
Message:   An unexpected database error occurred.
File info: main.py | line: 12 | function: run_pipeline
File path: /usr/app/src/main.py
═════════════════════════════════════════════════════════════════

3. Full layout:
═════════════════════════════════════════════════════════════════
⚠️ VALIDATION_ERROR: Request Payload Validation Failed
═════════════════════════════════════════════════════════════════
Message:   The submitted account configuration contains illegal data blocks.
Expected:  An active user payload containing a valid enterprise email layout.
Got:       {'email': 'bad_mail', 'tier': 'premium'} (dict)
Problem:   The provided email string does not contain an '@' sign symbol.
           Domain resolution check failed for host 'bad_mail'.
Context:   Client IP: 192.168.1.55
           Request ID: req-9942a-x
File info: validators.py | line: 204 | function: validate_email
File path: /usr/app/src/validators.py
─────────────────────────────────────────────────────────────────
🔧 How to fix:
     • Ensure the input field enforces front-end email format filtering.
     • Check the downstream gateway router payload parser encoding schema.
═════════════════════════════════════════════════════════════════
Intercepted exception (ValueError):
    String validation failed during schema extraction.
```

The code of the mode is in [README_CUSTOM_MODES](README_CUSTOM_MODES.md#the-pretty-implementation).

[▲ Back to top](#-table-of-contents)

---

### `SIMPLE`

The same lines as `PRETTY` without the frame. Reach for it when the frame is noise: a pipe, a small
terminal, a command-line tool whose output is read by people.

**Type:** `SimpleMessage`, an instance of `ModeBase` (the object you assign to `MESSAGE_MODE`).

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings, SIMPLE

SimpleExceptionSettings.MESSAGE_MODE = SIMPLE
```

The same three errors in this mode: nothing given, a message only, and every field given.

```text
1. Empty call (the minimum):
⚠️ ERROR
File info: main.py | line: 12 | function: run_pipeline
File path: /usr/app/src/main.py

2. Message only:
⚠️ ERROR
Message:   An unexpected database error occurred.
File info: main.py | line: 12 | function: run_pipeline
File path: /usr/app/src/main.py

3. Full layout:
⚠️ VALIDATION_ERROR: Request Payload Validation Failed
Message:   The submitted account configuration contains illegal data blocks.
Expected:  An active user payload containing a valid enterprise email layout.
Got:       {'email': 'bad_mail', 'tier': 'premium'} (dict)
Problem:   The provided email string does not contain an '@' sign symbol.
           Domain resolution check failed for host 'bad_mail'.
Context:   Client IP: 192.168.1.55
           Request ID: req-9942a-x
File info: validators.py | line: 204 | function: validate_email
File path: /usr/app/src/validators.py
🔧 How to fix:
     • Ensure the input field enforces front-end email format filtering.
     • Check the downstream gateway router payload parser encoding schema.
Intercepted exception (ValueError):
    String validation failed during schema extraction.
```

The code of the mode is in [README_CUSTOM_MODES](README_CUSTOM_MODES.md#the-simple-implementation).

[▲ Back to top](#-table-of-contents)

---

### `ONELINE`

The whole error in one row, the fields separated by `|`. Reach for it in an interactive shell or
when errors stream past and you want one row for each.

**Type:** `OnelineMessage`, an instance of `ModeBase` (the object you assign to `MESSAGE_MODE`).

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings, ONELINE

SimpleExceptionSettings.MESSAGE_MODE = ONELINE
```

The same three errors in this mode: nothing given, a message only, and every field given.

```text
1. Empty call (the minimum):
⚠️ ERROR | File info: main.py | line: 12 | function: run_pipeline | File path: /usr/app/src/main.py

2. Message only:
⚠️ ERROR | Message: An unexpected database error occurred. | File info: main.py | line: 12 | function: run_pipeline | File path: /usr/app/src/main.py

3. Full layout:
⚠️ VALIDATION_ERROR: Request Payload Validation Failed | Message: The submitted account configuration contains illegal data blocks. | Expected: An active user payload containing a valid enterprise email layout. | Got: {'email': 'bad_mail', 'tier': 'premium'} (dict) | Problem: The provided email string does not contain an '@' sign symbol. Domain resolution check failed for host 'bad_mail'. | Context: Client IP: 192.168.1.55 Request ID: req-9942a-x | File info: validators.py | line: 204 | function: validate_email | File path: /usr/app/src/validators.py | Intercepted exception (ValueError): String validation failed during schema extraction.
```

💡 **What a row leaves out.** The `how_to_fix` checklist is not in this mode; it would break the
single-row shape. A caught exception (`exception=e`) stays as the last segment, flattened to one
line (class and message, never a traceback), because without it the root cause would be invisible.

💡 **One error in one row.** An error created with `oneline=True` is rendered by `ONELINE` whatever
`MESSAGE_MODE` says:

```python
from simplibs.exception import ParamError

str(ParamError(label="age", message="Must be positive", oneline=True, get_location=False))   # -> '⚠️ PARAM_ERROR: age | Message: Must be positive'
```

The code of the mode is in [README_CUSTOM_MODES](README_CUSTOM_MODES.md#the-oneline-implementation).

[▲ Back to top](#-table-of-contents)

---

### `LOG`

One row of `key="value"` pairs in valid logfmt, for log systems (Datadog, Kibana, Loki, AWS
CloudWatch). Reach for it when a program, not a person, reads the error.

**Type:** `LogMessage`, an instance of `ModeBase` (the object you assign to `MESSAGE_MODE`).

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings, LOG

SimpleExceptionSettings.MESSAGE_MODE = LOG
```

The same three errors in this mode: nothing given, a message only, and every field given.

```text
1. Empty call (the minimum):
error=ERROR file=main.py line=12 function=run_pipeline path=/usr/app/src/main.py

2. Message only:
error=ERROR message="An unexpected database error occurred." file=main.py line=12 function=run_pipeline path=/usr/app/src/main.py

3. Full layout:
error=VALIDATION_ERROR label="Request Payload Validation Failed" message="The submitted account configuration contains illegal data blocks." expected="An active user payload containing a valid enterprise email layout." value="{'email': 'bad_mail', 'tier': 'premium'}" type=dict problem="The provided email string does not contain an '@' sign symbol. Domain resolution check failed for host 'bad_mail'." context="Client IP: 192.168.1.55 Request ID: req-9942a-x" file=validators.py line=204 function=validate_email path=/usr/app/src/validators.py intercepted_exception=ValueError intercepted_message="String validation failed during schema extraction."
```

A value is written bare when that is unambiguous and double-quoted (with escaping) otherwise, so a
logfmt parser reads every field back as exactly one value. A `str` value is written as its raw text,
any other value as its `repr`; the `type=` token tells which.

💡 **What a record leaves out.** `how_to_fix` is not in this mode: it is static guidance that would
repeat in every record. The root cause of a caught exception (`exception=e`) is kept as
`intercepted_exception` and, when it has one, `intercepted_message` (flattened to one line).

The code of the mode is in [README_CUSTOM_MODES](README_CUSTOM_MODES.md#the-log-implementation).

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

The four modes raise no cards of their own. An invalid object assigned to `MESSAGE_MODE` raises
`SETTINGS_ERROR`
(see [README_SETTINGS](../README_SETTINGS.md)); a mode written by you is checked by
`ModeBase.render`, which raises
`MODE_ERROR` (see [README_CUSTOM_MODES](README_CUSTOM_MODES.md#errors-of-this-package)).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-modes--how-an-error-looks)
