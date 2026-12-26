import ast
from pathlib import Path

_SKIPPED_FOLDERS = {"__pycache__", "_old"}


def collect_sources(package_dir: Path) -> dict[str, ast.Module]:
    """Parse every source file of a package.

    Args:
        package_dir: The folder of the package.

    Returns:
        The parsed tree of each file, keyed by its path relative to the folder (POSIX form), sorted.
    """
    sources: dict[str, ast.Module] = {}
    for path in sorted(package_dir.rglob("*.py")):
        relative = path.relative_to(package_dir)
        if _SKIPPED_FOLDERS.isdisjoint(relative.parts):
            sources[relative.as_posix()] = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    return sources


_DESIGN_NOTES = """
# collect_sources

The scan is static: the files are parsed, never executed. `utf-8-sig` accepts a
file saved with a byte order mark (common on Windows). `_old` backup folders and
caches are not part of the library.
"""
