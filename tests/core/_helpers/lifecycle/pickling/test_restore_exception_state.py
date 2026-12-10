from simplibs.exception import ParamError
from simplibs.exception.core._helpers.lifecycle.pickling.restore_exception_state import restore_exception_state


def _blank():
    return ParamError.__new__(ParamError)


def test_attributes_and_args_are_applied():
    """Fields and the native `args` come from the state."""
    blank = _blank()
    restore_exception_state(blank, ({"label": "age", "rendered_message": "text"}, ("text",)))

    assert blank.label == "age"
    assert blank.args == ("text",)


def test_a_caught_instance_becomes_the_cause():
    """Pickle does not carry `__cause__`, so it is re-linked from the stored exception."""
    caught = ValueError("deep")
    blank = _blank()
    restore_exception_state(blank, ({"exception": (KeyError, caught)}, ("x",)))

    assert blank.__cause__ is caught


def test_without_a_caught_instance_there_is_no_cause():
    """Only an instance counts; classes or nothing leave the cause empty."""
    for stored in (None, ValueError, (ValueError, KeyError)):
        blank = _blank()
        restore_exception_state(blank, ({"exception": stored}, ("x",)))

        assert blank.__cause__ is None
