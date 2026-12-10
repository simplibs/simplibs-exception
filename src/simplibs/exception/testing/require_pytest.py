from ..exceptions import DependencyError

_MINIMUM_MAJOR = 9
_INSTALL_EXTRA = 'pip install "simplibs-exception[testing]"'
_INSTALL_DIRECT = f'pip install "pytest>={_MINIMUM_MAJOR}.0"'


def require_pytest() -> None:
    """Fail early with an actionable DependencyError when pytest is missing or too old.

    Raises:
        DependencyError: If pytest cannot be imported, or its major version is below 9
            (the built-in `subtests` fixture used by the testing helpers needs pytest 9+).
    """
    # 1. pytest must be importable at all
    try:
        import pytest
    except ImportError as error:
        raise DependencyError(
            label="pytest",
            expected=f"pytest>={_MINIMUM_MAJOR}.0 installed in the active environment",
            problem="The testing helpers require pytest, but it could not be imported.",
            how_to_fix=(
                f"Install the testing extra: {_INSTALL_EXTRA}",
                f"Or install pytest directly: {_INSTALL_DIRECT}",
            ),
            exception=error,
        )

    # 2. pytest must be new enough to provide the built-in `subtests` fixture
    version = str(getattr(pytest, "__version__", ""))
    try:
        major = int(version.split(".")[0])
    except ValueError:
        return  # Unparsable (custom/dev) version string — never block on a guess

    if major < _MINIMUM_MAJOR:
        raise DependencyError(
            label="pytest",
            value=version,
            expected=f"pytest>={_MINIMUM_MAJOR}.0",
            problem=f"The installed pytest is too old: the `subtests` fixture is built in since pytest {_MINIMUM_MAJOR}.0.",
            how_to_fix=(
                f"Upgrade pytest: {_INSTALL_DIRECT}",
                f"Or install the testing extra: {_INSTALL_EXTRA}",
            ),
        )


_DESIGN_NOTES = """
# require_pytest

## Purpose
The `testing` sub-package is the shared test toolkit of the simplibs ecosystem. It imports `pytest` at
module level and relies on the `subtests` fixture that is built into pytest 9+. `require_pytest()` runs
once, as the very first statement of `testing/__init__.py`, and turns two otherwise confusing failures
into one clear, actionable `DependencyError`:

1. pytest is not installed (a bare `ModuleNotFoundError` deep inside a helper module);
2. pytest is installed but older than 9 (a later, cryptic "fixture 'subtests' not found").

## Design decisions
- **Where it lives:** `testing/` only. The runtime package (`simplibs.exception`) never imports pytest, so
  library users who do not test never need it. pytest is therefore an optional extra (`testing`), not a
  runtime dependency.
- **Which exception:** `DependencyError` from the shared tree — the library uses its own categorized
  exceptions. For the "missing" case the caught `ImportError` is passed as `exception=`, so the raised error
  can also be caught as `ImportError`.
- **Never block on a guess:** if the version string cannot be parsed (custom or development builds), the
  check passes instead of raising a false alarm.
- **Other libraries:** a library that ships its own `testing` helpers on top of this toolkit should declare
  `simplibs-exception[testing]` in its own `testing` extra, so the requirement is stated exactly once.
"""
