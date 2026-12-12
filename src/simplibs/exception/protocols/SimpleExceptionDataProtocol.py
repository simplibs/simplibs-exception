from typing import Any, Protocol, runtime_checkable
from simplibs.sentinels import UnsetType


@runtime_checkable
class SimpleExceptionDataProtocol(Protocol):
    """Protocol defining the public interface of SimpleExceptionData."""

    # --- Core exception info ---
    error_name: str
    # Read-only on purpose: a writable member is invariant, and the dataclass stores the narrower, normalized form
    # (types only), so a `ParamError` would not satisfy the protocol and `PRETTY.render(error)` would not type-check.
    @property
    def exception(self) -> type[Exception] | Exception | tuple[type[Exception] | Exception, ...] | None: ...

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
    # Read-only for the same reason as `exception`: the dataclass declares `int | bool | None` ("not set" before the
    # object is created), a created object always holds an `int | bool`, and a read-only property accepts both.
    @property
    def get_location(self) -> int | bool | None: ...

    skip_locations: tuple[str, ...]
    _location_frames: tuple[dict[str, Any], ...] | UnsetType

    # --- Single-line output ---
    oneline: bool

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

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



_DESIGN_NOTES = """
# SimpleExceptionDataProtocol

## Purpose
The type-level shape of the *state* of an exception: every field of `SimpleExceptionData`, the lazily computed
`caller_info` and the three serializers. The helpers that work with the state (`assemble_message`, the
`normalize_*` functions, `process_skip_locations`, `to_dict`, the renderers of the modes) annotate their
`instance`, `self` or `data` with it, so they accept a bare `SimpleExceptionData` as well as a full
`SimpleException` and never import the concrete classes.

## What It Contains

| Part            | Members                                                         |
| :-------------- | :-------------------------------------------------------------- |
| Core            | `error_name`, `exception`                                       |
| Inspected value | `value`, `label`                                                |
| Description     | `expected`, `message`, `problem`, `context`                     |
| Fix             | `how_to_fix`                                                    |
| Location        | `get_location`, `skip_locations`, `_location_frames`            |
| Output          | `oneline`                                                       |
| Computed        | `caller_info` (property), `to_dict()`, `to_debug_dict()`, `to_json()` |

## Why `exception` Is Wider Than on the Dataclass
An instance holds a class, a caught instance or a tuple of those (see `normalize_exception`). The class-level
default on `SimpleExceptionData` allows only a class or a tuple of classes, because a caught instance declared on a
class would be shared by every error of that class. The protocol describes the instance, so it carries the wider type.

## Why `exception` and `get_location` Are Read-Only Properties
A writable member of a protocol is invariant: an object satisfies it only when its attribute has exactly that type.
The dataclass (and so every `SimpleException`) stores the narrower, already normalized form (classes only), so with a
plain attribute here a `ParamError` would not satisfy its own protocol, and `PRETTY.render(error)`, `error.to_dict()`
and every custom mode would fail type checking in the user's code. A property is read-only, therefore covariant, and
the narrower form satisfies it. `get_location` is the same case the other way round: the dataclass declares it as
`int | bool | None` (`None` = "not set yet", resolved while the object is created), and a plain `int | bool` member
would not accept that wider declaration. Nothing changes at run time. `tests/protocols/test_SimpleExceptionDataProtocol.py`
knows both as properties.

## Why `_location_frames` Is Listed
The protocol mirrors the dataclass field by field. The leading underscore marks `_location_frames` as state to be
left alone, not an argument to pass by hand.

## Kept in Step by a Test
`tests/protocols/test_SimpleExceptionDataProtocol.py` compares the annotated names with the fields of the
dataclass, so a new field cannot be added to one and forgotten in the other.
"""
