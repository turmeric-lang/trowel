# Changelog

All notable changes to Trowel are documented here. Format loosely follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!-- New releases are inserted immediately below this comment. -->

## Unreleased

### Changed (Turmeric v0.73.0)
- **Bundled Turmeric is now v0.73.0** (from v0.62.0), toolchain and docs pack
  both. Language changes you may notice: type-declaration flags go before the
  name (`(defstruct ^copy Point ...)`; the old `:copy` spelling is error
  TUR-E0717, and `tur fmt` migrates it), and a qualified reference to a name a
  module does not export (`mod/private-fn`) is now an error instead of a runtime
  lookup. The `simd` and `r7rs-segmented-stack` experiments have graduated, and
  `compiled-repl` and `refined-fn-types` are new experiments you can turn on
  in Experiment Flags….

### Added (Turmeric v0.73.0)
- **Browse the docs by tag.** A Categories | Tags switch above the docs
  pane's nav regroups the guides by the tags v0.73.0's docs pack carries, as
  Try Turmeric's docs pane does: tags in alphabetical order, untagged guides
  under `other`, a guide with several tags listed under each. The home page's
  Browse section follows it, and the choice is remembered.
- **Plugin load errors carry their diagnostics.** A plugin that fails to load
  now reports the first error with its file, line and code (for example
  `plugin.tur:1:1: error [TUR-E0717]: ...`) instead of a bare failure, and its
  warnings are logged. The `plugin.status` control method lists every plugin
  with its load state and diagnostics, and any bundled or user keymap that
  failed to load.
- **Plugins granted `ffi` can call C.** Every `extern-c` call in a plugin
  used to return nil, because libturi only calls C once the host installs the
  JIT's FFI provider (see `docs/reported/libturi-ffi-provider-not-installed.md`).
  Trowel now does, and links the JIT library it needs. It works without a C
  toolchain on the machine. Without the capability, or with a misspelt C name,
  the call is now an error that says so.
- **A plugin command that fails says why**, in the status bar and the log,
  instead of doing nothing.
