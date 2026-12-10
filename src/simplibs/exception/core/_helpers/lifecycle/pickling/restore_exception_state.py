from typing import Any
# Inners
from ..init_utils.find_caught_exception import find_caught_exception


def restore_exception_state(instance: Any, state: tuple[dict[str, Any], tuple]) -> None:
    """Applies the pickled state to a blank exception (the body of `__setstate__`).

    Args:
        instance: The blank instance produced by `rebuild_exception`.
        state:    `(attributes, args)` as produced by `reduce_exception`.
    """
    attributes, args = state

    # 1. Fields, rendered message and stored frame chain exactly as they were
    instance.__dict__.update(attributes)
    instance.args = args

    # 2. The caught exception is the direct cause, as it was in the original process
    # (pickle does not carry `__cause__` itself)
    caught = find_caught_exception(attributes.get("exception"))
    if caught is not None:
        instance.__cause__ = caught


_DESIGN_NOTES = """
# restore_exception_state

## Purpose
The second half of unpickling. `rebuild_exception` returns a blank instance; this function fills it with the state
captured by `reduce_exception`: all attributes, the native `args`, and the `__cause__` link to the caught exception.

## Notes
- Nothing is recomputed: the rendered message and the stored frame chain are restored as they were, so the text and
  the reported location of an unpickled error equal the original's.
- `__traceback__` is not restored (tracebacks cannot be pickled); this is the same for every Python exception.
"""
