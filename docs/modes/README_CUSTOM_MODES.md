# 🧪 `exception/modes` — Write your own mode

If none of the four built-in modes fits, you write your own. That is useful for a command-line tool
with its own look, for a logging
setup with a format of its own, or for a library that formats terminal output. A mode is a class
with one method to write, `_render`.

```python
from simplibs.exception import ModeBase, SimpleExceptionData
from simplibs.exception.modes.printers import print_intro, print_message


class ArrowMode(ModeBase):
    def _render(self, data):
        parts = [print_intro(data.error_name, data.label), print_message(data.message)]
        return " >> ".join(part for part in parts if part)


ARROW = ArrowMode()
ARROW.render(SimpleExceptionData(error_name="DEMO", message="Boom"))   # -> '⚠️ DEMO >> Message:   Boom'
```

Assign the object to `SimpleExceptionSettings.MESSAGE_MODE` to make it the mode of the process. The
printers and the layout constants are not
in the names of the root package; they are imported from `simplibs.exception.modes.printers`.

## How to write your own mode

* **Override `_render(self, data)`** (mandatory). It gets an object that satisfies
  `SimpleExceptionDataProtocol` and returns the final `str`.
* **Never override `render`.** It is the public entry point that the framework calls; it validates
  the data and then calls your `_render`
  (the Template Method pattern). Because `_render` is the only abstract method, a class that
overrides `render` instead cannot be
  instantiated.
* **Collect the lines in a list and join them, leaving out the `None`s.** Every printer returns
  `None` for an empty field, so
  `"\n".join(line for line in lines if line)` is the whole elasticity of a layout.

## A note on reading the location

`SimpleExceptionData` finds the call site only when something reads the property `caller_info`:

1. **On demand.** The stack is inspected only when `data.caller_info` is read, normally by the mode
   while the exception is being constructed.
   A mode that prints no location costs nothing for it.
2. **A stored chain.** On the first read the chain of relevant frames (nearest first) is stored, and
   `get_location` selects one of them. Later reads
   do not depend on what the stack looks like by then.
3. **The value.** It is `None` when location tracking is off or no frame could be resolved,
   otherwise a dictionary with four keys:
   `file` (the short file name), `path` (the full path), `line` (an `int`) and `function` (the name
of the function or method).

## A note on empty fields

Every printer returns `None` when its input is empty or missing (`None`, an empty string, an empty
tuple), and `print_value_with_type`
does so for `UNSET`, which is how a value that was never given is told from the value `None`. A mode
therefore needs no `if` for a field: it
puts all the printers in a list and removes the `None`s. The one printer that always returns a line
is `print_intro`.

---

## 🧭 Table of Contents

