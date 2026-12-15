# libturi's FFI needs a provider no header declares

**Found:** 2026-12-15, against v0.73.0, checking what the JIT means for Trowel.
**Severity:** medium. The `ffi` plugin capability did nothing: every
`extern-c` call in a plugin returned nil, with no error.
**Upstream:** filed as turmeric `docs/reported/libturi-ffi-provider-not-exposed-to-embedders.md`
(on branch `claude/loving-ritchie-ebu3kr`).

## What happened

libturi's interpreter calls C through the MIR JIT's FFI provider, which
`tur_jit_ffi_install()` installs. `tur` calls it from `main`; libturi does
not, and no shipped header declares it. Without it every `extern-c` binds to
a stub that returns nil -- even in a plugin granted `ffi`. Measured in
Trowel with a plugin granted `ffi`: `(labs -7)` returned `0`.

## Workaround in Trowel (2026-12-15)

- `CMakeLists.txt` links `libtur_mir.a` after `libturi.a` (every archive since
  v0.60.1 ships it) and defines `TROWEL_TURI_JIT`.
- `src/plugin/turi_api.h` declares `tur_jit_ffi_install()`;
  `PluginHost`'s constructor calls it before any env exists.
- macOS: `resources/trowel.entitlements` grants `allow-jit`, since the thunks
  go through MIR's `MAP_JIT` allocator.

The thunks need no system headers, so this works on a machine with no C
toolchain (checked with `/usr/include` hidden). Pinned by
`tests/smoke/test_plugin_ffi.py`.

## Retire when

Upstream declares the function in a staged header. Then drop the local
declaration in `turi_api.h` and include that header instead. Keep the call.
