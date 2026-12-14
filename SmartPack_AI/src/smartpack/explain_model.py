"""Local explanations for the ML model (dependency-free, SHAP-like).

For one prediction, each feature is replaced in turn by its typical
(training median) value; the change in predicted score is that
feature's contribution. Positive = the feature's actual value pushed
this material up.
"""
import numpy as np
import pandas as pd

PRETTY = {
    "storage_temp_c": "storage temperature", "rh_pct": "humidity",
    "log_target_days": "target shelf life", "budget_usd": "budget",
    "sustainability_priority": "sustainability priority",
    "need_transparency": "see-through requirement", "o2_sens": "food O2 sensitivity",
    "moisture_sens": "food moisture sensitivity", "light_sens": "food light sensitivity",
    "grease_sens": "food fat/grease", "respiring": "fresh produce (respiring)",
    "base_shelf_days": "food's base shelf life", "log_base_shelf_days": "food's base shelf life",
    "is_liquid": "liquid food", "is_carbonated": "carbonated drink",
    "process_temp_c": "processing temperature", "ref_temp_c": "storage class",
    "log_otr": "oxygen barrier (OTR)", "log_wvtr": "moisture barrier (WVTR)",
    "rh_sensitive": "barrier humidity sensitivity", "light_barrier": "light barrier",
    "transparency": "transparency", "grease_resistance": "grease resistance",
    "wet_strength": "wet strength", "recyclability": "recyclability",
    "biodegradable": "biodegradability", "liquid_ok": "liquid-tight format",
    "pressure_ok": "pressure-rated format", "cost_per_pack": "cost per pack",
    "co2_per_pack": "CO2 per pack", "cost_vs_budget": "cost vs budget",
    "heat_margin_c": "heat resistance margin", "cold_margin_c": "cold resistance margin",
    "max_temp_c": "max service temperature", "min_temp_c": "min service temperature",
}


def contributions(model, X: pd.DataFrame, baseline: pd.Series) -> pd.DataFrame:
    """Return a (rows x features) frame of occlusion contributions."""
    base_pred = model.predict(X)
    out = np.zeros(X.shape)
    for j, col in enumerate(X.columns):
        Xp = X.copy()
        Xp[col] = baseline[col]
        out[:, j] = base_pred - model.predict(Xp)
    return pd.DataFrame(out, index=X.index, columns=X.columns)


def top_reasons(contrib_row: pd.Series, k: int = 5) -> list[str]:
    top = contrib_row.reindex(contrib_row.abs().sort_values(ascending=False).index).head(k)
    lines = []
    for feat, val in top.items():
        if abs(val) < 0.005:
            continue
        arrow = "raised" if val > 0 else "lowered"
        lines.append(f"{PRETTY.get(feat, feat)} {arrow} the AI score by {abs(val):.2f}")
    return lines