- **`mise.toml` installs Turmeric** through the
  [asdf-turmeric](https://github.com/turmeric-lang/asdf-turmeric) plugin, pinned
  to the same version Trowel bundles.

### Fixed
- **macOS: the REPL's JIT under the signed app.** The release build signs the
  bundled `tur` with the hardened runtime, which refuses JIT memory without
  the `allow-jit` entitlement -- and since Turmeric 0.65 the REPL compiles
  inline-C definitions through the JIT by default, as do the `jit` engine and
  the `compiled-repl` experiment. `tur` now has its own entitlements
  (`resources/turmeric.entitlements`: `allow-jit`, plus
  `disable-library-validation` so the REPL can load a project library it just
  built), Trowel gets `allow-jit` for plugin FFI, and the release workflow
  runs the signed `tur` through the JIT before notarizing.
- **The REPL banner's experiments for a project.** It read `:enable` from
  `build.tur`, but a manifest lists experiments under `:experiments` (`:enable`
  is the user file's key), so it ignored every project's list and showed the
  user file's instead. It now reads `:experiments` (from `build.tur.sweet`
  too), and agrees with `tur experiments`. The experiments file Trowel creates
  now says that an unknown name stops every `tur` command.
- **Typed plugin code can use the string helpers.** In a plugin's sandboxed
  environment `str-concat`, `int->str`, `show-int`, `show-float` and `sym->str`
  were untyped, so a typed `defn` returning `cstr` from them failed to
  elaborate and every use warned TUR-W0040 (see
  `docs/reported/libturi-preload-natives-are-untyped.md`).
- **The Snippets plugin's "No snippet for" message** called `str`, which a
  plugin environment does not have, so the status bar stayed empty. It is now
  shown.
- **Go to Line landed one line too far** (and one column right): `12` put the
  caret at the start of line 13. A line past the end of the file now goes to
  the last line instead of doing nothing, and a column past the end of a line
  stops at its end.
- **Linux and Windows builds.** Both had failed since libturi was linked in for
  plugins: GCC rejects `turi/value.h` as C++ (see
  `docs/reported/turi-value-h-not-cxx-under-gcc.md`). Two GCC-only warnings in
  Trowel's own code went with it. One was a real bug: Go to Line called
  Scintilla's `setFocus(bool)` instead of Qt's, so the editor did not take
  keyboard focus after the jump.
- **Go to Line with a column** (`12:3`) read only the first digit of the line
  number, so it jumped to line 1.
- **The Algebraic Effects example** used `nil-value`, which only the REPL's
  preload defines. Saved and run with `tur run`, or checked by `tur check`, it
  failed to elaborate. It now resumes with `nil`.

### Added
- **Plugin isolation.** Each plugin now runs in its own sandboxed Turmeric
  environment, so plugins no longer see each other's definitions and reloading
  one (`trowel-reload-plugin`) leaves the rest untouched; a plugin's commands,
  side-bar buttons and hooks are removed when it unloads. A plugin can ship a
  `manifest.tur` with `:capabilities [fs:read fs:write io proc ffi async env
  import import:plugins]`. Without one a plugin gets no stdlib file, network,
  process or import access (the `trowel-*` API is unaffected). On first load of
  a user plugin that requests capabilities, Trowel asks for permission and
  remembers the answer in `~/.trowel/plugin-permissions.json` until the
  manifest changes. Bundled plugins are trusted.
- **Docs pane.** Help → Turmeric Documentation now opens the full Turmeric
  guides and API reference in a tab instead of the website. It leads on the
  quickstart and a Recently Added list, has a browsable nav tree, and a search
  box over guide text and API symbols. Code samples show in Turmeric or
  sweet-exp, your choice. The docs are the release's `turmeric-docs` pack,
  bundled (~2.9 MB) at the same version as the toolchain, so they work offline
  and describe the `tur` you are running. Builds without a pack fall back to
  the website.
- **Help → Examples.** Seven bundled, runnable examples (hello, functions and
  control flow, Option/Result, structs and vectors, algebraic effects, sweet
  syntax, R7RS Scheme), each opening in a new tab with its `#lang` line so
  highlighting and Run use the right dialect. They are embedded in the binary.

### Changed (menu bar audit — Phase 1)
- **Menu bar reorganised.** LSP and navigation commands moved from Run to a
  new **Go** menu. Edit actions (Undo, Redo, Cut, Copy, Paste, Select All,
  Toggle Comment, Indent, Outdent, Format File, Complete Symbol, Show
  Documentation, Show Signature Help, Rename Symbol) are now in the **Edit**
  menu, which was previously empty. Focus commands moved to the **Window**
  menu. A **Help** menu was added. Font… was removed from View (replaced by
  Zoom In / Zoom Out / Actual Size).
- **Shortcut conflicts fixed.** `Ctrl+Shift+T` no longer collides between
  Trace Buffer and Find Symbol in Project (the latter is now `Ctrl+Shift+J`).
  On macOS, Next/Previous Tab moved to `⇧⌘]` / `⇧⌘[` (with `⌃Tab` as
  alternate), Complete Symbol moved to `⌃Space`, Toggle Focus moved to
  `⌃` ` ` , and Focus Editor moved to `⌥⌘E`.
- **Side-bar-only actions are now in menus.** Toggle Split Orientation, Show
  REPL, and Settings… are reachable from the View and Edit menus (or the app
  menu on macOS) and via `menu.invoke`.
- **Menu roles set explicitly** on macOS, so only About, Settings, and Quit
  move to the app menu.
- **New control command `menu.list`** returns every action with its path,
  shortcuts, role, and state. The control socket is a public API (see
  `socket-api.md`).
- **New `src/platform/shortcuts.{h,cpp}`** centralises every shortcut in one
  platform-aware table.

### Added
- **Go to Line…** command in the Go menu.
- **Toggle Comment** editor command (per-language line-comment token).
- **Zoom In / Zoom Out / Actual Size** in the View menu.
- **About** dialog and **Help** menu.

### Changed (settings file — Phase 2)
- **Settings are now a hand-editable JSON file** (`settings.json`), not an
  in-app tab. **Settings…** (`⌘,` / `Ctrl+,`) opens the file in a normal
  editor tab; changes apply on save. See `docs/guides/settings.md` for every
  key, its type, default, and effect.
- **`PreferencesView` removed.** The in-app preferences tab, its QSettings
  keys (`repl/turBinary`, `editor/rainbowBrackets`,
  `editor/bracketPairGuides`, `lsp/enabled`, `lsp/serverPath`,
  `editorFont`), and `TabContent::Kind::Preferences` are gone. A one-time
  migration moves any existing QSettings values into `settings.json` on
  first launch.
- **Font… removed from the menu.** The font is now `editor.font.family` and
  `editor.font.size` in `settings.json`. Zoom In / Zoom Out / Actual Size
  cover quick size changes.
- **`TROWEL_CONFIG_DIR`** environment variable pins the settings file
  location (mirrors `TROWEL_SETTINGS_DIR` for QSettings state).

### Added (find/replace — Phase 3)
- **Find and Replace** with a find bar at the bottom of the editor pane.
  Find (`⌘F` / `Ctrl+F`), Find and Replace (`⌥⌘F` / `Ctrl+H`), Find Next
  (`⌘G` / `F3`), Find Previous (`⇧⌘G` / `Shift+F3`), Select All Occurrences
  (`⌃⌘G` / `Ctrl+Shift+L`), and Use Selection for Find (`⌘E`, macOS only).
  Supports match case, whole word, regex, and in-selection modes. Replace
  All is one undo step.
- **New control commands** `find.state`, `find.set`, `find.replace`.

### Added (word wrap — Phase 4)
- **Word wrap** with per-buffer toggle (View > Word Wrap, `⌥Z` / `Alt+Z`).
  Prose (Markdown, PlainText) wraps by default; code does not. Defaults
  configurable via `editor.wrap.prose` and `editor.wrap.code` in
  `settings.json`.
- **`Language::PlainText`** for `.txt`, `.text`, `.rst`, `.adoc`, `.org`,
  and extensionless files like `LICENSE`, `COPYING`, `AUTHORS`, `NOTICE`.
  Unknown files still fall back to Turmeric.
- **New control command** `editor.state` returns `wrap` and `wrapOverride`.

### Added (folding — Phase 5)
- **Code folding** with three strategies: bracket depth (Turmeric, R7RS,
  JSON), indentation (Python, Just), and headings (Markdown). View >
  Folding submenu with Fold, Unfold, Toggle Fold, Fold All, Unfold All,
  and Fold Top-Level Forms. Uses VS Code's `⌘K` / `Ctrl+K` chord shortcuts.
- **`revealLine`** helper ensures jumps (go to definition, references,
  find matches, etc.) unfold their target before scrolling.
- **Fixed `turBracketDepth` bug**: bracket closers now decrement depth
  regardless of the rainbow-brackets setting. Previously, with rainbow off,
  depth only increased.
- **New control commands** `editor.folds`, `editor.fold`.

### Added (per-document state — Phase 6)
- **Per-document state** remembers caret, selection, scroll position,
  fold state, and wrap override per file. State is saved on tab close,
  window close, save, and tab switch; restored on open. Folds are only
  restored when the file has not changed (verified by size and mtime).
- **`editor.rememberDocumentState`** setting (default `true`) in
  `settings.json` controls whether state is saved and restored.
- **File > Open Recent > Clear Menu** also clears document state.
- **`TROWEL_DATA_DIR`** environment variable pins the document-state.json
  location (for test isolation).
- **New control commands** `editor.pos_from_linecol`, `doc_state.path`.

## [0.3.2] -- 2026-10-04

### Fixed
- **Linux AppImages build again**, for the first time since v0.2.1. Every
  AppImage leg has failed since v0.3.0 on both architectures: the build asked
  `ldd` about `turmeric/tur`, and `tur` has not been at that path since
  Turmeric v0.47.0 moved the released archives to a prefix layout
  (`bin/tur`, `lib/`, `share/`). v0.3.0 is the release whose pin crossed that
  boundary. Under `set -euo pipefail` the failing `ldd` ended the script with
  no message at all -- `2>/dev/null` discarded the only one -- and in the log
  it read as a failure of the tool download several statements earlier. Both
  archive layouts are probed now, and a missing `tur` degrades to the warning
  that already existed for it.

## [0.3.1] -- 2026-10-04

### Changed
- **Bundled Turmeric v0.62.0** -- updated the embedded `tur` compiler/REPL from
  v0.61.0. Places another file's diagnostics through `load` chains, macro calls
  and stdlib errors, so an error two `load`s deep now reports on the open file's
  own load form and names the hop it came through -- `in deep.tur:1:19 (via
  mid.tur): ...` -- with Go to Diagnostic Source landing in the innermost file
  rather than the intermediate one.

### Fixed
- **The AppImage build says why it failed.** Both Linux legs of the v0.3.0
  release died fetching linuxdeploy with nothing in the log but `exit code 1`:
  `curl -fsSL` fails the build on an HTTP error and silences the message
  explaining which one. The fetch now retries transient failures, bounds its
  timeouts, and on failure records the server's actual answer. (The v0.3.0
  AppImages are still missing; this is what makes the next failure
  diagnosable.)

