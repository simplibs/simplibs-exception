import json
import pytest
from simplibs.sentinels import UNSET
from dataclasses import dataclass
from simplibs.exception.core.SimpleExceptionData import SimpleExceptionData
from simplibs.exception.core.SimpleExceptionSettings import SimpleExceptionSettings


def test_default_field_values():
    """Validates that a fresh instance adheres to the system defaults and sentinel states."""
    data = SimpleExceptionData()
    assert data.error_name == "ERROR"
    assert data.value is UNSET
    assert data.label is None
    assert data.get_location == SimpleExceptionSettings.GET_LOCATION   # `None` in the class, resolved while creating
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
    chain = data._location_frames  # collected while the data was being created
    assert chain is not UNSET

    assert data.caller_info == chain[1]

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


# -----------------------------------------------------------------------------
# The location is captured while the data is created (B2) and follows the settings
# -----------------------------------------------------------------------------

def _create_here():
    return SimpleExceptionData(message="m")


def _read_there(data):
    return data.caller_info


def test_the_location_is_where_the_data_was_created_not_where_it_is_read():
    """Regression: bare data used to resolve its location at the first read, so it pointed into the library or at the reader."""
    data = _create_here()

    seen = _read_there(data)

    assert seen["function"] == "_create_here"
    assert data.caller_info["function"] == "_create_here"   # and it stays so for every later reader


def test_the_library_frames_are_hidden_for_bare_data_like_for_an_exception():
    """The same blacklist merge as in `SimpleException.__init__`: the location is never a line inside the library."""
    info = SimpleExceptionData(message="m").caller_info

    assert info["file"] == "test_SimpleExceptionData.py"
    assert info["function"] == "test_the_library_frames_are_hidden_for_bare_data_like_for_an_exception"


def test_the_global_mute_applies_to_bare_data():
    """`GET_LOCATION = False` is a library-wide mute; the data that does not pass the option follows it."""
    SimpleExceptionSettings.GET_LOCATION = False

    data = SimpleExceptionData(message="m")

    assert data.get_location is False
    assert data.caller_info is None
    assert data._location_frames is UNSET


def test_an_explicit_value_beats_the_global_mute():
    """The per-object option stays stronger than the settings."""
    SimpleExceptionSettings.GET_LOCATION = False

    assert SimpleExceptionData(message="m", get_location=True).caller_info is not None


def test_a_dataclass_subclass_can_declare_its_own_default():
    """The class-level default sits between the call and the settings."""
    @dataclass(eq=False)
    class Shallow(SimpleExceptionData):
        get_location: int | bool | None = False

    assert Shallow(message="m").caller_info is None
    assert Shallow(message="m", get_location=1).caller_info is not None


def test_skip_locations_of_bare_data_hold_the_merged_blacklist():
    """After creation the data holds the same merged tuple an exception holds, so `skip_locations` means one thing."""
    data = SimpleExceptionData(message="m", skip_locations=("my_fragment",))

    assert "my_fragment" in data.skip_locations
    assert "module:simplibs.exception" in data.skip_locations
