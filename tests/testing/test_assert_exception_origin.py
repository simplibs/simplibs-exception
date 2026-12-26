import itertools
import sys

import pytest

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_origin

_numbers = itertools.count()

MARKER_SOURCE = 'class SimplibsDemoError(Exception):\n    """Marker."""\n'
GOOD_CARD = '''from simplibs.exception import ParamError
from .exceptions.SimplibsDemoError import SimplibsDemoError


def fail():
    raise ParamError(error_name="DEMO_INPUT_ERROR", exception=(SimplibsDemoError, ValueError))
'''


@pytest.fixture
def make_package(tmp_path, monkeypatch):
    """Write a throwaway package and return its full name (`<unique>.demo`)."""
    monkeypatch.syspath_prepend(str(tmp_path))
    roots = []

    def build(files):
        root = f"origin_fixture_{next(_numbers)}"
        roots.append(root)
        package = tmp_path / root / "demo"
        all_files = {"__init__.py": "", "exceptions/SimplibsDemoError.py": MARKER_SOURCE, **files}
        for relative, text in all_files.items():
            if text is None:
                continue
            path = package / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        (tmp_path / root / "__init__.py").write_text("", encoding="utf-8")
        return f"{root}.demo"

    yield build

    for name in list(sys.modules):
        if name.split(".")[0] in roots:
            del sys.modules[name]


def test_a_correct_package_passes(make_package):
    assert_exception_origin(make_package({"fail.py": GOOD_CARD}))


def test_the_prefix_is_checked_only_on_request(make_package):
    package = make_package({"fail.py": GOOD_CARD.replace("DEMO_INPUT_ERROR", "INPUT_ERROR")})

    assert_exception_origin(package)
    with pytest.raises(AssertionError, match="must start with 'DEMO_'"):
        assert_exception_origin(package, prefix="DEMO_")


def test_all_problems_are_reported_together(make_package):
    package = make_package({
        "one.py": GOOD_CARD.replace(", exception=(SimplibsDemoError, ValueError)", ""),
        "two.py": GOOD_CARD.replace("DEMO_INPUT_ERROR", "bad"),
    })

    with pytest.raises(AssertionError) as caught:
        assert_exception_origin(package)

    text = str(caught.value)
    assert "one.py:6 has no exception=" in text
    assert "two.py:6 error_name is not UPPER_SNAKE" in text
    assert "two.py:6 error_name must end with '_ERROR'" in text
    assert "3 problem(s)" in text


def test_decorators_and_how_to_turn_them_off(make_package):
    package = make_package({"fail.py": GOOD_CARD, "use.py": "@validate_call\ndef f(x: int): ...\n"})

    with pytest.raises(AssertionError, match="use.py:1 validate_call has no exception=SimplibsDemoError"):
        assert_exception_origin(package)
    assert_exception_origin(package, decorators=())


def test_exclude_leaves_a_file_out(make_package):
    package = make_package({"fail.py": GOOD_CARD, "testing/sample.py": "@validate_call\ndef f(x): ...\n"})

    assert_exception_origin(package, exclude=("testing/sample.py",))


def test_an_exclusion_without_a_file_is_reported(make_package):
    package = make_package({"fail.py": GOOD_CARD})

    with pytest.raises(AssertionError, match="there is no file 'gone.py'"):
        assert_exception_origin(package, exclude=["gone.py"])


def test_nothing_to_check_is_a_failure(make_package):
    with pytest.raises(AssertionError, match="nothing to check"):
        assert_exception_origin(make_package({}))


def test_a_missing_marker_is_reported(make_package):
    package = make_package({"fail.py": GOOD_CARD, "exceptions/SimplibsDemoError.py": None})

    with pytest.raises(AssertionError, match="missing exceptions/SimplibsDemoError.py"):
        assert_exception_origin(package)


def test_another_marker_name_and_folder(make_package):
    package = make_package({
        "errors/DemoFailure.py": "class DemoFailure(Exception): ...\n",
        "fail.py": GOOD_CARD.replace("SimplibsDemoError", "DemoFailure"),
    })

    assert_exception_origin(package, marker="DemoFailure", exceptions_folder="errors")


@pytest.mark.parametrize("arguments", [{"exclude": "fail.py"}, {"decorators": "validate_call"}])
def test_a_single_string_is_not_a_collection(make_package, arguments):
    with pytest.raises(ParamError):
        assert_exception_origin(make_package({"fail.py": GOOD_CARD}), **arguments)
