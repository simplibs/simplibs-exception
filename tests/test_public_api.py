import importlib
from pathlib import Path

import pytest

PACKAGE_NAME = "exception"  # the part after `simplibs.`, filled in by the generator

package = importlib.import_module(f"simplibs.{PACKAGE_NAME}")

# The public names, written out by hand and grouped by what they are. Adding or removing one is a decision.
EXPECTED: set[str] = {
    # The exception and its state
    "SimpleException", "SimpleExceptionData", "SimpleExceptionSettings",
    # The output modes (ready-made instances) and their base class
    "LOG", "ONELINE", "PRETTY", "SIMPLE", "ModeBase",
    # The type contracts
    "ModeBaseProtocol", "SimpleExceptionDataProtocol", "SimpleExceptionProtocol",
    # The categorized exceptions shared by every simplibs library
    "SimpleError", "ValidationError", "ParamError", "StateError",
    "InitializationError", "ConfigurationError", "ResourceError", "NotFoundError", "AlreadyExistsError",
    "AccessError", "OperationError", "ConversionError", "DependencyError",
    # The builder of the parameter-validation exception
    "build_validation_error",
    # Tools that move the reported location
    "bool_or_exception", "raise_location_offset", "raise_with_location_offset",
}

# The sub-packages of the root: besides the public names the package shows only these. `testing` is not in the root's `__all__`
# on purpose (it needs pytest and is imported as `simplibs.exception.testing`).
SUBPACKAGES: set[str] = {"core", "exceptions", "modes", "protocols", "testing", "tools"}

# The names that must be of the right kind. The four modes are instances, not classes, so they are not in CLASSES.
CALLABLES: tuple[str, ...] = (
    "bool_or_exception", "raise_location_offset", "raise_with_location_offset", "build_validation_error",
)
CLASSES: tuple[str, ...] = (
    "SimpleException", "SimpleExceptionData", "SimpleExceptionSettings", "ModeBase",
    "ModeBaseProtocol", "SimpleExceptionDataProtocol", "SimpleExceptionProtocol",
    "SimpleError", "ValidationError", "ParamError", "StateError",
    "InitializationError", "ConfigurationError", "ResourceError", "NotFoundError", "AlreadyExistsError",
    "AccessError", "OperationError", "ConversionError", "DependencyError",
)

# The sub-packages that have an `__all__` of their own, written out by hand. `core` has none: its three classes are imported from
# their files, so that `core.SimpleException` stays the module and does not become the class.
DOMAINS: dict[str, set[str]] = {
    "exceptions": {
        "SimpleError", "ValidationError", "ParamError", "StateError",
        "InitializationError", "ConfigurationError", "ResourceError", "NotFoundError", "AlreadyExistsError",
        "AccessError", "OperationError", "ConversionError", "DependencyError",
    },
    "modes": {"LOG", "ONELINE", "PRETTY", "SIMPLE", "ModeBase"},
    "protocols": {"ModeBaseProtocol", "SimpleExceptionDataProtocol", "SimpleExceptionProtocol"},
    "testing": {
        "assert_exception_class", "assert_exception_function", "assert_exception_origin", "exceptions_bulk_test", "FuncCase", "Kwargs", "maybe_subtest",
        "assert_exception_fields", "assert_class_constructor", "assert_class_defaults", "assert_class_inheritance",
        "assert_class_interface", "assert_function_callable", "assert_function_raises", "assert_function_valid_input",
    },
    "tools": {"bool_or_exception", "raise_location_offset", "raise_with_location_offset"},
}

# The names of the root that are the very objects of a sub-package: the name and the sub-package it comes from. The classes of
# `core` and `build_validation_error` (a builder inside `exceptions`) are not listed: the first are not re-exported by `core`,
# the second is not in the `__all__` of `exceptions`.
ORIGINS: dict[str, str] = {
    **{name: "exceptions" for name in DOMAINS["exceptions"]},
    **{name: "modes" for name in DOMAINS["modes"]},
    **{name: "protocols" for name in DOMAINS["protocols"]},
    **{name: "tools" for name in DOMAINS["tools"]},
}


def test_the_public_names_are_exactly_the_agreed_ones() -> None:
    assert set(package.__all__) == EXPECTED


def test_no_name_is_listed_twice() -> None:
    assert len(package.__all__) == len(set(package.__all__))


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_every_public_name_exists(name: str) -> None:
    assert hasattr(package, name)


def test_a_star_import_brings_exactly_the_public_names() -> None:
    namespace: dict = {}
    exec(f"from simplibs.{PACKAGE_NAME} import *", namespace)
    namespace.pop("__builtins__")
    assert set(namespace) == EXPECTED


def test_nothing_else_is_public() -> None:
    # Besides the public names, the package shows only its own sub-packages.
    public = {name for name in dir(package) if not name.startswith("_")}
    assert public - set(package.__all__) <= SUBPACKAGES


@pytest.mark.parametrize("name", CALLABLES)
def test_the_functions_are_callable(name: str) -> None:
    assert callable(getattr(package, name))


@pytest.mark.parametrize("name", CLASSES)
def test_the_classes_are_classes(name: str) -> None:
    assert isinstance(getattr(package, name), type)


@pytest.mark.parametrize("domain", sorted(DOMAINS))
def test_a_sub_package_lists_exactly_its_agreed_names(domain: str) -> None:
    module = importlib.import_module(f"simplibs.{PACKAGE_NAME}.{domain}")
    assert set(module.__all__) == DOMAINS[domain]
    assert len(module.__all__) == len(set(module.__all__))
    assert all(hasattr(module, name) for name in module.__all__)


@pytest.mark.parametrize(("name", "origin"), sorted(ORIGINS.items()))
def test_a_root_name_is_the_very_object_of_its_sub_package(name: str, origin: str) -> None:
    module = importlib.import_module(f"simplibs.{PACKAGE_NAME}.{origin}")
    assert getattr(package, name) is getattr(module, name), name


def test_the_package_is_marked_as_typed() -> None:
    assert (Path(package.__file__).parent / "py.typed").is_file()


def test_the_four_modes_are_ready_made_instances_of_the_mode_base() -> None:
    assert all(isinstance(getattr(package, name), package.ModeBase) for name in ("LOG", "ONELINE", "PRETTY", "SIMPLE"))


def test_the_testing_toolkit_is_not_part_of_the_root() -> None:
    # It needs pytest, so it is only imported on purpose, as `simplibs.exception.testing`.
    assert "testing" not in package.__all__
    assert "assert_exception_class" not in package.__all__
