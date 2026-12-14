"""Phase 3: generate a small synthetic training set.

Each scenario = one food + storage conditions + user preferences.
Every scenario is paired with every material and labelled with the
rule-engine suitability score plus Gaussian noise (simulating
disagreement between human experts).

Usage: python src/generate_synthetic.py [--scenarios 1500] [--seed 42]
"""
import argparse

import numpy as np
import pandas as pd

from smartpack.data import TRAINING_CSV, load_foods, load_materials
from smartpack.domain import score_rows

TEMP_RANGES = {"ambient": (15, 40), "chilled": (0, 10), "frozen": (-25, -12)}


def sample_scenarios(foods: pd.DataFrame, n: int, rng) -> pd.DataFrame:
    f = foods.sample(n, replace=True, random_state=rng.integers(1e9)).reset_index(drop=True)
    lo = f["storage"].map(lambda s: TEMP_RANGES[s][0])
    hi = f["storage"].map(lambda s: TEMP_RANGES[s][1])
    return pd.DataFrame({
        "scenario_id": np.arange(n),
        "food": f["food"],
        "storage_temp_c": np.round(rng.uniform(lo, hi), 1),
        "rh_pct": np.round(rng.uniform(30, 95, n), 0),
        "target_days": np.maximum(1, np.round(f["base_shelf_days"] * rng.uniform(0.3, 1.2, n))),
        "budget": rng.choice(["low", "medium", "high"], n, p=[0.35, 0.45, 0.2]),
        "sustainability_priority": np.round(rng.uniform(0, 1, n), 2),
        "need_transparency": (rng.random(n) < 0.3).astype(int),
    })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", type=int, default=1500)
    ap.add_argument("--noise", type=float, default=0.03)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    foods, materials = load_foods(False), load_materials(False)
    scen = sample_scenarios(foods, args.scenarios, rng)
    rows = (scen.merge(foods, on="food")
                .merge(materials, how="cross")
                .sort_values(["scenario_id", "material"]).reset_index(drop=True))
    scored = score_rows(rows)
    scored["suitability"] = np.clip(
        scored["rule_score"] + rng.normal(0, args.noise, len(scored)), 0, 1).round(4)

    out = scored[list(scen.columns) + ["material", "suitability"]]
    TRAINING_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(TRAINING_CSV, index=False)

    best = out.loc[out.groupby("scenario_id")["suitability"].idxmax()]
    print(f"Wrote {len(out):,} rows ({args.scenarios} scenarios x {len(materials)} materials) "
          f"to {TRAINING_CSV} ({TRAINING_CSV.stat().st_size / 1e6:.2f} MB)")
    print("\nHow often each material is the best choice:")
    print(best["material"].value_counts().to_string())


if __name__ == "__main__":
    main()
