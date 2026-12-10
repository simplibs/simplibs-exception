import inspect
import os
from typing import Any

_MODULE_MARKER = "module:"
_CHAIN_LIMIT = 32


# noinspection PyBroadException
def collect_frames(
    excluded_patterns: tuple[str, ...] = (),
    depth: int = 1,
) -> tuple[dict[str, Any], ...]:
    """Walks the call stack and returns the chain of relevant frames, nearest first.

    Args:
        excluded_patterns:  Fully compiled tuple of strings describing frames to skip. A plain string is a
                            substring of the file path (any slash style). A string starting with `module:`
                            is a module-name prefix (`module:simplibs` hides `simplibs` and `simplibs.x.y`).
        depth:              The deepest frame the caller intends to pick. The chain always holds at least this
                            many valid frames when the stack has them.

    Returns:
        A tuple of dictionaries with keys: file, path, line, function (index 0 = nearest valid frame).
        When every frame is excluded, a one-item tuple with the nearest frame is returned instead.
        An empty tuple is returned only when the stack cannot be inspected.
    """
    frame = None
    try:
        # 1. Start at the caller of this utility (the utility's own frame is never a candidate)
        frame = inspect.currentframe()
        frame = frame.f_back if frame is not None else None

        # 2. Split the compiled patterns into path fragments and module prefixes
        path_patterns: list[str] = []
        module_prefixes: list[str] = []
        for raw in excluded_patterns or ():
            if not isinstance(raw, str):
                continue
            if raw.startswith(_MODULE_MARKER):
                prefix = raw[len(_MODULE_MARKER):].strip()
                if prefix:
                    module_prefixes.append(prefix)
            else:
                fragment = raw.replace("\\", "/")
                if fragment:
                    path_patterns.append(fragment)

        def describe(current: Any) -> dict[str, Any]:
            code = current.f_code
            return {
                "file": os.path.basename(code.co_filename),
                "path": code.co_filename,
                "line": current.f_lineno,
                "function": code.co_name,
            }

        # 3. Walk outwards, keeping every valid frame up to the requested depth
        limit = max(_CHAIN_LIMIT, depth)
        nearest = None
        valid: list[dict[str, Any]] = []
        while frame is not None and len(valid) < limit:
            if nearest is None:
                nearest = describe(frame)

            normalized_path = frame.f_code.co_filename.replace("\\", "/")
            module_name = frame.f_globals.get("__name__")
            hidden = any(fragment in normalized_path for fragment in path_patterns) or (
                isinstance(module_name, str)
                and any(module_name == m or module_name.startswith(m + ".") for m in module_prefixes)
            )
            if not hidden:
                valid.append(describe(frame))
            frame = frame.f_back

        # 4. Safety net: never come back empty-handed on a live stack
        if valid:
            return tuple(valid)
        return (nearest,) if nearest is not None else ()

    except Exception:
        # Diagnostic utility must never cause a crash; it degrades gracefully to an empty chain.
        return ()
    finally:
        # Frames reference their locals; dropping the reference avoids needless reference cycles.
        del frame


_DESIGN_NOTES = r"""
# collect_frames

## Purpose
A diagnostic utility that walks the active Python call stack and returns the chain of *relevant* frames
(nearest first) as small dictionaries. The exception stores this chain once, at creation time; choosing a
location (and later shifting it with `with_location_offset`) is then a plain index into the chain, with no
second look at a stack that may have changed in the meantime.

## Decoupled Architectural Design
The engine contains no hardcoded knowledge about the simplibs ecosystem. It consumes one pre-compiled source of
truth, `excluded_patterns`, which is built upstream by `process_skip_locations`. Two kinds of patterns exist:

- **Path fragments** (plain strings): matched as substrings of the frame's file path. Windows and POSIX slash
  styles are normalized by a plain `replace("\", "/")`, so the same pattern behaves identically on every OS.
  (`Path.as_posix()` was dropped on purpose: it only converts backslashes on Windows.)
- **Module prefixes** (`module:<name>`): matched against the frame's `__name__`. A prefix matches the module
  itself and its sub-modules (`module:simplibs` matches `simplibs` and `simplibs.exception.core`, not
  `simplibs_extra`).

## Why module names instead of path fragments
The old filter looked for `simplibs/` anywhere in the file path, which also swallowed the user's own code
whenever the project lived inside a directory with that name (a common development layout). The module name
describes *what the code is*, not *where it is stored*, so user code is never hidden by accident, and code run
through `exec`/`<string>`/REPL (which has no ecosystem module name) stays visible.

## Core Pillars of the Crystallized Logic

### 1. Nearest-first chain with a depth guarantee
The walk starts at the caller and moves outwards. It keeps every valid frame up to `max(32, depth)`, so
`get_location` values and later offsets can be resolved from the stored chain.

### 2. The Safety Net
If every frame is excluded (for example the user blacklisted their whole workspace), the engine returns the
*nearest* frame instead of nothing. The nearest frame is where the problem actually happened; the outermost
frame (the program entry point) says almost nothing and was the previous, misleading fallback.

### 3. Zero-Crash Guarantee Directive
As a diagnostic instrument inspecting an ongoing failure, this utility never raises. Any unexpected condition
degrades to an empty chain. It uses `inspect.currentframe()` and `f_back` (lazy, stops at the limit) instead of
building the full `inspect.stack()` list, and never touches the disk.
"""
