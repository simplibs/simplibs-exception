import importlib
from pathlib import Path
from typing import NoReturn

# Outers
from ...exceptions import ParamError


def find_package_dir(package: str) -> Path:
    """Import a package and return the folder of its sources.

    Args:
        package: The full dotted name, e.g. `"simplibs.rules"`.

    Returns:
        The folder that holds the `__init__.py` of the package.

    Raises:
        ParamError: If the name is not an importable package with an `__init__.py`.
        ModuleNotFoundError: If the package exists but imports a module that does not.
    """
    # 1. The name must be a non-empty string
    if not isinstance(package, str) or not package:
        _raise_not_a_package(package)

    # 2. Import it; a missing dependency of an existing package is not our business
    try:
        module = importlib.import_module(package)
    except ModuleNotFoundError as error:
        if error.name != package and not package.startswith(f"{error.name}."):
            raise
        _raise_not_a_package(package)

    # 3. Only a regular package has one folder to scan
    file = getattr(module, "__file__", None)
    if file is None or Path(file).name != "__init__.py":
        _raise_not_a_package(package)

    return Path(file).parent


def _raise_not_a_package(package: object) -> NoReturn:
    raise ParamError(
        label="package",
        value=package,
        expected="the full name of an importable package with an __init__.py",
        problem="There is no package of this name whose sources could be scanned.",
        how_to_fix='Pass the full dotted name, e.g. "simplibs.rules".',
    )


_DESIGN_NOTES = """
# find_package_dir

The package is found by importing it, so an installed library and a `src/` layout
work alike. A `ModuleNotFoundError` raised by the package's own imports is passed
through untouched: reporting it as "no such package" would hide the real cause.
"""
