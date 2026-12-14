"""Phase 2: load the curated CSVs into the central SQLite database."""
import sqlite3

import pandas as pd

from smartpack.data import DB_PATH, RAW


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    foods = pd.read_csv(RAW / "foods.csv")
    materials = pd.read_csv(RAW / "materials.csv")
    assert foods["food"].is_unique and materials["material"].is_unique
    with sqlite3.connect(DB_PATH) as con:
        foods.to_sql("foods", con, if_exists="replace", index=False)
        materials.to_sql("materials", con, if_exists="replace", index=False)
    print(f"Wrote {len(foods)} foods and {len(materials)} materials to {DB_PATH}")


if __name__ == "__main__":
    main()
