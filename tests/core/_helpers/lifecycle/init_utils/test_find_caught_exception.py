from simplibs.exception.core._helpers.lifecycle.init_utils.find_caught_exception import (
    find_caught_exception,
)


def test_instance_is_found():
    """A single caught instance is returned as-is."""
    err = ValueError("x")
    assert find_caught_exception(err) is err


def test_bare_classes_and_empty_values_are_not_caught_exceptions():
    """A class carries no message and is not an intercepted failure."""
    for value in (None, ValueError, (), (ValueError, KeyError), "text", 5):
        assert find_caught_exception(value) is None


def test_instance_inside_a_tuple_is_found():
    """The stored form can mix classes with one instance."""
    err = KeyError("k")
    assert find_caught_exception((TypeError, err)) is err
    assert find_caught_exception([TypeError, err]) is err


def test_first_instance_wins():
    """If, against the normalizer's rules, several instances are present, the first one is used."""
    first, second = KeyError("a"), TypeError("b")
    assert find_caught_exception((first, second)) is first
