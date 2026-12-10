"""
A tiny helper module living in its own file, used only so tests can verify
that `excluded_patterns` correctly skips frames based on *file path*
(this module's filename), not function name.
"""

from simplibs.exception.core._helpers.tracing.collect_frames import collect_frames


def call_collect_frames(excluded_patterns=(), depth=1):
    return collect_frames(excluded_patterns=excluded_patterns, depth=depth)
