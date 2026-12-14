"""Domain rules: shelf life, cost, sustainability and suitability scoring.

All functions work on a merged DataFrame where each row is one
(scenario, food, material) combination, so thousands of rows are scored
at once. The same rules are used to (a) generate synthetic training
labels and (b) explain recommendations at run time.

Assumptions (simplified, documented for the report):
- Every pack has the same surface area (PACK_AREA_M2, ~a 500 g pouch/jar).
- OTR is given at 23 C / 0% RH and WVTR at 38 C / 90% RH for the
  material's typical thickness; both roughly double per +10 C.
- Humidity-sensitive barriers (EVOH, nylon) lose up to 10x OTR at high RH.
- A food reaches its base shelf life when OTR/WVTR equal its reference
  requirement; better barriers extend it (capped at +30%), worse ones
  shorten it with a power law.
- Temperature acts on shelf life through a Q10 model.
- Liquids need a liquid-tight pack format; carbonated drinks also need a
  pressure-rated one (PET bottle, glass, can).
- The budget is a soft limit: a pack over budget keeps sqrt(budget/cost)
  of its score, so a much better pack slightly over budget can still win.
"""
import numpy as np
import pandas as pd

PACK_AREA_M2 = 0.06
PROCESS_TEMP = {"none": np.nan, "hot_fill": 85.0, "retort": 121.0}
REF_TEMP = {"ambient": 25.0, "chilled": 4.0, "frozen": -18.0}
BUDGET_USD = {"low": 0.03, "medium": 0.10, "high": 0.40}
RESPIRATION_MIN_OTR = 1500.0  # produce needs a breathable film below this


def add_pack_metrics(d: pd.DataFrame) -> pd.DataFrame:
    d["pack_mass_kg"] = PACK_AREA_M2 * d["thickness_um"] * 1e-6 * d["density_kg_m3"]
    d["cost_per_pack"] = d["pack_mass_kg"] * d["price_usd_kg"] + d["conversion_cost_usd"]
    d["co2_per_pack"] = d["pack_mass_kg"] * d["co2_kg_per_kg"]
    return d


