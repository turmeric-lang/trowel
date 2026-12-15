"""Help > Turmeric Documentation: the bundled docs pack in a tab."""


def open_docs(trowel, **args):
    trowel.call("menu.invoke", {"path": ["Help", "Turmeric Documentation"]})
    return trowel.call("docs.open", args)


def test_menu_opens_the_pack_on_its_home_page(trowel):
    trowel.wait_output("turmeric>", timeout_ms=5000)
    trowel.call("menu.invoke", {"path": ["Help", "Turmeric Documentation"]})
    state = trowel.call("docs.state")
    assert state["article"] == ""
    assert state["version"]
    # The home page leads on the quickstart and the recently-added list.
    assert "Start here" in state["text"]
    assert "Recently Added" in state["text"]
    assert len(state["recent"]) == 10


def test_second_open_reuses_the_tab(trowel):
    trowel.wait_output("turmeric>", timeout_ms=5000)

    def tab_count():
        return trowel.call("window.list")["windows"][0]["tab_count"]

    open_docs(trowel)
    after_first = tab_count()
    open_docs(trowel, article="quickstart")
    assert tab_count() == after_first


def test_article_by_slug_renders_its_body(trowel):
    state = open_docs(trowel, article="quickstart")
    assert state["article"] == "guides/quickstart.html"
    assert "Turmeric is a Lisp-family language" in state["text"]


def test_code_toggle_chrome_is_gone_and_one_syntax_shows(trowel):
    state = open_docs(trowel, article="quickstart", code_syntax="turmeric")
    assert "(+ 1 2)" in state["text"]
    assert "{1 + 2}" not in state["text"]
    assert "sweet-exp" not in state["text"]  # the toggle buttons
    state = trowel.call("docs.open", {"code_syntax": "sweet-exp"})
    assert "{1 + 2}" in state["text"]
    assert "(+ 1 2)" not in state["text"]


def test_search_ranks_the_exact_module_first(trowel):
    state = open_docs(trowel, query="arc")
    assert state["results"][0] == "api/arc.html"


def test_search_matches_api_symbols_and_requires_every_term(trowel):
    state = open_docs(trowel, query="arc-downgrade")
    assert "api/arc.html" in state["results"]
    state = trowel.call("docs.open", {"query": "arc-downgrade zzzznotaword"})
    assert state["results"] == []


def test_clearing_search_restores_the_nav_tree(trowel):
    state = open_docs(trowel, query="arc")
    narrowed = len(state["results"])
    state = trowel.call("docs.open", {"query": ""})
    assert len(state["results"]) > narrowed


# ---------- Categories | Tags ----------
#
# The Guides section groups by category or by tag, as the website's guides
# index and Try Turmeric's docs pane do: tags in alphabetical order, the
# untagged guides under a trailing "other", a guide with several tags listed
# under each, and the choice remembered.

import json
import sys

from conftest import BIN


def _bundled_pack():
    root = (BIN.parent.parent / "Resources" if sys.platform == "darwin" else BIN.parent)
    return root / "turmeric-docs"


def _pack_guides():
    return json.loads((_bundled_pack() / "index.json").read_text())["guides"]


def test_guides_group_by_category_by_default(trowel):
    state = open_docs(trowel)
    assert state["tag_switch"] is True
    assert state["guide_view"] == "category"
    names = [g["name"] for g in state["guide_groups"]]
    assert set(names) == {e["category"] for e in _pack_guides()}
    assert len(names) == len(set(names))
    assert "other" not in names


def test_tag_view_lists_tags_alphabetically_with_other_last(trowel):
    state = open_docs(trowel, guide_view="tag")
    assert state["guide_view"] == "tag"
    names = [g["name"] for g in state["guide_groups"]]
    tags = {t for e in _pack_guides() for t in e.get("tags", [])}
    untagged = [e["path"] for e in _pack_guides() if not e.get("tags")]
    real = names[:-1] if untagged else names
    assert set(real) == tags
    assert real == sorted(real, key=str.lower)
    if untagged:
        assert names[-1] == "other"
        assert set(untagged) <= set(state["guide_groups"][-1]["paths"])
    # The home page's Browse section follows the switch.
    assert "Browse by tag" in state["text"]


def test_a_guide_with_several_tags_is_listed_under_each(trowel):
    state = open_docs(trowel, guide_view="tag")
    by_name = {g["name"]: g["paths"] for g in state["guide_groups"]}
    multi = next(e for e in _pack_guides() if len(e.get("tags", [])) > 1)
    for tag in multi["tags"]:
        assert multi["path"] in by_name[tag], tag
    # ...and each group keeps the pack's own order.
    order = {e["path"]: i for i, e in enumerate(_pack_guides())}
    for paths in by_name.values():
        assert paths == sorted(paths, key=order.__getitem__)


def test_switching_back_restores_the_categories(trowel):
    before = open_docs(trowel)["guide_groups"]
    trowel.call("docs.open", {"guide_view": "tag"})
    state = trowel.call("docs.open", {"guide_view": "category"})
    assert state["guide_view"] == "category"
    assert state["guide_groups"] == before
    assert "Browse by tag" not in state["text"]


def test_an_unknown_view_reads_as_categories(trowel):
    state = open_docs(trowel, guide_view="tag")
    state = trowel.call("docs.open", {"guide_view": "bogus"})
    assert state["guide_view"] == "category"


def test_a_search_replaces_the_grouping_and_clearing_brings_it_back(trowel):
    open_docs(trowel, guide_view="tag")
    state = trowel.call("docs.open", {"query": "arc"})
    assert state["guide_groups"] == []
    state = trowel.call("docs.open", {"query": ""})
    assert state["guide_view"] == "tag"
    assert state["guide_groups"][-1]["name"] == "other"


def test_the_guide_view_is_remembered(trowel_session):
    t = trowel_session.launch()
    open_docs(t, guide_view="tag")
    trowel_session.quit(t)
    t = trowel_session.launch()
    state = open_docs(t)
    assert state["guide_view"] == "tag"


def test_a_pack_without_tags_hides_the_switch(trowel_session, tmp_path, monkeypatch):
    src = _bundled_pack()
    pack = tmp_path / "pack"
    pack.mkdir()
    for child in src.iterdir():
        if child.name != "index.json":
            (pack / child.name).symlink_to(child)
    index = json.loads((src / "index.json").read_text())
    for e in index["guides"]:
        e.pop("tags", None)
    (pack / "index.json").write_text(json.dumps(index))
    monkeypatch.setenv("TROWEL_DOCS_DIR", str(pack))

    t = trowel_session.launch()
    state = open_docs(t, guide_view="tag")
    assert state["tag_switch"] is False
    assert state["guide_view"] == "category"
    assert "other" not in [g["name"] for g in state["guide_groups"]]
