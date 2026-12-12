import json

from simplibs.exception.core._helpers.serializations.to_json import to_json
from simplibs.exception.core.SimpleExceptionData import SimpleExceptionData


def make(**kwargs):
    return SimpleExceptionData(message="m", get_location=False, **kwargs)


def test_a_plain_value_is_written_as_before():
    """Almost every value takes the normal path and the output is the same JSON as always."""
    parsed = json.loads(to_json(make(value={"a": [1, 2]}, label="L")))

    assert parsed["value"] == {"a": [1, 2]}
    assert parsed["label"] == "L"
    assert parsed["message"] == "m"


def test_an_unknown_object_inside_a_value_still_becomes_its_str():
    """`default=str` keeps working for values (it only never worked for keys)."""
    parsed = json.loads(to_json(make(value={"a": {1, 2}})))

    assert parsed["value"] == {"a": "{1, 2}"}


def test_a_dictionary_with_non_string_keys_becomes_its_repr():
    """Keys of a type JSON cannot write used to raise `TypeError`; now the value is written as text."""
    parsed = json.loads(to_json(make(value={(1, 2): "x"})))

    assert parsed["value"] == "{(1, 2): 'x'}"
    assert parsed["message"] == "m"


def test_a_self_referencing_value_becomes_its_repr():
    """A circular structure used to raise `ValueError: Circular reference detected`."""
    loop: list = []
    loop.append(loop)

    parsed = json.loads(to_json(make(value=loop)))

    assert parsed["value"] == "[[...]]"


def test_nan_and_infinity_never_reach_the_output():
    """`NaN` is not JSON; a strict parser must be able to read the result, so the value is written as text."""
    for number, text in ((float("nan"), "nan"), (float("inf"), "inf")):
        output = to_json(make(value=number))

        assert "NaN" not in output and "Infinity" not in output
        assert json.loads(output, parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))["value"] == text


def test_a_value_whose_repr_raises_is_still_serialized():
    """The fallback uses `safe_text`, so even a hostile object cannot make the serializer fail."""
    class Hostile:
        __hash__ = None

        def __repr__(self):
            raise RuntimeError("repr exploded")

        def __str__(self):
            raise RuntimeError("str exploded")

    parsed = json.loads(to_json(make(value=Hostile())))

    assert parsed["value"] == "<repr() of Hostile failed: RuntimeError>"


def test_an_unset_value_is_omitted_like_in_to_dict():
    """No fallback is needed (and no `value` key invented) when there is nothing to serialize."""
    assert "value" not in json.loads(to_json(make()))


def test_the_fallback_survives_a_field_that_was_assigned_by_hand():
    """The fields are mutable: a `NaN` put into `label` after construction must not raise, and no `value` is invented."""
    data = make()
    data.label = float("nan")

    parsed = json.loads(to_json(data))

    assert "value" not in parsed
    assert parsed["message"] == "m"