def score_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with shelf-life, cost, sustainability and rule scores."""
    d = add_pack_metrics(df.copy())
    T = d["storage_temp_c"]
    RH = d["rh_pct"]

    # --- Effective barrier under the actual storage conditions
    rh_mult = 1 + 9 * d["rh_sensitive"] * np.clip((RH - 50) / 40, 0, 1)
    d["otr_eff"] = np.maximum(d["otr"] * rh_mult * 2 ** ((T - 23) / 10), 0.01)
    grad = np.maximum((d["aw"] - RH / 100).abs(), 0.05)
    d["wvtr_eff"] = np.maximum(d["wvtr"] * grad / 0.9 * 2 ** ((T - 38) / 10), 0.001)

    # --- What the food needs
    d["otr_required"] = 10 ** (4.5 - 4.5 * d["o2_sens"])
    d["wvtr_required"] = 10 ** (3 - 3 * d["moisture_sens"])

    f_o2 = np.minimum(1.3, (d["otr_required"] / d["otr_eff"]) ** 0.3)
    f_w = np.minimum(1.3, (d["wvtr_required"] / d["wvtr_eff"]) ** 0.3)
    # Produce respiration slows with cold at about the same rate as film
    # permeation, so compare the film's 23 C OTR against the 23 C need.
    f_resp = np.where(d["respiring"] == 1,
                      np.minimum(1, np.maximum(d["otr"], 0.01) / RESPIRATION_MIN_OTR) ** 0.6,
                      1.0)
    f_light = 1 - 0.6 * d["light_sens"] * (1 - d["light_barrier"])
    f_grease = 1 - 0.5 * d["grease_sens"] * (1 - d["grease_resistance"])
    q10 = np.where(d["aw"] < 0.6, 2.0, 3.0)
    f_temp = q10 ** ((d["storage"].map(REF_TEMP) - T) / 10)

    d["f_oxygen"], d["f_moisture"], d["f_respiration"] = f_o2, f_w, f_resp
    d["f_light"], d["f_grease"], d["f_temp"] = f_light, f_grease, f_temp
    d["shelf_life_days"] = (d["base_shelf_days"] * f_temp *
                            np.minimum(f_o2, f_w) * f_resp * f_light * f_grease)

    # --- Component scores (0..1)
    d["tech_score"] = 1 / (1 + (d["target_days"] / d["shelf_life_days"]) ** 3)
    budget = d["budget"].map(BUDGET_USD)
    d["cost_score"] = 1 / (1 + (d["cost_per_pack"] / budget) ** 3)
    co2n = np.clip(np.log10(d["co2_per_pack"].clip(lower=1e-6) / 0.002) / np.log10(250), 0, 1)
    d["sustainability_score"] = (0.4 * d["recyclability"] + 0.2 * d["biodegradable"]
                                 + 0.4 * (1 - co2n))

    # --- Hard / soft constraints
    proc = d["process"].map(PROCESS_TEMP)
    hottest = np.fmax(T, proc)
    feas = np.where(hottest > d["max_temp_c"], 0.02, 1.0)
    feas = feas * np.where(T < d["min_temp_c"], 0.05, 1.0)
    feas = feas * np.where((d["need_transparency"] == 1) & (d["transparency"] < 0.5), 0.3, 1.0)
    wet = np.maximum(RH, d["aw"] * 100)
    feas = feas * (1 - (1 - d["wet_strength"]) * np.clip((wet - 60) / 35, 0, 1))
    is_fluid = d["state"].isin(["liquid", "carbonated"])
    feas = feas * np.where(is_fluid & (d["liquid_ok"] == 0), 0.05, 1.0)
    feas = feas * np.where((d["state"] == "carbonated") & (d["pressure_ok"] == 0), 0.05, 1.0)
    d["feasibility"] = feas

    # --- Budget: packs over the user's budget are scaled down by sqrt(budget/cost),
    # e.g. 2x over keeps 71% of its score, 4x over 50%, 12x over 29%.
    d["budget_fit"] = np.sqrt(np.minimum(1.0, budget / d["cost_per_pack"]))

    # --- Weighted suitability; poor technical fit and over-budget cost gate the total
    w_s = 0.1 + 0.4 * d["sustainability_priority"]
    w_c = 0.25
    w_t = 1 - w_s - w_c
    weighted = w_t * d["tech_score"] + w_c * d["cost_score"] + w_s * d["sustainability_score"]
    d["rule_score"] = (d["feasibility"] * np.sqrt(d["tech_score"]) * weighted
                       * d["budget_fit"])
    return d


def simple_reasons(row: pd.Series) -> tuple[list[str], list[str]]:
    """Short plain-language (pros, cons) for one scored row, for non-experts."""
    pros, cons = [], []
    proc = PROCESS_TEMP.get(row["process"], np.nan)
    hottest = np.nanmax([row["storage_temp_c"], proc])
    if hottest > row["max_temp_c"]:
        cons.append("Can't take the heat")
    if row["storage_temp_c"] < row["min_temp_c"]:
        cons.append("Cracks in the cold")
    if row["state"] in ("liquid", "carbonated") and row["liquid_ok"] == 0:
        cons.append("Can't hold liquid")
    elif row["state"] == "carbonated" and row["pressure_ok"] == 0:
        cons.append("Can't hold fizzy drinks")
    if row["need_transparency"] == 1 and row["transparency"] < 0.5:
        cons.append("Not see-through")
    if row["wet_strength"] < 0.9 and max(row["rh_pct"], row["aw"] * 100) > 70:
        cons.append("Gets weak when wet")

    if row["shelf_life_days"] >= row["target_days"]:
        pros.append("Stays fresh long enough")
    else:
        cons.append("Food spoils too soon")
    if row["f_oxygen"] < 0.8:
        cons.append("Lets air in")
    elif row["o2_sens"] >= 0.6:
        pros.append("Keeps air out")
    if row["f_moisture"] < 0.8:
        cons.append("Lets moisture through")
    elif row["moisture_sens"] >= 0.6:
        pros.append("Keeps moisture out")
    if row["respiring"] == 1:
        if row["f_respiration"] < 0.9:
            cons.append("Too airtight for fresh produce")
        else:
            pros.append("Lets produce breathe")
    if row["f_light"] < 0.85:
        cons.append("Lets light in")
    elif row["light_sens"] >= 0.5 and row["light_barrier"] >= 0.8:
        pros.append("Blocks light")
    if row["f_grease"] < 0.85:
        cons.append("Grease can soak through")

    if row["cost_per_pack"] <= BUDGET_USD[row["budget"]]:
        pros.append("Fits your budget")
    else:
        cons.append("Over your budget")
    if row["recyclability"] >= 0.7:
        pros.append("Easy to recycle")
    elif row["recyclability"] <= 0.3:
        cons.append("Hard to recycle")
    if row["biodegradable"] == 1:
        pros.append("Compostable")
    return pros, cons


def explain(row: pd.Series) -> list[str]:
    """Human-readable reasons for one scored (scenario, material) row."""
    r = []
    sl, tgt = row["shelf_life_days"], row["target_days"]
    verdict = "meets" if sl >= tgt else "falls short of"
    fmt = ".1f" if sl < 10 else ".0f"
    r.append(f"Estimated shelf life {sl:{fmt}} days {verdict} the {tgt:g}-day target.")

    if row["f_oxygen"] < 0.8:
        r.append(f"Weak oxygen barrier: effective OTR {row['otr_eff']:.3g} vs required "
                 f"<= {row['otr_required']:.3g} cc/m2/day.")
    elif row["o2_sens"] >= 0.6:
        r.append(f"Good oxygen barrier for an oxygen-sensitive food (OTR {row['otr_eff']:.3g}).")
    if row["f_moisture"] < 0.8:
        r.append(f"Weak moisture barrier: effective WVTR {row['wvtr_eff']:.3g} vs required "
                 f"<= {row['wvtr_required']:.3g} g/m2/day.")
    if row["respiring"] == 1:
        if row["f_respiration"] < 0.9:
            r.append("Too impermeable for fresh produce: risk of anaerobic spoilage.")
        else:
            r.append("Breathable enough for respiring fresh produce.")
    if row["f_light"] < 0.85:
        r.append("Lets light through; this food is light-sensitive.")
    if row["f_grease"] < 0.85:
        r.append("Low grease resistance for a fatty food.")

    proc = PROCESS_TEMP.get(row["process"], np.nan)
    hottest = np.nanmax([row["storage_temp_c"], proc])
    if hottest > row["max_temp_c"]:
        r.append(f"NOT suitable: max service temperature {row['max_temp_c']:.0f} C "
                 f"< required {hottest:.0f} C.")
    if row["storage_temp_c"] < row["min_temp_c"]:
        r.append(f"NOT suitable: becomes brittle below {row['min_temp_c']:.0f} C.")
    if row["need_transparency"] == 1 and row["transparency"] < 0.5:
        r.append("Opaque, but a see-through pack was requested.")
    if row["wet_strength"] < 0.9 and max(row["rh_pct"], row["aw"] * 100) > 70:
        r.append("Loses strength in humid or wet conditions.")
    if row["state"] in ("liquid", "carbonated") and row["liquid_ok"] == 0:
        r.append(f"NOT suitable: a {row['pack_format']} cannot hold a liquid.")
    elif row["state"] == "carbonated" and row["pressure_ok"] == 0:
        r.append(f"NOT suitable: a {row['pack_format']} cannot hold carbonation pressure.")

    budget = BUDGET_USD[row["budget"]]
    r.append(f"Cost ~${row['cost_per_pack']:.3f}/pack "
             f"({'within' if row['cost_per_pack'] <= budget else 'over'} the "
             f"${budget:.2f} budget); CO2 ~{row['co2_per_pack'] * 1000:.1f} g/pack; "
             f"recyclability {row['recyclability']:.0%}.")
    return r
