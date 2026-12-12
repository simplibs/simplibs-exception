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


# -----------------------------------------------------------------------------
# The promise of ONE line: line breaks inside the user's texts
# -----------------------------------------------------------------------------

class _MultilineData:
    error_name = "ERROR"
    label = "first\nsecond"
    message = "line one\nline two"
    expected = "a\r\nb"
    value = UNSET
    problem = "plain\nstring"
    context = ("c1\nc2", "c3")
    how_to_fix = None
    caller_info = None
    exception = None


class _MultilineRepr:
    def __repr__(self):
        return "Frame(\n  a=1,\n  b=2\n)"


def test_line_breaks_in_any_field_never_reach_the_output():
    """Regression: only `problem` and `context` tuples were flattened; message, label, expected, value did not."""
    data = _MultilineData()
    data.value = _MultilineRepr()

    result = ONELINE.render(data)

    assert "\n" not in result and "\r" not in result
    assert result == (
        "⚠️ ERROR: first second | Message: line one line two | Expected: a b | Got: Frame( a=1, b=2 ) (_MultilineRepr)"
        " | Problem: plain string | Context: c1 c2 c3"
    )


def test_every_kind_of_line_break_is_flattened():
    """Not only `\\n`: `\\r`, vertical tab, form feed, NEL and the Unicode separators split lines too."""
    class Data(_MultilineData):
        label = None
        expected = None
        problem = None
        context = None
        message = "a\rb\x0bc\x0cd\x85e\u2028f\u2029g"

    assert ONELINE.render(Data()) == "⚠️ ERROR | Message: a b c d e f g"


def test_a_text_without_a_line_break_is_left_untouched():
    """Inner spacing is not normalized: only line breaks are replaced."""
    class Data(_MultilineData):
        label = None
        expected = None
        problem = None
        context = None
        message = "two  spaces and\ttab"

    assert ONELINE.render(Data()) == "⚠️ ERROR | Message: two  spaces and\ttab"


def test_blank_lines_do_not_leave_gaps():
    """An empty line between two lines adds nothing."""
    class Data(_MultilineData):
        label = None
        expected = None
        problem = None
        context = None
        message = "top\n\n   \nbottom"

    assert ONELINE.render(Data()) == "⚠️ ERROR | Message: top bottom"
