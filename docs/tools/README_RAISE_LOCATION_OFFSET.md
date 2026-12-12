# 🧩 `exception/tools/raise_location_offset`

**A decorator that makes an error point at the caller instead of at the helper.**

A helper that checks its arguments raises from inside itself, so the traceback ends at the helper's own `raise`
line, a place the person calling it never wrote. `raise_location_offset` catches what the helper raises and
raises it again, so that the report points to the line that **called** the helper.

```python
from simplibs.exception import SimpleException
from simplibs.exception.tools import raise_location_offset

@raise_location_offset(offset=1)
def assert_positive(n):
    if n <= 0:
        raise SimpleException(value=n, label="number", expected="a value above 0")

assert_positive(-10)    # -> raises: the report points at this line, not into the helper
```

## A note on what `offset` means

The exception remembers the chain of relevant frames from the moment it was created (see
[README_DATA](../README_DATA.md)). The decorator moves `offset` frames further along that chain: `offset=1`
points to the function that called the decorated helper, `offset=2` to its caller, and so on; beyond the end of
the chain the outermost relevant frame is used. It is meant for helpers that live in **your own code**: a helper
inside a hidden simplibs library does not need it, because the library's frames are already skipped and the
location already is the caller.

## A note on what it does *not* touch

Only an `Exception` is caught. `KeyboardInterrupt`, `SystemExit` and the other exceptions that do not derive
from `Exception` pass through unchanged: an interrupt must never be raised again from a wrapper.

---

## 🧭 Table of Contents

* [`raise_location_offset`](#raise_location_offset)
* [Why it is built this way](#why-it-is-built-this-way)
* [Under the hood](#under-the-hood)
* [Practical usage](#practical-usage)
* [Errors of this decorator](#errors-of-this-decorator)

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)

---

### `raise_location_offset`

Decorates a function so that every exception it raises is raised again with its reported location moved out of
the function, to its caller.

**Parameters:**
* `offset` (*int*, default `1`): The number of relevant frames the reported location moves along the chain.
  `1` points to the caller of the decorated function.

**Returns:**
* `Callable[[Callable[..., Any]], Callable[..., Any]]`: A decorator. The decorated function keeps its name,
  signature, docstring and annotations (`functools.wraps`).

**Which functions:** ordinary functions and coroutine functions (`async def`). For a coroutine function the error is
shifted when the coroutine is awaited, and the reported location is the line with the `await` (before, the decorator
did nothing for `async def`, and the location stayed inside the function). Generators and async generators are not
wrapped: their body runs while they are iterated, long after the decorated call has returned.

**Raises:**
* Nothing of its own. An exception that has a `with_location_offset` method (a `SimpleException`) is raised
  again as a copy with the offset applied; any other `Exception` (`ValueError`, `KeyError`, ...) is raised
  again untouched.

**Example usage:**
```python
from simplibs.exception.tools import raise_location_offset

@raise_location_offset()                 # the default offset: 1
def check(n): ...

@raise_location_offset(offset=2)         # one frame further, for a helper called by a helper
def check_deep(n): ...

check_deep.__name__                      # -> 'check_deep'
```

[▲ Back to top](#-table-of-contents)

---

### Why it is built this way

* **The validation stays clean.** The decorator is a wrapper around the function, so the code that validates does
  not also have to know about stack frames (an aspect-oriented split of the two concerns).
* **The metadata is kept.** `functools.wraps` leaves the name, the docstring, the signature and the annotations as
  they were, so editors and type checkers still see the real function.
* **No import of a concrete exception class.** The decorator asks the caught exception whether it has
  `with_location_offset` (duck typing). That keeps the package free of import loops, and any exception that
  offers the method takes part.
* **A shifted `SimpleException` keeps its link to the caught error.** It is raised with
  `raise shifted from shifted.__cause__`: the decorator's own `except` block is not shown as a context, but a
  caught exception passed as `exception=e` stays linked. (`from None` would wipe it.)
* **`async def` gets an `async` wrapper.** A plain wrapper would only return the not yet awaited coroutine and the
  `try` would be over before the error exists. The `async` wrapper awaits the function inside the same `try`.
* **Native exceptions pass through untouched.** A bare `raise` keeps the traceback, the explicit cause
  (`raise ... from other`) and the implicit context exactly as the decorated function produced them, and the
  wrapper appears in the traceback once.

[▲ Back to top](#-table-of-contents)

---

### Under the hood

```python
def _shifted(error: Exception, offset: int) -> Exception | None:
    # Runtime duck-typing: any exception with a `with_location_offset` method counts, not only SimpleException
    if hasattr(error, "with_location_offset"):
        return error.with_location_offset(offset)
    return None


def raise_location_offset(
    offset: int = 1
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

    # 1. Define the decorator boundary layer receiving the target function blueprint
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:

        # 2. A coroutine function needs a coroutine wrapper: a plain wrapper would only return the un-awaited
        # coroutine, the error would be raised later, outside the `try`, and the offset would never apply
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    shifted = _shifted(e, offset)
                    if shifted is None:
                        raise
                    raise shifted from shifted.__cause__

            return async_wrapper

        # 3. Define the execution wrapper conserving the original signature metadata
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # 3.1 Evaluate via runtime duck-typing whether the exception supports frame shifting
                shifted = _shifted(e, offset)

                # 3.2 Native standard exceptions (e.g. ValueError) pass through untouched. A bare `raise` keeps the
                # traceback, the explicit `__cause__` and the implicit `__context__` exactly as Python reports them
                if shifted is None:
                    raise

                # 3.3 Add relative offset and re-raise suppressing the local execution context, but keep
                # the caught-exception link the clone carries (`from None` would silently wipe it)
                raise shifted from shifted.__cause__

        # Return the configured wrapper
        return wrapper

    # Return the structural decorator
    return decorator
```

> 💡 To shift the location of **one** exception inside an `except` block, and not of a whole function, the
> sibling [`raise_with_location_offset`](README_RAISE_WITH_LOCATION_OFFSET.md) does it in a single call.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Without the decorator**, the report points into the helper:

```python
from simplibs.exception import SimpleException

def assert_positive(n):
    if n <= 0:
        raise SimpleException(value=n, label="number", expected="a value above 0")

def handler():
    assert_positive(-10)

try:
    handler()
except SimpleException as error:
    caught = error

caught.caller_info["function"]    # -> 'assert_positive'
```

**With the decorator**, the same code reports the function that called the helper:

```python
from simplibs.exception import SimpleException
from simplibs.exception.tools import raise_location_offset

@raise_location_offset(offset=1)
def assert_positive(n):
    if n <= 0:
        raise SimpleException(value=n, label="number", expected="a value above 0")

def handler():
    assert_positive(-10)

try:
    handler()
except SimpleException as error:
    caught = error

caught.caller_info["function"]    # -> 'handler'
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this decorator

It raises **no cards of its own**: whatever the decorated function raises is what the caller receives, with the
location moved when the exception supports it.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-tools--small-helpers-for-errors)
