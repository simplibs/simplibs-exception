from simplibs.exception.core._helpers.lifecycle.init_utils.normalize_exception import (
    normalize_exception,
)


class Dummy:
    """Mock baseline schema container providing a standard class-level exception type fallback."""
    exception = ValueError


class NoDefault:
    """Mock schema container without any class-level exception default."""
    exception = None


def test_exception_instance_is_returned_as_is():
    """Ensures that a fully instantiated live exception object is accepted and returned un-mutated."""
    err = TypeError("boom")
    assert normalize_exception(NoDefault(), err, "exception") is err


def test_exception_class_is_returned_as_is():
    """Validates that a raw exception class type reference is processed and accepted correctly."""
    assert normalize_exception(NoDefault(), KeyError, "exception") is KeyError


def test_per_call_value_is_merged_with_the_class_default_not_replacing_it():
    """A subclass default stays in effect: the call adds to it (default first)."""
    assert normalize_exception(Dummy(), KeyError, "exception") == (ValueError, KeyError)


def test_the_owner_may_be_a_class_instead_of_an_instance():
    """__new__ has no instance yet, so the class itself must work as the source of the default."""
    assert normalize_exception(Dummy, None) is ValueError
    assert normalize_exception(Dummy, KeyError) == (ValueError, KeyError)


def test_tuple_and_list_are_flattened_and_unusable_items_are_ignored():
    """Several types can be passed at once; junk inside the collection is dropped, not fatal."""
    err = KeyError("k")
    for container in ((TypeError, err), [TypeError, err]):
        assert normalize_exception(NoDefault(), container) == (TypeError, err)

    assert normalize_exception(NoDefault(), (TypeError, "junk", 42, None, int)) is TypeError


def test_empty_or_all_junk_collections_fall_back_to_the_default():
    """Nothing usable in the value means: whatever the class default says."""
    for junk in ((), [], ("a", 1), [None]):
        assert normalize_exception(Dummy(), junk) is ValueError
        assert normalize_exception(NoDefault(), junk) is None


def test_identical_entries_are_kept_once():
    """The same class twice (or default plus the same class) collapses to one entry."""
    assert normalize_exception(NoDefault(), (KeyError, KeyError)) is KeyError
    assert normalize_exception(Dummy(), ValueError) is ValueError


def test_a_superclass_is_dropped_when_a_subclass_is_present():
    """Catching the subclass already catches the superclass: `Exception` next to `ValueError` is redundant."""
    assert normalize_exception(NoDefault(), (Exception, ValueError)) is ValueError
    assert normalize_exception(NoDefault(), (ValueError, Exception)) is ValueError
    assert normalize_exception(NoDefault(), (LookupError, KeyError, TypeError)) == (KeyError, TypeError)


def test_a_caught_instance_makes_its_own_class_redundant():
    """The instance already carries its class; listing the class again adds nothing."""
    err = ValueError("x")
    assert normalize_exception(Dummy(), err) is err
    assert normalize_exception(NoDefault(), (ValueError, err)) is err


def test_only_the_first_instance_keeps_its_message():
    """Later instances contribute their class only."""
    first, second = KeyError("a"), TypeError("b")
    assert normalize_exception(NoDefault(), (first, second)) == (first, TypeError)


def test_normalizing_a_normalized_value_changes_nothing():
    """Feeding the result back in (what with_location_offset does) is idempotent."""
    err = KeyError("k")
    once = normalize_exception(Dummy(), (TypeError, err))
    twice = normalize_exception(Dummy(), once)

    assert once == twice


def test_invalid_value_falls_back_to_class_default():
    """Guarantees that passing an entirely invalid data type triggers a silent fallback to the class default."""
    instance = Dummy()
    assert normalize_exception(instance, "not-an-exception", "exception") is ValueError


def test_invalid_value_falls_back_to_none_when_no_class_default():
    """
    Verifies defensive emergency handling: if an invalid payload is supplied and the class
    completely lacks a fallback attribute declaration, the engine safely returns None.
    """
    class NoDefault:
        pass

    instance = NoDefault()
    assert normalize_exception(instance, 123, "exception") is None


def test_default_attr_name_is_exception():
    """Confirms that the underlying string literal parameter default maps cleanly to the 'exception' key."""
    instance = Dummy()
    assert normalize_exception(instance, None) is ValueError


def test_non_exception_classes_and_raw_objects_safely_bypass_subclass_check():
    """
    Architectural Edge Case: Verifies the TypeError safety guard. Passing custom non-exception
    classes or raw instances must be intercepted early by the type inspector, preventing
    fatal built-in issubclass execution crashes and reverting cleanly to the registered fallback.
    """

    class RegularUserClass:
        pass

    instance = Dummy()

    # 1. Test passing a raw non-exception class type reference
    assert normalize_exception(instance, RegularUserClass, "exception") is ValueError

    # 2. Test passing an active instance of a non-exception class
    assert normalize_exception(instance, RegularUserClass(), "exception") is ValueError


class TupleDefault:
    """Mock schema container whose class-level default is a tuple of classes (a library marker plus a standard type)."""
    exception = (KeyError, ValueError)


def test_a_tuple_class_default_is_flattened_and_keeps_its_order():
    """The default tuple is not an opaque value: its classes take part like any per-call classes."""
    assert normalize_exception(TupleDefault(), None, "exception") == (KeyError, ValueError)


def test_a_tuple_class_default_is_merged_with_the_per_call_value():
    """The call adds to the default (default first), it does not replace it."""
    assert normalize_exception(TupleDefault(), TypeError, "exception") == (KeyError, ValueError, TypeError)


def test_a_caught_instance_makes_the_matching_class_of_a_tuple_default_redundant():
    """An instance carries its class: the same class from the default is dropped, the message travels."""
    err = ValueError("deep")
    assert normalize_exception(TupleDefault(), err, "exception") == (KeyError, err)


def test_a_tuple_class_default_with_redundant_entries_is_reduced():
    """`Exception` next to `ValueError` adds nothing, exactly as for a per-call tuple."""

    class Redundant:
        exception = (Exception, ValueError)

    assert normalize_exception(Redundant(), None, "exception") is ValueError
