from .init_subclass import check_children_attributes
from .init_utils import (
    assemble_message,
    normalize_bool,
    normalize_exception,
    normalize_string,
    normalize_strings,
    process_get_location,
    process_skip_locations,
)
from .new_method import add_exception_type
from .pickling import rebuild_exception, reduce_exception, restore_exception_state


_DESIGN_NOTES = """
# Master Exception Lifecycle Orchestration Sub-Package

## Purpose
Consolidates the complete sequence of allocation, construction, normalization, and verification steps 
governing how an exception instance is brought to life and securely configured.

## Internal Sub-Module Aggregation

| Category              | Components                                    | Description                                                                  |
| :-------------------- | :-------------------------------------------- | :--------------------------------------------------------------------------- |
| **New Method**        | `add_exception_type`                          | Dynamic exception type creation and class caching.                           |
| **Init Utils**        | `assemble_message`, `normalize_*`, `process_*` | Input normalization, validation, and caller resolution utilities.            |
| **Init Subclass**     | `check_children_attributes`                   | Inheritance validation and subclass consistency checks.                      |
| **Pickling**          | `reduce_exception`, `rebuild_exception`, `restore_exception_state` | Pickle/copy support, including dynamically injected types.     |
"""