from simplibs.exception.core._helpers.tracing.collect_frames import collect_frames
from _helper_wrapper import call_collect_frames
from _fake_modules import make_module


def _functions(frames):
    return [frame["function"] for frame in frames]


# -----------------------------------------------------------------------------
# Basic shape
# -----------------------------------------------------------------------------

def test_nearest_frame_comes_first():
    """With defaults the chain starts at the function that called the collector."""

    def entry_point():
        return collect_frames()

    frames = entry_point()

    assert frames[0]["function"] == "entry_point"
    assert frames[0]["line"] > 0
    assert frames[0]["file"].endswith(".py")


def test_each_frame_has_the_expected_keys():
    """Every frame is a dictionary with exactly: file, path, line, function."""

    def entry_point():
        return collect_frames()

    assert all(set(frame) == {"file", "path", "line", "function"} for frame in entry_point())


def test_chain_is_ordered_from_the_nearest_to_the_outermost_frame():
    """The chain follows the call order backwards: raise site, its caller, the caller's caller..."""

    def inner():
        return collect_frames()

    def middle():
        return inner()

    def outer():
        return middle()

    assert _functions(outer())[:3] == ["inner", "middle", "outer"]


def test_a_live_stack_never_gives_an_empty_chain():
    """Documents the baseline: on a running interpreter the collector always finds something."""
    assert len(collect_frames()) >= 1


# -----------------------------------------------------------------------------
# Path-fragment patterns
# -----------------------------------------------------------------------------

def test_path_fragment_skips_frames_of_the_matching_file():
    """A plain pattern is a substring of the file path, so a whole helper file can be skipped."""

    def entry_point():
        return call_collect_frames(excluded_patterns=("_helper_wrapper.py",))

    assert entry_point()[0]["function"] == "entry_point"


def test_without_patterns_the_nearest_wrapper_frame_is_first():
    """With no exclusions the helper frame itself is the nearest frame."""

    def entry_point():
        return call_collect_frames()

    assert entry_point()[0]["function"] == "call_collect_frames"


def test_backslash_patterns_match_on_every_operating_system():
    """
    Patterns written with Windows backslashes must work on POSIX too. Path.as_posix() only converts
    backslashes on Windows, which is why the normalization is a plain string replacement.
    """

    def entry_point():
        return call_collect_frames(excluded_patterns=("tracing\\_helper_wrapper.py",))

    assert entry_point()[0]["function"] == "entry_point"


def test_empty_and_invalid_patterns_are_ignored():
    """An empty string would match every path; it, an empty module prefix and non-strings must be ignored."""

    def entry_point():
        return collect_frames(excluded_patterns=("", "module:", 42, None))

    assert entry_point()[0]["function"] == "entry_point"


# -----------------------------------------------------------------------------
# Module-prefix patterns
# -----------------------------------------------------------------------------

def test_module_prefix_hides_that_module_and_its_submodules():
    """`module:simplibs` hides `simplibs.*` frames but keeps the code that called into them."""
    library = make_module(
        "simplibs.fakelib.api", "def call(fn):\n    return fn()\n", "/site-packages/simplibs/fakelib/api.py"
    )

    def entry():
        return library.call(lambda: collect_frames(excluded_patterns=("module:simplibs",)))

    functions = _functions(entry())
    assert "call" not in functions
    assert functions[:2] == ["<lambda>", "entry"]


def test_module_prefix_does_not_match_lookalike_module_names():
    """`simplibs_extra` is not part of the `simplibs` family."""
    lookalike = make_module(
        "simplibs_extra", "def call(fn):\n    return fn()\n", "/work/simplibs_extra/api.py"
    )

    frames = lookalike.call(lambda: collect_frames(excluded_patterns=("module:simplibs",)))

    assert "call" in _functions(frames)


def test_user_code_in_a_directory_named_simplibs_is_not_hidden():
    """
    Regression: the old path filter ("simplibs/") swallowed user code whenever the project lived in a
    directory with that name. Module names describe what the code is, not where it is stored.
    """
    user = make_module(
        "userland", "def run(fn):\n    return fn()\n", "/home/me/simplibs/LIBS/project/user_code.py"
    )

    frames = user.run(lambda: collect_frames(excluded_patterns=("module:simplibs",)))

    assert "run" in _functions(frames)


def test_code_executed_from_a_string_stays_visible():
    """Regression: frames of `<string>`/REPL-like code used to be hidden by a blanket "<" filter."""
    dynamic = make_module("dynamic_code", "def run(fn):\n    return fn()\n", "<string>")

    frames = dynamic.run(lambda: collect_frames(excluded_patterns=("<frozen", "module:simplibs")))

    assert "run" in _functions(frames)


def test_interpreter_internal_frozen_modules_are_skipped_by_the_frozen_pattern():
    """The `<frozen` pattern still hides interpreter-internal frames such as importlib bootstrap code."""
    frozen = make_module("frozen_like", "def run(fn):\n    return fn()\n", "<frozen importlib._bootstrap>")

    frames = frozen.run(lambda: collect_frames(excluded_patterns=("<frozen",)))

    assert "run" not in _functions(frames)


# -----------------------------------------------------------------------------
# Depth, limit and the safety net
# -----------------------------------------------------------------------------

def _recurse(levels, depth=1):
    if levels == 0:
        return collect_frames(depth=depth)
    return _recurse(levels - 1, depth)


def test_default_chain_is_capped():
    """A very deep stack yields a bounded chain."""
    assert len(_recurse(100)) == 32


def test_depth_raises_the_cap_so_the_requested_frame_exists():
    """A caller that needs a deeper frame than the default cap still gets it."""
    assert len(_recurse(100, depth=60)) >= 60


def test_when_every_frame_is_excluded_the_nearest_frame_is_returned():
    """
    Safety net: an exclusion that swallows the whole stack must not return nothing. The nearest frame is where
    the problem happened; the outermost frame (program entry point) was the old, misleading fallback.
    """

    def entry():
        # ".py" hides every source file; "<" hides the frames without a file (`<frozen runpy>`, `<string>`, ...).
        # Those exist when the run is started through runpy (`pytest.exe`, `python -m pytest`), so the test must
        # not assume that every frame of the stack has a path ending in `.py`.
        return collect_frames(excluded_patterns=(".py", "<"))

    frames = entry()

    assert len(frames) == 1
    assert frames[0]["function"] == "entry"


def test_a_broken_argument_never_crashes_the_collector():
    """Zero-crash guarantee: whatever goes wrong inside, the collector degrades to an empty chain."""
    assert collect_frames(excluded_patterns=5) == ()
