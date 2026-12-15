"""Every bundled plugin and the bundled keymap load cleanly at startup.

`tur check` cannot vet these files: they call `trowel-*` natives that only
exist inside Trowel, so it reports "unknown function" on every one, broken or
not. A Turmeric bump that changes the language (v0.73.0 made `:copy` and a
qualified reference to a private name into errors) breaks a bundled plugin
with nothing more than a line on stderr, and the editor starts anyway without
its bookmarks or snippets. This is the check that notices.
"""

import pytest


def _status(trowel):
    st = trowel.call("plugin.status")
    if not st["available"]:
        pytest.skip("this build has no libturi (no prebuilt Turmeric for the host)")
    return st


def test_every_bundled_plugin_loads(trowel):
    st = _status(trowel)
    bundled = [p for p in st["plugins"] if p["bundled"]]
    # The set is not empty: an empty list would pass every assertion below.
    assert {p["name"] for p in bundled} >= {"bookmarks", "snippets"}, st
    broken = [p for p in bundled if not p["disabled"] and not p["loaded"]]
    assert broken == [], broken


def test_bundled_plugins_load_without_diagnostics(trowel):
    """Not even a warning. The snippets plugin carried TUR-W0040 "unknown name
    'str'" for months: `str` exists nowhere in libturi, so its fallback branch
    failed every time it ran, and the warning was the only sign."""
    st = _status(trowel)
    noisy = {p["name"]: [d["text"] for d in p["diagnostics"]]
             for p in st["plugins"] if p["bundled"] and p["diagnostics"]}
    assert noisy == {}, noisy


def test_the_bundled_keymap_loads(trowel):
    st = _status(trowel)
    assert st["script_failures"] == {}, st["script_failures"]


def test_a_broken_user_plugin_is_reported(tmp_path, trowel_session):
    """The status can fail: a plugin that does not elaborate shows up as such."""
    d = tmp_path / "home" / ".trowel" / "plugins" / "broken"
    d.mkdir(parents=True)
    (d / "plugin.tur").write_text("(defstruct Bad :copy [x : int])\n")
    trowel = trowel_session.launch()
    st = _status(trowel)
    (p,) = [p for p in st["plugins"] if p["name"] == "broken"]
    assert p["bundled"] is False
    assert p["loaded"] is False
    # The REAL diagnostic, not libturi's bare "elaboration error": the load
    # runs under a diag sink so the status says what is wrong and where.
    assert "TUR-E0717" in p["error"], p
    assert "plugin.tur:1:" in p["error"], p
    assert any(d["code"] == "TUR-E0717" and d["level"] == 0 for d in p["diagnostics"]), p
    # The bundled ones are unaffected by a sibling failing.
    assert all(q["loaded"] for q in st["plugins"] if q["bundled"]), st


def test_a_broken_user_keymap_is_reported(tmp_path, trowel_session):
    keymap = tmp_path / "home" / ".trowel" / "keymap.tur"
    keymap.parent.mkdir(parents=True, exist_ok=True)
    keymap.write_text("(this-is-not-a-function 1)\n")
    trowel = trowel_session.launch()
    failures = _status(trowel)["script_failures"]
    assert any(k.endswith("keymap.tur") and not k.startswith(":") for k in failures), failures


def test_string_helpers_are_typed_for_plugins(tmp_path, trowel_session):
    """libturi registers int->str / str-concat & co. untyped, so a TYPED plugin
    function using them was a hard TUR-E0708 (cstr function returning int) and
    an untyped one warned TUR-W0040. PluginHost registers their return types."""
    d = tmp_path / "home" / ".trowel" / "plugins" / "typed"
    d.mkdir(parents=True)
    (d / "plugin.tur").write_text(
        '(defn label [n : int] : cstr (str-concat "n=" (int->str n)))\n'
        '(defn shown [n : int] : cstr (show-int n))\n'
        '(trowel-register-command "typed.cmd" "typed" "Test" ""'
        ' (fn [] (trowel-set-text (str-concat (label 7) (shown 1)))))\n')
    trowel = trowel_session.launch()
    (p,) = [p for p in _status(trowel)["plugins"] if p["name"] == "typed"]
    assert p["loaded"], p
    assert p["diagnostics"] == [], p["diagnostics"]
    trowel.call("command.run", {"id": "typed.cmd"})
    assert trowel.call("editor.get_text")["text"] == "n=71"


def test_snippet_fallback_reports_the_unknown_word(trowel):
    """The branch that used the nonexistent `str`: it must now say so."""
    _status(trowel)
    trowel.call("editor.set_text", {"text": "zzz"})
    trowel.call("editor.set_cursor", {"line": 0, "col": 3})
    trowel.call("command.run", {"id": "snippets.expand"})
    assert trowel.call("window.status_message")["message"] == "No snippet for: zzz"
