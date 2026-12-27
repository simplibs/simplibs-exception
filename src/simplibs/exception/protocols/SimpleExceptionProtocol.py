from typing import Any, Protocol, Self, runtime_checkable
from simplibs.sentinels import UNSET
from .SimpleExceptionDataProtocol import SimpleExceptionDataProtocol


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



_DESIGN_NOTES = """
# SimpleExceptionProtocol

## Purpose
The type-level shape of a whole `SimpleException`: the data protocol plus what only the exception itself has, namely
`rendered_message`, the constructor signature, `__str__`, `__repr__`, `with_location_offset` and `with_exception`. It is the type of
"one of our exceptions" where code receives one and shifts its location (`with_location_offset`,
`raise_with_location_offset`) or declares that it returns one.

## Not a Type to Raise
A protocol cannot derive from `BaseException`, so type checkers reject `raise` of a value typed as this protocol.
Code that raises the value should type it as `SimpleException`.

## Why It Repeats the Constructor Signature
So that a type checker can verify the keyword arguments of a call made on a value typed as this protocol, and so
that `with_location_offset` and `with_exception` are typed as `Self`. The names and the order of the parameters must equal the real
`SimpleException.__init__`.

## Relationship to the Data Protocol
It inherits `SimpleExceptionDataProtocol` and adds only the members above, so a `SimpleExceptionData` satisfies the
data protocol but not this one (it has no rendered message and cannot move its location).

## Kept in Step by a Test
`tests/protocols/test_SimpleExceptionProtocol.py` compares the constructor parameters with the real class and checks
the relationship to the data protocol.
"""
