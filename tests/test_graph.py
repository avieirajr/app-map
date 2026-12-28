import shutil

import pytest

from app_map.graph import group_colors, to_graphviz, to_html
from app_map.models import Catalog
from test_models import app, itf

HOSTILE = r'A|B {x} <y> \N "q" </script><script>alert(1)</script>'


@pytest.fixture
def catalog():
    return Catalog(applications=[app("a", name=HOSTILE), app("b")], interfaces=[itf(direction="bidirectional")])


def test_html_escapes_data(catalog):
    html = to_html(catalog, group_colors(catalog))
    assert "</script><script>alert(1)" not in html
    assert '"to, from"' in html


def test_dot_source(catalog):
    source = to_graphviz(catalog, group_colors(catalog)).source
    assert "a -> b" in source and "dir=both" in source
    assert r"A\|B \{x\}" in source


@pytest.mark.skipif(not shutil.which("dot"), reason="Graphviz não instalado")
def test_svg_and_png(catalog):
    dot = to_graphviz(catalog, group_colors(catalog))
    assert "A|B {x} &lt;y&gt;" in dot.pipe(format="svg", encoding="utf-8").replace("&#160;", " ")
    assert dot.pipe(format="png").startswith(b"\x89PNG")
