from .logfmt_value import logfmt_value

__all__ = [
    "logfmt_value",
]


_DESIGN_NOTES = """
# Logfmt Helper Sub-Package

## Purpose
Holds the one routine that turns display text into a valid logfmt value, shared by every printer's
`_log_mode` branch (and available to authors of custom log modes).

## Exported Registry

| Component       | Type     | Description                                                                  |
| :-------------- | :------- | :--------------------------------------------------------------------------- |
| `logfmt_value`  | Function | Writes a value bare when unambiguous, otherwise double-quoted with escaping. |
"""
