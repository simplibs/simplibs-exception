import ast

import pytest

from simplibs.exception.testing._utils import is_card


@pytest.mark.parametrize("source, expected", [
    ("ParamError()", True),
    ("errors.ValidationError(label='x')", True),
    ("SimpleException()", True),
    ("QuotaError(problem='x')", True),
    ("QuotaError('text')", False),
    ("ValueError(value=1)", False),
    ("AssertionError('x')", False),
    ("assert_exception_fields(error_name='X')", False),
    ("factories[0](label='x')", False),
])
def test_what_counts_as_a_card(source, expected):
    assert is_card(ast.parse(source, mode="eval").body) is expected
