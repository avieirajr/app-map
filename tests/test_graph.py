import json
import re

from app_map.graph import group_colors, to_html
from app_map.models import Catalog
from test_models import app, itf

HOSTILE = '</script><script>alert(1)</script> "q" __DAGRE__'


def test_html_embeds_catalog_safely():
    catalog = Catalog(applications=[app("a", name=HOSTILE), app("b")], interfaces=[itf(direction="bidirectional")])
    html = to_html(catalog, group_colors(catalog))
    assert "<script>alert(1)" not in html
    data = json.loads(re.search(r"^const \{ nodes, edges \} = (.*);$", html, re.M)[1])
    assert [n["name"] for n in data["nodes"]] == [HOSTILE, "b"]
    assert data["edges"][0]["bidirectional"] is True


def test_html_is_self_contained():
    html = to_html(Catalog(applications=[app()]), {"G": "#000"})
    assert not re.search(r"""(src|href)=["']?http""", html)


def test_group_color_does_not_depend_on_filter():
    catalog = Catalog(applications=[app("a"), app("b", group="H")])
    assert len(set(group_colors(catalog).values())) == 2
