"""
Test helper: module-level marker exception classes.

Pickle finds classes by their qualified name, so the markers used by the pickling tests must live in an importable
module (a class defined inside a test function cannot be pickled by reference, which is exactly what the
fallback tests rely on).
"""


class PickleMarker(Exception):
    """Stands for a per-library marker class."""


class OtherMarker(Exception):
    """A second importable marker class."""
