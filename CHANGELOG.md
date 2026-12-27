# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

---

## [1.5.1] - 2026-12-27

### 🐛 Fixed

* **Pyright / Pylance no longer report `raise ParamError(...)` as `Invalid exception class`.** `__new__` of
  `SimpleException` was annotated as returning `SimpleExceptionProtocol`, which does not derive from `BaseException`.
  This affected every exception class of the library and every subclass of it.
* **`raise error.with_location_offset(...)` and `raise error.with_exception(...)` pass type checking** (mypy and
  Pyright). All three now return `Self`, so the result keeps the class of the error.
* **A `ParamError` can be assigned to `SimpleExceptionProtocol`** in code checked by mypy.

Nothing changes at run time.

---

## [1.5.0] - 2026-12-26

### ✨ Added

* **`assert_exception_origin()`** in `simplibs.exception.testing`: a static check of a whole library that every error
  card, and every `validate_call` / `validate_dataclass`, carries the marker class of the library, and that each
  `error_name` is a literal in `UPPER_SNAKE` ending with `_ERROR`. A prefix of the names is checked only when `prefix=`
  is given. All problems are reported in one `AssertionError` with file and line.

---

## [1.4.0] - 2026-12-25

### ✨ Added

* **`with_exception()`**: a new method of `SimpleException` (and of `SimpleExceptionProtocol`). It returns a copy of
  an existing error that can also be caught as the given exception classes, typically the marker class of a library,
  for an error that was created elsewhere. `exception=` could add parents only while the error was being created.
  Text, fields, location, notes, cause and traceback are kept, the original is not changed, and the copy survives
  `pickle` and `copy`.

---

## [1.3.0] - 2026-12-12

### 🐛 Fixed

* **Type checking for users of `py.typed`**: `exception` and `get_location` are read-only properties in
  `SimpleExceptionDataProtocol` (they were writable attributes). A writable protocol member is invariant, while the dataclass stores the narrower,
  normalized form, so a `ParamError` did not satisfy its own protocol. In user code checked by mypy this reported
  `Invalid self argument` on `error.to_dict()` / `error.to_json()` and `incompatible type "ParamError"` on
  `PRETTY.render(error)` and in every custom mode. Nothing changes at run time.
* **An error report no longer fails because of the thing it reports.** A `value` whose `__repr__` raises (or returns
  a non-string), or a caught exception whose `__str__` raises, used to make the constructor raise that unrelated error
  and hide the real one. The text is now taken through the new `safe_text` printer helper and such an object is shown
  as `<repr() of TypeName failed: ErrorName>`. The same holds for `to_debug_dict()`. A caught exception that is falsy
  (`__bool__` returns False, or raises) is now rendered as well.
* **`to_json()` always returns valid JSON.** A `value` with non-string dictionary keys (tuples), a self-referencing
  structure, or `NaN` / `Infinity` raised `TypeError` / `ValueError` (or, for `NaN`, produced output that strict
  parsers reject). Such a `value` is now written as its `repr()` text; every other value is written as before.
* **Errors with an unpicklable `value` survive `pickle`, `copy` and `deepcopy`.** A lock, a lambda or an open file as
  `value` made the whole error unpicklable, so an error raised in a `ProcessPoolExecutor` worker arrived in the parent
  as a `PicklingError` that hid the real problem. Now only `value` degrades to its `repr()` text (the rendered message
  already shows it); a picklable `value` is never touched.
* **The subclass guard checks the elements of a tuple.** `problem = ("ok", 1)` used to pass the class definition and
  crash with a `TypeError` at the first instantiation; it is now rejected at the `class` statement, as the guard
  promises. `tuple[X, ...]` is checked item by item (also for unions such as `type[Exception] | Exception`).
* **`ONELINE` is one line.** A line break inside a `message`, `label`, `expected`, a `problem` or `context` given as a
  string, or the `repr` of a value (a DataFrame, an ORM row) went straight into the output, although the mode promises
  one row. Every kind of line break (`\n`, `\r`, `\x0b`, `\x0c`, NEL, the Unicode separators) is now replaced by a
  single space, empty lines are dropped, and text without a line break is left untouched.
