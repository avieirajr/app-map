import shutil

import pytest

from app_map import storage
from app_map.models import Catalog
from test_models import DATA, app


def test_samples_are_used_until_first_save(tmp_path):
    for name in storage.FILES:
        shutil.copy(DATA / f"sample_{name}.json", tmp_path)
    assert len(storage.load(tmp_path).applications) > 1
    catalog = Catalog(applications=[app(name="Ação")])
    storage.save(catalog, tmp_path)
    assert storage.load(tmp_path) == catalog
    assert "Ação" in (tmp_path / "applications.json").read_text(encoding="utf-8")
    assert not list(tmp_path.glob("*.tmp"))


def test_empty_folder_gives_empty_catalog(tmp_path):
    assert storage.load(tmp_path) == Catalog()


def test_corrupted_file_raises(tmp_path):
    (tmp_path / "applications.json").write_text("{oops", encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load(tmp_path)
