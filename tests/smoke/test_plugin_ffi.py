"""A plugin granted the `ffi` capability calls C through `extern-c`.

libturi's interpreter calls C through the MIR JIT, and only once the host has
installed the JIT's FFI provider; without it every `extern-c` bound to a stub
that returned nil, with no error (docs/reported/libturi-ffi-provider-not-exposed.md).
Each case runs the call from a command, so these also pin that a failing
plugin command says why, in the log and the status bar.
"""

import pytest

from test_plugin_isolation import _plugin, _run

FFI_MANIFEST = '(defplugin "ffp" :capabilities [ffi])\n'


def _source(decl, call):
    return (f"{decl}\n"
            '(trowel-register-command "ffp.cmd" "FFI probe" "Test" ""\n'
            f"  (fn [] (trowel-set-text (int->str {call}))))\n")


def _launch(tmp_path, monkeypatch, trowel_session, decl, call, permission="allow",
            manifest=FFI_MANIFEST):
    if permission:
        monkeypatch.setenv("TROWEL_PLUGIN_PERMISSIONS", permission)
    _plugin(tmp_path, "ffp", _source(decl, call), manifest)
    t = trowel_session.launch()
    t.call("editor.set_text", {"text": "start"})
    return t


def _status(t):
    return t.call("window.status_message")["message"]


@pytest.mark.parametrize("decl, call, want", [
    ("(extern-c labs [x : int] : int)", "(labs -7)", "7"),
    ("(extern-c atoi [s : cstr] : int)", '(atoi "42")', "42"),
])
def test_granted_ffi_calls_c(tmp_path, monkeypatch, trowel_session, decl, call, want):
    t = _launch(tmp_path, monkeypatch, trowel_session, decl, call)
    assert _run(t, "ffp.cmd") == want
    assert _status(t) == ""


@pytest.mark.parametrize("permission, manifest", [
    ("deny", FFI_MANIFEST),   # asked, and the user said no
    (None, None),             # never asked
])
def test_extern_c_without_the_capability_is_refused_aloud(
        tmp_path, monkeypatch, trowel_session, permission, manifest):
    t = _launch(tmp_path, monkeypatch, trowel_session,
                "(extern-c labs [x : int] : int)", "(labs -7)",
                permission=permission, manifest=manifest)
    assert _run(t, "ffp.cmd") == "start"
    status = _status(t)
    assert status.startswith("FFI probe failed:")
    assert "extern-c 'labs' is not allowed" in status


def test_a_misspelt_c_name_is_an_error_not_nil(tmp_path, monkeypatch, trowel_session):
    t = _launch(tmp_path, monkeypatch, trowel_session,
                "(extern-c labz [x : int] : int)", "(labz -7)")
    assert _run(t, "ffp.cmd") == "start"
    assert "extern-c 'labz': no C symbol of that name" in _status(t)


def test_any_failing_plugin_command_says_why(tmp_path, trowel_session):
    _plugin(tmp_path, "oops",
            '(trowel-register-command "oops.cmd" "Oops" "Test" ""\n'
            '  (fn [] (trowel-set-text (no-such-helper))))\n')
    t = trowel_session.launch()
    t.call("editor.set_text", {"text": "start"})
    assert _run(t, "oops.cmd") == "start"
    status = _status(t)
    assert status.startswith("Oops failed:")
    assert "no-such-helper" in status