### Internal
- Three smoke tests were timed with fixed sleeps rather than waiting for the
  condition they asserted, which made them fail under load and -- in one case
  -- unable to fail at all. All three now poll.

## [0.3.0] -- 2026-10-03

### Added
- **Saffron and R7RS** -- `#lang` now names one of ten base dialects and Trowel
  knows all of them. A **Dialect** picker (Run > Dialect) grouped by language
  edits the `#lang` line in place, in one undo step; `.scm` is recognized
  everywhere `.tur` is; Scheme gets its own scanner (`#true`, `#\x41`, `#(`,
  `#u8(`, `|bar symbols|`, radix prefixes, rationals, `,@`) with the
  Turmeric-only syntax gated off; and the REPL session follows the buffer --
  running a Scheme file switches the session to it, because `#lang r7rs`
  selects a prelude rather than just a reader.
- **Signature help** (`Ctrl+Shift+P`, and automatically after a space) and
  **Find Symbol in Project** (`Ctrl+Shift+T`) -- two capabilities the language
  server had always advertised and nothing asked for.
- **Go to Diagnostic Source** (`Shift+F12`) -- an error inside a `load`ed file
  is reported on the `(load ...)` form, so the status bar now says "Error in a
  dependency" and this jumps to the code that is actually wrong.

