import copy
import pickle

import pytest
from _marker_errors import OtherMarker, PickleMarker

from simplibs.exception import ParamError, SimpleException
from simplibs.exception.core._helpers.lifecycle.new_method.add_exception_type import add_exception_type
from simplibs.exception.core._helpers.lifecycle.pickling.rebuild_exception import rebuild_exception
from simplibs.exception.core._helpers.lifecycle.pickling.reduce_exception import reduce_exception

PROTOCOLS = range(0, pickle.HIGHEST_PROTOCOL + 1)


def _round_trip(exc, protocol=pickle.HIGHEST_PROTOCOL):
    return pickle.loads(pickle.dumps(exc, protocol))


# -----------------------------------------------------------------------------
# Plain exceptions
# -----------------------------------------------------------------------------

def test_plain_exception_survives_every_pickle_protocol():
    """Type, text, every field, the stored location and `args` come back exactly as they were."""
    original = SimpleException(
        "boom", label="x", value=[1, 2], expected="e", problem=("a", "b"), context="c", how_to_fix="f"
    )

    for protocol in PROTOCOLS:
        back = _round_trip(original, protocol)

        assert type(back) is SimpleException
        assert str(back) == str(original)
        assert back.args == original.args
        assert back.caller_info == original.caller_info
        assert back.__dict__ == original.__dict__


def test_shared_exception_round_trip():
    """A categorized exception of the shared tree keeps its class and fields."""
    back = _round_trip(ParamError("bad", label="age", value=-5, get_location=False))

    assert type(back) is ParamError
    assert (back.label, back.value, back.message) == ("age", -5, "bad")


def test_nothing_is_rendered_or_looked_up_again_on_the_way():
    """The text and the location are restored, not recomputed in the receiving process."""
    def raise_site():
        return ParamError("bad", label="age")

    original = raise_site()
    back = _round_trip(original)

    assert back.rendered_message == original.rendered_message
    assert back.caller_info["function"] == "raise_site"


# -----------------------------------------------------------------------------
# Injected types
# -----------------------------------------------------------------------------

def test_injected_types_are_restored_so_the_error_is_still_catchable_by_them():
    """The unpickled error can be caught by the library marker, by the standard type and by the shared class."""
    original = ParamError("bad", label="age", exception=(PickleMarker, ValueError), get_location=False)

    for protocol in PROTOCOLS:
        back = _round_trip(original, protocol)

        assert isinstance(back, (PickleMarker, ValueError, ParamError))
        assert str(back) == str(original)
        with pytest.raises(PickleMarker):
            raise back


def test_caught_instance_and_the_cause_link_are_restored():
    """The caught exception travels with the error and is the `__cause__` again (pickle does not carry causes)."""
    original = ParamError("bad", exception=(PickleMarker, KeyError("k")), get_location=False)
    back = _round_trip(original)

    assert isinstance(back.__cause__, KeyError)
    assert back.__cause__ is back.exception[1]
    assert isinstance(back, KeyError) and isinstance(back, PickleMarker)


def test_single_caught_instance_is_restored_as_the_cause():
    """The `exception=e` form: the instance becomes the cause on the other side too."""
    back = _round_trip(SimpleException("x", exception=ValueError("deep"), get_location=False))

    assert isinstance(back.__cause__, ValueError)
    assert str(back.__cause__) == "deep"


def test_oserror_family_with_a_marker_round_trips():
    """Compatible builtin layouts survive as well."""
    back = _round_trip(SimpleException("x", exception=(PickleMarker, FileNotFoundError), get_location=False))

    assert isinstance(back, OSError) and isinstance(back, PickleMarker)


def test_clone_created_by_with_location_offset_round_trips():
    """The shifted clone has a dynamic class too; its recipe must work."""
    clone = SimpleException("x", exception=PickleMarker).with_location_offset(1)
    back = _round_trip(clone)

    assert isinstance(back, PickleMarker)
    assert back.caller_info == clone.caller_info


def test_a_class_built_on_top_of_a_dynamic_class_keeps_the_real_host_and_all_types():
    """Nested dynamic classes record the real host with the accumulated types, never the unpicklable middle class."""
    inner = add_exception_type(ParamError, ValueError)
    outer = add_exception_type(inner, PickleMarker)
    instance = outer("x", get_location=False)

    _, (host, types), _ = reduce_exception(instance)
    assert host is ParamError
    assert types == (ValueError, PickleMarker)

    back = _round_trip(instance)
    assert isinstance(back, ValueError) and isinstance(back, PickleMarker) and isinstance(back, ParamError)


# -----------------------------------------------------------------------------
# Safety net
# -----------------------------------------------------------------------------

def test_a_type_that_cannot_be_pickled_by_name_is_dropped_instead_of_failing():
    """A marker defined inside a function is not importable: the error still travels, without that type."""

    class LocalMarker(Exception):
        pass

    original = ParamError("bad", label="age", exception=(PickleMarker, LocalMarker), get_location=False)
    back = _round_trip(original)

    assert isinstance(back, PickleMarker)
    assert not isinstance(back, LocalMarker)
    assert str(back) == str(original)
    assert back.label == "age"


