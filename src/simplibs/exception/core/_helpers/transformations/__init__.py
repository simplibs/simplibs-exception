from .with_exception import with_exception


__all__ = [
    "with_exception",
]


_DESIGN_NOTES = """
# Transformations Sub-Package

## Purpose
Operations that take an exception which already exists and return a changed copy of it. The original is never
touched.

## Exported Registry

| Component        | Type     | Description                                                                     |
| :--------------- | :------- | :------------------------------------------------------------------------------ |
| `with_exception` | Function | Copy of an error that can also be caught as further exception types (markers).   |

`with_location_offset` is a transformation as well; it stays in `tracing/`, next to the frame chain it works with.
"""
