from pathlib import Path

import pytest

# The typing contract is what a user with mypy sees. The test is skipped when mypy is not installed (it is in the `dev` extra).
mypy_api = pytest.importorskip("mypy.api")

SRC = Path(__file__).resolve().parents[2] / "src"

# What the README shows as everyday use. Each line used to fail when `exception` was a writable member of the protocol.
USER_CODE = '''
from simplibs.exception import PRETTY, ParamError, SimpleExceptionData, SimpleExceptionDataProtocol


def render(data: SimpleExceptionDataProtocol) -> str:
    return PRETTY.render(data)


error = ParamError("bad", value=1)
as_dict: dict[str, object] = error.to_dict()
as_json: str = error.to_json()
rendered: str = PRETTY.render(error)
via_protocol: str = render(error)
bare: str = render(SimpleExceptionData(message="x"))
'''


def test_a_user_with_mypy_gets_no_error_from_the_everyday_use(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = tmp_path / "user_code.py"
    script.write_text(USER_CODE, encoding="utf-8")
    monkeypatch.setenv("MYPYPATH", str(SRC))
    stdout, stderr, status = mypy_api.run(
        ["--strict", "--no-incremental", "--cache-dir", str(tmp_path / "cache"), str(script)]
    )
    assert status == 0, stdout + stderr
