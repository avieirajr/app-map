import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app_map import storage
from app_map.models import Application, Catalog, Interface, slugify

DATA = Path(__file__).parent.parent / "data"


def app(id_="a", **kwargs):
    return Application(**{"id": id_, "name": id_, "group": "G", "type": "Service", **kwargs})


def itf(source="a", target="b", **kwargs):
    return Interface(**{"id": "int-001", "source_app_id": source, "target_app_id": target, "protocol": "REST", **kwargs})


def test_sample_files_are_valid():
    raw = {n: json.loads((DATA / f"sample_{n}.json").read_text(encoding="utf-8")) for n in storage.FILES}
    catalog = Catalog.model_validate(raw)
    assert catalog.applications and catalog.interfaces


def test_interface_to_unknown_application_is_rejected():
    with pytest.raises(ValidationError, match="inexistente: ghost"):
        Catalog(applications=[app()], interfaces=[itf(target="ghost")])


def test_duplicate_ids_are_rejected():
    with pytest.raises(ValidationError, match="duplicado: a"):
        Catalog(applications=[app(), app()])
    with pytest.raises(ValidationError, match="duplicado: int-001"):
        Catalog(applications=[app("a"), app("b")], interfaces=[itf(), itf()])


@pytest.mark.parametrize(
    "bad", [{"id": "Not A Slug"}, {"name": " "}, {"sla": "DIAMOND"}, {"countries": ["B1"]}, {"unknown": 1}]
)
def test_invalid_application_fields_are_rejected(bad):
    with pytest.raises(ValidationError):
        app(**bad)


def test_countries_are_normalized():
    assert app(countries=["mx", "BR", "br"]).countries == ["BR", "MX"]


def test_filter_combines_criteria_and_drops_dangling_interfaces():
    catalog = Catalog(
        applications=[app("a", countries=["BR"], sla="GOLD"), app("b", countries=["BR", "AR"]), app("c", group="H")],
        interfaces=[itf("a", "b"), itf("b", "c", id="int-002")],
    )
    view = catalog.filter(countries=["BR"])
    assert [a.id for a in view.applications] == ["a", "b"]
    assert [i.id for i in view.interfaces] == ["int-001"]
    assert [a.id for a in catalog.filter(countries=["BR"], slas=[None]).applications] == ["b"]
    assert [a.id for a in catalog.filter(groups=["H"]).applications] == ["c"]
    assert catalog.filter() == catalog


def test_ids():
    assert slugify("  Gestão de Pedidos (v2) ") == "gestao-de-pedidos-v2"
    catalog = Catalog(applications=[app("a"), app("b")], interfaces=[itf(id="int-009"), itf(id="custom")])
    assert catalog.next_interface_id() == "int-010"
