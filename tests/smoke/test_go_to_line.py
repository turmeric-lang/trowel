"""Go > Go to Line: the "LINE" / "LINE:COL" parser and the jump it makes.

The dialog itself is a modal QInputDialog the control socket cannot type into,
so editor.go_to_line feeds the same MainWindow::goToLineSpec the dialog does.
Three bugs lived here with nothing to catch them:
- `12:3` read only the first character of the line (`text.left(col)` for
  `text.left(colon)`), so it went to line 1;
- the 1-based line and column went into the 0-based posFromLineCol, one line
  and one column past what was asked for;
- the editor never took keyboard focus: ScintillaEdit::setFocus(bool) hid
  QWidget::setFocus.
"""

import pytest

# Twenty lines of distinct width, so a column clamp is visible.
TEXT = "".join(f"line {n:02d} " + "x" * n + "\n" for n in range(1, 21))


@pytest.fixture
def editor(trowel):
    trowel.call("editor.set_text", {"text": TEXT})
    trowel.call("editor.set_cursor", {"line": 0, "col": 0})
    return trowel


def _go(trowel, spec):
    return trowel.call("editor.go_to_line", {"spec": spec})["ok"]


def _caret(trowel):
    c = trowel.call("editor.get_cursor")
    return c["line"], c["col"]  # 0-based


@pytest.mark.parametrize("spec,want", [
    ("12", (11, 0)),       # a bare line goes to its start
    ("12:3", (11, 2)),     # two-digit line WITH a column: the left(col) bug
    ("5:1", (4, 0)),
    (" 7 : 4 ", (6, 3)),   # whitespace around either number
    ("3:999", (2, len("line 03 xxx"))),  # column clamps to the line's end
    ("999", (20, 0)),      # past the end: the last line (the empty one after the final \n)
    ("1:0", (0, 0)),       # column below 1 means column 1
])
def test_go_to_line_lands_where_asked(editor, spec, want):
    assert _go(editor, spec) is True
    assert _caret(editor) == want


@pytest.mark.parametrize("spec", ["", "abc", "0", "-3", ":4", "x:2"])
def test_a_spec_that_does_not_parse_leaves_the_caret(editor, spec):
    editor.call("editor.set_cursor", {"line": 4, "col": 2})
    assert _go(editor, spec) is False
    assert _caret(editor) == (4, 2)


def test_go_to_line_leaves_no_selection(editor):
    editor.call("editor.set_selection", {"start": 0, "end": 30})
    _go(editor, "10:2")
    c = editor.call("editor.get_cursor")
    assert c["selection"][0] == c["selection"][1] == c["pos"]


def test_go_to_line_focuses_the_editor(editor):
    editor.call("window.focus", {"pane": "repl"})
    if editor.call("window.focus_info")["editor"]:
        pytest.skip("this platform could not move focus away from the editor")
    _go(editor, "8:2")
    assert editor.call("window.focus_info")["editor"] is True
