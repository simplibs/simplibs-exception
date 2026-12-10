# 🧰 `exception/testing/tools` — `maybe_subtest`

**A conditional subtest.**

One context manager instead of an `if verbose:` around every check.

---

## 🧭 Table of Contents

* [`maybe_subtest`](#maybe_subtest)
* [Why it exists](#why-it-exists)
* [Principles](#principles)
* [Console output](#console-output)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)

---

### `maybe_subtest`

A context manager that runs its block inside a pytest subtest when `verbose` is `True`, and directly
when it is `False`.

**Parameters:**
* `subtests` (*Any*): The `subtests` fixture of pytest 9.
* `name` (*str*, keyword-only): The name of the subtest, shown in the report.
* `verbose` (*bool*, keyword-only): `True` opens a subtest; `False` runs the block as it is.

**Returns:**
* `AbstractContextManager`: It yields the subtest context with `verbose=True`, and `None` with
  `verbose=False`.

**Example usage:**
```python
from dataclasses import dataclass

from simplibs.exception.testing import maybe_subtest


@dataclass
class User:
    email: str
    age: int
    is_active: bool


def verify_user_profile(subtests, user, *, verbose=True):
    with maybe_subtest(subtests, name="check_email_format", verbose=verbose):
        assert "@" in user.email
    with maybe_subtest(subtests, name="check_age_limit", verbose=verbose):
        assert user.age >= 18
    with maybe_subtest(subtests, name="check_active_status", verbose=verbose):
        assert user.is_active is True


def test_user_registration(subtests):
    verify_user_profile(subtests, User("ann@example.com", 30, True), verbose=True)
```

**Under the hood:**
```python
@contextmanager
def maybe_subtest(
    subtests: Any,
    *,
    name: str,
    verbose: bool,
)-> AbstractContextManager:
    if verbose:
        with subtests.test(name) as ctx:
            yield ctx
    else:
        yield None
```

💡 A failure inside a subtest does not stop the test: the next checkpoint still runs. Without
subtests the first failure stops it, which is what a fast CI run wants.

[▲ Back to top](#-table-of-contents)

---

### Why it exists

Two ways to run a sequence of checks are needed:

* **Verbose (`verbose=True`).** Every check runs in its own subtest (the `subtests` fixture built
  into pytest 9). When one fails, the test goes on and reports the rest.
* **Silent (`verbose=False`).** The whole sequence runs on the main path, without subtest overhead,
  and stops at the first failure. That suits CI.

Written by hand, both need a repeated `if verbose: with subtests.test(...)` around every step.
`maybe_subtest` removes that branching from the test.

[▲ Back to top](#-table-of-contents)

---

### Principles

* **No syntax pollution.** No duplicated branches and no nested `if/else` in a test file.
* **Null-object routing.** It either puts the block into pytest's tracking frame, or turns into a
  passthrough that costs nothing (it yields `None`).
* **Resource safety.** Because it is a `@contextmanager` generator, the boundary of a subtest is
  always closed, even when something unexpected goes wrong.

[▲ Back to top](#-table-of-contents)

---

### Console output

With `verbose=True` every checkpoint is reported on its own, and a failed age check would not stop
the check of the status:

```text
test_users.py::test_user_registration SUBPASSED[check_email_format]
test_users.py::test_user_registration SUBPASSED[check_age_limit]
test_users.py::test_user_registration SUBPASSED[check_active_status]
test_users.py::test_user_registration PASSED
```

With `verbose=False` the checks run on the main path:

```text
test_users.py::test_user_registration PASSED
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

It raises nothing of its own: whatever the block raises surfaces unchanged (inside a subtest, it is
reported as that subtest's failure).

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../../README.md#-testing--test-your-own-errors)
[⬅️ Back to README_TESTING](../README_TESTING.md)
