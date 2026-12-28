"""Schema do catálogo: aplicações, interfaces e integridade entre elas."""

import re
import unicodedata
from collections import Counter
from collections.abc import Collection
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Maintenance = Literal["LOCAL", "REGIONAL", "GLOBAL"]
SLA = Literal["PLATINUM", "GOLD", "SILVER", "BRONZE"]
Direction = Literal["unidirectional", "bidirectional"]
Frequency = Literal["real-time", "daily", "monthly"]

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Text = Annotated[str, StringConstraints(min_length=1)]
# Até 5 letras para aceitar regiões (ex.: LATAM) além dos códigos ISO.
Country = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{2,5}$")]


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Application(_Record):
    id: Slug
    name: Text
    group: Text
    type: Text
    maintenance: Maintenance | None = None
    sla: SLA | None = None
    hosted: str = ""
    tech_stack: str = ""
    database: str = ""
    countries: list[Country] = []
    description: str = ""

    @field_validator("countries")
    @classmethod
    def _unique_countries(cls, value: list[str]) -> list[str]:
        return sorted(set(value))


class Interface(_Record):
    id: Slug
    source_app_id: Slug
    target_app_id: Slug
    protocol: Text
    direction: Direction = "unidirectional"
    frequency: Frequency | None = None
    description: str = ""


class Catalog(_Record):
    applications: list[Application] = Field(default_factory=list)
    interfaces: list[Interface] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_integrity(self) -> "Catalog":
        errors = []
        for label, items in (("aplicação", self.applications), ("interface", self.interfaces)):
            counts = Counter(item.id for item in items)
            errors += [f"id de {label} duplicado: {id_}" for id_, n in counts.items() if n > 1]
        app_ids = {app.id for app in self.applications}
        for itf in self.interfaces:
            for app_id in (itf.source_app_id, itf.target_app_id):
                if app_id not in app_ids:
                    errors.append(f"interface {itf.id} aponta para aplicação inexistente: {app_id}")
        if errors:
            raise ValueError("; ".join(errors))
        return self

    def filter(
        self,
        countries: Collection[str] = (),
        slas: Collection[str | None] = (),
        hosted: Collection[str] = (),
        groups: Collection[str] = (),
    ) -> "Catalog":
        """Filtro vazio = sem restrição. Mantém só interfaces com as duas pontas visíveis."""
        apps = [
            app
            for app in self.applications
            if (not countries or set(countries) & set(app.countries))
            and (not slas or app.sla in slas)
            and (not hosted or app.hosted in hosted)
            and (not groups or app.group in groups)
        ]
        ids = {app.id for app in apps}
        return Catalog(
            applications=apps,
            interfaces=[i for i in self.interfaces if {i.source_app_id, i.target_app_id} <= ids],
        )

    def next_interface_id(self) -> str:
        used = [int(m[1]) for i in self.interfaces if (m := re.fullmatch(r"int-(\d+)", i.id))]
        return f"int-{max(used, default=0) + 1:03d}"


def slugify(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
