from typing import Union, get_origin, get_args, Any
from types import UnionType


def _type_matches(
    value: object,
    typ: type
) -> bool:
    """
    Recursively checks whether a value matches a (possibly parameterized) type.

    Handles:
        - Any                          -> always matches
        - X | Y / Union[X, Y]          -> matches if any member matches
        - tuple[X, ...] / tuple[X, Y]  -> the tuple AND every element against
                                           its member type
        - list[X], dict[K, V]...       -> checked only against the origin
                                           container, not the inner types
        - plain types                  -> standard isinstance check
    """

    # 1. Any takes precedence — always matches, no further check needed
    if typ is Any:
        return True

    # 2. Handle parameterized types
    origin = get_origin(typ)
    if origin is not None:

        # 2.1 Recursively check a union type
        if origin is UnionType or origin is Union:
            return any(
                _type_matches(value, arg)
                for arg in get_args(typ)
            )

        # 2.2 A tuple is checked together with its elements: `problem = ("ok", 1)` must not pass as `tuple[str, ...]`
        if origin is tuple:
            if not isinstance(value, tuple):
                return False
            args = get_args(typ)
            if len(args) == 2 and args[1] is Ellipsis:
                return all(_type_matches(item, args[0]) for item in value)
            # `tuple[()]` has no args at all; a fixed shape such as `tuple[str, int]` must match item by item
            return len(args) == len(value) and all(_type_matches(item, arg) for item, arg in zip(value, args, strict=True))

        # 2.3 Check any other parameterized type against its origin container only
        # noinspection PyTypeChecker
        return isinstance(value, origin)

    # 3. Handle a plain, non-parameterized type
    return isinstance(value, typ)


_DESIGN_NOTES = """
# type_matches

## Purpose
A recursive replacement for plain `isinstance()`, needed because `isinstance`
cannot handle two type shapes that are common in `SimpleExceptionData`'s
annotations:

    isinstance(val, str | UnsetType)   # TypeError-free, but doesn't recurse
                                        # into union members the way this
                                        # function's callers need
    isinstance(val, tuple[str, ...])   # TypeError: isinstance() argument 2
                                        # cannot be a parameterized generic

`type_matches` normalises both cases into a single, always-callable check —
used by `check_children_class_attributes` to validate subclass attribute
types against the schema declared in `SimpleExceptionData`.

## Processing flow

### Step 1 — Any
`Any` is the explicit escape hatch: if the parent annotation says `Any`,
no value could ever fail the check, so it returns `True` immediately without
inspecting `origin` at all.

### Step 2 — parameterized types (origin is not None)
`get_origin(typ)` returns `None` for plain types (`str`, `int`, custom
classes) and something non-`None` for parameterized ones — `types.UnionType`
for `X | Y`, `typing.Union` for `Union[X, Y]`, `tuple` for `tuple[str, ...]`,
`list` for `list[int]`, and so on.

#### Step 2.1 — unions
For `X | Y` (PEP 604) or `Union[X, Y]`, the function recurses into
`get_args(typ)` — the individual member types — and matches if *any* one of
them matches. This is what makes `str | UnsetType` actually validate `str`
**and** `UnsetType` correctly, instead of being skipped entirely (which is
what a naive `get_origin(typ) is None` guard used to do before this function
existed).

#### Step 2.2 — tuples
A `tuple[X, ...]` is checked as a whole: the value must be a tuple and every element must match `X` (recursively, so
`tuple[type[Exception] | Exception, ...]` works). A fixed shape such as `tuple[str, int]` must also have the same
length. This closes a gap of the subclass guard: `problem = ("ok", 1)` used to pass the declaration (only the container
was checked) and then crashed with a `TypeError` at the first instantiation, which is exactly the late failure the
guard exists to prevent. `tuple[()]` (no args) accepts only the empty tuple.

#### Step 2.3 — other parameterized generics
For anything else with a non-`None` origin (`list[int]`, `type[Exception]`, `dict[...]`), only the origin container is
checked — `isinstance(value, list)`, not "is every element an int?". This is a deliberate boundary: no field of
`SimpleExceptionData` uses such a type with content that could be mistyped in a subclass, and `type[Exception]` can
only be checked as "is a class" anyway. The function confirms *shape*, and for tuples also the *elements*.

`# noinspection PyTypeChecker` suppresses a static-analysis warning on this
line — `origin` is typed as `type | None` from `get_origin`'s signature, but
step 2's `if origin is not None` already guarantees it's a concrete type by
the time `isinstance` is called. The type checker can't see that guarantee
because it only tracks types by declaration, not by the narrowing already
performed a few lines above.

### Step 3 — plain types
If `origin` is `None`, `typ` is a plain, non-parameterized type (`str`,
`int`, a custom class) — a direct `isinstance(value, typ)` is safe and
sufficient.

## Notes
- The function is pure and side-effect-free — same inputs always produce the
  same output, making it easy to reason about and safe to call repeatedly
  (e.g. once per attribute in `check_children_class_attributes`).
- Recursion depth is bounded by how deeply nested the annotation itself is —
  in practice, one level (a union of at most a couple of parameterized
  members) for every field currently defined on `SimpleExceptionData`.
"""