### Changed
- **Bundled Turmeric v0.61.0** -- updated the embedded `tur` compiler/REPL from
  v0.42.2. Brings the Saffron and R7RS dialects this release is built on, the
  MIR JIT on by default, dialect-aware `tur fmt`, `tur repl --lang`, and
  `tur dialects`.
- **Format File uses `tur fmt --stdin --lang`** -- the previous call passed no
  dialect, which formatted a Scheme buffer to different bytes and destroyed a
  sweet one outright.
- **A new app icon**, and the debugger panes and tab bar take a monospace UI
  font.

### Fixed
- **Run Buffer loaded sweet programs instead of running them.** It routed
  `.tur.sweet` through `(load ...)` to work around a toolchain defect fixed
  long ago, and `load` defines `main` without invoking it -- the same bug
  v0.2.1 fixed for `.tur` and left standing for sweet.
- **The bundled toolchain could be the wrong one.** Staging never cleared, so a
  bumped pin left the previous `tur` beside the new one; and the stdlib pin was
  computed as `<dir-of-binary>/stdlib`, which the released archive layout moved
  -- four of its five call sites silently stopped applying it, and an ambient
  stdlib won instead, putting twelve phantom errors on every clean buffer.
- **Markdown code fences.** ```` ```sweet-exp ```` -- the tag Turmeric's own
  guides use for every sweet example -- was unrecognized, and ```` ```scheme ````
  highlighted as Turmeric.

