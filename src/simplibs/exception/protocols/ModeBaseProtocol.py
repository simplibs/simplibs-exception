from typing import Protocol, runtime_checkable, TYPE_CHECKING
# Annotations
if TYPE_CHECKING:
    from .SimpleExceptionDataProtocol import SimpleExceptionDataProtocol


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



_DESIGN_NOTES = """
# ModeBaseProtocol

## Purpose
The type-level contract of an output mode. Code that only has to *describe* a mode in an annotation
(`MESSAGE_MODE: "ModeBaseProtocol"`, the `self` of the `_render` of every built-in mode) points here instead of at
`ModeBase`, so the type hints need no runtime import of the class. The protocol itself imports its sibling only for
type checkers.

## The Contract

| Member                           | Role                                                                          |
| :------------------------------- | :---------------------------------------------------------------------------- |
| `render(data, *, validate=True)` | The public entry point; with `validate=True` it first checks the shape of `data`. |
| `_render(data)`                  | The layout itself, the one method a concrete mode has to implement.           |
| `__repr__()`                     | A readable name of the mode (`<PrettyMessage mode>`).                         |

## What It Does Not Enforce
The settings do not use this protocol to accept a mode: `MESSAGE_MODE` is validated by `isinstance(value, ModeBase)`,
so a custom mode has to inherit `ModeBase`. The protocol is the shape that inheritance provides, written down for
type checkers.

## Kept in Step by a Test
`tests/protocols/test_ModeBaseProtocol.py` checks that the four built-in modes satisfy it and that its `render`
has the signature of `ModeBase.render`, so the two cannot drift apart unnoticed.
"""
