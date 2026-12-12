"""
Test helper: a function that a worker process can import by name (a function defined in a test is not importable there).
"""
import threading

from simplibs.exception import ParamError


def raise_with_lock():
    """Raises the library's error carrying a value that cannot be pickled."""
    raise ParamError("worker failed", value=threading.Lock())
