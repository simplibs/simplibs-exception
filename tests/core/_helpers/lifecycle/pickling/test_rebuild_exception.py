from _marker_errors import PickleMarker

from simplibs.exception import ParamError
from simplibs.exception.core._helpers.lifecycle.pickling.rebuild_exception import rebuild_exception


def test_without_extra_types_a_blank_host_instance_is_returned():
    """No constructor call: nothing is rendered, the state is applied afterwards."""
    blank = rebuild_exception(ParamError)

    assert type(blank) is ParamError
    assert not hasattr(blank, "rendered_message")


def test_extra_types_are_merged_back_into_a_dynamic_class():
    """The blank instance can be caught by every restored type."""
    blank = rebuild_exception(ParamError, (PickleMarker, ValueError))

    assert isinstance(blank, (ParamError, PickleMarker, ValueError))


def test_the_same_cached_class_is_reused():
    """Unpickling many errors must not create many classes."""
    first = rebuild_exception(ParamError, (PickleMarker,))
    second = rebuild_exception(ParamError, (PickleMarker,))

    assert type(first) is type(second)


def test_an_impossible_combination_falls_back_to_the_host_class():
    """Failing to rebuild must never turn a useful error into a crash in the receiving process."""
    blank = rebuild_exception(ParamError, (OSError, UnicodeDecodeError))

    assert type(blank) is ParamError
