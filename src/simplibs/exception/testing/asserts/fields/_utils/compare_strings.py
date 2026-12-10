from typing import Any
# Inners
from ._normalize_value import _normalize_value


def compare_strings(
    test_value: Any,
    exc_value: Any,
    *,
    exact_match: bool = False,
    startswith: bool = False,
    field: str = "value",
) -> None:
    """Compare evaluation string metrics against target exception outputs.

    Provides multi-mode textual verification supporting absolute equality passes
    or dynamic substring inclusion lookups across normalized sequence structures.

    An empty expectation (`None`, `""`, an empty tuple) normalizes to `""`, which every text contains and starts
    with, so it always passes in the default and the `startswith` mode. Only `exact_match=True` can assert that
    a field is empty. (To skip a field altogether, the callers leave it `UNSET`.)

    Args:
        test_value: The expected value or criteria to verify.
        exc_value: The actual value retrieved from the exception object.
        exact_match: If True, triggers strict equality evaluation.
        startswith: If True, validates the prefix of the exception readout.
        field: Name of the compared field, used only in the failure message.

    Raises:
        AssertionError: If the comparison criteria are not met.
    """

    # Normalize inputs via the dedicated flattening utility
    normalized_test = _normalize_value(test_value)
    normalized_exc = _normalize_value(exc_value)

    # 1. Absolute Equality Mode (Highest Priority)
    if exact_match:
        if not (normalized_test == normalized_exc):
            raise AssertionError(
                f"Expected {field} to equal {normalized_test!r}, got {normalized_exc!r}."
            )
        return

    # 2. Prefix Mode (Secondary Priority)
    if startswith:
        if not normalized_exc.startswith(normalized_test):
            raise AssertionError(
                f"Expected {field} to start with {normalized_test!r}, got {normalized_exc!r}."
            )
        return

    # 3. Fuzzy Substring Mode (Default)
    if not (normalized_test in normalized_exc):
        raise AssertionError(
            f"Expected {field} to contain {normalized_test!r}, got {normalized_exc!r}."
        )


_DESIGN_NOTES = """
# compare_strings (Textual Inspector Helper)

## Purpose
An internal assertion engine specialized in verifying string and string-sequence attributes
(such as error messages, problems, context arrays, or hints). It bridges the gap between
strict literal data auditing and flexible, non-brittle diagnostics tracking.

## Operational Modalities (Evaluation Hierarchy)

### 1. Absolute Equality Mode (`exact_match=True`)
Triggers a direct equality verification gate (`test_value == exc_value`).
Critical for high-precision properties like `error_name`, custom metadata tokens,
or strict validation flags where mutation is unacceptable.

### 2. Prefix Validation Mode (`startswith=True`)
Validates that the target exception output begins with the expected test criteria.
Ideal for verifying dynamic messages where the specific error header is known,
but the trailing diagnostics (e.g., stack traces or runtime metadata) may vary.

### 3. Fuzzy Substring Mode (`default`)
Optimized for testing dynamic outputs like long formatted messages or generated advice.
The evaluation passes if the expected string criteria is contained anywhere within
the target exception readout (`test_value in exc_value`).

## Architectural Integration
This engine utilizes `_normalize_value` as a data-sanitization layer, ensuring that
all comparisons are performed against flattened, deterministic string buffers. This
abstraction allows the engine to remain agnostic to the underlying input types
(tuples, None, Unset tokens) while maintaining high-speed execution profiles.
## Failure Messages
Plain `assert` statements in an installed package are not rewritten by pytest, so a bare `assert`
would fail with an empty message. Every mode therefore carries its own message with the field name
(`field`), the expected text and the actual text.
"""
