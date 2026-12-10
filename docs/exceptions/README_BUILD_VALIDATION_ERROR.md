# 🧩 `exception/exceptions/build_validation_error`

**Builds a ready `ValidationError` for a failed callable rule.**

When a value is checked by a rule the caller supplied (a `lambda`, a plain function, any callable that returns a
`bool`), there is no class with a predefined message, unlike a rule that is a class and defines its own
`expected`, `problem` and `how_to_fix` text. `build_validation_error` fills this gap: it takes the failing
callable, reads its name and assembles a structured `ValidationError`, so that nobody has to write the same
diagnostic fields by hand each time a callable-based rule fails.

```python
from simplibs.exception import build_validation_error

def is_even(n):
    return n % 2 == 0

error = build_validation_error(is_even, 7, "number")
error.expected    # -> "value satisfying callable condition 'is_even'"
```

## A note on a builder that does not raise

The function only **returns** the exception and never calls `raise` itself. That keeps the caller's own `raise`
statement as the frame the location lookup sees, so the reported location is the function that raises, with no
offset adjustment needed: `raise build_validation_error(rule, value, "number")`.

---

## 🧭 Table of Contents

* [`build_validation_error`](#build_validation_error)
* [Why it is built this way](#why-it-is-built-this-way)
* [Under the hood](#under-the-hood)
* [Practical usage](#practical-usage)
* [Errors of this function](#errors-of-this-function)

[⬅️ Back to main README](../../README.md#-exceptions--a-shared-tree-of-errors)

---

### `build_validation_error`

Builds, and does not raise, the `ValidationError` for a value that failed a callable rule.

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `rule` | `Callable[[Any], bool]` | | The callable that rejected the value; its `__name__` (or `str(rule)`) goes into the message. |
| `value` | `Any` | | The value that failed. |
| `value_name` | `str \| None` | `None` | The name of the checked value; it becomes the `label`. |
| `context` | `str \| None` | `None` | Extra context for the report. |

**Returns:**
* `ValidationError`: A card that also is a `ValueError` (`exception=ValueError` is set), so `except ValueError`
  still catches it.

**Raises:**
* Nothing of its own: it builds the exception and leaves the `raise` to the caller.

**Example usage:**
```python
from simplibs.exception import build_validation_error

error = build_validation_error(lambda n: n > 0, -5, "count")
error.label                       # -> 'count'
isinstance(error, ValueError)     # -> True
```

[▲ Back to top](#-table-of-contents)

---

### Why it is built this way

* **A builder, not a raiser.** See the note above: the caller's own `raise` stays the frame that is reported.
* **A builder exists only where there is logic.** Not every category has one. This one exists because it
  encapsulates real work, extracting `rule.__name__` (or falling back to `str(rule)`), and not merely forwarding
  arguments into a constructor under different names.
* **Scoped to `ValidationError`.** It lives next to the `ValidationError` family, in
  `exceptions/validations_errors/builders/`, and not in the general `tools/`, because it is bound to one
  exception class and does not operate on exceptions generically.

[▲ Back to top](#-table-of-contents)

---

### Under the hood

```python
def build_validation_error(
    rule: Callable[[Any], bool],
    value: Any,
    value_name: str | None = None,
    context: str | None = None,
) -> ValidationError:
    rule_name = getattr(rule, "__name__", str(rule))

    return ValidationError(
        label=value_name,
        expected=f"value satisfying callable condition '{rule_name}'",
        value=value,
        problem=f"Value failed validation check executed by callable '{rule_name}'.",
        context=context,
        how_to_fix=(
            f"Provide a value that evaluates to True when passed to '{rule_name}'.",
        ),
        exception=ValueError,
    )
```

> 💡 The message names the rule by its `__name__`; a `lambda` is reported as `<lambda>`.

[▲ Back to top](#-table-of-contents)

---

### Practical usage

**Without `build_validation_error`**, every check assembles the diagnostic by hand:

```python
from simplibs.exception import ValidationError

def check(rule, value, value_name=None):
    if not rule(value):
        rule_name = getattr(rule, "__name__", str(rule))
        raise ValidationError(
            label=value_name,
            expected=f"value satisfying callable condition '{rule_name}'",
            value=value,
            problem=f"Value failed validation check executed by callable '{rule_name}'.",
            how_to_fix=(f"Provide a value that evaluates to True when passed to '{rule_name}'.",),
        )

def is_even(n):
    return n % 2 == 0

check(is_even, 8, "number")    # -> None
check(is_even, 7, "number")    # -> raises: a VALIDATION_ERROR card
```

**With `build_validation_error`**, it is one call:

```python
from simplibs.exception import build_validation_error

def check(rule, value, value_name=None):
    if not rule(value):
        raise build_validation_error(rule, value, value_name)

def is_even(n):
    return n % 2 == 0

check(is_even, 8, "number")    # -> None
check(is_even, 7, "number")    # -> raises: a VALIDATION_ERROR card
```

[▲ Back to top](#-table-of-contents)

---

### Errors of this function

It raises **no cards of its own**: it returns a `ValidationError` (`VALIDATION_ERROR`) for the caller to raise.

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../../README.md#-exceptions--a-shared-tree-of-errors)
