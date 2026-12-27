from typing import Self

import pytest
from _fake_modules import make_module
from simplibs.exception import SimpleExceptionSettings
from simplibs.exception.core.SimpleException import SimpleException
from simplibs.exception.core._helpers.internal_exceptions import SimpleExceptionInternalError
from simplibs.exception.core._helpers.internal_exceptions.SimpleExceptionInternalError import (
    SimpleExceptionInternalError,
)


def test_basic_construction_and_str_representation():
    """Validates construction and that the output renders the provided metadata."""
    err = SimpleException("boom", label="my-label")
    assert "my-label" in str(err)


def test_can_be_raised_and_caught():
    """Confirms native Python exception lifecycle integration."""
    with pytest.raises(SimpleException):
        raise SimpleException("boom", label="x")


def test_repr_contains_error_name():
    """Checks engineering signature for unique class/error identity identification."""
    err = SimpleException("boom", label="x", error_name="CUSTOM")
    assert repr(err) == "<SimpleException(error_name='CUSTOM')>"


def test_dynamic_exception_type_is_injected_into_mro():
    """Verifies that the exception factory successfully injects foreign exceptions into MRO."""
    err = SimpleException("boom", label="x", exception=ValueError)
    assert isinstance(err, ValueError)
    assert isinstance(err, SimpleException)


def test_with_location_offset_returns_new_instance():
    """Validates that cloning/transformation creates a fresh instance without mutating the original."""
    err = SimpleException("boom", label="x", get_location=1)
    new_err = err.with_location_offset(2)

    assert new_err.get_location == 3
    assert new_err is not err


def test_init_subclass_guards():
    """Tests the architectural guardrails against illegal subclass attributes."""
    with pytest.raises(SimpleExceptionInternalError):
        class BadSubclass(SimpleException):
            not_allowed_attr = "oops"


def test_init_subclass_valid_overrides():
    """Confirms that valid system contract overrides are accepted."""

    class GoodSubclass(SimpleException):
        error_name: str = "GOOD_ERROR"

    assert GoodSubclass.error_name == "GOOD_ERROR"


FOREIGN_EXCEPTIONS = [
    ValueError,
    KeyError,
    TypeError,
    StopIteration,
    UnicodeDecodeError,
    OSError,
    FileNotFoundError,
    NotADirectoryError,
    PermissionError,
]


@pytest.mark.parametrize("exc_type", FOREIGN_EXCEPTIONS)
def test_foreign_exception_is_catchable_as_native_type(exc_type):
    """Verifies except/isinstance compatibility, including types with their own C layout (OSError family)."""
    with pytest.raises(exc_type) as info:
        raise SimpleException("boom", label="x", exception=exc_type)

    assert isinstance(info.value, SimpleException)
    assert isinstance(info.value, exc_type)
    assert "boom" in str(info.value)


@pytest.mark.parametrize("exc_type", [ValueError, PermissionError])
def test_foreign_exception_instance_is_flattened_to_its_type(exc_type):
    """Verifies that passing an exception instance behaves like passing its class."""
    err = SimpleException("boom", label="x", exception=exc_type("original"))
    assert isinstance(err, exc_type)


def test_foreign_exception_from_class_attribute():
    """Verifies the class-level default `exception` is used for allocation when not passed explicitly."""

    class DeniedError(SimpleException):
        exception = PermissionError

    with pytest.raises(PermissionError):
        raise DeniedError("boom", label="x")


@pytest.mark.parametrize("exc_type", [ValueError, NotADirectoryError])
def test_with_location_offset_preserves_foreign_exception_type(exc_type):
    """Verifies that the cloned exception is still an instance of the injected foreign type."""
    err = SimpleException("boom", label="x", exception=exc_type)
    new_err = err.with_location_offset()

    assert new_err is not err
    assert isinstance(new_err, exc_type)


def test_exceptions_are_hashable_and_compare_by_identity():
    """Exceptions must work as set members / dict keys / cache arguments and never compare equal by payload."""
    first = SimpleException("same", label="x", get_location=False)
    second = SimpleException("same", label="x", get_location=False)

    assert first != second
    assert len({first, second}) == 2
    assert {first: "a"}[first] == "a"


def test_empty_string_blanks_a_class_level_default_but_empty_collection_does_not():
    """Explicit '' overrides a class-level how_to_fix (nothing rendered); an empty collection keeps the default."""

    class WithDefaultFix(SimpleException):
        how_to_fix = "Restart the service."

    kept = WithDefaultFix("boom", get_location=False)
    blanked = WithDefaultFix("boom", how_to_fix="", get_location=False)
    still_default = WithDefaultFix("boom", how_to_fix=[""], get_location=False)

    assert "Restart the service." in str(kept)
    assert blanked.how_to_fix == ""
    assert "Restart the service." not in str(blanked)
    assert still_default.how_to_fix == "Restart the service."


