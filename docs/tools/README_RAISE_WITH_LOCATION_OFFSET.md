# 🧩 `exception/tools/raise_with_location_offset`

**Raises an exception with its reported location moved, in one call.**

When an error is caught and raised again to a higher layer (an API controller, a database adapter, a middleware
wrapper), the frames of the adapter itself end up in the report. `exc.with_location_offset(offset)` moves the
location, but it returns a copy that you still have to `raise`. `raise_with_location_offset(exc, offset)` does
both in one call, and it accepts native Python exceptions too, so the same line works for either kind.

```python
from simplibs.exception import SimpleException
from simplibs.exception.tools import raise_with_location_offset

def run():
    raise_with_location_offset(SimpleException("Database transaction failed"), offset=1)

run()    # -> raises: reported at the caller of run, not inside it
```

## A note on `offset`

The exception remembers the chain of relevant frames from the moment it was created. `offset=1` moves the
reported location one frame further along that chain: to the caller of the function that created the exception,
when it was created in the function that calls `raise_with_location_offset`. The result does not depend on where
the call is made.

## A note on plain exceptions

A native exception (`ValueError`, `KeyError`, ...) is raised with `raise exc from None`. The traceback shows it
without the "During handling of the above exception..." chain, and an explicit `__cause__` that was set on the
instance before the call is cleared. To keep the original error as a cause, give it to a `SimpleException`
(`exception=err`), as in the example below.

---

## 🧭 Table of Contents

* [`raise_with_location_offset`](#raise_with_location_offset)
* [Why it is built this way](#why-it-is-built-this-way)
* [Under the hood](#under-the-hood)
* [Practical usage](#practical-usage)
* [Errors of this function](#errors-of-this-function)

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)

---

### `raise_with_location_offset`

Raises the given exception after moving its reported location by `offset` relevant frames, when it supports that.

**Parameters:**
* `exc` (*BaseException | SimpleExceptionProtocol | Any*): The exception to raise. Anything with a
  `with_location_offset` method (a `SimpleException`) is raised as a shifted copy; any other exception is
  raised as it is.
* `offset` (*int*, default `1`): The number of relevant frames the reported location moves along the chain.

**Returns:**
* `NoReturn`: It always raises.

**Raises:**
* The exception it was given, as described above. An object that is not an exception at all makes Python raise
  its own `TypeError` ("exceptions must derive from BaseException").

**Example usage:**
```python
from simplibs.exception import SimpleException
from simplibs.exception.tools import raise_with_location_offset

raise_with_location_offset(SimpleException("Failed"))         # -> raises: a SimpleException, one frame further
raise_with_location_offset(ValueError("plain"), offset=2)     # -> raises: the ValueError itself, untouched
raise_with_location_offset("not an exception")                # -> raises: Python's TypeError
```

[▲ Back to top](#-table-of-contents)

---

### Why it is built this way

* **Two steps become one.** Shifting and raising are always done together, so a forgotten `raise` cannot leave a
  shifted copy unused.
* **Explicit duck typing.** The function checks at runtime whether the exception has `with_location_offset`
  instead of importing a concrete class, which keeps the package free of import loops and open to any
  exception that offers the method.
* **A resilient standard fallback.** A native exception is passed through as a plain dispatcher: the raw error is
  raised without modification.
* **Traceback context isolation.** The native fallback uses `raise exc from None`, so Python does not add the
  context of the local frame to the original traceback.

[▲ Back to top](#-table-of-contents)

---

### Under the hood

```python
def raise_with_location_offset(
    exc: "BaseException | SimpleExceptionProtocol | Any",
    offset: int = 1,
) -> NoReturn:
    # 1. Evaluate via runtime duck-typing whether the exception supports frame shifting mutation
    if hasattr(exc, "with_location_offset"):
        raise exc.with_location_offset(offset)

    # 2. Resilient fallback for standard Python exceptions (e.g. ValueError, TypeError).
    # Using 'from None' prevents Python from compounding a local frame mutation exception context,
    # thereby fully preserving the original underlying traceback of the raw exception object.
    raise exc from None
```

> 💡 The shifted copy of a `SimpleException` is raised without `from None`: it keeps the link to a caught exception
> that was passed as `exception=`.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Without `raise_with_location_offset`**, shifting and raising are two steps:

```python
from simplibs.exception import SimpleException

def execute_db_query(data):
    raise ConnectionError("refused")

def process_transaction(data):
    try:
        execute_db_query(data)
    except ConnectionError as err:
        exc = SimpleException("Database transaction failed", exception=err)
        raise exc.with_location_offset(1)

def main():
    process_transaction({})

try:
    main()
except SimpleException as error:
    caught = error

caught.caller_info["function"]    # -> 'main'
```

**With `raise_with_location_offset`**, they are one call:

```python
from simplibs.exception import SimpleException
from simplibs.exception.tools import raise_with_location_offset

def execute_db_query(data):
    raise ConnectionError("refused")

def process_transaction(data):
    try:
        execute_db_query(data)
    except ConnectionError as err:
        raise_with_location_offset(SimpleException("Database transaction failed", exception=err), offset=1)

def main():
    process_transaction({})

try:
    main()
except SimpleException as error:
    caught = error

caught.caller_info["function"]    # -> 'main'
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this function

It raises **no cards of its own**: it raises the exception it was given. An object that is not an exception ends
in Python's own `TypeError`.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)
