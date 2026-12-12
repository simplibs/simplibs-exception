import pytest

from simplibs.exception.core._helpers.lifecycle.new_method.add_exception_type import (
    add_exception_type,
)
from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings
from simplibs.exception.core._helpers.internal_exceptions import SimpleExceptionInternalError


class PlainClsNoDefault:
    """A baseline host class with no 'exception' class attribute defined at all."""


class ClsWithNoneDefault:
    """Mirrors the real dataclass default where the 'exception' attribute is explicitly None."""
    exception = None


class MyCustomException(Exception):
    """A dummy custom exception used for ancestry evaluation."""


class ClsAlreadySubclassing(MyCustomException):
    """A host class that already includes MyCustomException in its static ancestry tree."""


def test_dynamic_class_is_created_and_cached_for_new_combination():
    """
    Verifies that a brand new combination of host class and foreign exception
    triggers the generation of a dynamic subclass, and that this new type
    is properly cataloged in the internal global memory cache.
    """
    class Base:
        pass

    class SomeException(Exception):
        pass

    # 1. Resolve the runtime class using the factory helper
    runtime_cls = add_exception_type(Base, exception=SomeException)

    # 2. Assert correct multi-inheritance graph resolution
    assert runtime_cls is not Base
    assert issubclass(runtime_cls, Base)
    assert issubclass(runtime_cls, SomeException)

    # 3. Assert registry state storage injection
    assert (Base, SomeException) in SimpleExceptionSettings._dynamic_cls_cache


def test_dynamic_class_is_reused_from_cache_on_second_call():
    """
    Guarantees that requesting the exact same combination of host class and
    foreign exception bypasses expensive type generation and reuses the previously
    compiled dynamic type blueprint from the performance cache.
    """
    class Base:
        pass

    class SomeException(Exception):
        pass

    # 1. Spawn the dynamic class representation twice
    first = add_exception_type(Base, exception=SomeException)
    second = add_exception_type(Base, exception=SomeException)

    # 2. Assert absolute structural identity to prove caching efficiency
    assert first is second


def test_exception_instance_is_normalized_to_its_type():
    """
    Ensures that if an external consumer accidentally passes an instantiated
    exception object instead of a class blueprint, the engine defensively flattens
    it to its root type and constructs the inheritance tree correctly.
    """
    class Base:
        pass

    class SomeException(Exception):
        pass

    # 1. Execute the factory, feeding an active exception instance
    runtime_cls = add_exception_type(Base, exception=SomeException("boom"))

    # 2. Validate that the root type was extracted and embedded
    assert issubclass(runtime_cls, Base)
    assert issubclass(runtime_cls, SomeException)


def test_no_exception_requested_and_no_class_default_returns_original_class():
    """
    Validates the empty fallback pathway: if no override parameter is supplied
    and the host class does not define a default attribute, the factory short-circuits
    and returns the original class blueprint completely untouched.
    """
    runtime_cls = add_exception_type(PlainClsNoDefault)
    assert runtime_cls is PlainClsNoDefault


def test_class_level_none_default_returns_original_class():
    """
    Verifies that a class-level default set explicitly to None is correctly resolved
    as a directive to skip dynamic inheritance, forcing the factory to return the
    original host blueprint unchanged.
    """
    runtime_cls = add_exception_type(ClsWithNoneDefault)
    assert runtime_cls is ClsWithNoneDefault


def test_already_subclassing_the_exception_returns_original_class():
    """
    Checks the circular redundancy shield: if the target host class already includes
    the requested exception type in its MRO graph, creating a dynamic type is redundant.
    The factory must return the original class to prevent graph corruption.
    """
    runtime_cls = add_exception_type(ClsAlreadySubclassing, exception=MyCustomException)
    assert runtime_cls is ClsAlreadySubclassing


def test_dynamic_class_mirrors_the_name_of_the_original_host_class():
    """
    Architectural Contract: Verifies that the factory injection process preserves
    the exact string name (__name__) of the original host class, ensuring that
    tracebacks, logger outputs, and debuggers remain intuitive.
    """

    class MySpecificDatabaseError(Exception):
        pass

    class TargetedHostBlueprint:
        pass

    runtime_cls = add_exception_type(TargetedHostBlueprint, exception=MySpecificDatabaseError)

    # The dynamically spawned class must inherit the semantic name signature exactly
    assert runtime_cls.__name__ == "TargetedHostBlueprint"


# -----------------------------------------------------------------------------
# Several types, merging, identity and failure modes
# -----------------------------------------------------------------------------

class LibraryMarker(Exception):
    """A per-library marker class, the pattern for 'catch everything this library raises'."""


