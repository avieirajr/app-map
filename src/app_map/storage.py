"""Leitura e gravação do catálogo em arquivos JSON."""

import json
import os
from pathlib import Path

from .models import Catalog

FILES = ("applications", "interfaces")


def load(data_dir: Path) -> Catalog:
    """Carrega o catálogo; sem dados próprios ainda, usa os arquivos sample_*.json."""
    prefix = "" if any((data_dir / f"{name}.json").exists() for name in FILES) else "sample_"
    raw = {}
    for name in FILES:
        path = data_dir / f"{prefix}{name}.json"
        if path.exists():
            raw[name] = json.loads(path.read_text(encoding="utf-8"))
    return Catalog.model_validate(raw)


def save(catalog: Catalog, data_dir: Path) -> None:
    """Grava os dois arquivos; os temporários evitam JSON truncado se a escrita falhar."""
    # shortcut: a última gravação vence, sem trava entre usuários; migrar para um banco se houver edição simultânea
    data_dir.mkdir(parents=True, exist_ok=True)
    dumped = catalog.model_dump(mode="json")
    temps = []
    for name in FILES:
        tmp = data_dir / f"{name}.json.tmp"
        tmp.write_text(json.dumps(dumped[name], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temps.append((tmp, data_dir / f"{name}.json"))
    for tmp, target in temps:
        os.replace(tmp, target)