# -----------------------------------------------------------------------------
# End-to-end location: which frame does the error point to?
# -----------------------------------------------------------------------------

_LIBRARY_SOURCE = """
from simplibs.exception import ParamError

def validate(value):
    raise ParamError(label="value", value=value)

def validate_via_other_library(value):
    return validate(value)
"""


def _library():
    return make_module("simplibs.fakelib.api", _LIBRARY_SOURCE, "/site-packages/simplibs/fakelib/api.py")


def test_error_raised_inside_a_library_points_to_the_users_call_site():
    """The ecosystem is hidden by default: the location is the user's own line, not the library internals."""
    library = _library()

    def user_function():
        return library.validate(-1)

    with pytest.raises(SimpleException) as info:
        user_function()

    assert info.value.caller_info["function"] == "user_function"


def test_library_calling_library_still_points_to_the_user():
    """A chain of ecosystem libraries is hidden as a whole."""
    library = _library()

    def user_function():
        return library.validate_via_other_library(-1)

    with pytest.raises(SimpleException) as info:
        user_function()

    assert info.value.caller_info["function"] == "user_function"


def test_user_code_inside_a_directory_called_simplibs_is_reported_correctly():
    """
    Regression: when the project itself lived in a path containing "simplibs/" every user frame was hidden and
    the report fell back to the outermost frame.
    """
    library = _library()
    user = make_module(
        "userland",
        "def user_function(library):\n    return library.validate(-1)\n",
        "/home/me/simplibs/LIBS/project/user_code.py",
    )

    with pytest.raises(SimpleException) as info:
        user.user_function(library)

    assert info.value.caller_info["function"] == "user_function"
    assert info.value.caller_info["path"] == "/home/me/simplibs/LIBS/project/user_code.py"


def test_show_internal_frames_reveals_the_raise_site_inside_the_library():
    """Library developers can switch the ecosystem filter off and see where inside the library the error arose."""
    SimpleExceptionSettings.SHOW_INTERNAL_FRAMES = True
    library = _library()

    with pytest.raises(SimpleException) as info:
        library.validate(-1)

    assert info.value.caller_info["function"] == "validate"
    assert info.value.caller_info["path"].endswith("simplibs/fakelib/api.py")


def test_location_never_points_into_the_exception_machinery_even_with_the_developer_switch():
    """The code that builds the error stays hidden in every mode."""
    SimpleExceptionSettings.SHOW_INTERNAL_FRAMES = True

    def raise_site():
        return SimpleException("x")

    assert raise_site().caller_info["function"] == "raise_site"


def test_negative_get_location_falls_back_to_the_default():
    """Regression: a negative per-call depth used to select an arbitrary (outermost) frame."""
    def raise_site():
        return SimpleException("x", get_location=-3)

    exc = raise_site()

    assert exc.get_location == SimpleExceptionSettings.GET_LOCATION
    assert exc.caller_info["function"] == "raise_site"


# -----------------------------------------------------------------------------
# exception=: several types, the class default, the cause link and defensive handling
# -----------------------------------------------------------------------------

import traceback


class SimplibsMarkerError(Exception):
    """Stands for a per-library marker class: `class SimplibsValidationError(Exception): pass`."""


def test_marker_class_makes_the_whole_library_catchable_next_to_the_shared_class():
    """One raise is catchable by the library marker, by a standard type and by the categorized class at once."""
    from simplibs.exception import ParamError

    for catcher in (SimplibsMarkerError, ValueError, ParamError):
        with pytest.raises(catcher):
            raise ParamError("bad", exception=(SimplibsMarkerError, ValueError), get_location=False)


def test_class_level_default_is_kept_when_a_call_adds_a_marker():
    """A subclass declaring exception=ValueError stays a ValueError even when the call adds another type."""

    class Declared(SimpleException):
        exception = ValueError

    err = Declared("x", exception=SimplibsMarkerError, get_location=False)

    assert isinstance(err, ValueError)
    assert isinstance(err, SimplibsMarkerError)


def test_stored_exception_attribute_keeps_its_single_value_form():
    """One value stays one value (class or instance); several become a tuple."""
    caught = KeyError("k")

    assert SimpleException("x", exception=ValueError, get_location=False).exception is ValueError
    assert SimpleException("x", exception=caught, get_location=False).exception is caught
    assert SimpleException("x", exception=(SimplibsMarkerError, caught), get_location=False).exception == (
        SimplibsMarkerError, caught
    )


