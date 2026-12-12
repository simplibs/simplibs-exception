# 🔧 `exception/core/SimpleExceptionSettings`

**The global defaults of the error framework, validated every time one of them changes.**

`SimpleExceptionSettings` is a runtime configuration registry that governs how every exception in your project
behaves: how the location is resolved and how the message is laid out. The settings are stateful, can be changed
at any time, and are restored to factory defaults by one call. The class is a static namespace and is
**intentionally protected against instantiation**.

```python
from simplibs.exception import LOG, SimpleExceptionSettings

SimpleExceptionSettings.MESSAGE_MODE = LOG
SimpleExceptionSettings.MESSAGE_MODE      # -> <LogMessage mode>
SimpleExceptionSettings.reset()
```

## A note on the static namespace

The registry cannot be instantiated. `SimpleExceptionSettings()` raises a `SimpleExceptionSettingsError` with clear
instructions on how to use the settings. Every write to an attribute is intercepted by the metaclass and
validated, so a typo in a name or a value of the wrong type is rejected at once, before it can affect anything
downstream.

## A note on the one-way dependency

The settings consume the layout modes (`PRETTY` and the others), so a mode must never import the settings at module
level: that would close a circular initialization loop. The one accepted exception is the printer
`print_value_with_type`, which reads `VALUE_TRUNCATION_LENGTH` through a lazy import inside the function, at render
time. A custom mode that wants a different limit passes `max_length` to the printer instead of reading the settings.

---

## 🧭 Table of Contents

