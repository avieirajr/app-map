from subprocess import CalledProcessError

import graphviz
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app_map import storage
from app_map.models import Catalog
from test_models import DATA, app, itf

SCRIPT = str(DATA.parent / "src" / "app_map" / "app.py")


@pytest.fixture
def ui(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MAP_DATA", str(tmp_path))
    storage.save(Catalog(applications=[app("a"), app("b", group="H")], interfaces=[itf()]), tmp_path)
    return AppTest.from_file(SCRIPT, default_timeout=30).run()


def field(widgets, label):
    return next(w for w in widgets if w.label == label)


def test_create_application(ui, tmp_path):
    field(ui.text_input, "Nome *").set_value("Nova App")
    field(ui.selectbox, "Grupo *").set_value("G")
    field(ui.selectbox, "Tipo *").set_value("API")
    field(ui.button, "Salvar aplicação").click().run()
    assert not ui.exception and not ui.error
    assert storage.load(tmp_path).applications[-1].id == "nova-app"


def test_duplicate_application_is_refused(ui, tmp_path):
    field(ui.text_input, "Nome *").set_value("A")
    field(ui.selectbox, "Grupo *").set_value("G")
    field(ui.selectbox, "Tipo *").set_value("API")
    field(ui.button, "Salvar aplicação").click().run()
    assert "duplicado" in ui.error[0].value
    assert len(storage.load(tmp_path).applications) == 2


def test_edit_application_keeps_id(ui, tmp_path):
    ui.selectbox(key="app_select").set_value("a").run()
    field(ui.text_input, "Nome *").set_value("Renomeada")
    field(ui.button, "Salvar aplicação").click().run()
    assert not ui.exception and not ui.error
    assert [(a.id, a.name) for a in storage.load(tmp_path).applications] == [("a", "Renomeada"), ("b", "b")]


def test_delete_interface_then_application(ui, tmp_path):
    ui.selectbox(key="app_select").set_value("a").run()
    assert field(ui.button, "Excluir aplicação").disabled
    ui.selectbox(key="itf_select").set_value("int-001").run()
    field(ui.button, "Excluir interface").click().run()
    field(ui.button, "Excluir aplicação").click().run()
    assert not ui.exception
    catalog = storage.load(tmp_path)
    assert [a.id for a in catalog.applications] == ["b"] and not catalog.interfaces


def test_create_interface(ui, tmp_path):
    field(ui.selectbox, "Origem *").set_value("b")
    field(ui.selectbox, "Destino *").set_value("a")
    field(ui.selectbox, "Protocolo *").set_value("MQ")
    field(ui.button, "Salvar interface").click().run()
    assert not ui.exception and not ui.error
    assert storage.load(tmp_path).interfaces[-1].id == "int-002"


def test_filter(ui):
    ui.multiselect(key="f_group").set_value(["H"]).run()
    assert ui.caption[0].value == "1 aplicações · 0 interfaces"


def test_corrupted_data_shows_error(ui, tmp_path):
    (tmp_path / "applications.json").write_text("{oops", encoding="utf-8")
    ui.run()
    assert not ui.exception and "Não foi possível ler" in ui.error[0].value


@pytest.mark.parametrize(
    "error", [graphviz.ExecutableNotFound(["dot"]), CalledProcessError(1, "dot", stderr=b"sem plugin")]
)
def test_graphviz_failure_does_not_break_the_page(ui, monkeypatch, error):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(graphviz.Source, "pipe", fail)
    st.cache_data.clear()
    ui.run()
    assert not ui.exception and "Graphviz" in ui.warning[0].value
    assert field(ui.button, "Salvar aplicação")
