"""
Tests for SimpleExceptionProtocol: the type contract of the whole exception must stay in step with the real class.
"""
import inspect

from simplibs.exception import ParamError, SimpleException, SimpleExceptionData
from simplibs.exception.protocols import SimpleExceptionDataProtocol, SimpleExceptionProtocol


def test_the_constructor_parameters_equal_the_real_ones_in_name_and_order():
    """Keyword calls are checked against the protocol, so it must not promise a different signature."""
    in_protocol = list(inspect.signature(SimpleExceptionProtocol.__init__).parameters)
    in_class = list(inspect.signature(SimpleException.__init__).parameters)

    assert in_protocol == in_class


def test_it_adds_only_the_rendered_message_to_the_data_protocol_fields():
    """Everything else it declares is behavior (constructor, str, repr, with_location_offset)."""
    assert set(inspect.get_annotations(SimpleExceptionProtocol)) == {"rendered_message"}


def test_a_full_exception_satisfies_it_and_a_bare_state_object_does_not():
    """The state object has neither a rendered message nor a way to move its location."""
    assert isinstance(ParamError("x", get_location=False), SimpleExceptionProtocol)
    assert not isinstance(SimpleExceptionData(), SimpleExceptionProtocol)


def test_it_is_a_refinement_of_the_data_protocol():
    """Whatever satisfies the exception protocol satisfies the data protocol too."""
    exc = SimpleException("x", get_location=False)

    # `issubclass` is refused for protocols with data members, so the relationship is read from the MRO.
    assert SimpleExceptionDataProtocol in SimpleExceptionProtocol.__mro__
    assert isinstance(exc, SimpleExceptionDataProtocol)
