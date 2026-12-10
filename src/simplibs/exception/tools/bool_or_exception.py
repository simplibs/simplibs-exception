from typing import Any, Literal
from simplibs.sentinels import UNSET


def bool_or_exception(
    return_bool: bool,
    *,
    message: str | None = None,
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
) -> Literal[False]:
    """Returns False or raises SimpleException — a shortcut for conditional validation routines.

    Args:
        return_bool:    If True, intercepts execution and returns False immediately.
                        If False, raises a configured SimpleException.
        message:        Custom error message override.
        value:          The evaluated payload that triggered the failure.
        label:          The name of the field, property, or context being validated.
        expected:       A clear description of the valid layout or type constraints.
        problem:        Precise description of what failed in the current state.
        context:        Broader execution state or diagnostic details.
        how_to_fix:     Actionable steps for the developer to resolve the issue.
        error_name:     Custom dynamic class name override for the exception.
        exception:      Foreign exception to link or inherit from.
        get_location:   Controls the stack-trace caller-site resolution depth.
        skip_locations: Custom patterns to exclude during location resolution.
        oneline:        If True, forces ultra-compact single-line log-style output.

    Returns:
        Literal[False]: Always returns False if return_bool is active.

    Raises:
        SimpleException: If return_bool is False.
    """
    # 1. Short-circuit and return False if a boolean fallback is explicitly requested
    if return_bool:
        return False

    # 2. Lazy-load SimpleException inside the execution block to dismantle package circular dependencies
    from ..core.SimpleException import SimpleException

    # 3. Fire the structured exception down the execution stream. This helper's own frame is part of the
    # exception machinery and therefore always hidden from the location lookup, so `get_location` is passed
    # through untouched and means exactly what it means for a direct `raise SimpleException(...)`.
    raise SimpleException(
        message=message,
        value=value,
        label=label,
        expected=expected,
        problem=problem,
        context=context,
        how_to_fix=how_to_fix,
        error_name=error_name,
        exception=exception,
        get_location=get_location,
        skip_locations=skip_locations,
        oneline=oneline,
    )


_DESIGN_NOTES = """
# bool_or_exception

## Purpose
A specialized operational shortcut optimized for data validation pipelines. It standardizes the 
common defensive pattern where guardrails must either gracefully fail by returning a boolean state 
indicator (`False`) or immediately terminate execution by throwing a rich error panel.

## Code Pattern Comparison

### Standard Layout (Without helper)
```python
if not is_valid:
    if return_bool:
        return False
    raise SimpleException(
        label="parameter age",
        expected="positive integer",
    )
return True

```

### Consolidated Layout (With helper)

```python
if not is_valid:
    return bool_or_exception(
        return_bool,
        label="parameter age",
        expected="positive integer",
    )
return True

```

## Explicit Signature Model

The keyword-only (`*`) configuration enforces full explicit parameter passing. This enables robust
IDE autocomplete reflection, strict type-checking, and static analysis visibility across the boundary layer.

## Location Offset Handling (Stack-Frame Continuity)

The entire exception package (`simplibs.exception`) is always hidden from the location lookup via the
framework-wide `_SYSTEM_BLACKLIST` (a module-name prefix). This helper's own frame is therefore never a
candidate, for any `get_location` value: `None`/`True` selects the first relevant frame (the caller of the
helper), `2` the one after that, `False` and `0` mute the location.

`get_location` is passed through to `SimpleException` **untouched**. Earlier versions added `+1` to explicit
integers "to skip the helper"; since the helper frame is already hidden, that shifted the location one frame
too far, and (because `bool` is an `int`) turned `False`/`0` into `1`, silently re-enabling a muted location.

## Defeating Circular Import Locks

The module layout creates a natural architectural cross-dependency: `SimpleException` relies on low-level
utility tooling, while this diagnostic helper must construct a `SimpleException` instance.

To remain completely decoupled without resorting to global runtime hacks, `SimpleException` is imported
via a lazy execution-time pattern directly inside the failure branch. Since this branch is only
entered when `return_bool=False`, the rest of the ecosystem is guaranteed to be fully compiled in memory,
guaranteeing clean initialization phases.
"""