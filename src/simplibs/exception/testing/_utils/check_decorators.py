import ast
from collections.abc import Sequence

# Inners
from .callee_name import callee_name


def check_decorators(path: str, tree: ast.Module, marker: str, decorators: Sequence[str]) -> tuple[int, list[str]]:
    """Check that the validating decorators of one file pass the marker on.

    Args:
        path: The path of the file, used in the messages.
        tree: The parsed file.
        marker: The name of the marker class.
        decorators: The names of the decorators that take `exception=`.

    Returns:
        The number of uses found and the problems among them.
    """
    # 1. A file that defines a decorator calls it internally, with whatever its caller passed
    own = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    names = set(decorators) - own

    # 2. Bare decorators (`@validate_call`) are not calls, so they are collected apart
    uses: list[ast.expr] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            uses.extend(
                item for item in node.decorator_list
                if not isinstance(item, ast.Call) and callee_name(item) in names
            )
        # 3. `@validate_call(...)` and `validate_call(func)`
        elif isinstance(node, ast.Call) and callee_name(node.func) in names:
            uses.append(node)

    problems = []
    for use in uses:
        keywords = {keyword.arg: keyword.value for keyword in use.keywords} if isinstance(use, ast.Call) else {}
        name = callee_name(use.func if isinstance(use, ast.Call) else use)
        where = f"{path}:{use.lineno} {name}"

        if None in keywords:
            problems.append(f"{where} is given **kwargs, it cannot be checked")
        elif "exception" not in keywords:
            problems.append(f"{where} has no exception={marker}")
        elif not _contains(keywords["exception"], marker):
            problems.append(f"{where} exception= does not contain {marker}: {ast.unparse(keywords['exception'])}")

    return len(uses), problems


def _contains(node: ast.expr, marker: str) -> bool:
    items = node.elts if isinstance(node, ast.Tuple) else [node]
    return any(callee_name(item) == marker for item in items)


_DESIGN_NOTES = """
# check_decorators

A decorator such as `validate_call` raises errors on behalf of the library that
uses it. They carry the library's marker only when `exception=` says so, which is
easy to forget and invisible until a caller's `except` misses.

Only real code is read: an example in a docstring is just text. Inside the file
that defines a decorator its name is skipped, because it calls itself there with
the value it received.
"""
