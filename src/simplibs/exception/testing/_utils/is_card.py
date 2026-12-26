import ast
import builtins

# Outers
from ... import exceptions
from ...core.SimpleException import SimpleException
# Inners
from .callee_name import callee_name

_LIBRARY_CARDS = {"SimpleException"} | {
    name for name, value in vars(exceptions).items()
    if isinstance(value, type) and issubclass(value, SimpleException)
}
_CARD_KEYWORDS = {
    "error_name", "label", "message", "expected", "value", "problem", "context", "how_to_fix", "exception",
}


def is_card(call: ast.Call) -> bool:
    """Tell whether a call creates an error card.

    Args:
        call: The call node.

    Returns:
        `True` for a call of an error class of `simplibs-exception`, or of another class named
        `...Error` / `...Exception` (not a builtin) that is given at least one card field.
    """
    name = callee_name(call.func)
    if name is None:
        return False
    if name in _LIBRARY_CARDS:
        return True
    if not name.endswith(("Error", "Exception")) or hasattr(builtins, name):
        return False
    return any(keyword.arg in _CARD_KEYWORDS for keyword in call.keywords)


_DESIGN_NOTES = """
# is_card — What Counts as an Error Card

## Why not "every call with error_name="
Testing helpers take `error_name=` as the *expected* value
(`assert_exception_fields(error_name=...)`), which would be reported falsely. And a
card written without `error_name=` would slip through unnoticed.

## The rule
1. A call of a class exported by `simplibs.exception.exceptions` (or of
   `SimpleException`) is a card, whatever it is given.
2. A call of any other `...Error` / `...Exception` name is a card when it is given a
   card field. Builtins (`ValueError`, `AssertionError`) never are.

## What it cannot see
A card class under a name with another ending, an import alias
(`ParamError as PE`), or a card built by a function that returns it.
"""
