from .callee_name import callee_name
from .check_cards import check_cards
from .check_decorators import check_decorators
from .check_marker import check_marker
from .collect_sources import collect_sources
from .find_package_dir import find_package_dir
from .is_card import is_card


_DESIGN_NOTES = """
# testing/_utils

The steps of `assert_exception_origin`, private to `testing/`: finding the package
(`find_package_dir`), parsing it (`collect_sources`), recognizing names and cards
(`callee_name`, `is_card`) and the three checks (`check_marker`, `check_cards`,
`check_decorators`). Each check returns its problems instead of raising, so the
caller can report all of them at once.
"""
