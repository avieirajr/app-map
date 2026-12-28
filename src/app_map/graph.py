"""Geração dos grafos: estático (Graphviz) e interativo (pyvis)."""

import re

import graphviz
from pyvis.network import Network

from .models import Application, Catalog, Interface

PALETTE = ("#BBDEFB", "#FFE0B2", "#C8E6C9", "#E1BEE7", "#FFF9C4", "#FFCDD2", "#B2DFDB", "#D7CCC8")


def group_colors(catalog: Catalog) -> dict[str, str]:
    """Calcule sobre o catálogo completo para a cor do grupo não mudar ao filtrar."""
    groups = sorted({app.group for app in catalog.applications})
    return {group: PALETTE[i % len(PALETTE)] for i, group in enumerate(groups)}


def _record_label(app: Application) -> str:
    """Mesmo layout da planilha original: manutenção/SLA | nome, países, stack | hospedagem/tipo."""

    def esc(text: str | None) -> str:
        return re.sub(r"([\\{}|<>])", r"\\\1", text or "-")

    return (
        f"{{{esc(app.maintenance)}|{esc(app.sla)}}}"
        f"|{{{esc(app.name)}|{esc(' '.join(app.countries))}|{{{esc(app.tech_stack)}|{esc(app.database)}}}}}"
        f"|{{{esc(app.hosted)}|{esc(app.type)}}}"
    )


def _app_tooltip(app: Application) -> str:
    rows = (
        ("Grupo", app.group),
        ("Tipo", app.type),
        ("Manutenção", app.maintenance),
        ("SLA", app.sla),
        ("Hospedagem", app.hosted),
        ("Tecnologia", app.tech_stack),
        ("Banco", app.database),
        ("Países", ", ".join(app.countries)),
        ("Descrição", app.description),
    )
    return "\n".join([app.name, *(f"{label}: {value}" for label, value in rows if value)])


def _interface_tooltip(itf: Interface) -> str:
    return "\n".join(filter(None, (itf.protocol, itf.frequency, itf.description)))


def to_graphviz(catalog: Catalog, colors: dict[str, str]) -> graphviz.Digraph:
    dot = graphviz.Digraph("app_map", graph_attr={"rankdir": "LR", "fontname": "Helvetica"})
    dot.attr("node", shape="record", style="filled", fontname="Helvetica", fontsize="10")
    dot.attr("edge", fontname="Helvetica", fontsize="9")
    for i, group in enumerate(sorted({app.group for app in catalog.applications})):
        with dot.subgraph(name=f"cluster_{i}") as cluster:
            cluster.attr(label=graphviz.escape(group), style="dashed", color="gray50")
            for app in catalog.applications:
                if app.group == group:
                    cluster.node(
                        app.id,
                        _record_label(app),
                        fillcolor=colors[group],
                        tooltip=graphviz.escape(_app_tooltip(app)),
                    )
    for itf in catalog.interfaces:
        dot.edge(
            itf.source_app_id,
            itf.target_app_id,
            label=graphviz.escape(itf.protocol),
            dir="both" if itf.direction == "bidirectional" else "forward",
            tooltip=graphviz.escape(_interface_tooltip(itf)),
        )
    return dot


def to_html(catalog: Catalog, colors: dict[str, str]) -> str:
    net = Network(height="700px", width="100%", directed=True, cdn_resources="in_line")
    for app in catalog.applications:
        net.add_node(
            app.id,
            label=f"{app.name}\n({app.group})",
            title=_app_tooltip(app),
            color=colors[app.group],
            shape="box",
        )
    for itf in catalog.interfaces:
        net.add_edge(
            itf.source_app_id,
            itf.target_app_id,
            label=itf.protocol,
            title=_interface_tooltip(itf),
            color="#616161",
            arrows="to, from" if itf.direction == "bidirectional" else "to",
        )
    net.repulsion(node_distance=200, spring_length=200)
    return net.generate_html()
