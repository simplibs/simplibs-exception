import pytest

from simplibs.sentinels import UNSET
from simplibs.exception.modes.LOG import LOG


class _StubData:
    """Mock structure with tuples to verify logfmt flattening for complex fields."""
    error_name = "ERROR"
    label = "my-label"
    message = "my message"
    expected = "expected thing"
    value = 42
    # Tuple inputs to test if LOG mode correctly flattens them via print_problem/print_context
    problem = ("Problem part 1", "Problem part 2")
    context = ("Context line 1", "Context line 2")
    how_to_fix = "fix it"
    caller_info = None
    exception = None


def test_render_produces_single_flat_line():
    result = LOG._render(_StubData())
    assert "\n" not in result


def test_render_includes_all_populated_fields():
    """Verifies that all tokens are correctly formatted and complex fields are flattened."""
    result = LOG._render(_StubData())

    # Assert primary structure (bare when unambiguous, double-quoted when the text has spaces)
    assert "error=ERROR label=my-label" in result
    assert 'message="my message"' in result
    assert 'expected="expected thing"' in result

    # Fixed assert: the type is expected as a bare token without quotes (int)
    assert "value=42 type=int" in result

    # Verifies that tuple items were merged into a single string and double-quoted as a valid logfmt value
    assert 'problem="Problem part 1 Problem part 2"' in result
    assert 'context="Context line 1 Context line 2"' in result


def test_render_omits_missing_optional_fields():
    class _MinimalData:
        error_name = "ERROR"
        label = None
        message = None
        expected = None
        value = UNSET
        problem = None
        context = None
        how_to_fix = None
        caller_info = None
        exception = None

    result = LOG._render(_MinimalData())
    assert result == "error=ERROR"


def test_singleton_repr():
    assert repr(LOG) == "<LogMessage mode>"


# -----------------------------------------------------------------------------
# Real logfmt: the row must be readable by a logfmt parser, and keep the root cause
# -----------------------------------------------------------------------------

def _parse_logfmt(line):
    """
    Minimal logfmt tokenizer written for these tests (go-logfmt/Loki semantics): `key=value`, where a value is
    either bare (up to the next space) or double-quoted with backslash escapes.
    """
    import json

    result, index, length = {}, 0, len(line)
    while index < length:
        while index < length and line[index] == " ":
            index += 1
        end = index
        while end < length and line[end] not in " =":
            end += 1
        key = line[index:end]
        index = end
        if index < length and line[index] == "=":
            index += 1
            if index < length and line[index] == '"':
                close = index + 1
                while line[close] != '"':
                    close += 2 if line[close] == "\\" else 1
                result[key] = json.loads(line[index:close + 1])
                index = close + 1
            else:
                end = index
                while end < length and line[end] != " ":
                    end += 1
                result[key] = line[index:end]
                index = end
        elif key:
            result[key] = True
    return result


def test_row_is_read_back_correctly_by_a_logfmt_parser():
    """
    Regression: the old repr-based output (`message='Cannot parse age'`) was split by real parsers at every space.
    Every field must come back as exactly one value.
    """
    parsed = _parse_logfmt(LOG._render(_StubData()))

    assert parsed["error"] == "ERROR"
    assert parsed["label"] == "my-label"
    assert parsed["message"] == "my message"
    assert parsed["expected"] == "expected thing"
    assert parsed["value"] == "42" and parsed["type"] == "int"
    assert parsed["problem"] == "Problem part 1 Problem part 2"
    assert parsed["context"] == "Context line 1 Context line 2"


def test_awkward_values_survive_a_parser_round_trip():
    """Quotes, equals signs, newlines, lists and Windows paths must all stay inside their own value."""

    class _Awkward(_StubData):
        message = 'He said "stop" and a=b\nnext line'
        value = [1, "two"]
        caller_info = {"file": "my file.py", "path": "G:\\My Project\\a.py", "line": 7, "function": "run"}

    parsed = _parse_logfmt(LOG._render(_Awkward()))

    assert parsed["message"] == 'He said "stop" and a=b\nnext line'
    assert parsed["value"] == "[1, 'two']" and parsed["type"] == "list"
    assert parsed["file"] == "my file.py"
    assert parsed["path"] == "G:\\My Project\\a.py"
    assert parsed["line"] == "7" and parsed["function"] == "run"


def test_caught_exception_is_kept_as_class_and_message():
    """The root cause appears in the log row (class and flattened message); without it the log would lose it."""

    class _WithCause(_StubData):
        exception = ValueError("invalid literal for int()\nwith base 10")

    result = LOG._render(_WithCause())
    parsed = _parse_logfmt(result)

    assert "\n" not in result
    assert parsed["intercepted_exception"] == "ValueError"
    assert parsed["intercepted_message"] == "invalid literal for int() with base 10"


def test_a_bare_exception_class_adds_no_cause_tokens():
    """Only an instance counts as a caught exception."""

    class _ClassOnly(_StubData):
        exception = ValueError

    assert "intercepted" not in LOG._render(_ClassOnly())


def test_how_to_fix_stays_out_of_the_log_row():
    """Static remediation advice is deliberately omitted from log records."""
    assert "how_to_fix" not in LOG._render(_StubData())
    assert "fix it" not in LOG._render(_StubData())
