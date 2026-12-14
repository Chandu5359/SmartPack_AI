"""Feature engineering shared by training and inference."""
import numpy as np
import pandas as pd

from .domain import BUDGET_USD, PROCESS_TEMP, REF_TEMP, add_pack_metrics

SCENARIO_COLS = ["storage_temp_c", "rh_pct", "target_days", "budget",
                 "sustainability_priority", "need_transparency"]
FOOD_COLS = ["moisture_pct", "fat_pct", "aw", "ph", "o2_sens", "moisture_sens",
             "light_sens", "grease_sens", "respiring", "base_shelf_days"]
MATERIAL_COLS = ["rh_sensitive", "density_kg_m3", "thickness_um", "max_temp_c",
                 "min_temp_c", "light_barrier", "transparency", "grease_resistance",
                 "wet_strength", "price_usd_kg", "co2_kg_per_kg", "recyclability",
                 "biodegradable", "liquid_ok", "pressure_ok"]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Model inputs from merged scenario + food + material rows.

    Only raw properties and simple derived quantities are used; the
    rule engine's own outputs (shelf life, scores) are deliberately left
    out so the model has to learn the relationships.
    """
    d = add_pack_metrics(df.copy())
    X = pd.DataFrame(index=d.index)
    X["storage_temp_c"] = d["storage_temp_c"]
    X["rh_pct"] = d["rh_pct"]
    X["log_target_days"] = np.log10(d["target_days"])
    X["budget_usd"] = d["budget"].map(BUDGET_USD)
    X["sustainability_priority"] = d["sustainability_priority"]
    X["need_transparency"] = d["need_transparency"]
    for c in FOOD_COLS:
        X[c] = d[c]
    X["log_base_shelf_days"] = np.log10(d["base_shelf_days"])
    X["is_liquid"] = d["state"].isin(["liquid", "carbonated"]).astype(int)
    X["is_carbonated"] = (d["state"] == "carbonated").astype(int)
    X["ref_temp_c"] = d["storage"].map(REF_TEMP)
    proc = d["process"].map(PROCESS_TEMP)
    X["process_temp_c"] = proc.fillna(0)
    for c in MATERIAL_COLS:
        X[c] = d[c]
    X["log_otr"] = np.log10(d["otr"] + 0.01)
    X["log_wvtr"] = np.log10(d["wvtr"] + 0.001)
    X["cost_per_pack"] = d["cost_per_pack"]
    X["co2_per_pack"] = d["co2_per_pack"]
    X["heat_margin_c"] = d["max_temp_c"] - np.fmax(d["storage_temp_c"], proc)
    X["cold_margin_c"] = d["storage_temp_c"] - d["min_temp_c"]
    X["cost_vs_budget"] = d["cost_per_pack"] / X["budget_usd"]
    return X
