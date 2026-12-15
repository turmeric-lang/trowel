# `turi/value.h` does not compile as C++ under GCC

**Found:** 2026-12-15, bringing Trowel onto v0.73.0. Present since libturi was
first linked into Trowel (the "Plugins" commits); the header region is
unchanged between v0.62.0 and v0.73.0.
**Severity:** high for Trowel: the Linux and Windows (MinGW) builds failed. CI
had been red on both since 2026-10-06. macOS (clang) was unaffected.
**Upstream:** turmeric `src/turi/value.h` (installed as `include/turi/value.h`)
and `src/turi/fiber.h`.

## What happens

Every Trowel TU that includes `src/plugin/turi_api.h` fails under g++ with
`-std=c++20`:

```
include/turi/value.h:88:81: error: either all initializer clauses should be designated or none of them should be
include/turi/value.h:87:98: error: ISO C++ forbids compound-literals [-Werror=pedantic]
```

Two separate problems:

1. **Compound literals** (`(TuriValue){...}`) are a GNU extension in C++, so
   `-Wpedantic -Werror` rejects them. That one is only a warning, and
   `turi_api.h`'s pragmas suppressed it, but only under `__clang__`.
2. **Mixed designators.** `turi_nil()` writes `{.tag = TURI_NIL, .as_int = 0}`,
   but the other eleven constructors write `{TURI_INT, .as_int = i}`: a
   positional first clause followed by a designated one. C allows that. C++20
   does not, and GCC makes it a **hard error** that no flag or pragma reaches,
   so marking the include dir `SYSTEM` is not enough. clang accepts it as an
   extension, which is why macOS never saw it.

`turi/fiber.h:123` has the same mixed-designator shape. Trowel does not include
it today, but it blocks the cleanup below.

## Trowel-side workaround (in place)

`CMakeLists.txt` stages a copy of `value.h` in
`${CMAKE_BINARY_DIR}/turi-compat/include/turi/`, with
`(TuriValue){TURI_X,` rewritten to `(TuriValue){.tag = TURI_X,` (the form
`turi_nil` already uses). That directory is searched before the archive's. The
prebuilt include dirs are also `SYSTEM`, which silences the compound-literal
pedwarn on every compiler.

The rewrite is a no-op on a header that is already uniform, so the workaround
retires itself once upstream fixes it. Delete the staging block then.

## Upstream fix

Done on turmeric branch `claude/loving-ritchie-ebu3kr` (2026-12-15), not yet
released: every constructor now designates `.tag`, and `stage-release.sh`
compiles the embedding headers as C++20 so this cannot come back unnoticed.
Upstream record: `docs/archive/turi-headers-not-cxx-under-gcc.md`. The change:
designate `.tag` in every constructor in `value.h`, and in the initializer at
`fiber.h:123`. It is valid C99 and changes nothing for C callers.

## What the fix unlocks

`turi_api.h` hand-copies libturi's declarations, the `TURI_CAP_*` bits and the
`TurNativeRetType` enum because, when it was written, the archive did not ship
the internal headers `turi/eval.h` and `turi/env.h` include. Since v0.73.0 (and
probably earlier) it ships `include/compiler/` and `include/runtime/` as well.
A C++ TU with `extern "C" { #include <turi/eval.h> <turi/env.h>
<runtime/globals.h> }` now compiles cleanly under clang. Under g++ its only
error is `fiber.h:123`. With that fixed, `turi_api.h` can include the real
headers and stop hand-copying an ABI that a future bump could change silently.
For v0.73.0 the hand copies were checked against the real headers and still
match.
