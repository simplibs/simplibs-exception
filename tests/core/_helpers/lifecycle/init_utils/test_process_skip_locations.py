from simplibs.exception.core._helpers.lifecycle.init_utils.process_skip_locations import (
    process_skip_locations,
)
from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings


class Dummy:
    """Mock container defining a baseline fallback for skip_locations attributes."""
    skip_locations = ()


def test_merges_local_value_with_global_and_system_blacklists():
    """
    Ensures the compilation matrix builds correctly: local, global user, and core
    system blacklists must be merged sequentially in the precise order of intent.
    """
    # 1. Initialize data mock environment
    instance = Dummy()

    # 2. Execute compilation with a local override tuple
    result = process_skip_locations(instance, ("my_wrapper.py",))

    # 3. Assert correct array sequencing and inclusion
    assert result[0] == "my_wrapper.py"
    for item in SimpleExceptionSettings.LOCATION_BLACKLIST:
        assert item in result
    for item in SimpleExceptionSettings._SYSTEM_BLACKLIST:
        assert item in result


def test_string_input_is_normalized_before_merging():
    """Validates that a single raw string parameter is correctly encapsulated into a tuple before consolidation."""
    instance = Dummy()
    result = process_skip_locations(instance, "single_pattern.py")

    assert result[0] == "single_pattern.py"


def test_none_input_still_includes_system_blacklist():
    """Verifies that an unconfigured or empty input argument still seamlessly inherits the core infrastructure filters."""
    instance = Dummy()
    result = process_skip_locations(instance, None)

    for item in SimpleExceptionSettings._SYSTEM_BLACKLIST:
        assert item in result


def test_result_is_always_a_tuple():
    """Guarantees that regardless of the incoming container type (e.g., list), the output is locked as an immutable tuple."""
    instance = Dummy()
    result = process_skip_locations(instance, ["a.py", "b.py"])

    assert isinstance(result, tuple)
    assert "a.py" in result
    assert "b.py" in result


def test_reflects_updated_location_blacklist_setting():
    """
    Confirms runtime reactivity: dynamically updating SimpleExceptionSettings.LOCATION_BLACKLIST
    must instantly impact downstream compilation results.
    """
    # 1. Hot-swap the shared settings registry matrix state
    SimpleExceptionSettings.LOCATION_BLACKLIST = ("custom_blacklisted.py",)
    instance = Dummy()

    # 2. Compile blacklist pipeline
    result = process_skip_locations(instance, None)

    # 3. Verify the dynamic setting injected successfully
    assert "custom_blacklisted.py" in result


def test_strict_sequential_compilation_ordering():
    """
    Architectural Contract: Verifies the exact sequence indexing of the compiled array.
    To guarantee short-circuit trace performance, the array must strictly layout:
    [Local Patterns] -> [Global User Blacklist] -> [System Protected Frames].
    """
    # 1. Setup isolated mock values only for the mutable user blacklist
    SimpleExceptionSettings.LOCATION_BLACKLIST = ("user_global.py",)

    # 2. Extract the actual read-only system blacklists dynamically (machinery always, ecosystem by default)
    actual_system_core = SimpleExceptionSettings._SYSTEM_BLACKLIST + SimpleExceptionSettings._ECOSYSTEM_BLACKLIST

    instance = Dummy()
    local_input = ("local_override.py",)

    # 3. Run compilation pass
    result = process_skip_locations(instance, local_input)

    # 4. Assert precise sequential compilation order using the immutable system tuple
    expected_layout = ("local_override.py", "user_global.py") + actual_system_core
    assert result == expected_layout


def test_merge_is_idempotent_so_clones_do_not_accumulate_entries():
    """Feeding an already merged tuple back in (what with_location_offset does) must change nothing."""
    instance = Dummy()
    first = process_skip_locations(instance, ("local.py",))
    second = process_skip_locations(instance, first)
    third = process_skip_locations(instance, second)

    assert first == second == third
    assert len(first) == len(set(first))


def test_duplicates_between_local_and_global_entries_are_removed_keeping_order():
    """Local entries come first; a repeated entry appears once, at its first position."""
    SimpleExceptionSettings.LOCATION_BLACKLIST = ("shared.py", "global_only.py")
    result = process_skip_locations(Dummy(), ("local.py", "shared.py"))

    assert result[:3] == ("local.py", "shared.py", "global_only.py")
    assert result.count("shared.py") == 1


def test_ecosystem_modules_are_hidden_by_default():
    """By default the whole simplibs ecosystem is hidden so the location points to the end user's code."""
    result = process_skip_locations(Dummy(), None)

    assert "module:simplibs" in result
    assert "module:simplibs.exception" in result


def test_show_internal_frames_reveals_the_ecosystem_but_never_the_exception_machinery():
    """Developers of other simplibs libraries can see their own frames; the exception machinery stays hidden."""
    SimpleExceptionSettings.SHOW_INTERNAL_FRAMES = True
    result = process_skip_locations(Dummy(), None)

    assert "module:simplibs" not in result
    assert "module:simplibs.exception" in result
