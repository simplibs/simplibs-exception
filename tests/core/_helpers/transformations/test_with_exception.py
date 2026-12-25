import copy
import pickle
import traceback

import pytest

from simplibs.exception.core._helpers.transformations.with_exception import with_exception
from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionInternalError import (
    SimpleExceptionInternalError,
)
from simplibs.exception.core.SimpleException import SimpleException
from simplibs.exception import ParamError


class Marker(Exception):
    pass


class OtherMarker(Exception):
    pass


def test_copy_is_caught_by_the_added_type_and_the_old_ones():
    original = ParamError("bad", exception=ValueError)
    new = with_exception(original, Marker)

    assert new is not original
    assert isinstance(new, Marker)
    assert isinstance(new, ValueError)
    assert isinstance(new, ParamError)
    assert not isinstance(original, Marker)


def test_tuple_adds_every_class():
    new = with_exception(SimpleException("x"), (Marker, OtherMarker))
    assert isinstance(new, Marker)
    assert isinstance(new, OtherMarker)


def test_exception_attribute_follows_the_parents():
    new = with_exception(SimpleException("x", exception=ValueError), Marker)
    assert new.exception == (ValueError, Marker)


def test_text_fields_and_location_are_unchanged():
    original = ParamError("bad", label="age", value=-1)
    new = with_exception(original, Marker)

    assert str(new) == str(original)
    assert new.args == original.args
    assert new.label == "age"
    assert new.value == -1
    assert new.caller_info == original.caller_info


@pytest.mark.parametrize("value", [None, (), "text", 5, int, ValueError("instance")])
def test_unusable_values_are_ignored(value):
    original = SimpleException("x")
    new = with_exception(original, value)

    assert type(new) is type(original)
    assert new is not original
    assert new.exception is None


def test_adding_an_already_inherited_type_keeps_the_class():
    original = SimpleException("x", exception=ValueError)
    assert type(with_exception(original, ValueError)) is type(original)


def test_python_links_are_carried_over():
    try:
        try:
            raise KeyError("context")
        except KeyError:
            raise SimpleException("x") from OSError("cause")
    except SimpleException as error:
        original = error
    new = with_exception(original, Marker)

    assert new.__cause__ is original.__cause__
    assert new.__context__ is original.__context__
    assert new.__suppress_context__ is True
    assert new.__traceback__ is original.__traceback__


def test_context_stays_visible_when_it_was_not_suppressed():
    try:
        try:
            raise KeyError("context")
        except KeyError:
            raise SimpleException("x")
    except SimpleException as error:
        original = error
    new = with_exception(original, Marker)

    assert new.__suppress_context__ is False
    assert isinstance(new.__context__, KeyError)


def test_raising_the_copy_keeps_the_original_frames():
    def creator():
        raise SimpleException("x")

    try:
        try:
            creator()
        except SimpleException as error:
            raise with_exception(error, Marker) from error.__cause__
    except Marker as caught:
        names = [frame.name for frame in traceback.extract_tb(caught.__traceback__)]

    assert "creator" in names


def test_notes_are_not_shared():
    original = SimpleException("x")
    original.add_note("first")
    new = with_exception(original, Marker)
    new.add_note("second")

    assert original.__notes__ == ["first"]
    assert new.__notes__ == ["first", "second"]


def test_copy_survives_pickle_and_copy():
    new = with_exception(ParamError("bad", exception=ValueError), Marker)

    for other in (pickle.loads(pickle.dumps(new)), copy.copy(new), copy.deepcopy(new)):
        assert isinstance(other, Marker)
        assert isinstance(other, ValueError)
        assert str(other) == str(new)


def test_works_for_a_subclass_with_its_own_init():
    class Custom(SimpleException):
        def __init__(self, number):
            super().__init__(f"number {number}")

    assert isinstance(with_exception(Custom(1), Marker), Marker)


def test_types_that_cannot_be_combined_raise_the_internal_error():
    original = SimpleException("x", exception=OSError)
    with pytest.raises(SimpleExceptionInternalError):
        with_exception(original, UnicodeDecodeError)