## [0.2.1] -- 2026-09-01

Supersedes v0.2.0, which was withdrawn: its Linux AppImage jobs failed to
build, so it shipped for macOS only, and Run Buffer did not actually run the
program. Everything v0.2.0 contained is listed here.

### Added
- **Debugger** -- `F5` runs the current buffer under `tur dap`, in a sibling tab to the REPL: breakpoints (`F9`, or click the gutter) including conditional ones, stepping, call stack, variables, and in-frame evaluation. Breakpoints follow their line as you edit and survive into the restored session.
- **Time-travel debugging** -- `Ctrl+F5` records the run first, then steps it in both directions. A timeline strip scrubs the whole recording -- slider, first/back/forward/last, a `file:line` cursor readout, and a call-depth ribbon showing where the recursion is -- and the console rewinds with it rather than showing output from steps you have stepped back past.
- **Trace buffer** -- `Ctrl+Shift+T` records an execution trace with `tur trace` and reports its summary (steps, peak depth, size).
- **LSP navigation** -- Go to definition (`F12`), Find references (`Shift+F12`), file outline (`Ctrl+Shift+M`), and Back/Forward (`Ctrl+Alt+-` / `Ctrl+Alt+Shift+-`) over the jump history. A definition inside the bundled stdlib opens a read-only tab marked `(ro)`, kept out of Open Recent and out of session restore.
- **Rename symbol** (`F2`) -- scope-aware: a `let` binding or parameter changes only in its own scope, a top-level name reaches every workspace file that imports it. Affected files open as dirty tabs and are never written to disk, so one `Ctrl+Z` undoes the whole rename; Trowel asks first past 20 files.
- **On-demand completion, docs, format, and a bracket guide** -- `Ctrl+Space` completes at the caret, `Ctrl+Shift+D` shows documentation, `Ctrl+Shift+F` formats with `tur format`, `Ctrl+Shift+K` clears the REPL, and a new **Bracket pair guide** setting underlines the expression enclosing the caret in that pair's own nesting-depth color.

### Changed
- **Bundled Turmeric v0.42.2** -- updated the embedded `tur` compiler/REPL from v0.33.2. Brings the replay-timeline DAP extension (`replayInfo`/`replaySeek`/`replaySites`) that Trowel's scrubber is built on, per-expression trace recording (`.turtrace` v2) in place of line-granular recording, and Justfile parity for `tur run`.

### Fixed
- **Run Buffer never ran the program** -- it evaluated the file with `load`,
  which runs the top-level forms and stops. A program shaped the way Turmeric
  programs are shaped -- a `defn main` and little else at the top level --
  therefore defined `main`, printed `=> #<fn main>`, and never executed, while
  Run Buffer reported success. It now uses the REPL's own `:run`, which
  evaluates the file and then invokes `main`. A script of bare top-level forms
  behaves exactly as before. Sweet-expression buffers (`.tur.sweet`, `.sweet`)
  are unchanged for now: `:run` is broken upstream for a non-default reader,
  so a sweet program that defines `main` still will not invoke it.