* [`SimpleExceptionSettings`](#simpleexceptionsettings)
* [`GET_LOCATION`](#get_location)
* [`LOCATION_BLACKLIST`](#location_blacklist)
* [`MESSAGE_MODE`](#message_mode)
* [`SHOW_INTERNAL_FRAMES`](#show_internal_frames)
* [`VALUE_TRUNCATION_LENGTH`](#value_truncation_length)
* [`reset()`](#reset)
* [The system blacklists](#the-system-blacklists)
* [Validation (`SettingsMeta`)](#validation-settingsmeta)
* [Practical usage](#practical-usage)
* [Under the hood](#under-the-hood)
* [Errors of this class](#errors-of-this-class)

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)

---

### `SimpleExceptionSettings`

The registry of five live settings, two sealed system blacklists and a private cache of dynamic classes.

**Attributes:**

| Attribute | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `GET_LOCATION` | `int` / `bool` | `1` | The switch and the depth of the stack lookup for the line where the error happened. |
| `LOCATION_BLACKLIST` | `tuple[str, ...]` | `()` | Your own file path fragments or `module:` prefixes to skip during the stack analysis. |
| `MESSAGE_MODE` | `ModeBase` | `PRETTY` | The default mode used to lay out the final text of the exception. |
| `SHOW_INTERNAL_FRAMES` | `bool` | `False` | A developer switch: also show the frames of other `simplibs` libraries in the location lookup. |
| `VALUE_TRUNCATION_LENGTH` | `int` | `70` | The maximum length of the representation of an inspected `value`. |

**Raises:**
* `SimpleExceptionSettingsError` (`SETTINGS_ERROR`): On instantiation, and on any invalid write (see *Validation*).

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.GET_LOCATION                  # -> 1
SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH       # -> 70
SimpleExceptionSettings()                             # -> raises: the class is not meant to be instantiated
```

[▲ Back to top](#-table-of-contents)

---

### `GET_LOCATION`

Specifies how deeply the traceback engine looks into the call stack to find the original source of the exception.

* `False` disables the location report (the `caller_info` property resolves to `None`).
* `True` takes the nearest user-code frame that created the error (depth `1`).
* An `int` (for example `2` or `3`) selects the n-th relevant frame (1 = nearest, 2 = its caller, ...). The value
  must be `>= 0`; a depth beyond the end of the collected frame chain resolves to the outermost relevant frame.

A **per-call** `get_location=` that is not a `bool` or a non-negative `int` (for example `-1`) is ignored, and
the next level is used instead. The order is: the value passed in the call, then a default declared on the
exception class (`class MyError(SimpleException): get_location = 2`), then this setting. The setting also applies to a
bare `SimpleExceptionData`, so `GET_LOCATION = False` mutes the whole library. The one exception is the library's
own internal error, which always shows where the library was misused.

```python
from simplibs.exception import ParamError, SimpleExceptionSettings

def handler():
    return ParamError("x")

handler().caller_info["function"]                 # -> 'handler'
SimpleExceptionSettings.GET_LOCATION = False
handler().caller_info                             # -> None
SimpleExceptionSettings.reset()
ParamError("x", get_location=-1).get_location    # -> 1
```

[▲ Back to top](#-table-of-contents)

---

### `LOCATION_BLACKLIST`

A tuple of strings to skip during the traversal of the call stack (auxiliary wrappers, route controllers,
third-party decorators). It defaults to an empty tuple. The engine merges these patterns with the system
blacklists while it processes the traceback, and duplicates are removed.

Every entry is one of two kinds of pattern:

* **A path fragment** (a plain string, such as `"my_project/decorators"`): skipped when it occurs anywhere in the
  file path of a frame. Windows backslashes and POSIX slashes are treated the same on every operating system.
* **A module prefix** (`"module:<name>"`, such as `"module:my_project.decorators"`): skipped when the module of
  the frame is `<name>` or one of its sub-modules (`"module:simplibs"` matches `simplibs` and
  `simplibs.exception.core`, but not `simplibs_extra`).

Module prefixes describe *what the code is*, not *where it is stored*. Earlier versions looked for `simplibs/` in
the file path, which also hid **your own code** whenever your project lived in a directory with that name.

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.LOCATION_BLACKLIST = ("utils/decorators.py", "module:libs.retry_helper")
SimpleExceptionSettings.LOCATION_BLACKLIST          # -> ('utils/decorators.py', 'module:libs.retry_helper')
SimpleExceptionSettings.LOCATION_BLACKLIST = ["a"]  # -> raises: a list is rejected, only a tuple of strings is accepted
SimpleExceptionSettings.reset()
```

[▲ Back to top](#-table-of-contents)

---

### `MESSAGE_MODE`

An instance of a class that inherits from `ModeBase`. It controls the default layout. You can assign any of the
four built-in singletons (`PRETTY`, `SIMPLE`, `ONELINE`, `LOG`) or your own mode (see
[README_CUSTOM_MODES](modes/README_CUSTOM_MODES.md)).

```python
from simplibs.exception import LOG, ParamError, SimpleExceptionSettings

SimpleExceptionSettings.MESSAGE_MODE = LOG
str(ParamError("x", label="age", get_location=False))    # -> 'error=PARAM_ERROR label=age message=x'
SimpleExceptionSettings.reset()
```

[▲ Back to top](#-table-of-contents)

---

### `SHOW_INTERNAL_FRAMES`

A strict `bool` (default `False`) for people **developing** simplibs libraries. With `True`, frames of other
simplibs libraries become visible, so an error raised inside library A on behalf of library B points to the line
inside A where it was raised. The exception machinery (`simplibs.exception`) stays hidden either way.

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.SHOW_INTERNAL_FRAMES = True
SimpleExceptionSettings.SHOW_INTERNAL_FRAMES        # -> True
SimpleExceptionSettings.SHOW_INTERNAL_FRAMES = 1    # -> raises: only a real bool is accepted
SimpleExceptionSettings.reset()
```

[▲ Back to top](#-table-of-contents)

---

### `VALUE_TRUNCATION_LENGTH`

An integer, strictly `> 0`, that limits the text of the inspected `value` (`data.value`). A representation longer
than the limit is cut and a safe counter is appended (`[truncated, 82 chars]`: the number of characters that were
cut off). It keeps logs and terminals from being flooded by huge dictionaries or database dumps.

```python
from simplibs.exception import ParamError, SimpleExceptionSettings

SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH = 20
"[truncated, 82 chars]" in str(ParamError("x", value="a" * 100, get_location=False))    # -> True
SimpleExceptionSettings.reset()
```

[▲ Back to top](#-table-of-contents)

---

### `reset()`

Restores `GET_LOCATION`, `LOCATION_BLACKLIST`, `SHOW_INTERNAL_FRAMES`, `VALUE_TRUNCATION_LENGTH` and
`MESSAGE_MODE` to their factory values and purges the private class cache. Useful in unit tests and when you start
separate execution contexts.

**Returns:**
* `None`.

**Example usage:**
```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH = 500
SimpleExceptionSettings.reset()
SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH     # -> 70
```

[▲ Back to top](#-table-of-contents)

---

### The system blacklists

Two read-only tuples keep the report pointing at **your** code. They are visible for transparency but sealed at
the metaclass layer; an attempt to change either of them fails at once, and you are directed to
`LOCATION_BLACKLIST` instead.

* **`_SYSTEM_BLACKLIST`** `== ("<frozen", "module:simplibs.exception")`, always applied, in every mode.
  `"<frozen"` ignores interpreter-internal frames such as `<frozen importlib._bootstrap>` (code run from `exec`,
  the REPL or `<string>` is **not** hidden: it is yours). `"module:simplibs.exception"` hides the exception
  machinery itself, so a location never points into the code that builds the error.
* **`_ECOSYSTEM_BLACKLIST`** `== ("module:simplibs",)`, applied unless `SHOW_INTERNAL_FRAMES` is `True`. It hides
  every other `simplibs` library, so a user of any of them sees the line in **their own code** that called it.

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings._SYSTEM_BLACKLIST           # -> ('<frozen', 'module:simplibs.exception')
SimpleExceptionSettings._ECOSYSTEM_BLACKLIST        # -> ('module:simplibs',)
SimpleExceptionSettings._SYSTEM_BLACKLIST = ()      # -> raises: the system blacklists are read-only
```

[▲ Back to top](#-table-of-contents)

---

### Validation (`SettingsMeta`)

The `SettingsMeta` metaclass keeps the registry intact. Every write (`__setattr__`) goes through a validation
firewall, and a violated rule raises a descriptive `SimpleExceptionSettingsError` with instructions for the fix:

1. **System blacklist lock.** Any attempt to change `_SYSTEM_BLACKLIST` or `_ECOSYSTEM_BLACKLIST` fails at once;
   you are directed to add your own paths to `LOCATION_BLACKLIST`.
2. **Typo prevention (strict whitelist).** Writing an unmapped attribute (`SimpleExceptionSettings.GET_LOCATON =
   True`) is blocked, the typo is identified and all permitted settings are listed.
3. **`GET_LOCATION` type guard.** Only `bool` or a non-negative `int`. Negative offsets are rejected because they
   have no meaning for the collected frame chain.
4. **`SHOW_INTERNAL_FRAMES` type guard.** Only a real `bool` (`1` and `0` are rejected on purpose).
5. **`LOCATION_BLACKLIST` integrity.** A `tuple` that holds only strings. A list, a raw string or a tuple with
   invalid items (`None`, `int`) fails with the exact count of invalid elements.
6. **`MESSAGE_MODE` inheritance check.** The assigned object must derive from `ModeBase`; anything else is rejected.
7. **`VALUE_TRUNCATION_LENGTH` boundary.** A positive `int`, strictly greater than `0`. `True` and `False` are
   blocked explicitly, although Python treats `bool` as a subclass of `int`.
8. **Cache protection (`_dynamic_cls_cache`).** Only an empty dictionary `{}` may be written: caches can be
   cleared during hot reloads or in unit tests, but unvalidated class mappings cannot be injected.

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.GET_LOCATON = True                  # -> raises: a typo in the name
SimpleExceptionSettings.GET_LOCATION = -1                   # -> raises: a negative depth
SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH = True      # -> raises: a bool is not accepted as a length
SimpleExceptionSettings.MESSAGE_MODE = "PRETTY"             # -> raises: a mode has to inherit ModeBase
```

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Case 1: switch to production logging.** If the application starts in a production environment, switch the whole
exception pipeline to compact, machine-readable `logfmt`:

```python
import os
from simplibs.exception import LOG, PRETTY, SimpleExceptionSettings

if os.getenv("ENV") == "production":
    SimpleExceptionSettings.MESSAGE_MODE = LOG
    SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH = 150
else:
    SimpleExceptionSettings.MESSAGE_MODE = PRETTY

SimpleExceptionSettings.MESSAGE_MODE is PRETTY     # -> True
SimpleExceptionSettings.reset()
```

**Case 2: ignore your own decorators and utilities.** When database drivers or API routes are wrapped in helper
decorators (`@retry`, `@validate`), skip their files so that the location points at the source lines of the user:

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.LOCATION_BLACKLIST = ("utils/decorators.py", "libs/retry_helper")
SimpleExceptionSettings.LOCATION_BLACKLIST          # -> ('utils/decorators.py', 'libs/retry_helper')
SimpleExceptionSettings.reset()
```

**Case 3: a factory reset.** In unit tests, or when you start separate execution contexts, roll the whole
configuration back to the clean baseline:

```python
from simplibs.exception import SimpleExceptionSettings

SimpleExceptionSettings.GET_LOCATION = 3
SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH = 500
SimpleExceptionSettings.reset()

SimpleExceptionSettings.GET_LOCATION                # -> 1
SimpleExceptionSettings.VALUE_TRUNCATION_LENGTH     # -> 70
```

[▲ Back to top](#-table-of-contents)

---

### Under the hood

```python
class SimpleExceptionSettings(metaclass=SettingsMeta):

    # --- System Blacklists (Read-Only) ---
    # Visible for maximum architectural transparency, but sealed at the metaclass layer.
    # Always applied: interpreter-internal frames and the exception machinery itself.
    _SYSTEM_BLACKLIST: tuple[str, ...] = ("<frozen", "module:simplibs.exception")
    # Hidden by default so end users see their own call site; skipped when SHOW_INTERNAL_FRAMES is True.
    _ECOSYSTEM_BLACKLIST: tuple[str, ...] = ("module:simplibs",)

    # --- Live Configuration Attributes ---
    GET_LOCATION: int | bool = 1
    LOCATION_BLACKLIST: tuple[str, ...] = ()
    MESSAGE_MODE: "ModeBaseProtocol" = PRETTY
    SHOW_INTERNAL_FRAMES: bool = False
    VALUE_TRUNCATION_LENGTH: int = 70

    # --- Internal Cache ---
    _dynamic_cls_cache: dict[
        tuple[type[BaseException], ...], type[BaseException]
    ] = {}

    # --- Prevent Instantiation ---
    def __init__(self) -> None:
        raise SimpleExceptionSettingsError(
            label="SimpleExceptionSettings",
            problem="This configuration registry class is not intended to be instantiated.",
            how_to_fix=(
                "Access or modify configuration attributes directly on the class: SimpleExceptionSettings.GET_LOCATION",
                "To restore factory defaults programmatically, call: SimpleExceptionSettings.reset()",
            ),
        )

    # --- Reset to Default Factory Values ---
    @classmethod
    def reset(cls) -> None:
        cls.GET_LOCATION = 1
        cls.LOCATION_BLACKLIST = ()
        cls.SHOW_INTERNAL_FRAMES = False
        cls.VALUE_TRUNCATION_LENGTH = 70
        cls.MESSAGE_MODE = PRETTY
        cls._dynamic_cls_cache = {}
```

> 💡 The class is the registry; the validation lives in its metaclass `SettingsMeta`.

[▲ Back to top](#-table-of-contents)

---

### Errors of this class

| Error name | Card | Wraps | When |
|------------|------|-------|------|
| `SETTINGS_ERROR` | `SimpleExceptionSettingsError` | | The class is instantiated, or an invalid value, an unknown name, a protected blacklist or a cache write is assigned. |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-core--the-exception-its-data-and-its-settings)
