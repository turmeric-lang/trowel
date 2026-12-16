# libturi's preloaded natives are untyped to the elaborator

**Found:** 2026-12-15, against v0.73.0, while tracing the TUR-W0040 warnings
plugins printed at load.
**Severity:** medium. For an embedder it is not cosmetic: a typed function
that calls one of these natives and returns a string fails to elaborate.
**Status:** filed and fixed upstream on turmeric branch
`claude/loving-ritchie-ebu3kr` (not yet released). The report is turmeric's
`docs/archive/libturi-preload-natives-are-untyped.md`. Fix direction 1 below is
what landed: a table generated from the stdlib declarations gives all 956
built-in natives a return type, so none of them warn W0040 any more and the
`:cstr` ones type as `:cstr`. Once a release carries it, the workaround below
can go. Until then it is harmless: an entry already registered wins.
**Upstream:** `src/turi/interpreter_natives.c` registers about 600 natives
with `turi_env_register_native` (untyped). `src/turi/preload.c` gives the
elaborator typed stubs for only some of them.

## What happens

In any libturi env, sandboxed or not:

| source | result |
|---|---|
| `(int->str 5)` | `"5"`, with **TUR-W0040** "unknown name 'int->str'; will runtime-dispatch" |
| `(str-concat "a" "b")` | `"ab"`, with TUR-W0040 |
| `(defn f [w : cstr] : cstr (str-concat "a" w))` | **TUR-E0708**: "declares return type 'cstr' but its body returns int". An unknown native's result types as `:int`. |

Of the natives `interpreter_natives.c` registers, 19 return a C string and have
no preload stub. All 19 warn in a sandboxed env:

`int->str`, `show-int`, `show-float`, `str-concat`, `sym->str`,
`result-debug`, `result-display`, `result-error-message`, `json/encode`,
`json/get-string`, `schema-error-message`, `schema-error-path`,
`schema-error-text`, `fs/dup-cstr`, `fs/path-join`, `fs/tmpfile-path`,
`datum-float-str-`, `datum-int-str-`, `datum-quote-str-`.

A plugin cannot fix it from Turmeric. A sandboxed env refuses
`(load "stdlib/str-build.tur")` ("load not allowed in sandboxed environment"),
and that is the module that defines `int->str` and `str-concat` with types.
`tur run` and `--interpret` don't have the problem: there these names are
simply unknown until `str-build.tur` is loaded.

A related bug this hid: the bundled snippets plugin called `(str ...)`, which
exists nowhere in libturi. The W0040 for it looked just like the harmless ones
above, so nobody noticed that the plugin's "No snippet for: ..." branch failed
every time it ran.

## Trowel-side workaround (in place)

`PluginHost`'s constructor calls `tur_native_sig_register(name, TUR_NRT_CSTR)`
for `int->str`, `show-int`, `show-float`, `str-concat` and `sym->str`. The
registry is process-wide, so it covers the host env and every plugin env.
Verified with a libturi harness and pinned by
`tests/smoke/test_plugin_startup.py::test_string_helpers_are_typed_for_plugins`.
The other non-string natives still warn when a plugin calls them.

## Upstream fix directions

1. **Register return types where the natives are registered.** Use
   `turi_env_register_native_typed` (or `tur_native_sig_register`) in
   `interpreter_natives.c`, at least for every native whose result is not
   `:int`. This fixes every embedder, Try Turmeric's web REPL included,
   without stubs. Stubs collide with modules that define the same names
   ("already defined by an auto-loaded stdlib module").
2. Or let a sandboxed env load stdlib modules (read-only, under the stdlib
   root), so a plugin can bring in `str-build.tur` itself.
