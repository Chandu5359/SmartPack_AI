"""Paths and loaders for the central SmartPack database.

Built-in foods and materials live in the `foods` / `materials` tables
(rebuilt from the CSVs by build_db.py). Items that users add themselves
live in `custom_foods` / `custom_materials`, which build_db.py never
touches, and are merged in by the loaders.
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DB_PATH = PROCESSED / "smartpack.db"
TRAINING_CSV = PROCESSED / "training_data.csv"
MODEL_PATH = ROOT / "models" / "smartpack_model.joblib"
REPORTS = ROOT / "reports"

CUSTOM_TABLE = {"foods": "custom_foods", "materials": "custom_materials"}
KEY = {"foods": "food", "materials": "material"}


def _tables(con) -> set[str]:
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _base(table: str, con=None) -> pd.DataFrame:
    if con is not None and table in _tables(con):
        return pd.read_sql(f"SELECT * FROM {table}", con)
    return pd.read_csv(RAW / f"{table}.csv")


def load_custom(table: str) -> pd.DataFrame:
    """Only the user-added rows of 'foods' or 'materials' (may be empty)."""
    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as con:
            if CUSTOM_TABLE[table] in _tables(con):
                return pd.read_sql(f"SELECT * FROM {CUSTOM_TABLE[table]}", con)
    return pd.DataFrame(columns=_base(table).columns)


def _load(table: str, include_custom: bool = True) -> pd.DataFrame:
    """Read a table from the SQLite DB (CSV fallback), plus user-added rows."""
    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as con:
            base = _base(table, con)
    else:
        base = _base(table)
    if include_custom:
        custom = load_custom(table)
        if len(custom):
            base = pd.concat([base, custom[base.columns]], ignore_index=True)
    return base


def load_foods(include_custom: bool = True) -> pd.DataFrame:
    return _load("foods", include_custom)


def load_materials(include_custom: bool = True) -> pd.DataFrame:
    return _load("materials", include_custom)


def add_custom(table: str, record: dict) -> None:
    """Save one user-added food or material. Raises ValueError on bad input."""
    base = _load(table)
    key = KEY[table]
    missing = set(base.columns) - set(record)
    if missing:
        raise ValueError(f"Missing fields: {', '.join(sorted(missing))}")
    name = str(record[key]).strip()
    if not name:
        raise ValueError("Name is required")
    if name.lower() in set(base[key].str.lower()):
        raise ValueError(f"'{name}' already exists")
    row = pd.DataFrame([{**{c: record[c] for c in base.columns}, key: name}])
    row = row.astype(base.dtypes.to_dict())
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        if table not in _tables(con):  # DB not built yet: seed it from the CSV
            _base(table).to_sql(table, con, index=False)
        row.to_sql(CUSTOM_TABLE[table], con, if_exists="append", index=False)


def delete_custom(table: str, name: str) -> bool:
    """Remove a user-added item. Built-in items cannot be deleted."""
    if not DB_PATH.exists():
        return False
    with sqlite3.connect(DB_PATH) as con:
        if CUSTOM_TABLE[table] not in _tables(con):
            return False
        cur = con.execute(f"DELETE FROM {CUSTOM_TABLE[table]} WHERE {KEY[table]} = ?", (name,))
        return cur.rowcount > 0
