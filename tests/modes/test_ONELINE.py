import pytest

from simplibs.sentinels import UNSET
from simplibs.exception.modes.ONELINE import ONELINE


class _StubData:
    """Mock structure with multi-line tuples to verify flattening and layout integrity."""
    error_name = "ERROR"
    label = "my-label"
    message = "my message"
    expected = "expected thing"
    value = 42
    # Tuple with multiple items to test flattening logic
    problem = ("Problem part 1", "Problem part 2")
    context = ("Context line 1", "Context line 2")
    how_to_fix = "fix it"
    caller_info = None
    exception = None


def test_render_flattens_tuples_horizontally():
    """
    Architectural Contract: Verifies that multi-line inputs (tuples) provided to
    problem/context fields are flattened into the horizontal pipe-separated stream,
    ensuring no physical newlines escape into the ONELINE output.
    """
    result = ONELINE._render(_StubData())

    # 1. Check that there is no '\n' anywhere (physical line break)
    assert "\n" not in result

    # 2. Check that tuple items were joined by a space within their block
    # (based on the print_problem/print_context implementation with _oneline=True)
    assert "Problem: Problem part 1 Problem part 2" in result
    assert "Context: Context line 1 Context line 2" in result

    # 3. Check the overall pipe separation
    assert " | " in result


def test_render_includes_all_populated_fields():
    """Verifies that all components are correctly strung together."""
    result = ONELINE._render(_StubData())
    assert "⚠️ ERROR: my-label" in result
    assert "Message: my message" in result
    assert "Got: 42 (int)" in result


def test_singleton_repr():
    assert repr(ONELINE) == "<OnelineMessage mode>"


def test_caught_exception_is_appended_as_the_last_segment_on_one_line():
    """The root cause is kept in ONELINE: class and message, a multi-line message flattened, still one row."""

    class _WithCause(_StubData):
        exception = ValueError("invalid literal\nfor int()")

    result = ONELINE._render(_WithCause())

    assert "\n" not in result
    assert result.endswith("Intercepted exception (ValueError): invalid literal for int()")


def test_a_bare_exception_class_adds_no_cause_segment():
    """Only an instance counts as a caught exception."""

    class _ClassOnly(_StubData):
        exception = ValueError

    assert "Intercepted" not in ONELINE._render(_ClassOnly())


def test_how_to_fix_stays_out_of_the_oneline_row():
    """Static remediation advice is deliberately omitted from this compact mode."""
    assert "How to fix" not in ONELINE._render(_StubData())


def test_every_label_is_followed_by_exactly_one_space():
    """A single line has no column to align: the padding that the multi-line modes use for it must not appear."""
    result = ONELINE._render(_StubData())

    for label in ("Message:", "Expected:", "Got:", "Problem:", "Context:"):
        assert f"{label} " in result
        assert f"{label}  " not in result
