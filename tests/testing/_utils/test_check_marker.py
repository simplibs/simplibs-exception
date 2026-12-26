import ast

import pytest

from simplibs.exception.testing._utils import check_marker


def check(source):
    return check_marker({"exceptions/M.py": ast.parse(source)}, "M", "exceptions")


@pytest.mark.parametrize("body", ['"""Doc."""', "pass", "..."])
def test_an_empty_class_is_in_order(body):
    assert check(f"class M(Exception):\n    {body}\n") == []


@pytest.mark.parametrize("source, expected", [
    ("x = 1", "does not define the class M"),
    ("class M(ValueError): ...", "must inherit only from Exception"),
    ("class M(Exception):\n    code = 1", "must be empty"),
])
def test_what_is_wrong_is_named(source, expected):
    assert expected in check(source)[0]


def test_a_missing_file():
    assert check_marker({}, "M", "exceptions") == ["missing exceptions/M.py"]
