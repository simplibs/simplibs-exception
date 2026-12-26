import ast


def check_marker(sources: dict[str, ast.Module], marker: str, folder: str) -> list[str]:
    """Check the file that defines the marker class of a library.

    Args:
        sources: The parsed files of the package, keyed by relative path.
        marker: The name of the marker class.
        folder: The folder of the package that holds the marker file.

    Returns:
        The problems found, empty when the marker is in order.
    """
    path = f"{folder}/{marker}.py"

    # 1. The file and the class in it
    if path not in sources:
        return [f"missing {path}"]
    definition = next(
        (node for node in sources[path].body if isinstance(node, ast.ClassDef) and node.name == marker), None
    )
    if definition is None:
        return [f"{path} does not define the class {marker}"]

    # 2. A label only: nothing but `Exception` above it and nothing inside it
    where = f"{path}:{definition.lineno}"
    problems = []
    if [ast.unparse(base) for base in definition.bases] != ["Exception"]:
        problems.append(f"{where} {marker} must inherit only from Exception")
    if not all(_is_empty_statement(node) for node in definition.body):
        problems.append(f"{where} {marker} must be empty (only a docstring is allowed)")
    return problems


def _is_empty_statement(node: ast.stmt) -> bool:
    return isinstance(node, ast.Pass) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))


_DESIGN_NOTES = """
# check_marker

The marker is a label that is mixed into error cards. Inheriting from a card or
defining methods would pull behaviour into every composed class, so both are
reported. A docstring, `pass` and `...` count as empty.
"""
