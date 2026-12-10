import pytest

from simplibs.exception.modes.printers.logfmt.logfmt_value import logfmt_value


@pytest.mark.parametrize("text", ["PARAM_ERROR", "42", "main.py", "/usr/app/src/main.py", "user@example.com", "ěščř", "a:b"])
def test_unambiguous_text_stays_bare(text):
    """Identifiers, numbers, simple names and paths without special characters stay readable and greppable."""
    assert logfmt_value(text) == text


@pytest.mark.parametrize("text", ["has space", "a=b", 'say "hi"', "back\\slash", "tab\there", "new\nline", " ", "\x00"])
def test_ambiguous_text_is_double_quoted(text):
    """Whitespace, `=`, quotes, backslashes and control characters force double quotes."""
    result = logfmt_value(text)

    assert result.startswith('"') and result.endswith('"')


def test_empty_string_is_quoted():
    """A bare empty value is ambiguous, so it is written as two quotes."""
    assert logfmt_value("") == '""'


def test_special_characters_are_escaped_inside_the_quotes():
    """Double quote, backslash and newline are escaped JSON-style."""
    assert logfmt_value('say "hi"') == '"say \\"hi\\""'
    assert logfmt_value("a\\b") == '"a\\\\b"'
    assert logfmt_value("line1\nline2") == '"line1\\nline2"'


def test_non_ascii_text_stays_readable_inside_quotes():
    """UTF-8 text is not turned into \\u escapes."""
    assert logfmt_value("příliš žluťoučký kůň") == '"příliš žluťoučký kůň"'


def test_quoted_result_round_trips_through_a_json_parser():
    """The quoting is exactly JSON string syntax, so any value can be read back unchanged."""
    import json

    for original in ('say "hi"', "a\\b", "line1\nline2", "tab\t", "ěščř příliš", ""):
        assert json.loads(logfmt_value(original)) == original
