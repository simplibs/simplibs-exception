import functools
import inspect
from typing import Any, Callable


def _shifted(error: Exception, offset: int) -> Exception | None:
    """Returns the shifted clone of an exception that supports frame shifting, or None when it does not."""
    # Runtime duck-typing: any exception with a `with_location_offset` method counts, not only SimpleException
    if hasattr(error, "with_location_offset"):
        return error.with_location_offset(offset)
    return None


def raise_location_offset(
    offset: int = 1
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that catches an exception and adds a location offset before re-raising.

    Useful for utility, gatekeeper, or validation functions where you want the terminal
    diagnostic report to point directly to the caller of the utility, not the line inside
    the utility itself.

    Works for ordinary functions and for coroutine functions (`async def`); for the latter the error is shifted
    when the coroutine is awaited. Generators and async generators are not wrapped: their body runs later, while
    they are iterated, not while the decorated function is called.
    """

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

            # 3.1 Enclose execution within a defensive evaluation block
            try:
                return func(*args, **kwargs)
            except Exception as e:

                # 3.2 Evaluate via runtime duck-typing whether the exception supports frame shifting
                shifted = _shifted(e, offset)

                # 3.3 Native standard exceptions (e.g. ValueError) pass through untouched. A bare `raise` keeps the
                # traceback, the explicit `__cause__` and the implicit `__context__` exactly as Python reports them
                # (`raise e from None` would wipe a `raise ... from other` made inside the decorated function).
                if shifted is None:
                    raise

                # 3.4 Add relative offset and re-raise suppressing the local execution context, but keep
                # the caught-exception link the clone carries (`from None` would silently wipe it)
                raise shifted from shifted.__cause__

        # Return the configured wrapper
        return wrapper

    # Return the structural decorator
    return decorator


_DESIGN_NOTES = """
# raise_location_offset (Decorator)

## Purpose
An Aspect-Oriented Programming (AOP) declarative macro utility that automates stack-frame re-targeting. 
It converts any standard function into a transparent "gatekeeper" boundary line, shifting the reported 
failure origin back to the client call-site.

## Execution Matrix & Context Suppression
When a decorated function throws an exception, the wrapper intercepts the bubbling signal. If the 
exception instance exposes a `with_location_offset` method via structural duck-typing, it applies 
the configured relative integer offset. 

The shifted clone is raised with `raise shifted from shifted.__cause__`. This hides the implicit context of the 
original (the wrapper's own `except` block) while the clone keeps the link to a caught exception, so terminal 
reports stay clean and skip any intermediary decoration mechanics.

## Coroutine Functions (`async def`)
Calling an `async def` function does not run its body: it returns a coroutine, and the body (and any error in it)
runs later, when the coroutine is awaited. A plain wrapper would return that coroutine untouched, the `try` would
already be over, and the offset would silently never apply (the reported location stayed inside the function).
So `inspect.iscoroutinefunction` selects an `async def` wrapper that awaits the function inside the same `try`.
The shift itself needs nothing special: while a coroutine runs, the frame chain of its awaiter is on the stack, so
`offset=1` points at the line with the `await` (the coroutine that awaited the function). A coroutine driven
directly by `asyncio.run(...)` has the event loop's own frames behind it, as any function called from foreign code.
Generators and async generators are deliberately not handled: their body runs while they are iterated, long after
the decorated call returned, so there is no single place where a `try` could wrap it.

## Native Exception Traceback Immunity
If the underlying execution throws a primitive native exception (such as an internal `IndexError`), the 
interceptor steps back into a passive passthrough state. A bare `raise` re-emits the very same exception 
object: its traceback, its explicit `__cause__` (`raise ... from other`) and its implicit `__context__` stay 
as the function produced them, and the wrapper appears in the traceback only once. (`raise e from None` used 
here before wiped an explicit cause and hid the context.)
"""