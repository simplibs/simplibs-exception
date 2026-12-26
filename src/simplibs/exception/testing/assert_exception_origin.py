"""
Static check that every error of a library carries the library's marker class.
"""
from collections.abc import Sequence

# Inners
from ._utils import check_cards, check_decorators, check_marker, collect_sources, find_package_dir
from ._validations import validate_name_sequence


def assert_exception_origin(
    package: str,
    *,
    marker: str | None = None,
    prefix: str | None = None,
    exceptions_folder: str = "exceptions",
    decorators: Sequence[str] = ("validate_call", "validate_dataclass"),
    exclude: Sequence[str] = (),
) -> None:
    """Assert that every error card of a package names the package as its origin.

    The sources are read, not executed. All problems are reported at once.

    Args:
        package: The full name of the package, e.g. `"simplibs.rules"`.
        marker: The name of the marker class. By default `"Simplibs"` + the CamelCase form of
            the last part of `package` + `"Error"` (`SimplibsRulesError`).
        prefix: A required start of every `error_name`, e.g. `"RULES_"`. Not checked by default.
        exceptions_folder: The folder of the package that holds `<marker>.py`.
        decorators: Names of decorators whose every use must pass `exception=` with the marker.
            `()` turns the check off.
        exclude: Files left out of all checks, relative to the package (`"testing/sample.py"`).

    Raises:
        AssertionError: If anything is wrong, or if there is nothing to check.
        ParamError: If `package`, `decorators` or `exclude` is not usable.

    Example:
        def test_every_card_names_the_library_as_its_origin():
            assert_exception_origin("simplibs.rules")
    """
    # 1. Arguments and sources
    validate_name_sequence(decorators, "decorators")
    validate_name_sequence(exclude, "exclude")
    sources = collect_sources(find_package_dir(package))

    last_part = package.rsplit(".", 1)[-1]
    marker = marker or "Simplibs" + "".join(part.capitalize() for part in last_part.split("_")) + "Error"

    # 2. The marker itself
    problems = check_marker(sources, marker, exceptions_folder)

    # 3. An exclusion that matches nothing is a leftover of a renamed file
    problems.extend(f"exclude: there is no file {path!r}" for path in exclude if path not in sources)

    # 4. Every file
    found = 0
    for path, tree in sources.items():
        if path in exclude:
            continue
        for count, file_problems in (
            check_cards(path, tree, marker, prefix),
            check_decorators(path, tree, marker, decorators),
        ):
            found += count
            problems.extend(file_problems)

    # 5. A scan that found nothing proves nothing
    if not found:
        problems.append("nothing to check: no error card and no decorator was found")

    if problems:
        raise AssertionError(
            f"{package}: {len(problems)} problem(s) with the origin of errors:\n  " + "\n  ".join(problems)
        )


_DESIGN_NOTES = """
# assert_exception_origin

## Purpose
A library built on `simplibs-exception` promises that `except <Marker>` catches
everything it raises. The promise holds only if every card, and every validating
decorator, was written with the marker. One forgotten place breaks it silently.
This check replaces a test that each library would otherwise copy.

## Static, not run time
Reading the sources reaches every card, including those on rare paths that a test
would have to provoke one by one. The price is that only what is written literally
can be read; everything else is reported as not checkable.

## Scope
It suits a library with a marker class of its own. A library that raises no
errors of its own does not use it. Whether the marker is exported from the root
is a matter of its public API test.
"""
