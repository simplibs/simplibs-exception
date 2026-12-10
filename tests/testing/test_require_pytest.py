"""
Tests for require_pytest — the early, actionable guard for the optional pytest dependency.
"""
import sys
import pytest

from simplibs.exception import DependencyError
from simplibs.exception.testing.require_pytest import require_pytest


def test_passes_silently_with_a_supported_pytest():
    """The pytest running this very test is supported, so the guard must not raise."""
    require_pytest()


def test_missing_pytest_raises_actionable_dependency_error(monkeypatch):
    """A missing pytest becomes a DependencyError (also catchable as ImportError) with install instructions."""
    monkeypatch.setitem(sys.modules, "pytest", None)

    with pytest.raises(DependencyError) as info:
        require_pytest()

    assert isinstance(info.value, ImportError)
    assert "pip install" in str(info.value)
    assert "simplibs-exception[testing]" in str(info.value)


def test_too_old_pytest_raises_dependency_error_naming_the_version(monkeypatch):
    """pytest below 9 lacks the built-in subtests fixture, so the guard rejects it and names the found version."""
    monkeypatch.setattr(pytest, "__version__", "8.4.1")

    with pytest.raises(DependencyError) as info:
        require_pytest()

    assert "8.4.1" in str(info.value)
    assert "pytest>=9.0" in str(info.value)


def test_unparsable_version_string_never_blocks(monkeypatch):
    """A custom or development version string must not trigger a false alarm."""
    monkeypatch.setattr(pytest, "__version__", "not-a-version")

    require_pytest()


def test_pre_release_of_a_supported_major_is_accepted(monkeypatch):
    """Pre-release builds of pytest 9 or newer are fine."""
    monkeypatch.setattr(pytest, "__version__", "9.1.0.dev3")

    require_pytest()