def test_several_types_become_bases_of_one_cached_class():
    """A tuple builds one dynamic class inheriting all of them, cached under (host, *types)."""
    class Base:
        pass

    runtime_cls = add_exception_type(Base, exception=(LibraryMarker, ValueError))

    assert issubclass(runtime_cls, Base)
    assert issubclass(runtime_cls, LibraryMarker)
    assert issubclass(runtime_cls, ValueError)
    assert (Base, LibraryMarker, ValueError) in SimpleExceptionSettings._dynamic_cls_cache
    assert add_exception_type(Base, exception=(LibraryMarker, ValueError)) is runtime_cls


def test_instance_inside_a_tuple_contributes_its_class():
    """A caught instance next to a marker: both classes are injected."""
    class Base:
        pass

    runtime_cls = add_exception_type(Base, exception=(LibraryMarker, KeyError("k")))

    assert issubclass(runtime_cls, LibraryMarker)
    assert issubclass(runtime_cls, KeyError)


def test_class_default_is_merged_with_the_per_call_types():
    """A host class with its own default keeps it when the call adds another type."""
    class Host:
        exception = ValueError

    runtime_cls = add_exception_type(Host, exception=LibraryMarker)

    assert issubclass(runtime_cls, ValueError)
    assert issubclass(runtime_cls, LibraryMarker)


def test_superclass_listed_before_its_subclass_does_not_break_the_mro():
    """Regression for Python's MRO linearization: `Exception` before `ValueError` used to raise a bare TypeError."""
    class Base:
        pass

    runtime_cls = add_exception_type(Base, exception=(Exception, ValueError))

    assert issubclass(runtime_cls, ValueError)


def test_invalid_values_are_ignored_instead_of_crashing_the_factory():
    """Regression: strings or junk collections used to crash with an unreadable TypeError."""
    class Base:
        pass

    for junk in ("ValueError", 42, ("a", 1), [None], object):
        assert add_exception_type(Base, exception=junk) is Base


def test_incompatible_layouts_raise_a_clear_internal_error_and_cache_nothing():
    """OSError and UnicodeDecodeError have different C-level layouts and cannot share one class."""
    class Base:
        pass

    with pytest.raises(SimpleExceptionInternalError) as info:
        add_exception_type(Base, exception=(OSError, UnicodeDecodeError))

    text = str(info.value)
    assert "OSError" in text and "UnicodeDecodeError" in text and "Base" in text
    assert not any(key[0] is Base for key in SimpleExceptionSettings._dynamic_cls_cache)


def test_a_type_derived_from_the_host_class_raises_a_clear_internal_error():
    """The host class cannot also inherit one of its own subclasses."""
    class Host(Exception):
        pass

    class Child(Host):
        pass

    with pytest.raises(SimpleExceptionInternalError):
        add_exception_type(Host, exception=Child)


def test_dynamic_class_keeps_the_module_and_qualname_of_the_host():
    """Tracebacks and logs must show the host's real identity, not the module that called type()."""
    class Host:
        pass

    runtime_cls = add_exception_type(Host, exception=LibraryMarker)

    assert runtime_cls.__module__ == Host.__module__
    assert runtime_cls.__qualname__ == Host.__qualname__


def test_dynamic_class_records_how_it_was_built():
    """The recipe (host + injected types) is what makes the class picklable."""
    class Host:
        pass

    runtime_cls = add_exception_type(Host, exception=(LibraryMarker, ValueError))

    assert runtime_cls.__dict__["_dynamic_host"] is Host
    assert runtime_cls.__dict__["_dynamic_types"] == (LibraryMarker, ValueError)


def test_building_on_a_dynamic_class_accumulates_the_recipe_and_keeps_the_real_host():
    """The middle class is not importable, so the recipe must always point to the real host."""
    class Host:
        pass

    first = add_exception_type(Host, exception=ValueError)
    second = add_exception_type(first, exception=LibraryMarker)

    assert second.__dict__["_dynamic_host"] is Host
    assert second.__dict__["_dynamic_types"] == (ValueError, LibraryMarker)


def test_an_unchanged_class_has_no_recipe():
    """Only dynamic classes carry one."""
    class Host:
        pass

    assert "_dynamic_host" not in Host.__dict__
    assert add_exception_type(Host) is Host


def test_the_original_type_error_is_the_explicit_cause_of_the_internal_error():
    """The failure is chained with `raise ... from`, not left as an implicit `During handling...` context."""
    class Base:
        pass

    with pytest.raises(SimpleExceptionInternalError) as info:
        add_exception_type(Base, exception=(OSError, UnicodeDecodeError))

    assert isinstance(info.value.__cause__, TypeError)
    assert "Intercepted exception (TypeError)" in str(info.value)
    assert info.value.__suppress_context__ is True
