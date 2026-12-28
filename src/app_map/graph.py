"""Gera o mapa interativo como um HTML autônomo (sem internet nem programas externos)."""

import json
from pathlib import Path

from .models import Application, Catalog, Interface

STATIC = Path(__file__).parent / "static"
PALETTE = ("#2563EB", "#EA580C", "#16A34A", "#9333EA", "#A16207", "#DC2626", "#0D9488", "#57534E")


def group_colors(catalog: Catalog) -> dict[str, str]:
    """Calcule sobre o catálogo completo para a cor do grupo não mudar ao filtrar."""
    groups = sorted({app.group for app in catalog.applications})
    return {group: PALETTE[i % len(PALETTE)] for i, group in enumerate(groups)}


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


def _join(*values: str | None) -> str:
    return " · ".join(filter(None, values))


def to_html(catalog: Catalog, colors: dict[str, str]) -> str:
    data = {
        "nodes": [
            {
                "id": app.id,
                "name": app.name,
                "group": app.group,
                "color": colors[app.group],
                "sla": app.sla or "",
                "lines": [
                    _join(app.type, app.hosted),
                    _join(app.tech_stack, app.database),
                    _join(app.maintenance, " ".join(app.countries)),
                ],
                "tooltip": _app_tooltip(app),
            }
            for app in catalog.applications
        ],
        "edges": [
            {
                "id": itf.id,
                "source": itf.source_app_id,
                "target": itf.target_app_id,
                "protocol": itf.protocol,
                "bidirectional": itf.direction == "bidirectional",
                "tooltip": _interface_tooltip(itf),
            }
            for itf in catalog.interfaces
        ],
    }
    # "<" escapado impede que um texto cadastrado feche a tag <script>.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    template = (STATIC / "graph.html").read_text(encoding="utf-8")
    dagre = (STATIC / "dagre.min.js").read_text(encoding="utf-8")
    return template.replace("__DAGRE__", dagre).replace("__DATA__", payload)
