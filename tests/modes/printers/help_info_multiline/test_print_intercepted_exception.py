from simplibs.exception.modes.printers.help_info_multiline.print_intercepted_exception import (
    print_intercepted_exception,
)


def test_none_returns_none():
    """Confirms that passing a None value gracefully yields None, indicating the field should be skipped in the layout."""
    assert print_intercepted_exception(None) is None


def test_non_exception_value_returns_none():
    """Ensures that basic primitive types or un-thrown objects fail the type guard and return None."""
    assert print_intercepted_exception("not an exception") is None


def test_exception_class_instead_of_instance_returns_none():
    """
    Architectural Contract: Enforces that an uninstantiated Exception blueprint class
    fails the strict instance check, protecting downstream renderers from type failures.
    """
    assert print_intercepted_exception(ValueError) is None


def test_standard_mode_with_message():
    """Validates standard human-friendly breakdown format, indenting third-party messages below the prefix line."""
    err = ValueError("bad value")
    result = print_intercepted_exception(err)
    assert result == "Intercepted exception (ValueError):\n    bad value"


def test_standard_mode_without_message():
    """Ensures that exceptions without message payloads omit the trailing colon and whitespace padding gracefully."""
    err = ValueError()
    result = print_intercepted_exception(err)
    assert result == "Intercepted exception (ValueError)"


def test_custom_prefix_is_respected():
    """Verifies layout flexibility by ensuring the intercept printer dynamically applies a customized prefix marker."""
    err = ValueError("bad value")
    result = print_intercepted_exception(err, prefix="Caused by")
    assert result == "Caused by (ValueError):\n    bad value"


def test_oneline_mode_flattens_multiline_message():
    """
    Verifies Horizontal Row Integrity: multi-line messages produced by third-party errors
    must collapse into a flat space-separated layout stream.
    """
    err = ValueError("line one\nline two")
    result = print_intercepted_exception(err, _oneline=True)
    assert result == "Intercepted exception (ValueError): line one line two"


def test_oneline_mode_without_message():
    """Ensures that Oneline Mode without an active message payload produces a clean, space-restricted format block."""
    err = ValueError()
    result = print_intercepted_exception(err, _oneline=True)
    assert result == "Intercepted exception (ValueError)"


def test_log_mode_includes_class_name_and_message():
    """
    Log Mode keeps the root cause: the class name and the message (flattened to one line, double-quoted as a valid
    logfmt value). Without it a log record would lose the most useful fact about a failure.
    """
    err = ValueError("bad value")
    result = print_intercepted_exception(err, _log_mode=True)
    assert result == 'intercepted_exception=ValueError intercepted_message="bad value"'


def test_log_mode_without_a_message_has_only_the_class_name():
    """An exception without text adds no empty message token."""
    assert print_intercepted_exception(ValueError(), _log_mode=True) == "intercepted_exception=ValueError"


def test_log_mode_flattens_multiline_messages():
    """A multi-line third-party message must never break the single-line log row."""
    err = ValueError("first line\nsecond line")
    result = print_intercepted_exception(err, _log_mode=True)
    assert result == 'intercepted_exception=ValueError intercepted_message="first line second line"'


def test_tuple_form_uses_the_caught_instance():
    """The stored form of several exception types is a tuple; the printer must find the instance in it."""
    result = print_intercepted_exception((KeyError, ValueError("boom")))

    assert result == "Intercepted exception (ValueError):\n    boom"


def test_tuple_without_an_instance_prints_nothing():
    """Only classes: nothing was intercepted."""
    assert print_intercepted_exception((KeyError, ValueError)) is None
    assert print_intercepted_exception(()) is None


def test_a_caught_exception_whose_str_raises_does_not_break_the_report():
    """The message of a third-party exception is user data: a failing `__str__` becomes a marker, not a new error."""
    class BrokenStr(Exception):
        def __str__(self):
            raise RuntimeError("str exploded")

    result = print_intercepted_exception(BrokenStr())

    assert result == "Intercepted exception (BrokenStr):\n    <str() of BrokenStr failed: RuntimeError>"


def test_an_exception_that_is_falsy_is_still_reported():
    """A caught exception whose class defines `__bool__` as False (or a raising one) must not be skipped or crash."""
    class Falsy(Exception):
        def __bool__(self):
            return False

    class BoolRaises(Exception):
        def __bool__(self):
            raise RuntimeError("no truth for you")

    assert print_intercepted_exception(Falsy("x")) == "Intercepted exception (Falsy):\n    x"
    assert print_intercepted_exception(BoolRaises("y")) == "Intercepted exception (BoolRaises):\n    y"
