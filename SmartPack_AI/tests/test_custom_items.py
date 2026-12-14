"""User-added foods and materials (stored in a temporary copy of the DB)."""
import shutil

import pytest

import smartpack.data as data
from recommend import recommend


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    db = tmp_path / "smartpack.db"
    if data.DB_PATH.exists():
        shutil.copy(data.DB_PATH, db)
    monkeypatch.setattr(data, "DB_PATH", db)
    for t in ("foods", "materials"):  # start from built-ins only
        for name in data.load_custom(t)[data.KEY[t]]:
            data.delete_custom(t, name)
    return db


def _like(table, key, name, **changes):
    base = data.load_foods() if table == "foods" else data.load_materials()
    rec = base[base[data.KEY[table]] == key].iloc[0].to_dict()
    rec.update(changes, **{data.KEY[table]: name})
    return rec


def test_custom_food_is_recommendable_and_removable():
    n = len(data.load_foods())
    data.add_custom("foods", _like("foods", "fruit_juice", "Mango pulp", base_shelf_days=200))
    assert len(data.load_foods()) == n + 1
    assert len(data.load_foods(include_custom=False)) == n
    res, _ = recommend("Mango pulp", 25, 60, 150)
    assert len(res) == len(data.load_materials())
    assert data.delete_custom("foods", "Mango pulp")
    assert len(data.load_foods()) == n


def test_custom_material_is_ranked():
    data.add_custom("materials", _like("materials", "Paperboard (uncoated)", "Kraft bag",
                                       price_usd_kg=0.9))
    res, _ = recommend("rice", 25, 60, 300)
    assert "Kraft bag" in set(res["material"])


def test_duplicate_names_are_rejected():
    with pytest.raises(ValueError):
        data.add_custom("foods", _like("foods", "beer", "BEER"))


def test_built_in_items_cannot_be_deleted():
    assert not data.delete_custom("foods", "beer")
