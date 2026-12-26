import ast

import pytest

from simplibs.exception.testing._utils import callee_name


@pytest.mark.parametrize("source, expected", [("name", "name"), ("module.name", "name"), ("items[0]", None)])
def test_the_last_part_of_the_name(source, expected):
    assert callee_name(ast.parse(source, mode="eval").body) == expected
