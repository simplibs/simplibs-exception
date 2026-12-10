# 📝 `exception/core/SimpleExceptionData`

**The state of an exception as plain data, with no formatting logic at all.**

`SimpleExceptionData` is the single source of truth for what an error knows: its name, message, value, hints and
the place it was raised from. It separates that state from the formatting rules, the layout engines and Python's
dynamic inheritance, so the state stays serializable and testable, and does not depend on how (or whether) the
error is finally printed to a console or a log.

```python
from simplibs.exception import SimpleExceptionData

data = SimpleExceptionData(label="age", value=-5)

data.error_name              # -> 'ERROR'
data.to_dict()["value"]      # -> -5
```

## A note on the role of the class

The class is a container and nothing else. It declares the fields, enforces the defaults, exposes a location
property backed by a stored frame chain, and provides the serializers. It contains no printing, no terminal
formatting and no layout drawing. It structurally satisfies
[`SimpleExceptionDataProtocol`](protocols/README_PROTOCOLS.md#simpleexceptiondataprotocol), and every concrete error class of the family either inherits from it
(cooperative multiple inheritance) or carries it as a data payload.

## A note on `UNSET`

The `value` can be anything, including a literal `None`, so "not given" needs a marker of its own. The field
uses the sentinel `UNSET`, which tells an omitted `value` apart from a `value` that was passed as `None`.

---

## 🧭 Table of Contents

* [`SimpleExceptionData`](#simpleexceptiondata)
* [`caller_info`](#caller_info)
* [How the frames are collected](#how-the-frames-are-collected)
* [`to_dict()`](#to_dict)
* [`to_debug_dict()`](#to_debug_dict)
* [`to_json()`](#to_json)
* [Under the hood](#under-the-hood)
* [Errors of this class](#errors-of-this-class)

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)

---

### `SimpleExceptionData`

The dataclass that holds the state. Every field has a default, so it can be created with no arguments.

**Attributes:**

| Attribute | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `error_name` | `str` | `"ERROR"` | The primary exception category or name printed in the header of the report. |
| `exception` | `type[Exception] \| tuple[type[Exception], ...]` | `None` | The exception class used for the injection into the class hierarchy. At runtime it may also hold a caught exception instance (see below). |
| `value` | `Any` | `UNSET` | The live runtime object that failed validation (`None` is handled natively thanks to the `UNSET` sentinel). |
| `label` | `str` | `None` | An identifier for the inspected value (for example `"user_id"`). |
| `expected` | `str` | `None` | The constraint that describes what state was anticipated. |
| `message` | `str` | `None` | A traditional free-text message for the developer. |
| `problem` | `str` / `tuple[str, ...]` | `None` | An explanation of what failed. A tuple gives several lines. |
| `context` | `str` / `tuple[str, ...]` | `None` | Supplementary environment data (IP addresses, hashes, request IDs). |
| `how_to_fix` | `str` / `tuple[str, ...]` | `None` | Actionable steps, formatted as a checklist. |
| `get_location` | `int` / `bool` | `True` | The switch for the stack lookup, or the depth to use (an index into the frame chain). |
| `skip_locations` | `tuple[str, ...]` | `()` | File path patterns or modules to filter out when the stack is scanned. |
| `_location_frames` | `tuple[dict, ...]` | `UNSET` | A private slot with the chain of relevant frames (nearest first) behind `caller_info`. |
| `oneline` | `bool` | `False` | A hint to output the exception as one flattened row. |

**Notes on the matrix:**
* **`exception` holds a class, a caught instance, or a tuple of those.** A class (for example `ValueError`) only
  drives the injection, so the new exception can also be caught by that type. A caught *instance*
  (`except ValueError as e:` then `exception=e`) does the same with its class, additionally has its message
  rendered as an `Intercepted exception` block at the end of the PRETTY and SIMPLE output, and becomes the
  `__cause__`. Several values given as a tuple are merged with the class-level default (see
  [README_EXCEPTION](README_EXCEPTION.md)).
* **Identity semantics.** The dataclass is declared with `eq=False`. Exceptions are identity objects, so they stay
  hashable (sets, dict keys, caches) and two errors never compare equal merely because their payloads match.

**Example usage:**
```python
from simplibs.exception import SimpleExceptionData

SimpleExceptionData().error_name                                       # -> 'ERROR'
SimpleExceptionData(label="age") == SimpleExceptionData(label="age")   # -> False
len({SimpleExceptionData(), SimpleExceptionData()})                    # -> 2
```

[▲ Back to top](#-table-of-contents)

---

### `caller_info`

A property: the call site of the error as a dictionary with the keys `file`, `path`, `line` and `function`, or
`None` when the location is muted or cannot be resolved. Resolving a file path and a line number means walking
live frame objects of the interpreter, which is costly, so the class uses **lazy evaluation** with **defensive
caching**.

**The lifecycle of `caller_info`:**

1. **Instantiation.** The field `_location_frames` starts as `UNSET`. For a `SimpleException` the first read of
   `caller_info` happens while the message is rendered, i.e. **during construction**, so the stack is inspected
   exactly once, at the moment the exception is created (not when it is raised or printed later).
2. **First access.** The first read checks the configuration:
   * If `get_location` is `False` (or `0`), the property returns `None` at once, without inspecting any frame and
     without creating a chain.
   * If `_location_frames` is `UNSET`, the engine runs the stack utility `collect_frames()`, which returns the
     **chain of relevant frames, nearest first**.
3. **Storing the chain.** The chain (a tuple of dictionaries with `file`, `path`, `line` and `function`) is
   written to `_location_frames`.
4. **Picking a frame.** `get_location` is an index into the chain (1 = the nearest relevant frame, 2 = its caller,
   ...). A value beyond the end of the chain resolves to the outermost relevant frame. Every read returns a fresh
   copy of the chosen dictionary, so callers cannot corrupt the stored chain.
5. **Shifting the location.** `with_location_offset()` hands the same chain to a clone and only changes the index,
   so the result never depends on the stack of whoever applies the offset.

**Example usage:**
```python
from simplibs.exception import ParamError

def handler():
    return ParamError("x", label="age")

list(handler().caller_info)                          # -> ['file', 'path', 'line', 'function']
handler().caller_info["function"]                    # -> 'handler'
ParamError("x", get_location=False).caller_info      # -> None
```

> 💡 The frames of the library are hidden by the blacklists that `SimpleException` merges when it is created. A
> bare `SimpleExceptionData` does not merge them, so its `caller_info` can point into the library itself. Ask a
> `SimpleException` for the location.

[▲ Back to top](#-table-of-contents)

---

### How the frames are collected

The utility `collect_frames` is a decoupled diagnostic tool built on five design principles.

#### 1. A lazy walk that does not touch the disk

The engine starts at `inspect.currentframe()` and follows `f_back`. It never builds the full `inspect.stack()`
list, never reads source lines from disk, and stops as soon as it has collected enough frames (`max(32, depth)`).

#### 2. Cross-platform path normalization

Frame paths and path patterns are normalized with a plain `replace("\\", "/")` before they are compared.
(`Path.as_posix()` was dropped: it only converts backslashes on Windows, so patterns written with backslashes
silently stopped matching on Linux and macOS.)

#### 3. Content-based filtering instead of hardcoded offsets

Instead of fragile integer offsets, the engine filters dynamically. A pattern is either a **path fragment** or a
**module prefix** (`module:<name>`, matched against the `__name__` of the frame). The system hides the ecosystem
by *module name*, so your own code is never swallowed just because your project sits in a directory called
`simplibs/`, and code run from `exec`, the REPL or `<string>` stays visible.

#### 4. The safety net: the nearest frame, not the outermost

If every frame is excluded, the engine returns the **nearest** frame instead of nothing. The nearest frame is where
the problem happened; the old fallback (the outermost frame, i.e. the program entry point) was misleading.

#### 5. The "do no harm" zero-crash directive

As a diagnostic utility that runs while an error is being handled, it must never cause a crash. The whole body is
wrapped in a `try-except`, and any unexpected interpreter anomaly degrades to an empty chain (and `caller_info` to
`None`).

```python
from simplibs.exception.core._helpers.tracing.collect_frames import collect_frames

def entry():
    return collect_frames()

entry()[0]["function"]                  # -> 'entry'
list(entry()[0])                        # -> ['file', 'path', 'line', 'function']
```

[▲ Back to top](#-table-of-contents)

---

### `to_dict()`

Compiles a compact dictionary of the public diagnostic data: `error_name`, `label`, `message`, `expected`, `value`,
`problem`, `context` and `how_to_fix`.

**Returns:**
* `dict[str, Any]`: The public fields. The configuration flags (`oneline`, `get_location`) and the location
  metadata are left out, to keep public logs clean.

**Raises:**
* Nothing of its own.

Only `value` can be `UNSET`, and it is dropped when it was not given; every other field that was not given is
`None` in the result.

**Example usage:**
```python
from simplibs.exception import SimpleExceptionData

list(SimpleExceptionData(label="age", value=-5).to_dict())
# -> ['error_name', 'label', 'message', 'expected', 'value', 'problem', 'context', 'how_to_fix']
"value" in SimpleExceptionData().to_dict()          # -> False
SimpleExceptionData(value=None).to_dict()["value"]  # -> None
```

[▲ Back to top](#-table-of-contents)

---

### `to_debug_dict()`

A low-level snapshot for telemetry systems, crash logs and debugging pipelines.

**Returns:**
* `dict[str, Any]`: Everything from `to_dict()`, plus:
  * `"caller_info"`: the fully resolved call-site metadata (only when there is one),
  * `"intercepted_exception"`: a `"ClassName: message"` summary, computed and not stored, only when `exception`
    holds a caught instance (a bare exception class adds nothing),
  * `"rendered_message"`: the exact text shown to the user. It is read defensively with `getattr`, because the
    method can run before the message has been compiled.

**Raises:**
* Nothing of its own.

**Example usage:**
```python
from simplibs.exception import ParamError

try:
    int("abc")
except ValueError as caught:
    error = ParamError("Cannot parse age", label="age", exception=caught)

list(error.to_debug_dict())[-3:]                                      # -> ['caller_info', 'intercepted_exception', 'rendered_message']
error.to_debug_dict()["intercepted_exception"].startswith("ValueError: ")    # -> True
```

[▲ Back to top](#-table-of-contents)

---

### `to_json()`

Converts the output of `to_dict()` to a compact JSON string without indentation. Non-primitive objects inside the
state are turned into strings safely (`default=str`).

**Returns:**
* `str`: A JSON document.

**Raises:**
* Nothing of its own.

**Example usage:**
```python
import json
from simplibs.exception import SimpleExceptionData

data = SimpleExceptionData(label="age", value=-5)

json.loads(data.to_json())["value"]            # -> -5
json.loads(data.to_json())["message"] is None  # -> True
```

[▲ Back to top](#-table-of-contents)

---

### Under the hood

The real code of the state class, the frame collector and the two serializers:

```python
@dataclass(eq=False)
class SimpleExceptionData:

    # --- Core exception info ---
    error_name: str = "ERROR"
    # The class-level default: one exception class or a tuple of classes. The attribute of an instance can also
    # hold a caught instance (`exception=e`); see `normalize_exception`.
    exception: type[Exception] | tuple[type[Exception], ...] | None = None

    # --- Info about the inspected value ---
    # The sentinel MUST remain here because the value can literally be anything (including None)
    value: Any = UNSET

    # --- Exception description ---
    label: str | None = None
    expected: str | None = None
    message: str | None = None
    problem: str | tuple[str, ...] | None = None
    context: str | tuple[str, ...] | None = None

    # --- How to fix ---
    how_to_fix: str | tuple[str, ...] | None = None

    # --- Location info ---
    get_location: int | bool = True
    skip_locations: tuple[str, ...] = ()
    _location_frames: tuple[dict[str, Any], ...] | UnsetType = UNSET

    # --- Single-line output ---
    oneline: bool = False

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

    @property
    def caller_info(self) -> dict[str, Any] | None:
        # 1. Immediately short-circuit if the consumer explicitly muted tracking
        if not self.get_location:
            return None

        # 2. Collect the frame chain only if it has never been collected
        if self._location_frames is UNSET:
            self._location_frames = collect_frames(
                excluded_patterns=self.skip_locations,
                depth=int(self.get_location),
            )

        # 3. Pick the requested frame (1 = nearest relevant frame), clamped to the chain
        # noinspection PyTypeChecker
        frames: tuple[dict[str, Any], ...] = self._location_frames
        if not frames:
            return None
        index = max(1, min(int(self.get_location), len(frames))) - 1
        return dict(frames[index])

    # -------------------------------------------------------------------------
    # Serializers
    # -------------------------------------------------------------------------

    def to_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        return _to_dict(self)

    def to_debug_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        return _to_debug_dict(self)

    def to_json(self: "SimpleExceptionDataProtocol") -> str:
        return json.dumps(self.to_dict(), default=str)
```

```python
_MODULE_MARKER = "module:"
_CHAIN_LIMIT = 32


def collect_frames(
    excluded_patterns: tuple[str, ...] = (),
    depth: int = 1,
) -> tuple[dict[str, Any], ...]:
    frame = None
    try:
        # 1. Start at the caller of this utility (the utility's own frame is never a candidate)
        frame = inspect.currentframe()
        frame = frame.f_back if frame is not None else None

        # 2. Split the compiled patterns into path fragments and module prefixes
        path_patterns: list[str] = []
        module_prefixes: list[str] = []
        for raw in excluded_patterns or ():
            if not isinstance(raw, str):
                continue
            if raw.startswith(_MODULE_MARKER):
                prefix = raw[len(_MODULE_MARKER):].strip()
                if prefix:
                    module_prefixes.append(prefix)
            else:
                fragment = raw.replace("\\", "/")
                if fragment:
                    path_patterns.append(fragment)

        def describe(current: Any) -> dict[str, Any]:
            code = current.f_code
            return {
                "file": os.path.basename(code.co_filename),
                "path": code.co_filename,
                "line": current.f_lineno,
                "function": code.co_name,
            }

        # 3. Walk outwards, keeping every valid frame up to the requested depth
        limit = max(_CHAIN_LIMIT, depth)
        nearest = None
        valid: list[dict[str, Any]] = []
        while frame is not None and len(valid) < limit:
            if nearest is None:
                nearest = describe(frame)

            normalized_path = frame.f_code.co_filename.replace("\\", "/")
            module_name = frame.f_globals.get("__name__")
            hidden = any(fragment in normalized_path for fragment in path_patterns) or (
                isinstance(module_name, str)
                and any(module_name == m or module_name.startswith(m + ".") for m in module_prefixes)
            )
            if not hidden:
                valid.append(describe(frame))
            frame = frame.f_back

        # 4. Safety net: never come back empty-handed on a live stack
        if valid:
            return tuple(valid)
        return (nearest,) if nearest is not None else ()

    except Exception:
        # Diagnostic utility must never cause a crash; it degrades gracefully to an empty chain.
        return ()
    finally:
        # Frames reference their locals; dropping the reference avoids needless reference cycles.
        del frame
```

```python
def to_dict(
    self: "SimpleExceptionDataProtocol"
) -> dict[str, Any]:
    # Explicit definition of public business-logic attributes
    candidates = {
        "error_name": self.error_name,
        "label": self.label,
        "message": self.message,
        "expected": self.expected,
        "value": self.value,
        "problem": self.problem,
        "context": self.context,
        "how_to_fix": self.how_to_fix,
    }

    # Filter out UNSET values dynamically
    return {key: val for key, val in candidates.items() if val is not UNSET}
```

```python
def to_debug_dict(
    self: "SimpleExceptionDataProtocol"
) -> dict[str, Any]:
    # 1. Establish foundation using the standard public serialization
    result = to_dict(self)

    # 2. Inject lazy-loaded, structural location footprint metadata
    # (Extracts file, path, line, function from the dynamic execution context)
    if self.caller_info:
        result["caller_info"] = self.caller_info

    # 3. Summarize the intercepted exception, but only when a caught instance was passed in
    # (a bare exception class carries no message and is not an "intercepted" failure)
    # Imported at call time: a top-level import would close an import cycle (Data -> serializations -> lifecycle -> Data)
    from ..lifecycle.init_utils.find_caught_exception import find_caught_exception

    intercepted = find_caught_exception(getattr(self, "exception", None))
    if intercepted is not None:
        result["intercepted_exception"] = f"{type(intercepted).__name__}: {intercepted}"

    # 4. Inject the absolute compiled console layout output representation string
    # (Safe-guarding via getattr in case serialization executes pre-initialization)
    rendered_msg = getattr(self, "rendered_message", None)
    if rendered_msg:
        result["rendered_message"] = rendered_msg

    return result
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this class

It raises **no cards of its own**: it is a data container, and the checks of the subclasses of `SimpleException`
belong to [README_EXCEPTION](README_EXCEPTION.md#subclass-contract-verification-__init_subclass__).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)
