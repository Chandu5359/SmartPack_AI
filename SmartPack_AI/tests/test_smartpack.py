"""Unit and sanity tests. Run: python -m pytest -q"""
import numpy as np
import pandas as pd
import pytest

from smartpack.data import load_foods, load_materials
from smartpack.domain import score_rows
from smartpack.mcdm import ahp_weights, pairwise_from_priority, topsis
from recommend import recommend


def scenario(food, temp, rh=60, target=30, budget="medium", sus=0.5, transparent=0):
    s = pd.DataFrame([{"food": food, "storage_temp_c": temp, "rh_pct": rh,
                       "target_days": target, "budget": budget,
                       "sustainability_priority": sus, "need_transparency": transparent}])
    rows = s.merge(load_foods(), on="food").merge(load_materials(), how="cross")
    return score_rows(rows).set_index("material")


# ---------- data integrity
def test_tables_are_clean():
    f, m = load_foods(), load_materials()
    assert f["food"].is_unique and m["material"].is_unique
    assert not f.isna().any().any() and not m.isna().any().any()
    for col in ["o2_sens", "moisture_sens", "light_sens", "grease_sens"]:
        assert f[col].between(0, 1).all()
    assert set(f["storage"]) <= {"ambient", "chilled", "frozen"}
    assert set(f["state"]) <= {"solid", "liquid", "carbonated"}
    assert (m["max_temp_c"] > m["min_temp_c"]).all()


# ---------- domain rules
def test_retort_excludes_low_temperature_materials():
    s = scenario("ready_meal_retort", 25, target=365)
    low = s[s["max_temp_c"] < 121]
    assert (low["feasibility"] < 0.1).all()
    assert s.loc["PET/Al/PP retort laminate", "feasibility"] == 1


def test_carbonated_needs_pressure_rated_pack():
    s = scenario("beer", 20, target=150)
    assert (s.loc[s["pressure_ok"] == 0, "feasibility"] <= 0.05).all()
    top3 = s.sort_values("rule_score", ascending=False).index[:3]
    assert set(top3) <= {"Tinplate steel can", "Glass bottle (amber)",
                         "Glass jar/bottle (clear)", "PET (bottle/tray)"}


def test_shelf_life_falls_with_temperature():
    cold = scenario("potato_chips", 10)["shelf_life_days"]
    hot = scenario("potato_chips", 35)["shelf_life_days"]
    assert (hot < cold).all()


def test_better_oxygen_barrier_helps_oxygen_sensitive_food():
    s = scenario("roasted_coffee", 25, target=180)
    assert s.loc["Aluminium foil/PE laminate", "shelf_life_days"] > \
           s.loc["LDPE film", "shelf_life_days"]


def test_produce_prefers_breathable_film():
    s = scenario("leafy_greens", 5, rh=90, target=6)
    assert s.loc["LDPE film", "f_respiration"] == 1
    assert s.loc["Tinplate steel can", "f_respiration"] < 0.1


def test_transparency_requirement_penalises_opaque():
    s = scenario("biscuits", 25, transparent=1)
    assert s.loc["Aluminium foil/PE laminate", "feasibility"] < 0.5
    assert s.loc["BOPP film", "feasibility"] == 1


def test_scores_are_bounded():
    s = scenario("fresh_meat", 4, target=7)
    for col in ["rule_score", "tech_score", "cost_score", "sustainability_score"]:
        assert s[col].between(0, 1).all()


# ---------- MCDM
@pytest.mark.parametrize("p", [0, 0.25, 0.5, 0.75, 1])
def test_ahp_weights_are_consistent(p):
    w, cr = ahp_weights(pairwise_from_priority(p))
    assert np.isclose(w.sum(), 1) and (w > 0).all()
    assert cr < 0.1  # Saaty's acceptability threshold


def test_ahp_sustainability_weight_grows_with_priority():
    w_lo, _ = ahp_weights(pairwise_from_priority(0))
    w_hi, _ = ahp_weights(pairwise_from_priority(1))
    assert w_hi[2] > w_lo[2]


def test_topsis_dominant_alternative_wins():
    m = np.array([[0.9, 0.01, 0.8],   # best on every criterion
                  [0.5, 0.05, 0.4],
                  [0.2, 0.10, 0.1]])
    s = topsis(m, np.array([0.5, 0.25, 0.25]), [True, False, True])
    assert s.argmax() == 0 and s.argmin() == 2


# ---------- end-to-end
def test_recommend_returns_ranked_materials():
    res, info = recommend("potato_chips", 30, 75, 120, "low", 0.4)
    assert len(res) == len(load_materials())
    assert res["ai_score"].is_monotonic_decreasing
    assert all(len(r) > 0 for r in res["reasons"])
    assert info["consistency_ratio"] < 0.1


def test_recommend_rejects_unknown_food():
    with pytest.raises(ValueError):
        recommend("unicorn_steak", 4, 60, 10)


def test_low_budget_keeps_expensive_packs_out_of_top3():
    res, _ = recommend("potato_chips", 30, 75, 120, "low", 0.6, explain_top=0)
    top3 = res.head(3)
    assert "Glass bottle (amber)" not in set(top3["material"])
    assert (top3["cost_per_pack"] <= 0.03 * 3).all()  # at most 3x over a $0.03 budget
    assert (res["budget_fit"] <= 1).all()
