import sys

import pytest

from simplibs.exception import ParamError
from simplibs.exception.testing._utils import find_package_dir


def test_the_folder_of_a_package():
    assert (find_package_dir("simplibs.exception") / "__init__.py").is_file()


@pytest.mark.parametrize("name", ["", 1, "no_such_package_here", "no_such_root.child", "ast"])
def test_what_is_not_a_package_is_rejected(name):
    with pytest.raises(ParamError):
        find_package_dir(name)


def test_a_missing_dependency_is_passed_through(tmp_path, monkeypatch):
    package = tmp_path / "origin_broken_package"
    package.mkdir()
    (package / "__init__.py").write_text("import no_such_dependency_here\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))

    with pytest.raises(ModuleNotFoundError, match="no_such_dependency_here"):
        find_package_dir("origin_broken_package")
    sys.modules.pop("origin_broken_package", None)
