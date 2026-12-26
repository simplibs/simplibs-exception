import ast

import pytest

from simplibs.exception.testing._utils import check_decorators


def check(source):
    return check_decorators("a.py", ast.parse(source), "M", ("validate_call",))


@pytest.mark.parametrize("source", [
    "@validate_call(exception=M)\ndef f(): ...",
    "@v.validate_call(exception=(Other, M))\nclass C: ...",
    "f = validate_call(f, exception=M)",
])
def test_a_use_with_the_marker(source):
    assert check(source) == (1, [])


@pytest.mark.parametrize("source, expected", [
    ("@validate_call\ndef f(): ...", "has no exception=M"),
    ("@validate_call()\nasync def f(): ...", "has no exception=M"),
    ("validate_call(f)", "has no exception=M"),
    ("validate_call(f, exception=Other)", "does not contain M"),
    ("validate_call(f, **options)", "cannot be checked"),
])
def test_a_use_without_the_marker(source, expected):
    count, problems = check(source)

    assert count == 1
    assert expected in problems[0]


def test_the_defining_file_and_docstrings_are_left_alone():
    assert check('def validate_call(f):\n    """@validate_call"""\n    return validate_call(f)') == (0, [])
