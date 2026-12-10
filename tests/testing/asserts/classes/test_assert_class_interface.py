"""
Tests for assert_class_interface — API contract verification for exception serialization and dunder methods.
"""
import pytest
from typing import Any
from simplibs.exception.testing.asserts.classes.assert_class_interface import assert_class_interface


# -----------------------------------------------------------------------------
# Test Target Dummies & Mocks
# -----------------------------------------------------------------------------

class CompliantInterfaceMock:
    """A mock exception matching the full public serialization API contract."""
    def __str__(self) -> str:
        return "Pretty Message"

    def __repr__(self) -> str:
        return "CompliantInterfaceMock()"

    def to_dict(self) -> dict[str, Any]:
        return {"error_name": "MOCK"}

    def to_debug_dict(self) -> dict[str, Any]:
        return {"error_name": "MOCK", "debug": True}

    def to_json(self) -> str:
        return '{"error_name": "MOCK"}'


class MissingMethodInterfaceMock(CompliantInterfaceMock):
    """Broken API: Deliberately omits the required 'to_json' method."""
    def __init__(self) -> None:
        # noinspection PyAttributeOutsideInit
        delattr(MissingMethodInterfaceMock, "to_json")


class BrokenTypeInterfaceMock(CompliantInterfaceMock):
    """Broken API: Method exists but violates type contract by returning an integer."""
    def to_dict(self) -> Any:
        return 12345  # Malfunction: Should return a dictionary


class BrokenDebugDictInterfaceMock(CompliantInterfaceMock):
    """Broken API: `to_debug_dict` returns a list instead of a dictionary."""
    def to_debug_dict(self) -> Any:
        return ["not", "a", "dict"]


class BrokenJsonInterfaceMock(CompliantInterfaceMock):
    """Broken API: `to_json` returns bytes instead of a str."""
    def to_json(self) -> Any:
        return b'{"error_name": "MOCK"}'


class RaisingStrInterfaceMock(CompliantInterfaceMock):
    """Broken API: `str()` blows up."""
    def __str__(self) -> str:
        raise RuntimeError("str() failed")


class SubtestNoOpSpy:
    """Zero-overhead dummy tracking stub satisfying subtests contract parameters."""
    def test(self, name: str):
        return self
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


# -----------------------------------------------------------------------------
# Unit Tests
# -----------------------------------------------------------------------------

def test_interface_passes_for_fully_compliant_api_specification():
    """Verify that an object implementing all string and serialization methods passes cleanly."""
    spy = SubtestNoOpSpy()

    # Trigger public API validation check
    instance = assert_class_interface(spy, CompliantInterfaceMock, verbose=False)

    # Fluid API check: must return the instantiated and validated object
    assert isinstance(instance, CompliantInterfaceMock)


def test_interface_fails_if_required_method_is_missing():
    """Verify that omitting a mandatory API method like 'to_json' causes a failure."""
    spy = SubtestNoOpSpy()

    # Must raise AttributeError when step 5 attempts to invoke the missing to_json routine
    with pytest.raises(AttributeError):
        assert_class_interface(spy, MissingMethodInterfaceMock, verbose=False)


def test_interface_fails_if_method_returns_invalid_type():
    """Verify that a serialization method returning an unexpected primitive type trips the audit."""
    spy = SubtestNoOpSpy()

    # Must raise AssertionError when step 3 discovers that to_dict did not return a dict instance
    with pytest.raises(AssertionError):
        assert_class_interface(spy, BrokenTypeInterfaceMock, verbose=False)



def test_interface_fails_if_to_debug_dict_does_not_return_a_dict():
    with pytest.raises(AssertionError, match="to_debug_dict"):
        assert_class_interface(SubtestNoOpSpy(), BrokenDebugDictInterfaceMock, verbose=False)


def test_interface_fails_if_to_json_does_not_return_a_str():
    with pytest.raises(AssertionError, match="to_json"):
        assert_class_interface(SubtestNoOpSpy(), BrokenJsonInterfaceMock, verbose=False)


def test_interface_surfaces_a_str_that_raises():
    """The `str()` step proves that the call works: an error inside it is not swallowed."""
    with pytest.raises(RuntimeError, match="str\\(\\) failed"):
        assert_class_interface(SubtestNoOpSpy(), RaisingStrInterfaceMock, verbose=False)