def test_caught_instance_becomes_the_direct_cause():
    """Passing the caught exception behaves like `raise ... from e`, without writing it."""
    try:
        try:
            int("abc")
        except ValueError as caught:
            raise SimpleException("Cannot parse age", exception=caught, get_location=False)
    except SimpleException as err:
        assert err.__cause__ is err.exception
        assert err.__suppress_context__ is True
        rendered = "".join(traceback.format_exception(err))
        assert "direct cause" in rendered
        assert "During handling of the above exception" not in rendered


def test_explicit_from_none_still_overrides_the_automatic_cause():
    """The caller keeps the last word: `raise ... from None` removes the link."""
    try:
        try:
            int("abc")
        except ValueError as caught:
            raise SimpleException("x", exception=caught, get_location=False) from None
    except SimpleException as err:
        assert err.__cause__ is None


def test_cause_is_linked_when_the_instance_comes_from_a_tuple():
    """The caught instance inside a tuple is the cause, the classes are only injected."""
    caught = KeyError("k")
    err = SimpleException("x", exception=(SimplibsMarkerError, caught), get_location=False)

    assert err.__cause__ is caught
    assert isinstance(err, KeyError) and isinstance(err, SimplibsMarkerError)


def test_class_only_has_no_cause():
    """A bare class carries no message and creates no link."""
    assert SimpleException("x", exception=ValueError, get_location=False).__cause__ is None


def test_rendered_message_shows_the_message_of_the_caught_instance_only():
    """The Intercepted block appears for an instance, also when it is wrapped in a tuple."""
    err = SimpleException("x", exception=(SimplibsMarkerError, ValueError("deep detail")), get_location=False)

    assert "Intercepted exception (ValueError)" in str(err)
    assert "deep detail" in str(err)


def test_clone_from_with_location_offset_keeps_types_and_cause():
    """The shifted clone must be catchable the same way and still point to the same cause."""
    caught = KeyError("k")
    original = SimpleException("x", exception=(SimplibsMarkerError, caught))
    clone = original.with_location_offset(1)

    assert isinstance(clone, SimplibsMarkerError) and isinstance(clone, KeyError)
    assert clone.__cause__ is caught
    assert clone.exception == original.exception


def test_invalid_exception_values_never_crash_construction():
    """Regression: strings or junk used to crash __new__ with a bare TypeError while __init__ ignored them."""
    for junk in ("ValueError", 42, ("a", 1), [None], object, 3.5):
        err = SimpleException("x", exception=junk, get_location=False)
        assert err.exception is None


def test_incompatible_exception_types_raise_a_clear_internal_error():
    """Types that cannot share one class are reported by name, not as a metaclass TypeError."""
    with pytest.raises(SimpleExceptionInternalError) as info:
        SimpleException("x", exception=(OSError, UnicodeDecodeError), get_location=False)

    assert "OSError" in str(info.value) and "UnicodeDecodeError" in str(info.value)


def test_traceback_names_the_real_class_not_the_factory_module():
    """Regression: the dynamic class used to be reported as `...new_method.add_exception_type.SimpleException`."""
    err = SimpleException("x", exception=ValueError, get_location=False)
    header = traceback.format_exception_only(type(err), err)[0]

    assert "add_exception_type" not in header
    assert "SimpleException" in header
    assert type(err).__module__ == SimpleException.__module__


def test_oserror_family_can_be_combined_with_a_marker():
    """Compatible builtin layouts (the OSError family) mix with a plain marker class."""
    err = SimpleException("x", exception=(SimplibsMarkerError, FileNotFoundError), get_location=False)

    assert isinstance(err, OSError) and isinstance(err, SimplibsMarkerError)


# -----------------------------------------------------------------------------
# exception= as a class-level default: one class or a tuple of classes
# -----------------------------------------------------------------------------

def test_class_level_tuple_default_makes_every_error_of_the_class_catchable_by_all_its_types():
    """A library declares its marker once on a base class instead of passing it at every raise."""
    from simplibs.exception import ParamError

    class LibraryParamError(ParamError):
        exception = (SimplibsMarkerError, ValueError)

    for catcher in (SimplibsMarkerError, ValueError, ParamError, LibraryParamError):
        with pytest.raises(catcher):
            raise LibraryParamError("bad", get_location=False)


def test_class_level_tuple_default_is_merged_with_a_caught_instance_from_the_call():
    """The call adds the caught instance to the declared types: it becomes the cause and keeps its message."""
    from simplibs.exception import ParamError

    class LibraryParamError(ParamError):
        exception = (SimplibsMarkerError, ValueError)

    caught = KeyError("k")
    err = LibraryParamError("bad", exception=caught, get_location=False)

    assert isinstance(err, SimplibsMarkerError) and isinstance(err, ValueError) and isinstance(err, KeyError)
    assert err.__cause__ is caught
    assert err.exception == (SimplibsMarkerError, ValueError, caught)


