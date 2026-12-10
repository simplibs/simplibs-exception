from .collect_frames import collect_frames
from .with_location_offset import with_location_offset


_DESIGN_NOTES = """
# Telemetry Stack Tracing Sub-Package

## Purpose
Low-level computational subsystem interacting with the interpreter's frame vectors to discover, filter, 
and return caller-site filepath locations and line indicators while skipping active blacklists.

## Internal Components Registry

| Component               | Type     | Description                                                                         |
| :---------------------- | :------- | :---------------------------------------------------------------------------------- |
| `collect_frames`        | Function | Collects the chain of relevant stack frames (nearest first), applying skip rules.   |
| `with_location_offset`  | Function | Shifts the chosen location further along the stored frame chain (spawns a clone).   |
"""