def test_when_every_extra_type_is_unusable_the_error_arrives_as_its_host_class():
    """Only a local marker: the result is a plain host-class error with all of its data."""

    class LocalMarker(Exception):
        pass

    back = _round_trip(ParamError("bad", label="age", exception=LocalMarker, get_location=False))

    assert type(back) is ParamError
    assert back.label == "age"
    assert back.exception is None


def test_the_recipe_lists_only_importable_types():
    """The recipe itself never contains something that cannot be found again by name."""

    class LocalMarker(Exception):
        pass

    exc = ParamError("x", exception=(PickleMarker, OtherMarker, LocalMarker), get_location=False)
    function, (host, types), (attributes, args) = reduce_exception(exc)

    assert function is rebuild_exception
    assert host is ParamError
    assert types == (PickleMarker, OtherMarker)
    assert LocalMarker not in attributes["exception"]
    assert args == exc.args


# -----------------------------------------------------------------------------
# copy / deepcopy use the same recipe
# -----------------------------------------------------------------------------

def test_copy_and_deepcopy_keep_the_injected_types():
    """`copy.copy` and `copy.deepcopy` go through __reduce__ as well."""
    original = ParamError("bad", label="age", exception=(PickleMarker, ValueError), get_location=False)

    for duplicate in (copy.copy(original), copy.deepcopy(original)):
        assert duplicate is not original
        assert isinstance(duplicate, PickleMarker) and isinstance(duplicate, ValueError)
        assert str(duplicate) == str(original)

    assert copy.deepcopy(original).__dict__ is not original.__dict__


class DeclaredMarkerError(ParamError):
    """A library class that carries its marker types as a class-level tuple default (importable on purpose)."""
    exception = (PickleMarker, ValueError)


def test_a_class_declaring_its_types_as_a_tuple_default_round_trips_with_all_of_them():
    """The class-level tuple takes the same recipe as per-call types: host class plus the importable types."""
    original = DeclaredMarkerError("bad", label="age", get_location=False)

    for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
        back = pickle.loads(pickle.dumps(original, protocol))
        assert isinstance(back, DeclaredMarkerError)
        assert isinstance(back, PickleMarker) and isinstance(back, ValueError)
        assert back.label == "age" and str(back) == str(original)


def test_a_type_whose_qualified_name_no_longer_resolves_is_dropped():
    """The module can be found, but the name leads nowhere: the receiving process could not import it either."""

    class Ghost(Exception):
        pass

    Ghost.__module__ = __name__
    Ghost.__qualname__ = "NoSuchName"

    back = _round_trip(ParamError("bad", exception=(PickleMarker, Ghost), get_location=False))

    assert isinstance(back, PickleMarker)
    assert not isinstance(back, Ghost)


# -----------------------------------------------------------------------------
# The inspected value that cannot be pickled
# -----------------------------------------------------------------------------

def _unpicklable_value():
    import threading

    return threading.Lock()


def test_an_unpicklable_value_travels_as_its_repr_and_the_error_survives():
    """A lock as `value` used to make the whole error unpicklable; now only `value` degrades to its text."""
    original = ParamError("bad", value=_unpicklable_value(), label="L")

    restored = _round_trip(original)

    assert type(restored) is ParamError
    assert restored.value == repr(original.value)
    assert str(restored) == str(original)
    assert restored.label == "L"
    assert restored.caller_info == original.caller_info


def test_a_lambda_value_is_handled_too():
    """A local function cannot be pickled by name either."""
    original = SimpleException(message="m", value=lambda: 1)

    assert _round_trip(original).value.startswith("<function")


def test_a_picklable_value_is_never_touched():
    """The substitution happens only when pickling the value really fails."""
    original = SimpleException(message="m", value={"a": [1, 2, 3]})

    assert _round_trip(original).value == {"a": [1, 2, 3]}


def test_an_error_without_a_value_keeps_it_unset():
    """`UNSET` is skipped by the check and stays the sentinel."""
    from simplibs.sentinels import UNSET

    assert _round_trip(SimpleException(message="m")).value is UNSET


def test_the_original_error_is_not_modified_by_pickling_it():
    """Only the recipe carries the text; the live error keeps its object."""
    lock = _unpicklable_value()
    error = SimpleException(message="m", value=lock)

    _round_trip(error)

    assert error.value is lock


def test_deepcopy_of_an_error_with_an_unpicklable_value_works():
    """`deepcopy` used to fail on the lock; it follows the same recipe and holds the text."""
    original = SimpleException(message="m", value=_unpicklable_value())

    assert copy.deepcopy(original).value == repr(original.value)


def test_an_unpicklable_value_survives_a_real_process_boundary():
    """The motivating case: the error raised in a worker process must arrive as itself, not as a `PicklingError`."""
    from concurrent.futures import ProcessPoolExecutor

    from _worker import raise_with_lock

    with ProcessPoolExecutor(max_workers=1) as pool:
        with pytest.raises(ParamError) as info:
            pool.submit(raise_with_lock).result()

    assert "worker failed" in str(info.value)
    assert "lock" in info.value.value
