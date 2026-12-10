import json


def logfmt_value(text: str) -> str:
    """Returns `text` as a valid logfmt value: bare when that is unambiguous, otherwise double-quoted.

    A value is written bare only when it is non-empty and contains no whitespace, no `=`, no `"`, no backslash
    and no control or non-printable character. Everything else (including the empty string) is wrapped in double
    quotes with JSON-style escaping (`\\"`, `\\\\`, `\\n`, ...), which is exactly what logfmt parsers expect.

    Args:
        text: The already prepared display text of one value.

    Returns:
        The token to place right after `key=`.
    """
    if text and not any(char in '="\\' or char.isspace() or not char.isprintable() for char in text):
        return text
    return json.dumps(text, ensure_ascii=False)


_DESIGN_NOTES = """
# logfmt_value

## Purpose
Single place that decides how a value is written in `LOG` mode, so that every printer produces output a real
logfmt parser reads back correctly (`key=value key2="value with spaces"`).

## Why not `repr()`
Earlier log output used Python `repr`, which wraps strings in *single* quotes. Logfmt does not treat single
quotes as quoting characters, so `message='Cannot parse age'` was split by parsers at every space into
`message='Cannot`, `parse`, `age'`. Values such as lists (`value=[1, 2]`) had no quotes at all, and a truncated
value was wrapped twice. The rules below fix all of that.

## Rules
1. **Bare** when non-empty and free of whitespace, `=`, `"`, backslash and control/non-printable characters
   (identifiers, numbers, simple names stay readable and greppable: `error=PARAM_ERROR`).
2. **Quoted** otherwise, using `json.dumps(..., ensure_ascii=False)`: the double quote, the backslash and control
   characters (newline, tab, ...) are escaped, non-ASCII text stays readable (UTF-8).
3. **Empty string** is always quoted (`message=""`), because a bare empty value is ambiguous.
4. A Windows path is quoted (it contains backslashes), so it round-trips through any parser.

## Contract with the printers
Callers pass the *display text* (already flattened and, if needed, truncated) and get exactly one token back.
Quoting happens once, last: truncation markers are part of the text, never a second layer of quotes.
"""
