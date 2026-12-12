import json
from typing import TYPE_CHECKING

# Inners
from .to_dict import to_dict

# Annotations
if TYPE_CHECKING:
    from ....protocols import SimpleExceptionDataProtocol


def to_json(
    self: "SimpleExceptionDataProtocol"
) -> str:
    """
    Serializes the public fields (see `to_dict`) into an un-indented JSON string that is always valid JSON.

    Every field except `value` is text, so only `value` can hold something JSON cannot write: a dictionary with
    non-string keys (a tuple key), a self-referencing structure, or `NaN` / `Infinity` (which strict JSON parsers
    reject). Such a value is written as its `repr()` text instead of making the serializer raise. A value that JSON can
    write, including one that needs `str()` for a single unknown object inside it, is written as before.
    """
    # 1. The normal path: strict JSON (no NaN / Infinity), unknown objects become their `str()`
    data = to_dict(self)
    try:
        return json.dumps(data, default=str, allow_nan=False)
    except Exception:
        # 2. Fallback: the whole `value` becomes its `repr()` text; every other field is text already.
        # Imported at call time: a top-level import would close an import cycle (core -> modes -> core).
        from ....modes.printers.safe_text import safe_text

        if "value" in data:
            data["value"] = safe_text(data["value"], as_repr=True)
        return json.dumps(data, default=str)


_DESIGN_NOTES = """
# to_json

## Purpose
The body of `SimpleExceptionData.to_json()`: the public fields of `to_dict()` as one JSON string.

## Why Not Just `json.dumps(..., default=str)`
`default=str` only helps with *values*. It is never consulted for dictionary *keys*, and it does not stop `NaN` from
being written as the bare word `NaN`, which is not JSON:
- `value={(1, 2): "x"}` raised `TypeError: keys must be str, int, float, bool or None`;
- a self-referencing `value` raised `ValueError: Circular reference detected`;
- `value=float("nan")` produced output that strict parsers (and most log shippers) refuse.
A diagnostic serializer is called exactly when something is already wrong, so it must not fail on the thing it reports.

## Behavior
1. Try strict JSON (`allow_nan=False`, `default=str`). Almost every value takes this path and the output is unchanged.
2. On any failure, replace `value` by its `repr()` text (via `safe_text`, which cannot raise) and dump again. All other
   fields are strings or tuples of strings, so the second attempt cannot fail for the same reason.

## Notes
- Only `value` is replaced, as a whole. The result is a JSON string, so `json.loads(...)["value"]` is then text.
- `safe_text` is imported inside the fallback: `core` may import `modes` only lazily (see the `core` package notes).
- UNSET is still omitted, exactly as in `to_dict`.
"""
