import json
import pytest
from simplibs.sentinels import UNSET
from simplibs.exception.core.SimpleExceptionData import SimpleExceptionData


def test_default_field_values():
    """Validates that a fresh instance adheres to the system defaults and sentinel states."""
    data = SimpleExceptionData()
    assert data.error_name == "ERROR"
    assert data.value is UNSET
    assert data.label is None
    assert data.get_location is True
    assert data.oneline is False


def test_caller_info_is_none_when_get_location_disabled():
    """Confirms location inspection is fully muted when disabled via flag."""
    data = SimpleExceptionData(get_location=False)
    assert data.caller_info is None


def test_caller_info_is_cached():
    """Verifies that the frame chain is collected once and every later access reads the stored chain."""
    data = SimpleExceptionData(get_location=1)
    first_access = data.caller_info
    chain = data._location_frames
    second_access = data.caller_info

    assert first_access == second_access
    assert data._location_frames is chain


def test_caller_info_returns_a_copy_so_callers_cannot_corrupt_the_stored_chain():
    """Mutating the returned dictionary must not change what later reads see."""
    data = SimpleExceptionData(get_location=1)
    first = data.caller_info
    first["line"] = -1
    first["function"] = "tampered"

    assert data.caller_info["line"] != -1
    assert data.caller_info["function"] != "tampered"


def test_get_location_selects_the_frame_from_the_stored_chain():
    """get_location is an index into the chain; a value beyond the chain resolves to the outermost relevant frame."""
    data = SimpleExceptionData(get_location=2)
    nearest = data._location_frames  # not collected yet
    assert nearest is UNSET

    second = data.caller_info
    chain = data._location_frames
    assert second == chain[1]

    data.get_location = 10_000
    assert data.caller_info == chain[-1]


def test_muted_location_never_collects_a_chain():
    """get_location=False must stay free: no stack walk, no chain."""
    data = SimpleExceptionData(get_location=False)

    assert data.caller_info is None
    assert data._location_frames is UNSET


def test_to_dict_omits_unset_and_preserves_none():
    """Contract: Omit UNSET tokens in serialization, but preserve explicit None values for API clarity."""
    data = SimpleExceptionData(label="Test", message="Fail")
    serialized = data.to_dict()

    # Assert specific presence/absence
    assert serialized["label"] == "Test"
    assert serialized["expected"] is None  # Should be preserved
    assert "value" not in serialized  # Should be omitted as it remains UNSET


def test_to_json_handles_complex_types():
    """Ensures complex, non-JSON-native types gracefully degrade to their string representations."""

    class WeirdObject:
        def __str__(self): return "custom-repr"

    data = SimpleExceptionData(value=WeirdObject())
    parsed = json.loads(data.to_json())

    assert parsed["value"] == "custom-repr"


def test_caller_info_respects_skip_locations():
    """Validates frame filtering during stack traversal."""
    data = SimpleExceptionData(
        get_location=1,
        skip_locations=(__file__,),
    )
    # If the current file is skipped, the next available frame (if any) should be returned
    info = data.caller_info
    if info:
        assert info["path"] != __file__


def test_instances_use_identity_equality_and_are_hashable():
    """eq=False: two data objects with the same payload are different objects, and both are hashable."""
    first = SimpleExceptionData(label="same", get_location=False)
    second = SimpleExceptionData(label="same", get_location=False)

    assert first == first
    assert first != second
    assert len({first, second}) == 2


def test_caller_info_is_none_when_the_frame_chain_is_empty():
    """An empty chain (nothing could be collected) means there is no location to report, and it is not an error."""
    data = SimpleExceptionData(get_location=1, _location_frames=())

    assert data.caller_info is None