* **Bare `SimpleExceptionData` reports where it was created.** It used to collect its frame chain at the first read of
  `caller_info`, so the result depended on who read it first and by default pointed into the library
  (`SimpleExceptionData.py: caller_info`). It now resolves its options and captures the chain in `__post_init__`, with
  the same blacklist merge an exception uses. The documented guarantee ("never depends on the stack of whoever reads the
  property later") now holds for it too. Creating bare data costs one stack walk (about 20 to 50 µs); pass
  `get_location=False` for data that never shows a location.
* **`GET_LOCATION = False` mutes bare data as well.** Their default was a hard `True`; it is now "not set" and resolves
  through the same levels as an exception (the call, a default declared on the class, the settings). The library's
  own internal error deliberately ignores the mute and always shows where the library was misused.
* **A `get_location` or `oneline` declared on a subclass is no longer ignored.** The subclass guard validated
  `class Flat(SimpleException): oneline = True` and `get_location = 2`, and the constructor then silently replaced them
  with `False` and the settings value, although the README promises that the defaults a subclass declares are never
  lost. The order is now: the value of the call, the class default, the settings.
* **`with_location_offset()` works for a subclass with its own `__init__`.** The clone was built by calling the
  constructor with the keyword arguments of `SimpleException.__init__`, which failed for another signature. It is now
  a copy of the state (the way `copy` and pickle build one): no constructor call, `add_note` notes are kept, and `value`
  stays the very same object.
* **`@raise_location_offset` works on `async def`.** It wrapped a coroutine function in a plain wrapper, so the error
  was raised later outside its `try` and the offset silently never applied. A coroutine function now gets an `async`
  wrapper and the location points at the line with the `await`. Generators and async generators are not wrapped
  (documented).
* **A clearer chain for the internal error of incompatible exception types.** `exception=(OSError,
  UnicodeDecodeError)` and the like raise the internal error `from` the original `TypeError` (an explicit `__cause__`
  and an "Intercepted exception" block instead of "During handling of the above exception").

### ✨ Added

* `safe_text(value, *, as_repr=False)` in `simplibs.exception.modes.printers`: `str()` / `repr()` that never raises,
  for the printers of your own custom modes (documented in `README_CUSTOM_MODES.md`).

### 🔄 Changed

* `SimpleExceptionData.get_location` defaults to `None` ("not set", resolved while the object is created) instead of
  `True`; a created object always holds an `int` or a `bool`. The `oneline` parameter of `SimpleException` is
  `bool | None = None` so that a class default can apply. The internal `process_get_location` takes the instance as its
  first argument.

### 📋 Improved

* **Layer test enabled**: `tests/test_architecture.py` checks the order `protocols < modes < core < exceptions < tools
  < testing` (it used to be skipped because `LAYERS` was empty). The two imports that go from `modes` up into `core`
  are listed with their reason; a new upward import, or an exception that is no longer used, fails the test.
* **Typing contract test**: `tests/integration/test_typing_contract.py` runs `mypy --strict` over the everyday use shown
  in the README (skipped when mypy is missing; `mypy` joined the `dev` extra).
* **Documentation matches the code**: the settings notes no longer claim that modes never read the settings
  (`print_value_with_type` does, through a lazy import); `MESSAGE_MODE` is described as requiring a `ModeBase`
  instance; `SimpleExceptionData` is no longer called frozen; a stale `_get_location` remark was removed; the
  `core` notes explain the layers and the two upward imports.
* Removed an unused import (`UnsetType`) from `SimpleExceptionProtocol.py`.

---

## [1.2.0] - 2026-12-10

### 🐛 Fixed

* **Exceptions are hashable again**: `SimpleExceptionData` and the internal error family were plain
  `@dataclass`es, which generated value-based `__eq__` and set `__hash__` to `None`. Exceptions could not be
  put into a `set`, used as a `dict` key or passed to `functools.lru_cache`, and two errors with the same payload
  compared equal. All four dataclasses now use `eq=False` (standard identity equality and hashing).
* **Shared exceptions no longer all print `ERROR`**: every class of the `exceptions/` tree now ships its own
  default `error_name` (`PARAM_ERROR`, `NOT_FOUND_ERROR`, ...). See *Changed* for the naming convention.
* **`Kwargs` raised the wrong kind of error**: a malformed `Kwargs(...)` is a bad parameter, not a settings
  problem. It now raises `ParamError` instead of `SimpleExceptionSettingsError`.
* **Testing helpers survive `python -O`**: the 20 plain `assert` statements in the testing package were stripped
  by `-O`, which silently turned the helpers into no-ops. They now raise `AssertionError` explicitly (same
  messages, same exception type).
* **`build_validation_error`** is annotated as returning `ValidationError` (it returned `Exception`).

* **Wrong location when the project lives in a directory called `simplibs/`**: the ecosystem was hidden by
  looking for `simplibs/` anywhere in the file path, which also swallowed the user's own frames. The report then
  fell back to the outermost frame (the program entry point). The ecosystem is now hidden by **module name**
  (`simplibs`, `simplibs.*`), so user code is never hidden by accident. Code run from `exec`, `<string>` or the
  REPL is visible too (a blanket `"<"` filter used to hide it).
* **Better fallback**: when every frame is excluded, the *nearest* frame is reported instead of the outermost one.
* **`@raise_location_offset` reported one frame too far** (the caller's caller instead of the caller of the
  decorated helper). The location is now picked from the frame chain captured at creation, so the offset helpers
  no longer depend on where in the stack they are applied. The previous tests used a mock and could not see this.
* **`bool_or_exception` shifted explicit locations by one frame**: it added `+1` to `get_location` although its own
  frame is already hidden, so `get_location=1` landed one frame further than the default, and (because `bool`
  is an `int`) `False`/`0` became `1`, silently re-enabling a muted location. The value is passed through untouched.
* **`skip_locations` grew with every `with_location_offset` clone** (4 -> 8 -> 12 entries). The merge is
  idempotent and de-duplicated now.
* **Patterns with Windows backslashes did not match on Linux/macOS**: `Path.as_posix()` only converts backslashes
  on Windows. Paths are normalized with a plain `replace("\\", "/")` on every OS.
* **A negative per-call `get_location`** silently selected an arbitrary (outermost) frame. It is treated like any
  other invalid per-call value and falls back to the configured default.

* **Wrong location of internal errors**: `SimpleExceptionInternalError` (and its settings/mode variants) never merged
  the system blacklists, so every internal error reported a line inside the library (`SimpleExceptionData.py:
  caller_info`). They now point to the code that triggered them (for example the line that assigned an invalid setting).
* **Unreadable crash for invalid `exception=` values**: strings, numbers or tuples crashed `__new__` with a bare
  `TypeError` (metaclass conflict) while `__init__` silently ignored them. Both phases now share one normalizer;
  unusable values are ignored consistently.
* **Dynamic class had the wrong identity**: tracebacks named it
  `simplibs.exception.core._helpers.lifecycle.new_method.add_exception_type.ParamError`. It now keeps the
  `__module__` and `__qualname__` of the real class.
* **Inheritance-order trap**: `exception=(Exception, ValueError)` raised an MRO `TypeError`. Redundant superclasses
  are removed during normalization.
* **Exceptions with injected types could not be pickled**: an error built with `exception=...` has a class created at
  runtime, which Python cannot find by name, so it failed with `PicklingError`. In `ProcessPoolExecutor`,
  `multiprocessing`, joblib or Celery the parent received that generic error instead of the real one. The exceptions now
  define `__reduce__`/`__setstate__`: the real class and the injected types are rebuilt on the other side, the state
  (fields, text, location, caught exception, `__cause__`) is restored as it was, and types that cannot be found by name
  are dropped instead of failing the whole error. `copy` and `deepcopy` use the same recipe.
* **Internal errors came back from `pickle` with a different text**: the default recipe rebuilt them with the rendered
  text as their first field (`SimpleExceptionInternalError`, `...SettingsError`, `...ModeError`).
* **`LOG` mode was not valid logfmt**: values were written with Python `repr()` (single quotes), which logfmt parsers do
  not treat as quoting, so every value containing a space (`message='Cannot parse age'`) was split into bogus tokens;
  lists (`value=[1, 2]`) had no quotes at all, and a truncated value was wrapped in two layers of quotes. Values are now
  bare when unambiguous and double-quoted with JSON-style escaping otherwise, quoted exactly once (after truncation).
  **The output format of `LOG` changed** (`error='PARAM_ERROR'` is now `error=PARAM_ERROR`,
  `message='x y'` is now `message="x y"`); anything that parses these rows with a real logfmt parser now gets
  correct fields instead of garbage.
* **The root cause disappeared from `ONELINE` and `LOG`**: a caught exception passed as `exception=e` was only shown by
  `PRETTY` and `SIMPLE`. `ONELINE` now appends `Intercepted exception (Type): <message flattened>` and `LOG`
  adds `intercepted_exception=<Type>` and, when it has one, `intercepted_message=<message>`. `how_to_fix` stays
  out of both on purpose (static guidance that would repeat in every record). The documentation that contradicted
  itself on this point (omitted vs. pruned to the class name) was aligned.
* **`@raise_location_offset` dropped the caught-exception link** (`raise ... from None` also wiped `__cause__`).
* **`@raise_location_offset` wiped the explicit cause of plain exceptions**: a native exception passing through the
  decorator was re-raised with `raise e from None`, which erased a `raise ... from other` made inside the decorated
  function and hid its context. Native exceptions are now re-raised with a bare `raise` (the same object, with its
  traceback, cause and context untouched; the wrapper shows up in the traceback once instead of twice).
* **`py.typed` was missing from the wheel**: the marker file existed in the source tree, but without a `package-data`
  section it was not packaged, so type checkers ignored the installed package. The section and the
  `Typing :: Typed` classifier are in place now.

### ✨ Added

* **Pickle support** (`simplibs.exception.core._helpers.lifecycle.pickling`: `reduce_exception`, `rebuild_exception`,
  `restore_exception_state`) with a documented safety net, see `docs/README_EXCEPTION.md`.
* **`logfmt_value`** (in `simplibs.exception.modes.printers`): the single routine that writes a value as a valid logfmt
  token; documented for authors of custom log modes.
* **`exception=` accepts a tuple/list** of classes and one caught instance (`exception=(SimplibsValidationError, e)`),
  so one error can be caught by several unrelated types at once. This is the basis for **per-library marker
  classes**: one tiny `class MyLibraryError(Exception): pass` per library instead of a whole parallel tree of
  exception classes (see `docs/README_EXCEPTION.md`).
* **A caught instance becomes the `__cause__` automatically** (the effect of `raise ... from e`, plus the new
  error stays catchable as the original type). An explicit `raise ... from None` at the raise site still wins.
* **Impossible combinations fail clearly**: builtin exceptions with different C-level layouts
  (`OSError` + `UnicodeDecodeError`) or a type derived from the raised class raise a `SimpleExceptionInternalError`
  that names the class and the types.
* **`SimpleExceptionSettings.SHOW_INTERNAL_FRAMES`** (default `False`): a developer switch for people building
  simplibs libraries. With `True`, frames of other simplibs libraries are not hidden, so an error raised inside
  library A points to the line inside A. The exception machinery (`simplibs.exception`) stays hidden either way.
* **`module:<name>` patterns** in `LOCATION_BLACKLIST` and `skip_locations` (match a module and its sub-modules by
  name), next to the existing path fragments.
* **`SimpleExceptionSettings._ECOSYSTEM_BLACKLIST`** (read-only): the layer of the system blacklist that hides the
  rest of the ecosystem and is skipped by `SHOW_INTERNAL_FRAMES`.
* **A class-level `exception` default may be a tuple of classes** (`class LibraryParamError(ParamError): exception =
  (LibraryError, ValueError)`), next to a single class. A library can declare its marker once on a base class instead
  of passing it at every raise; the tuple is merged with the per-call value like any other. A caught instance is still
  not accepted as a class-level default (every error of the class would share it).

### 🔄 Changed

* **The class-level `exception` default is merged with the per-call value, not replaced by it.** A subclass that
  declares `exception = ValueError` stays catchable as `ValueError` when a call adds another type. Code that relied on
  a per-call value *replacing* the default sees one more base class (it only widens what can be caught).
* **Stored `exception` attribute:** one value stays as before (class or instance); several values are stored as a
  tuple. `_dynamic_cls_cache` keys are now `(host class, *types)`.
* **Location is resolved from a stored frame chain.** The exception collects the chain of relevant frames once, when
  it is created (previously it already read the stack at creation, but kept a single frame). `get_location` is an
  index into that chain and `with_location_offset` hands the same chain to its clone (no second stack walk).
  `extract_caller_info` was replaced by `collect_frames` (internal helper, not part of the public API).
  The private slot `_cached_caller_info` became `_location_frames`.
* **`_SYSTEM_BLACKLIST` is now `("<frozen", "module:simplibs.exception")`** and `LOCATION_BLACKLIST` defaults to
  `()` (it used to repeat the system entries). Anything that assigned `LOCATION_BLACKLIST` explicitly keeps working.
* **`error_name` convention is `UPPER_SNAKE_CASE`** everywhere. The internal errors changed from
  `INTERNAL ERROR`, `SETTINGS ERROR`, `MODE ERROR` to `INTERNAL_ERROR`, `SETTINGS_ERROR`, `MODE_ERROR`;
  documentation examples were aligned. **This is visible in the rendered output** of those errors.
* **pytest 9+ is the declared requirement of the testing toolkit.** New optional extra `testing`
  (`pip install "simplibs-exception[testing]"`); the `dev` extra now requires `pytest>=9.0` (the built-in
  `subtests` fixture is no longer a separate plugin).
* **Importing `simplibs.exception.testing`** without a suitable pytest raises a clear `DependencyError` with
  install instructions instead of a bare `ModuleNotFoundError`.
* **`SimpleExceptionDataProtocol.exception`** is typed `type[Exception] | Exception | tuple[...] | None` (a caught
  instance and tuples are accepted); the class-level annotation of `SimpleExceptionData.exception` is
  `type[Exception] | tuple[type[Exception], ...] | None`.
* **`assert_class_defaults` compares leniently by default** (`exact_match=False`, was `True`), like every other
  helper of the testing toolkit: a class default only has to be contained in the value of the instance. It can only
  make an assertion pass that failed before, never the other way round; pass `exact_match=True` for strict equality.
  `assert_exception_class` is not affected (it passes its own flags).
* **`ONELINE` labels are single-spaced** (`Message: text | Expected: x | Got: 5 (int)`). The mode used the padded
  prefixes of the multi-line modes (`Message:   `, `Got:       `), which line values up in a column that a single line
  does not have, while the docstring of the mode and the documentation always showed one space. The four
  printers get compact prefixes from `ONELINE`; `PRETTY`, `SIMPLE` and `LOG` are unchanged.
* **Internal module path:** the folder `modes/printers/hepl_info_multiline` (a typo) is now `help_info_multiline`.
  It holds `print_how_to_fix` and `print_intercepted_exception`, which are re-exported by `modes.printers` as before;
  only code that imported from the old path (not documented) has to follow.
* **`dev` extra** also installs `pytest-cov`; `pyproject.toml` got the coverage settings, `-rs` in `addopts`,
  `norecursedirs` and the Python 3.14 classifier, as the guide's template has them.

### 🗑️ Removed

* **`SimpleExceptionData.intercepted_exception`**: the field was declared, documented and serialized but never
  assigned anywhere (the modes read `exception` instead). `to_debug_dict()` still reports the key, now computed
  from `exception` when it holds a caught instance (`"ClassName: message"`).
* **`SimpleExceptionSettingsProtocol`**: unused and outdated (it described `DEFAULT_*` names that no longer
  exist).
* **Code that could never run**, found while bringing the coverage to 100 %: the `pass` after the docstring of
  `ModeBase._render`; the `isinstance(str(exc), str)` and `isinstance(repr(exc), str)` checks of
  `assert_class_interface` (Python itself raises `TypeError` for a `__str__` or `__repr__` that returns anything but a
  str, so the check could not fail; both steps remain as subtests that prove the call works); and the second type
  check of `assert_function_raises`, which repeated the hard stop right above it. A passing check of the exception
  type therefore no longer adds a `test_exception_type` line to the verbose report.

### 📋 Improved

* **Tests**: error-name convention, identity/hashing (data, exception, internal family), the `require_pytest`
  guard, a scan that forbids plain `assert` in library code, the comparison flags of `assert_exception_class` (friendly
  substring default, strictness on request), and the
  explicit-empty-string behavior of the normalizers.
* **Housekeeping**: remaining Czech comments translated to English, `tests/modes/test_online.py` renamed to
  `test_oneline.py`, `_type_matches` no longer re-exported by `lifecycle`, and the empty-string behavior of
  `normalize_string(s)` (explicit blanking of a class default) is documented.
* **Tests of this round**: `test_collect_frames` no longer assumes that every frame of the stack has a path ending in
  `.py` (a run started through `runpy`, such as `pytest.exe`, has `<frozen runpy>` frames); the zero-crash branch of
  `collect_frames`, the class-level tuple default (normalizer, subclass check, catching, pickling), the decorator with
  plain exceptions and the lenient defaults of `assert_class_defaults` are covered.
* **Documented**: an empty expectation (`None`, `""`) always passes in the default and `startswith` modes of the
  field comparison; only `exact_match=True` can assert that a field is empty. The documentation of
  `@raise_location_offset` shows the real code again, and mentions of the old `pytest-subtests` plugin were removed.
* **Tests follow the structure of the guide**: every test file carries the name of the file it tests, with the letter
  case and the leading underscores of the source (`test_SimpleException.py`, `test__type_matches.py`, `test_LOG.py`),
  and the folders mirror the source folders (`_utils`, `_validations`, `help_info_multiline`). Five tests that belong
  to no single source file moved to `tests/integration/`. `tests/protocols/` tests the three protocols against the real
  classes (the fields of the dataclass, the constructor parameters, the signature of `render`), so a contract cannot
  drift from the class unnoticed.
* **`test_public_api.py` and `test_architecture.py`** are filled in and current: the 28 public names, the
  sub-packages and their `__all__`, the origin of every re-exported name, and the architecture rules of the guide
  (`DEFINITION_FILES` included). The layer check stays off with a reason: `core` and `modes` import each other.
* **`_DESIGN_NOTES`** for `core/__init__.py` and the three protocols; two test files that had been pasted twice
  (`test_print_expected.py`, `test_print_how_to_fix.py`) hold each test once.
* **Documentation brought in line with the code**: the main README follows the structure of the guide (the promise,
  the philosophy, the four-level Quick Start, one section per folder with a complete table of its names, the table of
  all errors, the related libraries) and every example in it runs as written, with its results checked; the card
  that opens it and the `Level` outputs come from a real run (the file line used to read `File: main.py | Line: 42`).
  The code copies in the helper READMEs are the real code of the sources again (15 had drifted: for example
  `to_debug_dict`, `@dataclass(eq=False)` of the internal errors, the import in `bool_or_exception`), the sample
  outputs of the modes show `ERROR` instead of the placeholder `ERROR NAME`, `LOG` is described as `key="value"`,
  and the broken link to the builder README is fixed. `docs/protocols/README_PROTOCOLS.md` describes the three
  protocols, and every markdown file is stored with LF line endings and a final newline.
* **The READMEs of `core/`, `exceptions/` and `tools/` follow the structure of the guide** (a first line naming the
  folder, a table of contents, one card per element with parameters, returns, raises and an example, the reasons it
  is built this way, the real code, a practical usage, the errors of the package, and a link back to the main README
  with an anchor). All their examples run as written and their results are checked. Facts that had drifted were
  corrected: the runtime hybrid classes carry the name of their real class (`SimpleException_ValueError` was an
  older wording), `to_dict()` drops only an unset `value` (the other fields that were not given are `None`), the
  counter in `[truncated, N chars]` is the number of cut-off characters, and the location of a bare
  `SimpleExceptionData` is not hidden from the frames of the library (that is done by `SimpleException`).
* **The READMEs of `modes/` and `testing/` follow the structure of the guide** (a first line naming the folder, a table of contents, one card per
  element, the real code, examples that run, the errors of the package, and a link back to the main README with an anchor). The examples of `testing/` are
  complete test files that were run under pytest 9, and the console output in them comes from that run (the line `test_exception_type`, which the
  code no longer produces, is gone). Facts that had drifted were corrected: the example of `exceptions_bulk_test` imported from `_core_logic`, a module that
  no longer exists, and the examples of the orchestrators stood on internal error classes, so they now use the public `ParamError` and `SimpleError`;
  `intercepted_exception` was listed as an attribute of the data (it is the field `exception`), `print_value_with_type` was said to return `None` for
  `None` (only `UNSET` does), and the attribute table of `modes/` now lists `get_location`, `skip_locations` and `oneline`. `README_MAYBE_SUBSET.md` was
  renamed to `README_MAYBE_SUBTEST.md`, after the function `maybe_subtest`.
* **The design notes of the printers (`_DESIGN_NOTES`) describe what the code does.** They still described a log format made with `repr()` / `!r`, with the
  message of a caught exception left out; the log mode writes logfmt tokens made by `logfmt_value` and keeps `intercepted_message`. A second, leftover
  `_DESIGN_NOTES` block ("Mixin") in `print_value_with_type` was removed, and a docstring example of a truncated value no longer shows a closing quote that the output
  does not have. Only comments and docstrings changed; the behaviour is the same.
* **Coverage of lines and branches is 100 %** and enforced (`fail_under = 100`): new tests for an empty frame chain, a
  failing merge of the skip rules in the internal error, a type that cannot be found again by name when pickling,
  the failing `str()` smoke checks of `assert_class_constructor`, the failing serializers in `assert_class_interface`
  and the `oneline` comparison in `assert_exception_fields`.

---

## [1.1.5] - 2026-11-17

### 🐛 Fixed

* **`assert_function_raises` in `verbose=True`**: a function that raised nothing ended in a confusing
  error from an empty `pytest.raises` context. It now stops with a clear `[Framework Guard]` message
  that names the called arguments.
* **`exceptions_bulk_test` tuple items without parameters**: `(ExceptionClass, func)` could never pass,
  because the missing parameters were handed over as `UNSET`, which `process_params` always rejected.
  It now calls the function without arguments. The documented example with `{"strict": True}` is
  corrected to `Kwargs(strict=True)` (a plain `dict` is a positional value). A callable without
  `__name__` (a `partial`, an instance) no longer fails when the test name is built.
* **`assert_class_inheritance`**: passing something that is not a class raised `TypeError` from
  `issubclass`; it is now a failed check with a message.

### 🔄 Changed

* **Failure messages**: the plain `assert` statements of the testing package carried no message, and
  pytest does not rewrite asserts of an installed package, so they failed with an empty text. Every
  such failure now names the field, the expected value and the actual value (`compare_strings`,
  `compare_values`, `assert_exception_fields`, `assert_function_callable`, `assert_function_raises`,
  `assert_class_inheritance`, `assert_class_interface`). `compare_strings` and `compare_values` take an
  optional keyword-only `field=` for the message; existing calls are unaffected.

### 📋 Improved

* **Tests**: new tests for the no-exception guard, tuple items of `exceptions_bulk_test` and the failure
  messages.
* **Documentation**: corrected design notes (a local variable that shadowed the `expected` parameter, a
  reference to the non-existent `generate_bulk_tests`, a leftover non-English word, the constructor
  docstring) and short notes in the testing READMEs.

---

## [1.1.4] - 2026-10-11

### 🐛 Fixed

* **Dynamic MRO Injection of `OSError` Family**: Raising a `SimpleException` (or any subclass)
  with `exception=` set to a type with its own C-level layout (`OSError`, `FileNotFoundError`,
  `NotADirectoryError`, `PermissionError`, ...) failed with
  `TypeError: Exception.__new__(X) is not safe, use OSError.__new__()`.
  `SimpleException.__new__` now looks up the allocator in the MRO of the resolved dynamic class
  (`super(SimpleException, resolved_cls)`) instead of the original class. Behaviour for exceptions
  without an injected type, and for types sharing the plain `BaseException` layout
  (`ValueError`, `KeyError`, ...), is unchanged.

### 📋 Improved

* **Test Coverage**: Added a parametrized matrix test verifying `except` / `isinstance()`
  compatibility for foreign exception types, instance flattening, class-level `exception`
  defaults and `with_location_offset()` cloning.

### ℹ️ Notes

* For injected `OSError`-family types, `errno`, `strerror` and `filename` remain `None`,
  because initialization is handled by `SimpleException.__init__`.

---

## [1.1.3] - 2026-09-24

### ✨ Added

* **`compare_values` Assertion Utility**: Introduced a generic value comparison 
  engine (`simplibs.exception.testing.asserts.fields._utils.compare_values`) 
  featuring explicit IEEE 754 NaN handling (`float('nan') == float('nan')`). 
  Integrated into `assert_exception_fields` to ensure deterministic validation 
  of exact exception payloads (`exc.value`).

---

## [1.1.2] - 2026-09-23

### ✨ Added

* **Re-exported Builder Utility**: Direct re-export of `build_validation_error` 
  in the top-level package namespace (`simplibs.exception`), allowing rule validation 
  builders to be accessed directly alongside exception classes.

---

## [1.1.1] - 2026-09-23

### 🔄 Changed

* **Top-Level Exception Re-exports**: Updated the root `__init__.py` to re-export the 
  entire set of categorized domain exceptions (`SimpleError`, `ValidationError`, 
  `ParamError`, `StateError`, `InitializationError`, `ConfigurationError`, `ResourceError`, 
  `NotFoundError`, `AlreadyExistsError`, `AccessError`, `OperationError`, `ConversionError`, 
  `DependencyError`).
* **Flat API Consistency**: Standardized the public export contract (`__all__`) 
  at both the root level and the `simplibs.exception` package level, allowing consumers 
  to import standard exceptions directly from the framework root without requiring 
  internal sub-module paths.

---

## [1.1.0] - 2026-09-23

### ✨ Added

* **Shared Exception Library**: Introduced a new `exceptions` package containing a categorized tree of
  general-purpose exceptions (`SimpleError` as the root, plus `ValidationError`, `ParamError`,
  `StateError`, `InitializationError`, `ConfigurationError`, `ResourceError`, `NotFoundError`,
  `AlreadyExistsError`, `AccessError`, `OperationError`, `ConversionError`, `DependencyError`).
  These are meant to be imported directly by any `simplibs` library instead of each library
  redefining its own equivalent exception.
* **`build_validation_error`**: New factory function under `exceptions.validations_errors.builders`
  that builds a structured `ValidationError` for a failed user-supplied callable rule (lambda or
  function), automatically extracting the callable's name into the diagnostic message.

### 🔄 Changed

* **`_SYSTEM_BLACKLIST`**: Broadened from `("<", "simplibs/exception")` to `("<", "simplibs/")`, so the
  location scanner now automatically excludes the internals of every `simplibs` library from caller
  detection, not just `simplibs-exception` itself. This applies both to the class default and to
  `SimpleExceptionSettings.reset()`.

---

## [1.0.2] - 2026-09-07

### 🐛 Fixed

* **`maybe_subtest` Return Type Annotation**:
Updated the public return type hint of `maybe_subtest` from `Iterator[Any]` to `AbstractContextManager[Any]`.
This resolves static inspection errors (`PyTypeChecker`) in external packages and dependent test suites consuming `maybe_subtest` within `with` blocks.
An internal `# noinspection PyTypeChecker` was applied strictly to the helper's definition to account for Python's `@contextmanager` generator dualism while delivering a clean, fully typed interface for consumers.
* 

---

## [1.0.1] - 2026-07-18

### 🐛 Fixed

* **skip_locations Validation Logic**:  
  Updated `assert_exception_fields` to correctly validate `skip_locations` as a *composite constructor‑processed field*.  
  The validator now:
  - normalizes string inputs into tuple form to prevent character‑level splitting,
  - and verifies that class‑declared values form a **prefix** of the fully processed runtime sequence (local declaration + global blacklist + system blacklist).  
  This replaces the previous strict equality check, which did not reflect the actual behavior of `process_skip_locations()`.

### 📋 Improved

* **Test Reliability**:  
  The new prefix‑based validation ensures accurate and stable testing of exception classes whose `skip_locations` values are expanded during initialization.  
  This change is fully backward‑compatible and aligns the testing engine with the real constructor semantics of `SimpleException`.

---

## [1.0.0] - 2026-07-16

### ⚠️ Breaking Changes

* **Renamed Property**: `value_label` in `SimpleExceptionData` (and `SimpleException`) has been renamed to `label`. This provides broader context usage for exceptions even when no `value` is present.
* **Dependency Constraint**: Recommend using `~= 0.2.0` in dependent projects to avoid automatic upgrades to 1.0.0 due to breaking changes.

### 🔄 Changed

* **Code Refactoring**: Massive transition from Mixin-based logic to functional composition within `_core_logic`. This significantly lightens the class MRO and improves maintainability.
* **Internal Structure**: All supporting logic (previously mixin methods) has been moved to internal-only functional utilities within `_core_logic`, ensuring clean separation between internal mechanics and public API.

### ✨ Added

* **Testing Ecosystem**: Introduced a comprehensive `testing` package containing advanced tools (such as `assert_exception_class`, custom assertions, and automated bulk test matrix engines) to easily validate exceptions, custom subclasses, and functional logic.
* **Multi-line Support**: `problem` and `context` fields now support `tuple[str, ...]` input, allowing for structured multi-line output in all modes.

### 📋 Improved

* **Stability**: Refactored the core engine for production readiness; transitioned to version 1.0.0 to signal API stability.
* **Codebase Cleanliness**: Removed redundant mixin boilerplate in favor of specialized initialization and normalization functions.

---

## [0.2.0] - 2026-04-11

### 🔄 Changed

* **Core Architecture**: Unified rendering workflow by centralizing logic into the data layer (`SimpleExceptionData`)
* **Output Modes API**: All output modes (`PRETTY`, `SIMPLE`, `LOG`, `ONELINE`) now accept only `data: SimpleExceptionData` parameter
* **Location Resolution**: Decoupled manual `caller_info` dictionary passing; call stack introspection now handled lazily via `SimpleExceptionData.caller_info`
* **Mixin Composition**: Refactored `ModeBase` to use explicit mixin hierarchy (`RenderMessageMixin`, `PrintCallerInfoMixin`, `PrintIntroLineMixin`, `PrintValueWithTypeMixin`)
* **Internal Structure**: Reorganized core modules:
* Separated workflow logic into dedicated mixins for better separation of concerns
* Created `_data_mixin` layer for data-centric operations
* Improved code reusability across the ecosystem



### ✨ Added

* **New Tools in `tools/**`:
* `raise_with_location_offset()`: Function for raising exceptions with custom stack depth adjustment
* `raise_location_offset`: Decorator for elegant stack offset handling in helper functions
* `decorators/` subpackage for composable decorator utilities


* **Smart Value Truncation**: Advanced truncation in `PrintValueWithTypeMixin` with character count indication
* **Enhanced Data Layer**: `SimpleExceptionData` now includes lazy-loaded `caller_info` property
* **New Setting**: `DEFAULT_VALUE_TRUNCATION_LENGTH` for controlling max value display length

### 🐛 Fixed

* **Consistency**: Standardized all helper method signatures across mixins
* **Documentation**: Updated all Design Notes to reflect current architecture (removed historical notes)
* **Import Structure**: Clarified lazy import patterns to prevent circular dependencies
* **Type Hints**: Enhanced type annotations across the codebase

### 📋 Improved

* **Code Organization**: Flattened public API while maintaining deep modularity internally
* **Testability**: Each mixin is now independently testable
* **Readability**: Design notes in each module now match actual implementation exactly

---

## [0.1.1] - 2026-03-30

### 🐛 Fixed

* **README**: Corrected outdated import paths and library references
* **Documentation**: Updated example code snippets to match current package structure
* **Type Hints**: Fixed incomplete type annotations in utility functions

---

## [0.1.0] - 2026-03-30

### ✨ Added

#### Core Exception Class

* `SimpleException` — structured exception with diagnostic output and rich formatting

#### Parameters & Customization

* Support for `message`, `value`, `value_label`, `expected`, `problem`, `context`, `how_to_fix`
* Support for `error_name`, `exception`, `get_location`, `skip_locations`, `oneline`
* Custom exception subclasses with inherited defaults
* Runtime validation of subclass attributes

#### Output Modes

* `PRETTY` — framed structured output (default)
* `SIMPLE` — plain text without decorative lines
* `ONELINE` — compact single-line format
* `LOG` — machine-readable key=value format
* `ModeBase` — abstract base for custom modes

#### Configuration & Settings

* `SimpleExceptionSettings` — global configuration for the entire ecosystem
* Settings validation with clear error messages
* Support for mode switching and location reporting control

#### Serialisation

* `to_dict()` — public attributes as dictionary
* `to_json()` — JSON string representation
* `to_debug_dict()` — complete internal state for debugging

#### Developer Tools

* `bool_or_exception()` — boolean result to exception conversion
* `extract_caller_info()` — independent call stack introspection
* Location tracking and stack depth control

#### Quality Assurance

* Full test coverage (~281 tests)
* Unit and integration tests
* Living documentation via test examples

#### Dependencies

* `simplibs-sentinels` — sentinel values (`UNSET`) for distinguishing unset from `None`

---

## Legend

* 🔄 **Changed** — modifications to existing functionality
* ✨ **Added** — new features and components
* 🐛 **Fixed** — bug fixes
* 📋 **Improved** — enhancements to existing features
* ⚠️ **Deprecated** — deprecated functionality (not used yet in this project)
* 🗑️ **Removed** — removed functionality (not used yet in this project)