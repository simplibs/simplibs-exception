"""
Guard test: the library's own code must never rely on plain `assert` statements.

Python strips `assert` when running with `-O`, which would turn every testing helper into a silent no-op.
Helpers must raise AssertionError explicitly instead.
"""
import ast
from pathlib import Path

import simplibs.exception as package


def test_library_code_contains_no_plain_assert_statements():
    """Scans every module of the installed package for `assert` statements."""
    root = Path(package.__file__).parent
    offenders = []

    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        offenders.extend(
            f"{path.relative_to(root).as_posix()}:{node.lineno}"
            for node in ast.walk(tree)
            if isinstance(node, ast.Assert)
        )

    assert not offenders, f"Plain assert statements found (stripped under -O): {offenders}"
