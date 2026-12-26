import ast

import pytest

from simplibs.exception.testing._utils import check_cards


def check(card, prefix=None, imports="from x import M"):
    return check_cards("a.py", ast.parse(f"{imports}\nraise {card}"), "M", prefix)


@pytest.mark.parametrize("card", [
    "ParamError(error_name='A_ERROR', exception=(M, ValueError))",
    "ParamError(exception=M)",
    "ParamError(exception=(errors.M, TypeError))",
])
def test_a_correct_card(card):
    assert check(card) == (1, [])


@pytest.mark.parametrize("card, expected", [
    ("ParamError()", "has no exception="),
    ("ParamError(exception=ValueError)", "found ValueError"),
    ("ParamError(exception=(ValueError, M))", "tuple starting with it"),
    ("ParamError(exception=())", "found ()"),
    ("ParamError(exception=M, error_name=name)", "not a string literal"),
    ("ParamError(exception=M, error_name=f'{x}_ERROR')", "not a string literal"),
    ("ParamError(**fields)", "built dynamically"),
])
def test_a_wrong_card(card, expected):
    count, problems = check(card)

    assert count == 1
    assert expected in problems[0]


def test_a_required_prefix_needs_a_name():
    assert "has no error_name" in check("ParamError(exception=M)", prefix="X_")[1][0]


def test_the_marker_must_be_imported():
    assert check("ParamError(exception=M)", imports="import x")[1] == ["a.py raises cards but does not import M"]