- **The gutter was four margins wide** -- diagnostics, breakpoints, and the
  execution marker had each been given their own column as they were added,
  putting 82px of gutter beside every line before a character of code. They
  now share one, and the line-number margin is measured from the digits the
  buffer actually has rather than fixed at five. Stopping on a breakpoint
  draws one dot carrying both states -- the breakpoint's amber ring around the
  execution marker's red centre -- instead of two dots in two columns.
- **No Linux build in v0.2.0** -- `ScintillaEdit::setFocus(bool)` hides
  `QWidget::setFocus`, so restoring focus after a rename passed a focus-reason
  enum into a bool. GCC rejects that under `-Werror`, which failed both
  AppImage jobs; clang compiled it silently. Focus now returns to the editor
  properly, and the Linux artifacts build again.
- **Hang on typing a bare `^`** -- the Turmeric scanner's symbol-start and symbol-continue sets disagreed, so `^` alone consumed no characters and looped forever on the UI thread. Typing `^` and pausing before the `m` of `^mut` was enough to freeze the app. Found by a new fuzz suite.
- **Window state lost when closing the last window** -- the close path forgot the window and then persisted "everything that survives", which by then was nothing, writing an empty session. Geometry, splitter position, tabs, and breakpoints are now snapshotted from the closing window.
- **Empty status bar wedged across the window** -- showing the bar for a timed message never hid it again, so the first transient message of a session left a blank strip along the bottom for the rest of it.

## [0.1.3] -- 2026-08-02

### Changed
- **Bundled Turmeric v0.33.2** -- updated the embedded `tur` compiler/REPL from v0.32.6. Refinement types graduated out of `--enable=refined` and are now discharged statically on every compile, `#writes` write frames arrived behind `--enable=write-frames`, and the interpreter now copies by-value struct arguments so `turi` and the compiled backend agree on the same program.

## [0.1.2] -- 2026-07-31

### Added
- **Vertical toolbar** -- the horizontal toolbar is now a vertical icon bar down the left edge of the window, with the settings menu at its foot. Buttons are flat, carry their action's tooltip, and grey out with it.
- **Build Project** -- a `build.tur` manifest describes a project, not a script, so **Run > Build Project** runs `tur build` as a child process and echoes its output into the same terminal as the REPL.
- **Sweet-expression support** -- `.tur.sweet` files get their own indentation-aware highlighting, and `#lang` lines are honoured the way the toolchain honours them.
- **More languages highlighted** -- Python, shell, TOML, and CMake each get a real scanner, joining Turmeric, C, JSON, Markdown, and Justfiles. The dark theme was extended to cover them.

### Changed
- **Evaluation is gated by file type** -- Run/evaluate is a Turmeric-only action, so non-Turmeric documents grey it out, and opening or saving-as a `build.tur` retargets Run at the project build instead of loading the manifest into the REPL.

## [0.1.1] -- 2026-07-27

### Fixed
- **Crash when closing a window** -- tearing down a window destroyed its editor views after the buffer list was already gone, and the still-live `LspManager::diagnosticsUpdated` connection then read freed memory. The connection is now severed before teardown begins.

## [0.1.0] -- 2026-07-27

