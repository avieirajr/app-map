"""Interface web: streamlit run src/app_map/app.py"""

import os
from collections.abc import Iterable
from pathlib import Path
from subprocess import CalledProcessError
from typing import get_args

import graphviz
import streamlit as st
from pydantic import ValidationError

from app_map import storage
from app_map.graph import group_colors, to_graphviz, to_html
from app_map.models import SLA, Application, Catalog, Direction, Frequency, Interface, Maintenance, slugify

DATA_DIR = Path(os.environ.get("APP_MAP_DATA", "data"))
NEW = ""


def options(values: Iterable[str | None]) -> list:
    return sorted(set(values), key=lambda v: v or "")


def blank(value: str | None) -> str:
    return value or "(vazio)"


def messages(error: ValidationError) -> str:
    return "\n".join(
        f"- {'.'.join(map(str, e['loc']))}: {e['msg']}" if e["loc"] else f"- {e['msg']}" for e in error.errors()
    )


def commit(applications: list, interfaces: list, message: str) -> None:
    """Valida o catálogo inteiro antes de gravar; em caso de erro nada muda no disco."""
    storage.save(Catalog(applications=applications, interfaces=interfaces), DATA_DIR)
    st.session_state.saved = message
    # Trocar a versão recria os formulários com os valores gravados.
    st.session_state.version = st.session_state.get("version", 0) + 1
    st.rerun()


def replace_or_add(items: list, old, new) -> list:
    return [new if item is old else item for item in items] if old else [*items, new]


def choice(label: str, values: Iterable[str], current: str | None, key: str, **kwargs):
    values = list(values)
    return st.selectbox(label, values, index=values.index(current) if current in values else None, key=key, **kwargs)


@st.cache_data(max_entries=20, show_spinner=False)
def render(source: str, fmt: str) -> bytes:
    return graphviz.Source(source).pipe(format=fmt)


def sidebar_filters(catalog: Catalog) -> Catalog:
    apps = catalog.applications
    with st.sidebar:
        st.header("Filtros")
        return catalog.filter(
            countries=st.multiselect("País", options(c for a in apps for c in a.countries), key="f_country"),
            slas=st.multiselect("SLA", options(a.sla for a in apps), format_func=blank, key="f_sla"),
            hosted=st.multiselect("Hospedagem", options(a.hosted for a in apps), format_func=blank, key="f_hosted"),
            groups=st.multiselect("Grupo", options(a.group for a in apps), key="f_group"),
        )


def map_tab(view: Catalog, colors: dict[str, str]) -> None:
    if not view.applications:
        st.info("Nenhuma aplicação corresponde aos filtros.")
        return
    dot = to_graphviz(view, colors)
    html = to_html(view, colors)
    if st.radio("Visualização", ["Interativa", "Estática"], horizontal=True) == "Interativa":
        st.iframe(html, height=720)
    else:
        st.graphviz_chart(dot, width="stretch")

    columns = st.columns(3)
    columns[0].download_button("Exportar HTML", html, "app-map.html", "text/html")
    try:
        for column, fmt, mime in ((columns[1], "svg", "image/svg+xml"), (columns[2], "png", "image/png")):
            column.download_button(f"Exportar {fmt.upper()}", render(dot.source, fmt), f"app-map.{fmt}", mime)
    except graphviz.ExecutableNotFound:
        columns[1].warning("Instale o Graphviz (`dot`) para exportar SVG e PNG.")
    except CalledProcessError as error:
        columns[2].warning(f"O Graphviz falhou ao gerar a imagem: {error.stderr.decode(errors='replace')}")


