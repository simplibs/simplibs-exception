# 📜 `exception/protocols` — The shape of the classes

The protocols describe what a simplibs exception, its state and an output mode look like, so that your own code
can accept any of them in an annotation without importing the concrete class.

```python
from simplibs.exception import ParamError, SimpleExceptionDataProtocol

def header_of(data: SimpleExceptionDataProtocol) -> str:
    return f"{data.error_name}: {data.label}"

header_of(ParamError(label="age"))    # -> 'PARAM_ERROR: age'
```

Every protocol is `runtime_checkable`, so `isinstance` works with it. It checks that the members exist, not their
types.

## A note on what the protocols do not enforce

`SimpleExceptionSettings.MESSAGE_MODE` is validated with `isinstance(value, ModeBase)`. An object that has the right
methods but does not inherit `ModeBase` satisfies `ModeBaseProtocol` and is still refused as a mode. The protocols
are the shape that the classes provide, written down for type checkers and for your own annotations.

---

## 🧭 Table of Contents

* [`SimpleExceptionDataProtocol`](#simpleexceptiondataprotocol)
* [`SimpleExceptionProtocol`](#simpleexceptionprotocol)
* [`ModeBaseProtocol`](#modebaseprotocol)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../README.md#-protocols--the-shape-of-the-classes)

---

### `SimpleExceptionDataProtocol`

The shape of the state of an exception: the fields of `SimpleExceptionData`, the call site and the serializers.
Reach for it when a function only reads the data and should accept a bare `SimpleExceptionData` as well as a
full exception.

| Attribute | Type | Description |
|-----------|------|-------------|
| `error_name` | `str` | The name shown in the header of the report. |
| `exception` | `type[Exception] \| Exception \| tuple[...] \| None` | The standard exception type(s) or the caught instance that the error also is. Read-only in the protocol (a property), see below. |
| `value` | `object \| UnsetType` | The offending value; `UNSET` when none was given. |
| `label` | `str \| None` | The name of what was checked. |
| `expected` | `str \| None` | What was expected. |
| `message` | `str \| None` | The free-text message. |
| `problem`, `context`, `how_to_fix` | `str \| tuple[str, ...] \| None` | What failed, the surrounding state, and the steps to fix it. |
| `get_location` | `int \| bool \| None` | Whether the location is resolved, and how many relevant frames up it is taken. Read-only in the protocol (a property); `None` only before the object is created, a created object holds an `int` or a `bool`. |
| `skip_locations` | `tuple[str, ...]` | Extra frame patterns to skip. |
| `_location_frames` | `tuple[dict[str, Any], ...] \| UnsetType` | The collected frame chain: state, not an argument to pass. |
| `oneline` | `bool` | The hint to render this error as a single row. |

| Member | Description |
|--------|-------------|
| `caller_info` | A property: the cached call site as a dictionary, or `None`. |
| `to_dict()`, `to_debug_dict()`, `to_json()` | The serializers: public fields, a diagnostic snapshot, and a JSON string. |

**Example usage:**
```python
from simplibs.exception import ParamError, SimpleExceptionData, SimpleExceptionDataProtocol

isinstance(SimpleExceptionData(), SimpleExceptionDataProtocol)         # -> True
isinstance(ParamError(label="age"), SimpleExceptionDataProtocol)       # -> True
isinstance(object(), SimpleExceptionDataProtocol)                      # -> False
```

**Under the hood:**
```python
@runtime_checkable
class SimpleExceptionDataProtocol(Protocol):
    """Protocol defining the public interface of SimpleExceptionData."""

    # --- Core exception info ---
    error_name: str

    # --- Info about the inspected value ---
    value: object | UnsetType
    label: str | None

    # --- Exception description ---
    expected: str | None
    message: str | None
    problem: str | tuple[str, ...] | None
    context: str | tuple[str, ...] | None

    # --- How to fix ---
    how_to_fix: str | tuple[str, ...] | None

    # --- Location info ---
    @property
    def get_location(self) -> int | bool | None: ...
    skip_locations: tuple[str, ...]
    _location_frames: tuple[dict[str, Any], ...] | UnsetType

    # --- Single-line output ---
    oneline: bool

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

    # Read-only on purpose: a writable member is invariant, and the dataclass stores the narrower, normalized form
    # (types only), so a `ParamError` would not satisfy the protocol and `PRETTY.render(error)` would not type-check.
    @property
    def exception(self) -> type[Exception] | Exception | tuple[type[Exception] | Exception, ...] | None: ...

    @property
    def caller_info(self) -> dict[str, Any] | None:
        """
        Lazily-computed and cached call site information.
        Returns a dictionary with keys (file, path, line, function) or None.
        """
        ...

    # -------------------------------------------------------------------------
    # Serializers
    # -------------------------------------------------------------------------

    def to_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        """Serializes core public exception attributes into a clean dictionary — UNSET values are omitted."""
        ...

    def to_debug_dict(self: "SimpleExceptionDataProtocol") -> dict[str, Any]:
        """Compiles a comprehensive diagnostic snapshot dictionary including computed metadata."""
        ...

    def to_json(self: "SimpleExceptionDataProtocol") -> str:
        """Serializes core instance public data fields into an un-indented JSON string representation."""
        ...
```

> 💡 The protocol mirrors the dataclass field by field; a test fails when the two drift apart.
>
> 💡 `exception` and `get_location` are declared as read-only properties, not as plain attributes. A writable member of a protocol is
> invariant, and an instance stores a narrower, already normalized form than the protocol allows, so a `ParamError`
> would not satisfy a writable `exception` and type checkers would reject `PRETTY.render(error)` or `error.to_dict()`.
> As a property, the narrower form is accepted. `get_location` is the same case the other way round: the dataclass
> declares `int | bool | None` (`None` = not set yet), a created object holds an `int` or a `bool`. For you nothing
> changes at run time; you only read them.

[▲ Back to top](#-table-of-contents)

---

### `SimpleExceptionProtocol`

The shape of a whole exception: the data protocol plus the rendered message, `str` and `repr`,
`with_location_offset` and `with_exception`.

| Member | Description |
|--------|-------------|
| `rendered_message` | The final text of the report, as `str(error)` returns it. |
| `__init__(message=None, ...)` | The constructor, with the same parameters as `SimpleException`. |
| `with_location_offset(offset)` | Returns a new exception whose reported location is `offset` relevant frames further up. |
| `with_exception(exception)` | Returns a new exception that can also be caught as the given exception classes. |

> 💡 A protocol cannot derive from `BaseException`, so a type checker rejects `raise` of a value typed as
> `SimpleExceptionProtocol`. If you are going to raise the value, type it as `SimpleException`.

**Example usage:**
```python
from simplibs.exception import ParamError, SimpleExceptionData, SimpleExceptionProtocol

isinstance(ParamError("x"), SimpleExceptionProtocol)           # -> True
isinstance(SimpleExceptionData(), SimpleExceptionProtocol)     # -> False
```

**Under the hood:**
```python
@runtime_checkable
class SimpleExceptionProtocol(SimpleExceptionDataProtocol, Protocol):
    """
    Protocol defining the full public interface of SimpleException.

    Inherits all data attributes and properties from SimpleExceptionDataProtocol.
    """

    # --- Additional exception-specific fields ---
    rendered_message: str

    # -------------------------------------------------------------------------
    # Dunder / Magic methods (from Exception and Custom)
    # -------------------------------------------------------------------------

    def __init__(
        self,
        message: str | None = None,
        *,
        value: Any = UNSET,
        label: str | None = None,
        expected: str | None = None,
        problem: str | tuple[str, ...] | list[str] | None = None,
        context: str | tuple[str, ...] | list[str] | None = None,
        how_to_fix: str | tuple[str, ...] | list[str] | None = None,
        error_name: str | None = None,
        exception: Exception | type[Exception] | tuple[Exception | type[Exception], ...] | None = None,
        get_location: bool | int | None = None,
        skip_locations: tuple[str, ...] | str | None = None,
        oneline: bool = False,
    ) -> None: ...

    def __repr__(self) -> str: ...

    def __str__(self) -> str: ...

    # -------------------------------------------------------------------------
    # Transformators
    # -------------------------------------------------------------------------

    def with_location_offset(self, offset: int = 1) -> Self:
        """Creates a new exception instance with increased get_location depth."""
        ...

    def with_exception(self, exception: type[Exception] | tuple[type[Exception], ...] | None) -> Self:
        """Creates a new exception instance that can also be caught as the given exception types."""
        ...
```

> 💡 A bare `SimpleExceptionData` satisfies the data protocol but not this one: it has no rendered message and
> cannot move its location.

[▲ Back to top](#-table-of-contents)

---

### `ModeBaseProtocol`

The shape of an output mode: the public `render`, the internal `_render` that writes the layout, and a readable
`repr`.

| Member | Description |
|--------|-------------|
| `render(data, *, validate=True)` | The public entry point; with `validate=True` it first checks the shape of `data`. |
| `_render(data)` | The layout itself, the one method a concrete mode has to write. |
| `__repr__()` | A readable name of the mode. |

**Example usage:**
```python
from simplibs.exception import PRETTY, ModeBaseProtocol, SimpleExceptionSettings

class Duck:
    def render(self, data, *, validate=True): return ""
    def _render(self, data): return ""
    def __repr__(self): return "<Duck mode>"

isinstance(PRETTY, ModeBaseProtocol)                # -> True
isinstance(Duck(), ModeBaseProtocol)                # -> True
SimpleExceptionSettings.MESSAGE_MODE = Duck()       # -> raises: a mode has to inherit ModeBase
```

**Under the hood:**
```python
@runtime_checkable
class ModeBaseProtocol(Protocol):
    """
    Comprehensive protocol mirroring the entire contract of an exception mode.
    Used for full-spectrum type hinting and internal code intelligence.
    """

    def render(
        self,
        data: "SimpleExceptionDataProtocol",
        *,
        validate: bool = True
    ) -> str:
        """Public entry point with built-in validation."""
        ...

    def _render(self, data: "SimpleExceptionDataProtocol") -> str:
        """Internal abstract method defining the specific text layout."""
        ...

    def __repr__(self) -> str: ...
```

> 💡 To write a mode of your own, inherit `ModeBase`: see
> [README_CUSTOM_MODES](../modes/README_CUSTOM_MODES.md).

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

The protocols raise no cards of their own: they are declarations and run no code.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-protocols--the-shape-of-the-classes)