### Added
- **Language intelligence** -- Trowel now speaks LSP to the bundled `tur` language server: inline diagnostics (squiggles plus gutter markers), completion, and hover. Analysis is debounced as you type, and a file open in two windows shares one document with the server.
- **Multi-language syntax highlighting** -- Turmeric, C, JSON, Markdown, and Justfiles each get a real scanner, replacing the single Turmeric-only lexer. Themes were reworked to match.
- **Multiple windows** -- Trowel can now open more than one window. **File > New Window** (`Ctrl/Cmd+Shift+N`) opens an empty one, **Close Window** (`Ctrl/Cmd+Shift+W`) closes it, and the new **Window** menu lists everything open. Each window has its own tabs and its own REPL. See [Windows, tabs & the REPL](docs/guides/windows-tabs-and-repl.md).
- **Open-in-window rules** -- opening a file with no window open creates one; with a window open it becomes a tab in that window; opening a file that is already open focuses its existing tab instead of duplicating it. This applies to the File menu, the `trowel` command line, Finder, and single-instance forwarding alike.
- **Drag and drop** -- dropping a file onto a window replaces the current tab (prompting first if it has unsaved changes), or fills the tab when the window is empty. Dropping several files replaces the current tab with the first and opens the rest as tabs; dropping a directory opens the directory browser.
- **Per-window session restore** -- quitting now remembers every open window (tabs, active tab, geometry, REPL visibility) and restores them all on the next launch. Closing a window removes it from the saved session. Existing single-window sessions migrate automatically.
- **macOS app lifecycle** -- closing the last window leaves Trowel running in the dock, as Mac apps normally do; a dock click or an opened document brings a window back. Linux and Windows continue to exit with the last window.
- **REPL working-directory indicator** -- the REPL's startup banner now names the directory it is rooted in (`[trowel] tur repl started in ~/projects/foo`, with `$HOME` shown as `~`), so the working directory is visible rather than something you infer. Restarting the REPL reports the new directory too.
- **Run > Restart REPL In…** -- pick any directory and restart this window's REPL there. A running process cannot be moved between directories, so changing it necessarily restarts the REPL (clearing its state) -- which is why the menu entry says "Restart". The chosen directory holds until the next plain **Restart REPL**, which returns to the current file's directory.
- **Follows the REPL's own `:cd`** -- when the REPL reports a working-directory change (OSC 7, emitted by `tur repl`'s `:cd`), Trowel updates what it reports so the two stay in agreement. Unlike the menu commands this needs no restart, so REPL state survives. Inert with a `tur` that does not emit it.

### Changed
- **Bundled Turmeric v0.32.2** -- updated the embedded `tur` compiler/REPL from v0.30.8. Brings `positionEncoding` negotiation, `textDocument/formatting`, signature help, completion in an unbalanced buffer, and language-server support for untitled documents.
- **Restart REPL tooltip** -- now states what it has always done: restarts the REPL in the current file's directory.

### Fixed
- **Crash on editor commands with a non-editor tab** -- driving the control socket (`editor.get_text`, `editor.type`, and friends) while a directory browser or the preferences pane was the active tab dereferenced a null editor and killed the app. These commands now return a `no_editor` error.
- **REPL working directory on launch** -- starting Trowel with a file (`trowel foo.tur`, or opening a document from Finder) now roots that window's REPL in the file's directory. It previously rooted at the restored session's directory, or the home directory, ignoring the file being opened.
- **Recent files lost with several windows open** -- each window kept its own recent-files list and the last window to close overwrote the others'. The lists are now merged.

## [0.0.10] -- 2026-07-24

### Changed
- **Bundled Turmeric v0.30.8** -- updated the embedded `tur` compiler/REPL from v0.30.5 to v0.30.8.

## [0.0.9] -- 2026-07-22

### Changed
- **Bundled Turmeric v0.30.5** -- updated the embedded `tur` compiler/REPL from v0.30.4 to v0.30.5.

## [0.0.8] -- 2026-07-22

### Fixed
- **Crash launching from Finder** -- the macOS app now bundles the Qt frameworks and plugins inside `Trowel.app` (via `macdeployqt`) and code-signs them with the app's Developer ID. Previously the notarized binary still referenced the build machine's Homebrew Qt, so a Finder launch aborted before startup with a "Library not loaded / different Team IDs" dyld error. Launching from the CLI happened to mask the bug.

## [0.0.7] -- 2026-07-22

### Changed
- **Bundled Turmeric v0.30.4** -- updated the embedded `tur` compiler/REPL from v0.30.3 to v0.30.4.

## [0.0.6] -- 2026-07-21