def test_the_three_ways_of_passing_exception_work_next_to_each_other():
    """A class, a caught instance and a tuple of both are all accepted by the same parameter."""
    caught = ValueError("deep")

    by_class = SimpleException("x", exception=ValueError, get_location=False)
    by_instance = SimpleException("x", exception=caught, get_location=False)
    by_tuple = SimpleException("x", exception=(SimplibsMarkerError, caught), get_location=False)

    assert isinstance(by_class, ValueError) and by_class.__cause__ is None
    assert isinstance(by_instance, ValueError) and by_instance.__cause__ is caught
    assert isinstance(by_tuple, ValueError) and isinstance(by_tuple, SimplibsMarkerError)
    assert by_tuple.__cause__ is caught


def test_a_class_level_default_must_be_a_class_or_a_tuple_of_classes():
    """A caught instance (shared by every error of the class), a list or a string is rejected at definition."""
    for invalid in (ValueError("shared"), [ValueError], "ValueError"):
        with pytest.raises(SimpleExceptionInternalError):
            type("Invalid", (SimpleException,), {"exception": invalid})


def test_a_value_with_a_raising_repr_does_not_replace_the_real_error():
    """Building the message must not execute user code unprotected: the constructor returns a normal exception."""
    class Broken:
        def __repr__(self):
            raise RuntimeError("repr exploded")

    error = SimpleException(message="real problem", value=Broken())

    assert "real problem" in str(error)
    assert "repr() of Broken failed: RuntimeError" in str(error)


def test_a_class_default_tuple_with_a_wrong_element_is_rejected_when_the_class_is_defined():
    """The typo is reported at the `class` statement, not as a `TypeError` at the first instantiation."""
    with pytest.raises(SimpleExceptionInternalError):
        class BadProblem(SimpleException):
            problem = ("fine", 1)

    class GoodProblem(SimpleException):
        problem = ("fine", "also fine")
        exception = (ValueError, KeyError)

    assert "also fine" in str(GoodProblem(message="m"))


# -----------------------------------------------------------------------------
# Defaults declared on a subclass are not lost (get_location, oneline)
# -----------------------------------------------------------------------------

def test_a_subclass_default_for_get_location_is_used():
    """Regression: the value was validated by the subclass guard and then silently replaced by the settings."""
    class Muted(SimpleException):
        get_location = False

    class Deep(SimpleException):
        get_location = 2

    assert Muted("m").caller_info is None
    assert Deep("m").get_location == 2
    assert Deep("m", get_location=1).get_location == 1       # the call wins
    assert Muted("m", get_location=True).caller_info is not None


def test_the_settings_default_applies_when_nobody_declares_one():
    """With no per-call value and no subclass default, the global setting decides (and can mute everything)."""
    from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings

    SimpleExceptionSettings.GET_LOCATION = False

    assert SimpleException("m").caller_info is None


def test_a_subclass_default_for_oneline_is_used():
    """Regression: `oneline = True` on a subclass was ignored because the parameter's own default was `False`."""
    class Flat(SimpleException):
        oneline = True

    flat = Flat(message="first", problem=("a", "b"))

    assert flat.oneline is True
    assert "\n" not in str(flat)
    assert Flat("m", oneline=False).oneline is False          # the call wins
    assert SimpleException("m").oneline is False


def test_an_internal_error_shows_its_location_even_when_the_user_muted_the_library():
    """An internal error reports a misuse of the library, so the user's mute does not apply to it."""
    from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings

    SimpleExceptionSettings.GET_LOCATION = False

    error = SimpleExceptionInternalError(label="x")

    assert error.get_location is True
    assert error.caller_info is not None


def test_with_exception_method_returns_a_marked_copy():
    """The method is the public door to `with_exception`: the copy carries the marker, the original does not."""
    class _MethodMarker(Exception):
        pass

    original = SimpleException("x")
    new = original.with_exception(_MethodMarker)

    assert isinstance(new, _MethodMarker)
    assert not isinstance(original, _MethodMarker)


@pytest.mark.parametrize("name", ["__new__", "with_location_offset", "with_exception"])
def test_the_methods_returning_an_exception_are_annotated_with_self(name):
    """A protocol here makes Pyright report `raise ParamError(...)` as an invalid exception class."""
    assert getattr(SimpleException, name).__annotations__["return"] is Self
