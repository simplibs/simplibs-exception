import pytest

from simplibs.exception import (
    AccessError,
    AlreadyExistsError,
    ConfigurationError,
    ConversionError,
    DependencyError,
    InitializationError,
    NotFoundError,
    OperationError,
    ParamError,
    ResourceError,
    SimpleError,
    StateError,
    ValidationError,
)

EXPECTED_ERROR_NAMES = {
    ValidationError: "VALIDATION_ERROR",
    ParamError: "PARAM_ERROR",
    StateError: "STATE_ERROR",
    InitializationError: "INITIALIZATION_ERROR",
    ConfigurationError: "CONFIGURATION_ERROR",
    ResourceError: "RESOURCE_ERROR",
    NotFoundError: "NOT_FOUND_ERROR",
    AlreadyExistsError: "ALREADY_EXISTS_ERROR",
    AccessError: "ACCESS_ERROR",
    OperationError: "OPERATION_ERROR",
    ConversionError: "CONVERSION_ERROR",
    DependencyError: "DEPENDENCY_ERROR",
}


@pytest.mark.parametrize("exc_class, expected_name", list(EXPECTED_ERROR_NAMES.items()))
def test_every_shared_exception_has_its_own_default_error_name(exc_class, expected_name):
    """Each categorized exception ships a meaningful default error_name (UPPER_SNAKE_CASE) of its own."""
    assert exc_class.__dict__["error_name"] == expected_name
    assert exc_class(get_location=False).error_name == expected_name


def test_default_error_names_are_unique():
    """No two categorized exceptions share the same header name."""
    names = list(EXPECTED_ERROR_NAMES.values())
    assert len(names) == len(set(names))


def test_every_default_error_name_is_upper_snake_case():
    """The ecosystem convention: letters and underscores only, upper case, no spaces."""
    for name in EXPECTED_ERROR_NAMES.values():
        assert name == name.upper()
        assert " " not in name
        assert name.endswith("_ERROR")


def test_simple_error_root_keeps_the_generic_name():
    """The abstract root intentionally keeps the generic SimpleException default."""
    assert SimpleError(get_location=False).error_name == "ERROR"


def test_instance_error_name_still_overrides_the_class_default():
    """A per-call error_name always wins over the class-level default."""
    assert ParamError(error_name="CUSTOM_NAME", get_location=False).error_name == "CUSTOM_NAME"