### Added
- **Rainbow brackets** -- matching parentheses, square brackets, and curly braces are colored by nesting depth (cycling through seven colors), so it's easy to see which delimiters pair up. Unmatched closing brackets are flagged in red. Toggle it from **Trowel Settings** (on by default).

### Changed
- **Bundled Turmeric v0.30.3** -- updated the embedded `tur` compiler/REPL from v0.30.2 to v0.30.3.

### Fixed
- **REPL stdlib mismatch** -- the REPL now pins `TUR_STDLIB_DIR` to the stdlib shipped alongside the launched `tur` binary, so a stale ambient environment (e.g. a mise export) can no longer point the bundled REPL at a mismatched stdlib version.

## [0.0.5] -- 2026-07-21

### Added
- **Linux support** -- Trowel now runs on Linux, distributed as a self-contained `Trowel-<version>-<arch>.AppImage` (x86_64 and aarch64) that bundles Qt, Turmeric, and libedit; the release workflow builds and publishes these alongside the macOS bundle.
- **Desktop integration (Linux)** -- ships a `.desktop` launcher, XDG MIME registration for `.tur`/`.sweet` files, AppStream metainfo, and a hicolor icon set.
- **Single-instance forwarding (Linux)** -- a second `trowel foo.tur` forwards its files to the running window over the control socket and opens them as tabs, mirroring the macOS behavior.

### Changed
- **Bundled Turmeric v0.30.2** -- updated the embedded `tur` compiler/REPL from v0.29.1 to v0.30.2.

## [0.0.4] -- 2026-07-19

### Added
- **`trowel` CLI command** -- Homebrew now installs a `trowel` launcher (like `code`) that opens files as new tabs in the running Trowel window; passing multiple files opens multiple tabs.
- **macOS document types** -- Trowel registers as an editor for `.tur` and `.tur.sweet` files, so you can double-click them in Finder or use "Open With".

### Changed
- **Bundled Turmeric v0.29.1** -- updated the embedded `tur` compiler/REPL from v0.27.0 to v0.29.1.

### Fixed
- **Tab bar borders** -- the last tab is now closed off with a border, and the trailing border is hidden when the tab bar is scrollable.

## [0.0.3] -- 2026-07-10

### Internal
- **VERSION file** -- moved the version source of truth from `CMakeLists.txt` to a top-level `VERSION` file, read at configure time.
- **Automated cask update** -- the release workflow now edits `Casks/trowel.rb` with the new version and SHA-256 automatically after publishing, and pushes to `main` via a bot commit.

## [0.0.2] -- 2026-07-10

Initial tagged release of Trowel. Snapshot of the editor as it stands today.

### Added
- **Editor core** -- Scintilla-based text editor with a custom Turmeric lexer and theme loader.
- **Directory view** -- sidebar file browser rooted at the open project directory.
- **Tab bar** -- scrollable tab bar with open-file management and reorderable tabs.
- **REPL pane** -- embedded terminal running a Turmeric REPL, toggleable via toolbar with switchable horizontal/vertical orientation and reload.
- **Toolbar** -- Show/Hide REPL, orientation toggle, and other view controls.
- **Turmeric bundled** -- `tur` binary embedded in the app bundle under `Contents/Resources/turmeric/`, so the REPL works out of the box.
- **Socket control API** -- external processes can drive the editor over a local socket (see `docs/plans/socket-api.md`).
- **App bundle** -- proper macOS `.app` with icon, hardened runtime, and Developer ID signing wired into the CMake build.
- **Notarization pipeline** -- `scripts/notarize-app.sh` submits, staples, and validates via `xcrun notarytool`.
- **Release automation** -- GitHub Actions workflow builds, signs, notarizes, and publishes a zipped `.app` on tag push; Homebrew Cask recipe at `Casks/trowel.rb`.

### Docs
- Signing and notarization guide at `docs/guides/signing-and-notarization.md`.
- Keyboard shortcuts reference at `docs/guides/keyboard-shortcuts.md`.