def applications_tab(catalog: Catalog, view: Catalog) -> None:
    apps = catalog.applications
    st.dataframe([a.model_dump() for a in view.applications], hide_index=True)
    by_id = {a.id: a for a in view.applications}
    selected = st.selectbox(
        "Aplicação",
        [NEW, *by_id],
        format_func=lambda i: f"{by_id[i].name} ({i})" if i else "➕ Nova aplicação",
        key="app_select",
    )
    app = by_id.get(selected)
    key = f"app_{selected}_{st.session_state.get('version', 0)}_"

    with st.form(key + "form"):
        left, right = st.columns(2)
        with left:
            name = st.text_input("Nome *", app.name if app else "", key=key + "name")
            group = choice(
                "Grupo *", options(a.group for a in apps), app and app.group, key + "group", accept_new_options=True
            )
            type_ = choice(
                "Tipo *",
                options({"Application", "Service", "API", "Database"} | {a.type for a in apps}),
                app and app.type,
                key + "type",
                accept_new_options=True,
            )
            maintenance = choice("Manutenção", get_args(Maintenance), app and app.maintenance, key + "maintenance")
            sla = choice("SLA", get_args(SLA), app and app.sla, key + "sla")
        with right:
            hosted = st.text_input("Hospedagem", app.hosted if app else "", key=key + "hosted")
            tech_stack = st.text_input("Tecnologia", app.tech_stack if app else "", key=key + "tech")
            database = st.text_input("Banco de dados", app.database if app else "", key=key + "database")
            countries = st.multiselect(
                "Países (digite para incluir)",
                options(c for a in apps for c in a.countries),
                app.countries if app else [],
                accept_new_options=True,
                key=key + "countries",
            )
            description = st.text_area("Descrição", app.description if app else "", key=key + "description")
        submitted = st.form_submit_button("Salvar aplicação", type="primary", key=key + "save")

    if submitted:
        try:
            new = Application(
                id=app.id if app else slugify(name),
                name=name,
                group=group or "",
                type=type_ or "",
                maintenance=maintenance,
                sla=sla,
                hosted=hosted,
                tech_stack=tech_stack,
                database=database,
                countries=countries,
                description=description,
            )
            commit(replace_or_add(apps, app, new), catalog.interfaces, f"Aplicação {new.name} salva.")
        except ValidationError as error:
            st.error(messages(error))

    if app:
        linked = [i.id for i in catalog.interfaces if app.id in (i.source_app_id, i.target_app_id)]
        if linked:
            st.caption(f"Para excluir esta aplicação, remova antes as interfaces: {', '.join(linked)}.")
        if st.button("Excluir aplicação", disabled=bool(linked), key=key + "delete"):
            commit([a for a in apps if a is not app], catalog.interfaces, f"Aplicação {app.name} excluída.")


def interfaces_tab(catalog: Catalog, view: Catalog) -> None:
    names = {a.id: a.name for a in catalog.applications}
    if not names:
        st.info("Cadastre uma aplicação primeiro.")
        return
    st.dataframe([i.model_dump() for i in view.interfaces], hide_index=True)
    by_id = {i.id: i for i in view.interfaces}

    def describe(id_: str) -> str:
        if not id_:
            return "➕ Nova interface"
        i = by_id[id_]
        return f"{id_}: {names[i.source_app_id]} → {names[i.target_app_id]} ({i.protocol})"

    selected = st.selectbox("Interface", [NEW, *by_id], format_func=describe, key="itf_select")
    itf = by_id.get(selected)
    key = f"itf_{selected}_{st.session_state.get('version', 0)}_"

    with st.form(key + "form"):
        left, right = st.columns(2)
        with left:
            source = choice("Origem *", names, itf and itf.source_app_id, key + "source", format_func=names.get)
            target = choice("Destino *", names, itf and itf.target_app_id, key + "target", format_func=names.get)
            protocol = choice(
                "Protocolo *",
                options({"REST", "SOAP", "MQ", "Batch/File", "DB Link"} | {i.protocol for i in catalog.interfaces}),
                itf and itf.protocol,
                key + "protocol",
                accept_new_options=True,
            )
        with right:
            direction = st.radio(
                "Direção",
                get_args(Direction),
                index=get_args(Direction).index(itf.direction) if itf else 0,
                horizontal=True,
                key=key + "direction",
            )
            frequency = choice("Frequência", get_args(Frequency), itf and itf.frequency, key + "frequency")
            description = st.text_area("O que trafega", itf.description if itf else "", key=key + "description")
        submitted = st.form_submit_button("Salvar interface", type="primary", key=key + "save")

    if submitted:
        try:
            new = Interface(
                id=itf.id if itf else catalog.next_interface_id(),
                source_app_id=source or "",
                target_app_id=target or "",
                protocol=protocol or "",
                direction=direction,
                frequency=frequency,
                description=description,
            )
            commit(catalog.applications, replace_or_add(catalog.interfaces, itf, new), f"Interface {new.id} salva.")
        except ValidationError as error:
            st.error(messages(error))

    if itf and st.button("Excluir interface", key=key + "delete"):
        commit(catalog.applications, [i for i in catalog.interfaces if i is not itf], f"Interface {itf.id} excluída.")


def main() -> None:
    st.set_page_config(page_title="app-map", page_icon="🗺️", layout="wide")
    st.title("Mapa de Aplicações")
    try:
        catalog = storage.load(DATA_DIR)
    except (ValueError, OSError) as error:
        st.error(f"Não foi possível ler os dados em `{DATA_DIR}`. Corrija os arquivos e recarregue.\n\n{error}")
        st.stop()

    if saved := st.session_state.pop("saved", None):
        st.toast(saved)

    view = sidebar_filters(catalog)
    st.caption(f"{len(view.applications)} aplicações · {len(view.interfaces)} interfaces")
    map_, apps, interfaces = st.tabs(["Mapa", "Aplicações", "Interfaces"])
    with map_:
        map_tab(view, group_colors(catalog))
    with apps:
        applications_tab(catalog, view)
    with interfaces:
        interfaces_tab(catalog, view)


main()
