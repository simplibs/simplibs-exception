import pytest

from simplibs.exception import ParamError
from simplibs.exception.testing._validations import validate_name_sequence


@pytest.mark.parametrize("value", [(), ["a"], ("a", "b")])
def test_a_collection_of_names_passes(value):
    assert validate_name_sequence(value, "exclude") is None


@pytest.mark.parametrize("value", ["a", None, (1,), {"a"}])
def test_anything_else_is_rejected(value):
    with pytest.raises(ParamError):
        validate_name_sequence(value, "exclude")
