import pytest
from simplibs.exception.core.SimpleException import SimpleException
from simplibs.exception.tools.raise_location_offset import raise_location_offset


class _MockAwareError(Exception):
    def __init__(self, tag):
        super().__init__(tag)
        self.offset_applied = None

    def with_location_offset(self, offset=1):
        new = _MockAwareError("cloned")
        new.offset_applied = offset
        return new


def test_transparency_on_success():
    """Verifies the decorator does not interfere with normal function execution."""

    @raise_location_offset()
    def get_val(): return 42

    assert get_val() == 42


def test_offset_mutation_on_error():
    """Ensures the decorator successfully applies the offset to aware exceptions."""

    @raise_location_offset(offset=2)
    def fail():
        raise _MockAwareError("trigger")

    with pytest.raises(_MockAwareError) as exc:
        fail()

    assert exc.value.offset_applied == 2


def test_plain_exception_preservation():
    """Confirms plain exceptions pass through without being wrapped in context."""

    @raise_location_offset()
    def fail():
        raise ValueError("raw")

    with pytest.raises(ValueError) as exc:
        fail()

    assert str(exc.value) == "raw"
    assert exc.value.__cause__ is None
    assert exc.value.__suppress_context__ is False


def test_plain_exception_keeps_its_explicit_cause():
    """Regression: `raise e from None` inside the decorator used to wipe the cause of a plain exception."""

    @raise_location_offset()
    def fail():
        try:
            int("abc")
        except ValueError as original:
            raise KeyError("lookup failed") from original

    with pytest.raises(KeyError) as info:
        fail()

    assert isinstance(info.value.__cause__, ValueError)


def test_plain_exception_keeps_its_implicit_context():
    """A plain exception raised inside the helper's own `except` shows its context like undecorated code."""

    @raise_location_offset()
    def fail():
        try:
            int("abc")
        except ValueError:
            raise RuntimeError("raised while handling")

    with pytest.raises(RuntimeError) as info:
        fail()

    assert isinstance(info.value.__context__, ValueError)
    assert info.value.__suppress_context__ is False


def test_plain_exception_is_the_very_same_object():
    """The decorator never wraps or copies a native exception."""
    original = ValueError("same")

    @raise_location_offset()
    def fail():
        raise original

    with pytest.raises(ValueError) as info:
        fail()

    assert info.value is original


def test_metadata_preservation():
    """Checks that function signatures/docs survive the decoration process."""

    @raise_location_offset()
    def my_func():
        """Docs."""
        pass

    assert my_func.__name__ == "my_func"
    assert my_func.__doc__ == "Docs."


# -----------------------------------------------------------------------------
# Real location behavior (not mocks): the decorator must point to the call site
# -----------------------------------------------------------------------------

def test_decorated_user_helper_reports_the_call_site_of_the_helper():
    """
    Regression: the decorator used to report one frame too far (the caller's caller). With offset=1 the report
    must point to the function that called the decorated helper.
    """

    @raise_location_offset(offset=1)
    def assert_positive(number):
        if number <= 0:
            raise SimpleException(value=number, expected="strictly positive")

    def business_logic():
        assert_positive(-1)

    def entry():
        business_logic()

    with pytest.raises(SimpleException) as info:
        entry()

    assert info.value.caller_info["function"] == "business_logic"


def test_decorator_offset_two_points_one_frame_further_out():
    """offset=2 is the caller of the function that called the decorated helper."""

    @raise_location_offset(offset=2)
    def assert_positive(number):
        raise SimpleException(value=number)

    def business_logic():
        assert_positive(-1)

    def entry():
        business_logic()

    with pytest.raises(SimpleException) as info:
        entry()

    assert info.value.caller_info["function"] == "entry"


def test_decorator_keeps_the_payload_of_the_original_exception():
    """Only the location changes; the payload is carried over."""

    @raise_location_offset(offset=1)
    def failing():
        raise SimpleException("boom", label="x", value=7)

    with pytest.raises(SimpleException) as info:
        failing()

    assert (info.value.message, info.value.label, info.value.value) == ("boom", "x", 7)


def test_decorator_keeps_the_caught_exception_link():
    """Regression: `raise ... from None` inside the decorator used to wipe the automatic __cause__."""

    @raise_location_offset(offset=1)
    def failing():
        try:
            int("abc")
        except ValueError as caught:
            raise SimpleException("x", exception=caught)

    with pytest.raises(SimpleException) as info:
        failing()

    assert isinstance(info.value.__cause__, ValueError)
    assert info.value.__suppress_context__ is True


# -----------------------------------------------------------------------------
# Coroutine functions
# -----------------------------------------------------------------------------

import asyncio
import inspect


def test_an_async_function_stays_a_coroutine_function():
    """The wrapper of a coroutine function must itself be one, so frameworks still await it."""
    @raise_location_offset()
    async def work():
        return 1

    assert inspect.iscoroutinefunction(work)
    assert asyncio.run(work()) == 1


def test_the_offset_is_applied_to_an_error_raised_in_an_async_function():
    """Regression: a plain wrapper returned the coroutine, so the error escaped later and the offset never applied."""
    @raise_location_offset(offset=2)
    async def fail():
        raise _MockAwareError("trigger")

    with pytest.raises(_MockAwareError) as exc:
        asyncio.run(fail())

    assert exc.value.offset_applied == 2


def test_the_location_points_at_the_awaiting_coroutine():
    """With a real SimpleException: the reported line is the `await`, not the line inside the decorated function."""
    @raise_location_offset()
    async def validate():
        raise SimpleException("bad input")

    async def handler():
        await validate()

    with pytest.raises(SimpleException) as exc:
        asyncio.run(handler())

    assert exc.value.caller_info["function"] == "handler"


def test_a_plain_exception_passes_through_an_async_function_untouched():
    """A native exception keeps its identity, and so does its explicit cause."""
    cause = KeyError("k")

    @raise_location_offset()
    async def fail():
        raise ValueError("native") from cause

    with pytest.raises(ValueError) as exc:
        asyncio.run(fail())

    assert exc.value.__cause__ is cause


def test_the_caught_exception_link_survives_the_shift_in_an_async_function():
    """As in the synchronous wrapper: `raise shifted from shifted.__cause__` keeps the link."""
    low = ConnectionError("low level")

    @raise_location_offset()
    async def fail():
        raise SimpleException("high level", exception=low)

    with pytest.raises(SimpleException) as exc:
        asyncio.run(fail())

    assert exc.value.__cause__ is low