* [`ModeBase`](#modebase)
* [The attributes of the data](#the-attributes-of-the-data)
* [`print_intro`](#print_intro)
* [`print_message`](#print_message)
* [`print_value_with_type`](#print_value_with_type)
* [`print_expected`](#print_expected)
* [`print_problem`](#print_problem)
* [`print_context`](#print_context)
* [`print_file_info`](#print_file_info)
* [`print_file_path`](#print_file_path)
* [`print_how_to_fix`](#print_how_to_fix)
* [`print_intercepted_exception`](#print_intercepted_exception)
* [`logfmt_value`](#logfmt_value)
* [`safe_text`](#safe_text)
* [`DOUBLE_LINE`](#double_line)
* [`SINGLE_LINE`](#single_line)
* [`EMPTY_PREFIX`](#empty_prefix)
* [`DOT_PREFIX`](#dot_prefix)
* [The built-in modes as examples](#the-built-in-modes-as-examples)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../README.md#-modes--how-an-error-looks)

---

### `ModeBase`

The abstract base class of every mode.

**Methods:**
* `_render(self, data) -> str`: *Abstract.* The layout of your mode.
* `render(self, data, *, validate=True) -> str`: *Never override.* The entry point. With
  `validate=True` it checks that `data` has the attributes `message` and `error_name`
  and then returns `self._render(data)`. The library itself passes `validate=False`, because it
trusts its own data.

**Raises:**
* `SimpleExceptionModeError` (`MODE_ERROR`): `validate=True` and `data` does not look like exception
  data.

**Example usage:**
```python
from simplibs.exception import LOG

LOG.render(object())                     # -> raises: the object is not exception data
LOG.render(object(), validate=False)     # -> raises: the check is off, so the object is read and has no attributes
```

**Under the hood:**
```python
class ModeBase(ABC):
    @abstractmethod
    def _render(self, data: "SimpleExceptionDataProtocol") -> str:
    def render(
        self,
        data: "SimpleExceptionDataProtocol",
        *,
        validate: bool = True
    ) -> str:
        # 1. Optional data structure validation
        if validate:
            if not hasattr(data, "message") or not hasattr(data, "error_name"):
                raise SimpleExceptionModeError(
                    value=data,
                    label="data",
                    expected="an object satisfying SimpleExceptionDataProtocol",
                    problem="the provided object does not match the expected exception data structure",
                    how_to_fix=(
                        "Pass an instance of SimpleExceptionData or any object implementing its protocol.",
                        "For trusted internal calls, use validate=False to skip this check.",
                    ),
                )

        # 2. Delegate the actual layout rendering to the concrete subclass
        return self._render(data)

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} mode>"
```

💡 `ModeBase` has to be instantiated once (`ARROW = ArrowMode()`): the mode of the settings is an
object, not a class.

---

### The attributes of the data

The public attributes that `_render` can read from `data`. The data is the state of the exception
and does not change while you render it.

| Attribute | Default | Description |
|-----------|---------|-------------|
| `error_name` | `"ERROR"` | The category of the error, printed in the header. |
| `exception` | `None` | The standard exception the error also is: a class or a tuple of classes, or the caught instance (`exception=e`), which `print_intercepted_exception` shows. |
| `value` | `UNSET` | The value that was checked. `UNSET` tells that none was given, so `None` can be a value. |
| `label` | `None` | The name of what was checked (`"user_id"`). |
| `expected` | `None` | What was expected. |
| `message` | `None` | The free-text message. |
| `problem` | `None` | What failed: a `str`, or a `tuple[str, ...]` for several lines. |
| `context` | `None` | The surrounding state (an IP, a request id): a `str` or a `tuple[str, ...]`. |
| `how_to_fix` | `None` | The steps that fix it: a `str` or a `tuple[str, ...]`. |
| `get_location` | `True` | Whether the location is resolved, and which of the relevant frames is taken. |
| `skip_locations` | `()` | Extra frame patterns that are skipped when the location is resolved. |
| `oneline` | `False` | The hint to render this one error with `ONELINE`; the framework acts on it before any mode is called. |
| `caller_info` | | A property: the cached call site as a dictionary (see above), or `None`. |

[▲ Back to top](#-table-of-contents)

---

### `print_intro`

Renders the header: the error name, followed by an optional label.

**Parameters:**
* `error_name` (*str*): The name of the error (`VALUE_ERROR`).
* `label` (*str | None*): What was checked; omitted from the line when empty.
* `prefix` (*str*, keyword-only, default `⚠️ `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str`: `<prefix><error_name>[: <label>]`, or `error=<error_name>[ label=<label>]` in log mode. It
  is the one printer that always returns a line.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_intro

print_intro("VALUE_ERROR", None)   # -> '⚠️ VALUE_ERROR'
print_intro("VALUE_ERROR", "Invalid email format")   # -> '⚠️ VALUE_ERROR: Invalid email format'
print_intro("VALUE_ERROR", "Invalid email format", _log_mode=True)   # -> 'error=VALUE_ERROR label="Invalid email format"'
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_intro(
    error_name: str,
    label: str | None,
    *,
    prefix: str = "⚠️ ",
    _log_mode: bool = False
) -> str:
    # 1. LOG MODE: Structured key-value formatting for log parsers
    if _log_mode:
        if label:
            return f"error={logfmt_value(error_name)} label={logfmt_value(label)}"
        return f"error={logfmt_value(error_name)}"

    # 2. STANDARD MODE: Human-readable presentation header with visual emoji prefix
    if label:
        return f"{prefix}{error_name}: {label}"
    return f"{prefix}{error_name}"
```

</details>

[▲ Back to top](#-table-of-contents)

---
### `print_message`

Renders the free-text message that the developer gave.

**Parameters:**
* `message` (*str | None*): The message.
* `prefix` (*str*, keyword-only, default `Message:   `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_message

print_message("The requested user ID was not found in the database.")   # -> 'Message:   The requested user ID was not found in the database.'
print_message("The requested user ID was not found in the database.", _log_mode=True)   # -> 'message="The requested user ID was not found in the database."'
print_message(None)   # -> None
```

**Under the hood:**
```python
def print_message(
    message: str | None,
    *,
    prefix: str = "Message:   ",
    _log_mode: bool = False
) -> str | None:
    if not message:
        return None

    # 1. LOG MODE: Valid logfmt token for log aggregators
    if _log_mode:
        return f"message={logfmt_value(message)}"

    # 2. STANDARD MODE: Human-friendly literal message rendering with a fixed prefix margin
    return prefix + message
```

[▲ Back to top](#-table-of-contents)

---
### `print_value_with_type`

Renders the value that was checked, with its type. A long value is cut by a truncation step.

**Parameters:**
* `value` (*Any*): The value. `UNSET` means that none was given; `None` is a value like any other.
* `max_length` (*int | None*, default `None`): The length at which the text is cut. `None` takes
  `SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH`.
* `prefix` (*str*, keyword-only, default `Got:       `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str | None`: The line, or `None` when `value` is `UNSET`. A cut text ends with
  `... [truncated, N chars]`, where `N` is the number of characters that were cut off.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_value_with_type

print_value_with_type(42)   # -> 'Got:       42 (int)'
print_value_with_type(None)   # -> 'Got:       None (NoneType)'
print_value_with_type("this is a very long string that will be cut", max_length=20)   # -> "Got:       'this is a very long... [truncated, 25 chars] (str)"
print_value_with_type([1, 2], _log_mode=True)   # -> 'value="[1, 2]" type=list'
print_value_with_type("hello", _log_mode=True)   # -> 'value=hello type=str'
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_value_with_type(
    value: Any,
    max_length: int | None = None,
    *,
    prefix: str = "Got:       ",
    _log_mode: bool = False
) -> str | None:
    # 1. Short-circuit if the value was never supplied
    if value is UNSET:
        return None

    # 2. Extract the display text: standard mode shows repr (with quotes); log mode shows the raw text of a str
    # (the quotes would be a second layer on top of logfmt quoting) and repr for everything else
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
```

</details>

💡 In log mode a `str` is written as its raw text and any other value as its `repr`, so the quotes of
a string are not quoted a second time.

💡 The `repr` is taken through [`safe_text`](#safe_text): an object whose `__repr__` raises is shown as
`<repr() of TypeName failed: ErrorName>` instead of making the whole error fail.

[▲ Back to top](#-table-of-contents)

---
### `print_expected`

Renders what the code expected to get.

**Parameters:**
* `expected` (*str | None*): The condition or the shape that was expected.
* `prefix` (*str*, keyword-only, default `Expected:  `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_expected

print_expected("a positive integer greater than 0")   # -> 'Expected:  a positive integer greater than 0'
print_expected("a positive integer greater than 0", _log_mode=True)   # -> 'expected="a positive integer greater than 0"'
```

**Under the hood:**
```python
def print_expected(
    expected: str | None,
    *,
    prefix: str = "Expected:  ",
    _log_mode: bool = False
) -> str | None:
    if not expected:
        return None

    # 1. LOG MODE: Valid logfmt token for centralized logging
    if _log_mode:
        return f"expected={logfmt_value(expected)}"

    # 2. STANDARD MODE: Human-friendly literal rendering with a fixed prefix margin
    return prefix + expected
```

[▲ Back to top](#-table-of-contents)

---
### `print_problem`

Renders the explanation of what failed. One string or a tuple of lines.

**Parameters:**
* `problem` (*tuple[str, ...] | str | None*): The explanation.
* `prefix` (*str*, keyword-only, default `Problem:   `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.
* `_oneline` (*bool*, keyword-only, default `False`): Return the field as one row, without the
  vertical alignment.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_problem

print_problem(("The database connection timed out after 5 seconds.", "Please check your network configuration and try again."), _oneline=True)   # -> 'Problem:   The database connection timed out after 5 seconds. Please check your network configuration and try again.'
print_problem(("The database connection timed out after 5 seconds.", "Please check your network configuration and try again."), _log_mode=True)   # -> 'problem="The database connection timed out after 5 seconds. Please check your network configuration and try again."'
```

```python
from simplibs.exception.modes.printers import print_problem

print(print_problem(("The database connection timed out after 5 seconds.", "Please check your network configuration and try again.")))
```

```text
Problem:   The database connection timed out after 5 seconds.
           Please check your network configuration and try again.
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_problem(
    problem: tuple[str, ...] | str | None,
    *,
    prefix: str = "Problem:   ",
    _log_mode: bool = False,
    _oneline: bool = False,
) -> str | None:
    if not problem:
        return None

    # --- FAST PATH: Optimize for primitive flat string inputs ---
    if isinstance(problem, str):
        if _log_mode:
            return f"problem={logfmt_value(problem)}"
        return prefix + problem

    # --- STANDARD PATH: Process multi-line collections (tuple) ---
    # 1. LOG MODE: Flatten all lines into a single string for machine processing
    if _log_mode:
        flat_problem = " ".join(problem)
        return f"problem={logfmt_value(flat_problem)}"

    # 2. ONELINE MODE: Inline all items separated by spaces, ignoring vertical margins
    if _oneline:
        return prefix + " ".join(problem)

    # 3. STANDARD MODE: Inline first item, align subsequent items via EMPTY_PREFIX
    first_line = problem[0]
    remaining_lines = problem[1:]

    if not remaining_lines:
        return prefix + first_line

    return prefix + first_line + EMPTY_PREFIX + EMPTY_PREFIX.join(remaining_lines)
```

</details>

💡 The first line stands next to the label and every further line is indented to the same column
(`EMPTY_PREFIX`), so the lines of one field form a column.

[▲ Back to top](#-table-of-contents)

---
### `print_context`

Renders the state around the error (a request id, a record number). One string or a tuple of lines.

**Parameters:**
* `context` (*tuple[str, ...] | str | None*): The surrounding state.
* `prefix` (*str*, keyword-only, default `Context:   `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.
* `_oneline` (*bool*, keyword-only, default `False`): Return the field as one row, without the
  vertical alignment.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_context

print_context(("Occurred during the batch migration of user profiles.", "Processing record chunk #42 (items 4200-4300)."), _oneline=True)   # -> 'Context:   Occurred during the batch migration of user profiles. Processing record chunk #42 (items 4200-4300).'
print_context(("Occurred during the batch migration of user profiles.", "Processing record chunk #42 (items 4200-4300)."), _log_mode=True)   # -> 'context="Occurred during the batch migration of user profiles. Processing record chunk #42 (items 4200-4300)."'
```

```python
from simplibs.exception.modes.printers import print_context

print(print_context(("Occurred during the batch migration of user profiles.", "Processing record chunk #42 (items 4200-4300).")))
```

```text
Context:   Occurred during the batch migration of user profiles.
           Processing record chunk #42 (items 4200-4300).
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_context(
    context: tuple[str, ...] | str | None,
    *,
    prefix: str = "Context:   ",
    _log_mode: bool = False,
    _oneline: bool = False,
) -> str | None:
    if not context:
        return None

    # --- FAST PATH: Optimize for primitive flat string inputs ---
    if isinstance(context, str):
        if _log_mode:
            return f"context={logfmt_value(context)}"
        return prefix + context

    # --- STANDARD PATH: Process multi-line collections (tuple) ---
    # 1. LOG MODE: Flatten all lines into a single string for machine processing
    if _log_mode:
        flat_context = " ".join(context)
        return f"context={logfmt_value(flat_context)}"

    # 2. ONELINE MODE: Inline all items separated by spaces, ignoring vertical margins
    if _oneline:
        return prefix + " ".join(context)

    # 3. STANDARD MODE: Inline first item, align subsequent items via EMPTY_PREFIX
    first_line = context[0]
    remaining_lines = context[1:]

    if not remaining_lines:
        return prefix + first_line

    return prefix + first_line + EMPTY_PREFIX + EMPTY_PREFIX.join(remaining_lines)
```

</details>

[▲ Back to top](#-table-of-contents)

---
### `print_file_info`

Renders the short location: the file, the line and the function where the error was raised.

**Parameters:**
* `caller_info` (*dict | None*): The `caller_info` of the data: the keys `file`, `path`, `line` and
  `function`.
* `prefix` (*str*, keyword-only, default `File info: `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_file_info
EXAMPLE_DATA = {"file": "service.py", "path": "/home/user/project/src/auth/service.py", "line": 42, "function": "login_user"}

print_file_info(EXAMPLE_DATA)   # -> 'File info: service.py | line: 42 | function: login_user'
print_file_info(EXAMPLE_DATA, _log_mode=True)   # -> 'file=service.py line=42 function=login_user'
print_file_info(None)   # -> None
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_file_info(
    caller_info: dict | None,
    *,
    prefix: str = "File info: ",
    _log_mode: bool = False
) -> str | None:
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
```

</details>

[▲ Back to top](#-table-of-contents)

---
### `print_file_path`

Renders the full path of the file where the error was raised.

**Parameters:**
* `caller_info` (*dict | None*): The `caller_info` of the data.
* `prefix` (*str*, keyword-only, default `File path: `): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_file_path
EXAMPLE_DATA = {"file": "service.py", "path": "/home/user/project/src/auth/service.py", "line": 42, "function": "login_user"}

print_file_path(EXAMPLE_DATA)   # -> 'File path: /home/user/project/src/auth/service.py'
print_file_path(EXAMPLE_DATA, _log_mode=True)   # -> 'path=/home/user/project/src/auth/service.py'
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_file_path(
    caller_info: dict | None,
    *,
    prefix: str = "File path: ",
    _log_mode: bool = False
) -> str | None:
    if not caller_info:
        return None

    path = caller_info["path"]

    # 1. LOG MODE: Valid logfmt token (Windows paths contain backslashes and are therefore quoted)
    if _log_mode:
        return f"path={logfmt_value(path)}"

    # 2. STANDARD MODE: Human-friendly literal file path rendering
    return prefix + path
```

</details>

[▲ Back to top](#-table-of-contents)

---
### `print_how_to_fix`

Renders the steps that fix the problem as a checklist.

**Parameters:**
* `how_to_fix` (*tuple[str, ...] | str | None*): The steps.
* `prefix` (*str*, keyword-only, default `🔧 How to fix:`): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.
* `_oneline` (*bool*, keyword-only, default `False`): Return the field as one row, without the
  vertical alignment.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_how_to_fix

print_how_to_fix(("Ensure the input field enforces front-end email format filtering.", "Check the downstream gateway router payload parser encoding schema."), _oneline=True)   # -> '🔧 How to fix: Ensure the input field enforces front-end email format filtering. Check the downstream gateway router payload parser encoding schema.'
print_how_to_fix(("Ensure the input field enforces front-end email format filtering.", "Check the downstream gateway router payload parser encoding schema."), _log_mode=True)   # -> 'how_to_fix="Ensure the input field enforces front-end email format filtering. Check the downstream gateway router payload parser encoding schema."'
```

```python
from simplibs.exception.modes.printers import print_how_to_fix

print(print_how_to_fix(("Ensure the input field enforces front-end email format filtering.", "Check the downstream gateway router payload parser encoding schema.")))
```

```text
🔧 How to fix:
     • Ensure the input field enforces front-end email format filtering.
     • Check the downstream gateway router payload parser encoding schema.
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_how_to_fix(
    how_to_fix: tuple[str, ...] | str | None,
    *,
    prefix: str = "🔧 How to fix:",
    _log_mode: bool = False,
    _oneline: bool = False,
) -> str | None:
    if not how_to_fix:
        return None

    # --- FAST PATH: Optimize for primitive flat string inputs ---
    if isinstance(how_to_fix, str):
        if _log_mode:
            return f"how_to_fix={logfmt_value(how_to_fix)}"
        if _oneline:
            return prefix + " " + how_to_fix
        return prefix + DOT_PREFIX + how_to_fix

    # --- STANDARD PATH: Process multi-line collections (tuple) ---
    # 1. LOG MODE: Flatten all checklist steps into a single machine-safe token
    if _log_mode:
        flat_fix = " ".join(how_to_fix)
        return f"how_to_fix={logfmt_value(flat_fix)}"

    # 2. ONELINE MODE: Inline all items separated by spaces, removing vertical bullets
    if _oneline:
        return prefix + " " + " ".join(how_to_fix)

    # 3. STANDARD MODE: Rich vertical bulleted list layout
    return prefix + DOT_PREFIX + DOT_PREFIX.join(how_to_fix)
```

</details>

💡 Every step, the first included, gets its own bullet (`DOT_PREFIX`). The built-in `ONELINE` and
`LOG` modes do not call this printer at all.

[▲ Back to top](#-table-of-contents)

---
### `print_intercepted_exception`

Renders the exception that was caught in a `try`/`except` block and passed as `exception=e`. Its text is taken
through [`safe_text`](#safe_text), so a caught exception whose `__str__` raises is shown as
`<str() of TypeName failed: ErrorName>` instead of breaking the report. An exception that is falsy (a class that
defines `__bool__` or `__len__`) is rendered like any other.

**Parameters:**
* `exception` (*Any*): The caught exception. Only an exception instance is rendered; a class, or
  anything else, gives `None`.
* `prefix` (*str*, keyword-only, default `Intercepted exception`): The label in front of the value.
* `_log_mode` (*bool*, keyword-only, default `False`): Return the logfmt token instead of the text
  for people.
* `_oneline` (*bool*, keyword-only, default `False`): Return the field as one row, without the
  vertical alignment.

**Returns:**
* `str | None`: The line, or `None` when there is nothing to show.

**Example usage:**
```python
from simplibs.exception.modes.printers import print_intercepted_exception

print_intercepted_exception(ValueError("Expecting value: line 1 column 1 (char 0)"), _oneline=True)   # -> 'Intercepted exception (ValueError): Expecting value: line 1 column 1 (char 0)'
print_intercepted_exception(ValueError("Expecting value: line 1 column 1 (char 0)"), _log_mode=True)   # -> 'intercepted_exception=ValueError intercepted_message="Expecting value: line 1 column 1 (char 0)"'
print_intercepted_exception(ValueError)   # -> None
```

```python
from simplibs.exception.modes.printers import print_intercepted_exception

print(print_intercepted_exception(ValueError("Expecting value: line 1 column 1 (char 0)")))
```

```text
Intercepted exception (ValueError):
    Expecting value: line 1 column 1 (char 0)
```

<details>
<summary>🔍 Under the hood</summary>

```python
def print_intercepted_exception(
    exception: Any,
    *,
    prefix: str = "Intercepted exception",
    _log_mode: bool = False,
    _oneline: bool = False,
) -> str | None:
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
```

</details>

💡 A message of several lines is flattened to one line in `_oneline` and log mode.

[▲ Back to top](#-table-of-contents)

---
### `logfmt_value`

Turns a text into one valid logfmt token. The helper behind the `_log_mode` of every printer; use it
when you write a key-value printer of your own.

**Parameters:**
* `text` (*str*): The display text, already flattened and, if needed, truncated.

**Returns:**
* `str`: The text itself when it is non-empty and has no whitespace, `=`, `"`, backslash or control
  character; otherwise the text in double quotes with JSON-style escaping (always so for the empty
  string).

**Example usage:**
```python
from simplibs.exception.modes.printers import logfmt_value

logfmt_value("PARAM_ERROR")   # -> 'PARAM_ERROR'
logfmt_value("Cannot parse age")   # -> '"Cannot parse age"'
logfmt_value("")   # -> '""'
f"message={logfmt_value('Cannot parse age')}"   # -> 'message="Cannot parse age"'
```

**Under the hood:**
```python
def logfmt_value(text: str) -> str:
    if text and not any(char in '="\\' or char.isspace() or not char.isprintable() for char in text):
        return text
    return json.dumps(text, ensure_ascii=False)
```

💡 `repr()` is not a substitute: it uses single quotes, which logfmt parsers do not recognize, so a
value with a space is split into several wrong tokens.

[▲ Back to top](#-table-of-contents)

---

### `safe_text`

Turns any object into text with `str()` or `repr()` and never raises. Use it in a printer of your own for
everything that belongs to the user (the inspected value, the text of a caught exception): the message of an exception
is built inside its constructor, so a `__repr__` that raises would replace the real error with an unrelated one.

**Parameters:**
* `value` (*Any*): Any object.
* `as_repr` (*bool*, keyword-only, default `False`): `True` for `repr(value)`, `False` for `str(value)`.

**Returns:**
* `str`: The text; when the conversion fails (it raises, or returns something that is not a string), the marker
  `<repr() of TypeName failed: ErrorName>` (or `<str() of ...>`).

**Raises:**
* Nothing. Only `Exception` is caught: `KeyboardInterrupt` and `SystemExit` still propagate.

**Example usage:**
```python
from simplibs.exception.modes.printers import safe_text

class Broken:
    def __repr__(self):
        raise RuntimeError("boom")

safe_text(42)                       # -> '42'
safe_text("text", as_repr=True)     # -> "'text'"
safe_text(Broken(), as_repr=True)   # -> '<repr() of Broken failed: RuntimeError>'
```

**Under the hood:**
```python
def safe_text(value: Any, *, as_repr: bool = False) -> str:
    try:
        return repr(value) if as_repr else str(value)
    except Exception as error:
        return f"<{'repr' if as_repr else 'str'}() of {type(value).__name__} failed: {type(error).__name__}>"
```

[▲ Back to top](#-table-of-contents)

---

### `DOUBLE_LINE`

The primary frame line.

**Type:** `str`

**Value:** `═` repeated 65 times.

**Used for:** the top and the bottom of a `PRETTY` card, and below the header when more fields
follow it.

**Example usage:**
```python
from simplibs.exception.modes.printers import DOUBLE_LINE

DOUBLE_LINE   # -> '═════════════════════════════════════════════════════════════════'
```

**Under the hood:**
```python
DOUBLE_LINE = "═" * 65
```

[▲ Back to top](#-table-of-contents)

---
### `SINGLE_LINE`

The secondary divider.

**Type:** `str`

**Value:** `─` repeated 65 times.

**Used for:** separating the `🔧 How to fix:` block from the data above it.

**Example usage:**
```python
from simplibs.exception.modes.printers import SINGLE_LINE

SINGLE_LINE   # -> '─────────────────────────────────────────────────────────────────'
```

**Under the hood:**
```python
SINGLE_LINE = "─" * 65
```

[▲ Back to top](#-table-of-contents)

---
### `EMPTY_PREFIX`

The margin of a field that has more lines.

**Type:** `str`

**Value:** a newline followed by 11 spaces.

**Used for:** aligning the further lines of a multi-line field (`problem`, `context`) under the
first one: 11 is the width of a label such as `Problem:   `.

**Example usage:**
```python
from simplibs.exception.modes.printers import EMPTY_PREFIX

EMPTY_PREFIX   # -> '\n           '
```

**Under the hood:**
```python
EMPTY_PREFIX = "\n           "
```

[▲ Back to top](#-table-of-contents)

---
### `DOT_PREFIX`

The bullet of a checklist step.

**Type:** `str`

**Value:** a newline, 5 spaces and `• `.

**Used for:** the steps beneath the `🔧 How to fix:` header. It is indented a little under the header
on purpose, so the steps read as one list.

**Example usage:**
```python
from simplibs.exception.modes.printers import DOT_PREFIX

DOT_PREFIX   # -> '\n     • '
```

**Under the hood:**
```python
DOT_PREFIX = "\n     • "
```

[▲ Back to top](#-table-of-contents)

---

### The built-in modes as examples

The four built-in modes are written with the printers above. The pattern is the same in all of them:
**collect the formatted segments in a sequence,
then join the ones that are not `None`**. Their output is shown in [README_MODES](README_MODES.md).

#### The `PRETTY` implementation

**Under the hood:**
```python
class PrettyMessage(ModeBase):
    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
        location = data.caller_info

        # Check if we have any granular structured data for the inner body block
        has_details = any(
            [
                data.expected,
                data.value is not UNSET,
                data.problem,
                data.context,
            ]
        )

        lines = [

            # 1. Primary identification header (⚠️ ERROR_NAME: label)
            DOUBLE_LINE,
            print_intro(data.error_name, data.label),

            # 2. Render secondary line ONLY if granular structure details follow
            DOUBLE_LINE if has_details else None,

            # 3. Core body section (Printers return None internally if fields are omitted)
            print_message(data.message),
            print_expected(data.expected),
            print_value_with_type(data.value),
            print_problem(data.problem),
            print_context(data.context),

            # 4. Shared location metadata components
            print_file_info(location),
            print_file_path(location),

            # 5. Actionable remediation block (How to fix)
            SINGLE_LINE if data.how_to_fix else None,
            print_how_to_fix(data.how_to_fix),
            DOUBLE_LINE,

            # 6. Captured underlying exception block at the absolute bottom
            print_intercepted_exception(data.exception),
        ]

        return "\n".join(line for line in lines if line)
```

#### The `SIMPLE` implementation

**Under the hood:**
```python
class SimpleMessage(ModeBase):
    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
        location = data.caller_info

        lines = [
            # 1. Primary identification header (⚠️ ERROR_NAME: label)
            print_intro(data.error_name, data.label),

            # 2. Core exception details (Printers return None if values are omitted)
            print_message(data.message),
            print_expected(data.expected),
            print_value_with_type(data.value),
            print_problem(data.problem),
            print_context(data.context),

            # 3. Shared location metadata components
            print_file_info(location),
            print_file_path(location),

            # 4. Actionable remediation block (How to fix)
            print_how_to_fix(data.how_to_fix),

            # 5. Captured underlying exception block at the absolute bottom
            print_intercepted_exception(data.exception),
        ]

        # Join only existing segments—empty rows caused by missing data dissolve instantly
        return "\n".join(line for line in lines if line)
```

#### The `ONELINE` implementation

**Under the hood:**
```python
class OnelineMessage(ModeBase):
    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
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
```

#### The `LOG` implementation

**Under the hood:**
```python
class LogMessage(ModeBase):
    def _render(
        self: "ModeBaseProtocol", data: "SimpleExceptionDataProtocol"
    ) -> str:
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
```

---

### Errors of this package

| Error name | Card | Wraps | Raised by | When |
|------------|------|-------|-----------|------|
| `MODE_ERROR` | `SimpleExceptionModeError` | | `ModeBase.render` | `validate=True` and the object has no `message` or no `error_name`. |

The printers raise nothing: an empty input gives `None`.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-modes--how-an-error-looks)
