import functools
from typing import Any, Callable


def raise_location_offset(
    offset: int = 1
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that catches an exception and adds a location offset before re-raising.

    Useful for utility, gatekeeper, or validation functions where you want the terminal
    diagnostic report to point directly to the caller of the utility, not the line inside
    the utility itself.
    """

    # 1. Define the decorator boundary layer receiving the target function blueprint
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:

        # 2. Define the execution wrapper conserving the original signature metadata
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:

            # 2.1 Enclose execution within a defensive evaluation block
            try:
                return func(*args, **kwargs)
            except Exception as e:

                # 2.2 Evaluate via runtime duck-typing whether the exception supports frame shifting
                if hasattr(e, "with_location_offset"):
                    # 2.3 Add relative offset and re-raise suppressing the local execution context, but keep
                    # the caught-exception link the clone carries (`from None` would silently wipe it)
                    shifted = e.with_location_offset(offset)
                    raise shifted from shifted.__cause__

                # 2.4 Native standard exceptions (e.g. ValueError) pass through untouched. A bare `raise` keeps the
                # traceback, the explicit `__cause__` and the implicit `__context__` exactly as Python reports them
                # (`raise e from None` would wipe a `raise ... from other` made inside the decorated function).
                raise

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

## Native Exception Traceback Immunity
If the underlying execution throws a primitive native exception (such as an internal `IndexError`), the 
interceptor steps back into a passive passthrough state. A bare `raise` re-emits the very same exception 
object: its traceback, its explicit `__cause__` (`raise ... from other`) and its implicit `__context__` stay 
as the function produced them, and the wrapper appears in the traceback only once. (`raise e from None` used 
here before wiped an explicit cause and hid the context.)
"""