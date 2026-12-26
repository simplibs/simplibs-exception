import ast
import re

# Inners
from .callee_name import callee_name
from .is_card import is_card

_UPPER_SNAKE = re.compile(r"[A-Z][A-Z0-9_]*")


def check_cards(path: str, tree: ast.Module, marker: str, prefix: str | None) -> tuple[int, list[str]]:
    """Check the error cards of one file.

    Args:
        path: The path of the file, used in the messages.
        tree: The parsed file.
        marker: The name of the marker class.
        prefix: The required start of every `error_name`; `None` or `""` does not check it.

    Returns:
        The number of cards found and the problems among them.
    """
    cards = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and is_card(node)]
    problems: list[str] = []

    for card in cards:
        where = f"{path}:{card.lineno}"
        keywords = {keyword.arg: keyword.value for keyword in card.keywords}

        # 1. Fields hidden in `**kwargs` cannot be read from the source
        if None in keywords:
            problems.append(f"{where} the card is built dynamically (**kwargs), it cannot be checked")
            continue

        # 2. The origin
        problems.extend(f"{where} {problem}" for problem in _exception_problems(keywords.get("exception"), marker))

        # 3. The name
        problems.extend(f"{where} {problem}" for problem in _name_problems(keywords.get("error_name"), prefix))

    # 4. The marker must come from somewhere
    if cards and not _imports(tree, marker):
        problems.append(f"{path} raises cards but does not import {marker}")

    return len(cards), problems


def _exception_problems(node: ast.expr | None, marker: str) -> list[str]:
    if node is None:
        return [f"has no exception= (expected ({marker}, <builtin>))"]
    first = node.elts[0] if isinstance(node, ast.Tuple) and node.elts else node
    if callee_name(first) != marker:
        return [f"exception= must be {marker} or a tuple starting with it, found {ast.unparse(node)}"]
    return []


def _name_problems(node: ast.expr | None, prefix: str | None) -> list[str]:
    # A card without `error_name=` keeps the name of its class, which is fine unless a prefix is required
    if node is None:
        return [f"has no error_name (it must start with {prefix!r})"] if prefix else []
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return ["error_name is not a string literal, it cannot be checked"]

    name = node.value
    problems = []
    if not _UPPER_SNAKE.fullmatch(name):
        problems.append(f"error_name is not UPPER_SNAKE: {name!r}")
    if not name.endswith("_ERROR"):
        problems.append(f"error_name must end with '_ERROR': {name!r}")
    if prefix and not name.startswith(prefix):
        problems.append(f"error_name must start with {prefix!r}: {name!r}")
    return problems


def _imports(tree: ast.Module, marker: str) -> bool:
    return any(
        isinstance(node, ast.ImportFrom) and any(alias.name == marker for alias in node.names)
        for node in ast.walk(tree)
    )


_DESIGN_NOTES = """
# check_cards

* The marker goes first in the tuple, so one look tells the origin. A bare
  `exception=<Marker>` (no builtin next to it) is accepted: the origin is there.
* `error_name` is free in its wording. Only its form is checked (a literal,
  `UPPER_SNAKE`, ending `_ERROR`); a prefix is checked only when asked for.
* What cannot be read from the source is reported, never skipped silently.
"""
