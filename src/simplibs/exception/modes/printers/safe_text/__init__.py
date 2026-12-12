from .safe_text import safe_text

__all__ = [
    "safe_text",
]


_DESIGN_NOTES = """
# Safe Text Helper Sub-Package

## Purpose
Holds the one routine that turns an arbitrary object into display text without ever raising, shared by the printers
that show user data (`print_value_with_type`, `print_intercepted_exception`) and by the debug serializer.

## Exported Registry

| Component   | Type     | Description                                                                         |
| :---------- | :------- | :---------------------------------------------------------------------------------- |
| `safe_text` | Function | `str()` or `repr()` of an object; a failing conversion becomes a short marker text. |
"""
