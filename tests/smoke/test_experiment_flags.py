"""Experiment flags — resolveExperiments scanner, REPL banner, control API.

Tests that writing ``:enable [name]`` to ``~/.config/turmeric/experiments.tur``
causes ``experiments.status`` to report the names and source, that a
``build.tur`` ``:experiments`` list overrides the user file, and that the REPL
banner shows the resolved set.

The two files spell the key differently: the user file says ``:enable``, the
manifest ``:experiments``. Trowel once read ``:enable`` from both, so its
banner ignored every real manifest; ``test_matches_tur_experiments`` checks the
resolved set against ``tur experiments`` itself.

See docs/plans/experiment-flags.md.
"""


def test_default_no_experiments(trowel):
    """With no experiments.tur and no build.tur, status reports empty."""
    status = trowel.call("experiments.status")
    assert status["names"] == []
    assert status["source"] == ""


def test_user_settings_experiments(trowel_session):
    """Writing :enable [reflected-measures] to experiments.tur."""
    trowel_session.experiments_file.write_text(
        ":enable [reflected-measures]\n"
    )
    t = trowel_session.launch()
    status = t.call("experiments.status")
    assert "reflected-measures" in status["names"]
    assert status["source"] == "user settings"
    assert status["opted_out"] is False


def test_user_settings_multiple_experiments(trowel_session):
    """Multiple experiment names in the user file."""
    trowel_session.experiments_file.write_text(
        ":enable [reflected-measures compiled-repl]\n"
    )
    t = trowel_session.launch()
    status = t.call("experiments.status")
    assert status["names"] == ["reflected-measures", "compiled-repl"]
    assert status["source"] == "user settings"


def test_build_tur_overrides_user_file(trowel_session, tmp_path):
    """build.tur :experiments wins over the user file."""
    # Write a user file with one experiment.
    trowel_session.experiments_file.write_text(
        ":enable [reflected-measures]\n"
    )

    # Create a project dir with a build.tur that has a different :experiments list.
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "build.tur").write_text(
        '(defpackage proj\n  :version "0.1.0"\n  :experiments [compiled-repl])\n'
    )
    (proj / "main.tur").write_text('(defn main [] (println "hello"))\n')

    t = trowel_session.launch()
    t.call("editor.open", {"path": str(proj / "main.tur")})
    status = t.call("experiments.status")
    assert status["names"] == ["compiled-repl"]
    assert status["source"] == "build.tur"


def test_build_tur_explicit_empty_opts_out(trowel_session, tmp_path):
    """build.tur with :experiments [] explicitly opts out of user-level flags."""
    trowel_session.experiments_file.write_text(
        ":enable [reflected-measures]\n"
    )

    proj = tmp_path / "optout"
    proj.mkdir()
    (proj / "build.tur").write_text(
        '(defpackage optout\n  :version "0.1.0"\n  :experiments [])\n'
    )
    (proj / "main.tur").write_text('(defn main [] (println "hello"))\n')

    t = trowel_session.launch()
    t.call("editor.open", {"path": str(proj / "main.tur")})
    status = t.call("experiments.status")
    assert status["names"] == []
    assert status["source"] == "build.tur"
    assert status["opted_out"] is True


def test_repl_banner_shows_experiments(trowel_session):
    """The REPL banner includes the resolved experiment set."""
    trowel_session.experiments_file.write_text(
        ":enable [reflected-measures]\n"
    )
    t = trowel_session.launch()
    t.wait_output("turmeric>", timeout_ms=8000)
    screen = t.call("repl.get_screen", {"lines": 200})["text"]
    banner_lines = [l for l in screen.splitlines() if "repl started" in l]
    assert banner_lines, "no startup banner found"
    banner = banner_lines[-1]
    assert "reflected-measures" in banner
    assert "from user settings" in banner


def test_repl_banner_shows_none(trowel):
    """The REPL banner shows 'experiments: none' when no flags are set."""
    trowel.wait_output("turmeric>", timeout_ms=8000)
    screen = trowel.call("repl.get_screen", {"lines": 200})["text"]
    banner_lines = [l for l in screen.splitlines() if "repl started" in l]
    assert banner_lines, "no startup banner found"
    assert "experiments: none" in banner_lines[-1]


def test_malformed_experiments_file(trowel_session):
    """A malformed experiments.tur is treated as no user-level flags."""
    trowel_session.experiments_file.write_text(
        "this is not valid turmeric\n"
    )
    t = trowel_session.launch()
    status = t.call("experiments.status")
    assert status["names"] == []
    assert status["source"] == ""


# ---------- the resolved set agrees with `tur experiments` ----------

import os
import subprocess

import pytest

USER_FILE = ":enable [reflected-measures]\n"

MANIFESTS = {
    # The manifest's own key, with a symbol.
    "symbol": ("build.tur",
               '(defpackage p\n  :version "0.1.0"\n  :experiments [compiled-repl])\n'),
    # Keywords and strings name an experiment too.
    "keyword-and-string": ("build.tur",
                           '(defpackage p\n  :version "0.1.0"\n'
                           '  :experiments [:compiled-repl "refined-fn-types"])\n'),
    # Present but empty: the project opts out of the user file.
    "empty-opts-out": ("build.tur",
                       '(defpackage p\n  :version "0.1.0"\n  :experiments [])\n'),
    # The user file's key is not the manifest's: tur ignores it here.
    "user-key-in-manifest": ("build.tur",
                             '(defpackage p\n  :version "0.1.0"\n  (:enable [compiled-repl]))\n'),
    # A key that only appears in a comment or a string is not a key.
    "commented-out": ("build.tur",
                      '(defpackage p\n  :version "0.1.0"\n  ;; :experiments [compiled-repl]\n)\n'),
    "in-a-string": ("build.tur",
                    '(defpackage p\n  :version "0.1.0"\n'
                    '  :description ":experiments [compiled-repl]")\n'),
    # The sweet-exp manifest name is read too.
    "sweet": ("build.tur.sweet",
              '#lang sweet-exp\ndefpackage "p"\n  :version "0.1.0"\n'
              '  :experiments [compiled-repl]\n'),
}


def _tur_enabled(tur, proj, home):
    """The experiments `tur` itself turns on in `proj`: its ENABLED column."""
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"))
    out = subprocess.run([tur, "experiments"], cwd=proj, env=env, check=True,
                         capture_output=True, text=True, timeout=60).stdout
    rows = [line.split() for line in out.splitlines()[1:]]
    return {r[0] for r in rows if len(r) > 4 and r[4].startswith("yes")}


@pytest.mark.parametrize("case", MANIFESTS)
def test_matches_tur_experiments(case, trowel_session, tmp_path, tur_binary):
    trowel_session.experiments_file.write_text(USER_FILE)
    name, text = MANIFESTS[case]
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / name).write_text(text)
    (proj / "main.tur").write_text('(defn main [] (println "hello"))\n')

    t = trowel_session.launch()
    t.call("editor.open", {"path": str(proj / "main.tur")})
    status = t.call("experiments.status")

    assert set(status["names"]) == _tur_enabled(tur_binary, proj, tmp_path / "home")
    from_user = status["names"] == ["reflected-measures"]
    assert status["source"] == ("user settings" if from_user else "build.tur")
