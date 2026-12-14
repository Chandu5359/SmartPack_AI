"""Phase 5: recommend packaging materials for one situation.

Example:
  python src/recommend.py --food potato_chips --temp 30 --rh 75 \
      --target-days 120 --budget low --sustainability 0.6
"""
import argparse

import joblib
import pandas as pd

from smartpack.data import MODEL_PATH, load_foods, load_materials
from smartpack.domain import explain, score_rows
from smartpack.explain_model import contributions, top_reasons
from smartpack.features import build_features
from smartpack.mcdm import CRITERIA, rank_topsis

_MODEL = None


def _model():
    global _MODEL
    if _MODEL is None and MODEL_PATH.exists():
        _MODEL = joblib.load(MODEL_PATH)
    return _MODEL


def recommend(food: str, storage_temp_c: float, rh_pct: float, target_days: float,
              budget: str = "medium", sustainability_priority: float = 0.5,
              need_transparency: bool = False, explain_top: int = 3):
    """Rank all materials. Returns (ranked DataFrame, info dict)."""
    foods, materials = load_foods(), load_materials()
    if food not in set(foods["food"]):
        raise ValueError(f"Unknown food '{food}'. Choose from: {', '.join(foods['food'])}")
    scen = pd.DataFrame([{
        "food": food, "storage_temp_c": storage_temp_c, "rh_pct": rh_pct,
        "target_days": target_days, "budget": budget,
        "sustainability_priority": sustainability_priority,
        "need_transparency": int(need_transparency),
    }])
    rows = scen.merge(foods, on="food").merge(materials, how="cross")
    scored = score_rows(rows)
    scored["topsis_score"], weights, cr = rank_topsis(scored, sustainability_priority)

    bundle = _model()
    if bundle is not None:
        X = build_features(rows)[bundle["features"]]
        scored["ai_score"] = bundle["model"].predict(X).clip(0, 1)
    else:  # model not trained yet: fall back to the rule engine
        X = None
        scored["ai_score"] = scored["rule_score"]

    scored["reasons"] = scored.apply(explain, axis=1)
    scored = scored.sort_values("ai_score", ascending=False)
    scored["model_reasons"] = [[] for _ in range(len(scored))]
    if X is not None and explain_top:
        idx = scored.index[:explain_top]
        contrib = contributions(bundle["model"], X.loc[idx], bundle["baseline"])
        for i in idx:
            scored.at[i, "model_reasons"] = top_reasons(contrib.loc[i])

    info = {"ahp_weights": {k: float(v) for k, v in zip(CRITERIA, weights.round(3))},
            "consistency_ratio": round(cr, 4),
            "model_used": bundle is not None}
    return scored.reset_index(drop=True), info


def main():
    ap = argparse.ArgumentParser(description="SmartPack AI recommender")
    ap.add_argument("--food", required=True)
    ap.add_argument("--temp", type=float, required=True, help="storage temperature, C")
    ap.add_argument("--rh", type=float, default=60, help="relative humidity, %%")
    ap.add_argument("--target-days", type=float, required=True)
    ap.add_argument("--budget", choices=["low", "medium", "high"], default="medium")
    ap.add_argument("--sustainability", type=float, default=0.5, help="0..1 priority")
    ap.add_argument("--transparent", action="store_true", help="pack must be see-through")
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()

    res, info = recommend(a.food, a.temp, a.rh, a.target_days, a.budget,
                          a.sustainability, a.transparent)
    cols = ["material", "pack_format", "ai_score", "topsis_score", "shelf_life_days",
            "cost_per_pack", "co2_per_pack"]
    print(res[cols].head(a.top).round(3).to_string(index=True))
    print(f"\nAHP weights {info['ahp_weights']}  (consistency ratio {info['consistency_ratio']})")
    for i, row in res.head(3).iterrows():
        print(f"\n#{i + 1} {row['material']} [{row['pack_format']}]")
        for reason in row["reasons"]:
            print(f"  - {reason}")
        for reason in row["model_reasons"]:
            print(f"  * AI: {reason}")


if __name__ == "__main__":
    main()
