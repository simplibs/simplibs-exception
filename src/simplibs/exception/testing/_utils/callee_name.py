import ast


def callee_name(node: ast.expr) -> str | None:
    """Return the last part of the name an expression refers to.

    Args:
        node: The expression, typically `call.func` or a decorator.

    Returns:
        `"ParamError"` for both `ParamError` and `errors.ParamError`, `None` for anything else.
    """
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


_DESIGN_NOTES = """
# callee_name

The static scan compares names only, so an imported name and a dotted access to it
must read the same. A subscript or a call returns `None`: there is no name to compare.
"""
