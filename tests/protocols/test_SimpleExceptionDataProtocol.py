"""
Tests for SimpleExceptionDataProtocol: the type contract of the state must stay in step with the real dataclass.
"""
import dataclasses
import inspect

from simplibs.exception import ParamError, SimpleExceptionData
from simplibs.exception.protocols import SimpleExceptionDataProtocol


def test_the_protocol_names_exactly_the_fields_of_the_dataclass():
    """A field added to the dataclass and forgotten in the protocol (or the other way round) fails here."""
    # `exception` and `get_location` are read-only properties in the protocol (so that the form stored by the dataclass
    # satisfies them); the other properties are not fields of the dataclass.
    in_protocol = set(inspect.get_annotations(SimpleExceptionDataProtocol)) | {"exception", "get_location"}
    in_dataclass = {field.name for field in dataclasses.fields(SimpleExceptionData)}

    assert in_protocol == in_dataclass


def test_a_bare_state_object_and_a_full_exception_both_satisfy_it():
    """The helpers accept either of them, which is the reason the protocol exists."""
    assert isinstance(SimpleExceptionData(), SimpleExceptionDataProtocol)
    assert isinstance(ParamError("x", get_location=False), SimpleExceptionDataProtocol)


def test_an_unrelated_object_does_not_satisfy_it():
    assert not isinstance(object(), SimpleExceptionDataProtocol)


def test_an_object_missing_one_member_does_not_satisfy_it():
    """Every member counts: the object below has all of them (the properties too) except `to_json`."""
    almost = type("Almost", (), {name: None for name in inspect.get_annotations(SimpleExceptionDataProtocol)})
    for name in ("exception", "get_location", "caller_info", "to_dict", "to_debug_dict"):
        setattr(almost, name, lambda self: None)

    assert not isinstance(almost(), SimpleExceptionDataProtocol)

    almost.to_json = lambda self: ""

    assert isinstance(almost(), SimpleExceptionDataProtocol)
