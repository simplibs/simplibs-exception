import pytest

from simplibs.exception.modes.printers.safe_text.safe_text import safe_text


class ReprRaises:
    def __repr__(self):
        raise RuntimeError("repr exploded")


class ReprNotString:
    def __repr__(self):
        return 123


class StrRaises:
    def __str__(self):
        raise ValueError("str exploded")


class Interrupts:
    def __repr__(self):
        raise KeyboardInterrupt


def test_str_is_the_default_conversion():
    """Without `as_repr` the text is `str(value)`."""
    assert safe_text(42) == "42"
    assert safe_text("text") == "text"


def test_repr_is_used_when_requested():
    """With `as_repr=True` the text is `repr(value)`, quotes included."""
    assert safe_text("text", as_repr=True) == "'text'"


def test_a_raising_repr_becomes_a_marker():
    """The marker names the type and the swallowed error, so the missing text is still explained."""
    assert safe_text(ReprRaises(), as_repr=True) == "<repr() of ReprRaises failed: RuntimeError>"


def test_a_repr_that_returns_a_non_string_becomes_a_marker():
    """`repr()` raises `TypeError` for a non-string result; that is swallowed the same way."""
    assert safe_text(ReprNotString(), as_repr=True) == "<repr() of ReprNotString failed: TypeError>"


def test_a_raising_str_becomes_a_marker():
    """The same protection applies to `str()`."""
    assert safe_text(StrRaises()) == "<str() of StrRaises failed: ValueError>"


def test_a_recursion_error_becomes_a_marker():
    """A `RecursionError` is an `Exception`: a value that cannot be shown must not break the report.

    The error is raised directly. A really endless `__repr__` can overflow the C stack before Python raises it
    (CPython 3.11 on Windows), which kills the whole test run.
    """
    class Recursive:
        def __repr__(self):
            raise RecursionError("maximum recursion depth exceeded")

    assert safe_text(Recursive(), as_repr=True) == "<repr() of Recursive failed: RecursionError>"


def test_keyboard_interrupt_is_not_swallowed():
    """Only `Exception` is caught: the user's Ctrl+C must keep propagating."""
    with pytest.raises(KeyboardInterrupt):
        safe_text(Interrupts(), as_repr=True)
