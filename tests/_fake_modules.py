"""
Test helper: builds a real module object with a chosen `__name__` and a chosen source file name.

Frames report `f_globals["__name__"]` as their module and `co_filename` as their path, so this is enough to
simulate "a simplibs library" (module `simplibs.fakelib.api`) or "user code living in a directory called
`simplibs/`" without touching the real filesystem.
"""
import types


def make_module(name: str, source: str, filename: str) -> types.ModuleType:
    module = types.ModuleType(name)
    exec(compile(source, filename, "exec"), module.__dict__)
    return module
