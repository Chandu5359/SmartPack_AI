"""SmartPack AI web app. Run: streamlit run app/streamlit_app.py"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recommend import recommend  # noqa: E402
from smartpack.data import REPORTS, load_foods, load_materials  # noqa: E402

st.set_page_config(page_title="SmartPack AI", layout="wide")
st.title("SmartPack AI")
st.caption("Intelligent food packaging material recommendation and optimization")

foods = load_foods()
with st.sidebar:
    st.header("Your product")
    food = st.selectbox("Food", foods["food"].tolist(),
                        format_func=lambda f: f.replace("_", " ").capitalize())
    info = foods.set_index("food").loc[food]
    default_t = {"ambient": 25.0, "chilled": 4.0, "frozen": -18.0}[info["storage"]]
    temp = st.slider("Storage temperature (°C)", -30.0, 45.0, default_t, 0.5, key=f"t_{food}")
    rh = st.slider("Relative humidity (%)", 20, 98, 60)
    target = st.number_input("Target shelf life (days)", 1, 1500,
                             max(1, int(info["base_shelf_days"] * 0.8)), key=f"d_{food}")
    st.header("Priorities")
    budget = st.select_slider("Budget per pack", ["low", "medium", "high"], "medium",
                              help="low ≈ $0.03, medium ≈ $0.10, high ≈ $0.40 per pack")
    sus = st.slider("Sustainability priority", 0.0, 1.0, 0.5, 0.05)
    transparent = st.checkbox("Pack must be see-through")
    top_n = st.slider("Show top N", 3, 18, 5)

tab_rec, tab_compare, tab_eval, tab_data = st.tabs(
    ["Recommendation", "AI vs AHP-TOPSIS", "Model evaluation", "Materials database"])

res, meta = recommend(food, temp, rh, target, budget, sus, transparent)
top = res.head(top_n)

with tab_rec:
    st.markdown(f"**{food.replace('_', ' ').capitalize()}**: {info['category']}, "
                f"{info['state']}, {info['storage']} storage, process: {info['process']}, "
                f"fat {info['fat_pct']}%, water activity {info['aw']}")
    best = top.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Top pick", best["material"], best["pack_format"])
    c2.metric("Est. shelf life", f"{best['shelf_life_days']:.0f} days",
              f"{best['shelf_life_days'] - target:+.0f} vs target")
    c3.metric("Cost per pack", f"${best['cost_per_pack']:.3f}")
    c4.metric("CO₂ per pack", f"{best['co2_per_pack'] * 1000:.1f} g")

    st.subheader("Ranked materials")
    st.dataframe(
        top[["material", "pack_format", "ai_score", "topsis_score", "shelf_life_days",
             "cost_per_pack", "co2_per_pack", "sustainability_score"]].rename(columns={
                "material": "Material", "pack_format": "Format", "ai_score": "AI score",
                "topsis_score": "AHP-TOPSIS", "shelf_life_days": "Shelf life (days)",
                "cost_per_pack": "Cost/pack ($)", "co2_per_pack": "CO₂/pack (kg)",
                "sustainability_score": "Sustainability"}).round(3),
        hide_index=True, width="stretch")

    st.subheader("Why these materials?")
    for i, row in top.head(3).iterrows():
        with st.expander(f"#{i + 1} {row['material']} ({row['pack_format']}), "
                         f"AI score {row['ai_score']:.2f}", expanded=(i == 0)):
            left, right = st.columns(2)
            with left:
                st.markdown("**Technical reasoning (rules)**")
                for reason in row["reasons"]:
                    st.markdown(f"- {reason}")
            with right:
                st.markdown("**What drove the AI score**")
                for reason in row["model_reasons"] or ["(model explanation unavailable)"]:
                    st.markdown(f"- {reason}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Estimated shelf life (days)**")
        st.bar_chart(top.set_index("material")["shelf_life_days"], horizontal=True)
    with c2:
        st.markdown("**Cost per pack ($)**")
        st.bar_chart(top.set_index("material")["cost_per_pack"], horizontal=True)

with tab_compare:
    st.markdown("Two independent rankings: the **ML model**, and classical multi-criteria "
                "decision making (**AHP** weights + **TOPSIS** ranking).")
    w = meta["ahp_weights"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Shelf-life weight", f"{w['Shelf-life fit']:.2f}")
    c2.metric("Cost weight", f"{w['Cost']:.2f}")
    c3.metric("Sustainability weight", f"{w['Sustainability']:.2f}")
    c4.metric("Consistency ratio", f"{meta['consistency_ratio']:.3f}",
              "acceptable (< 0.10)" if meta["consistency_ratio"] < 0.1 else "inconsistent")
    ai_rank = res[["material"]].assign(**{"AI rank": range(1, len(res) + 1)})
    tp = res.sort_values("topsis_score", ascending=False)[["material", "topsis_score"]]
    tp["TOPSIS rank"] = range(1, len(tp) + 1)
    both = ai_rank.merge(tp, on="material").head(top_n)
    st.dataframe(both.rename(columns={"material": "Material", "topsis_score": "TOPSIS score"})
                     .round(3), hide_index=True, width="stretch")
    agree = set(res["material"].head(3)) & set(tp["material"].head(3))
    st.info(f"The two methods agree on {len(agree)} of their top-3 materials.")

with tab_eval:
    mpath = REPORTS / "metrics.json"
    if mpath.exists():
        m = json.loads(mpath.read_text())
        rk = pd.DataFrame(m["ranking"]).T.rename(columns={
            "top1_accuracy": "Top-1 accuracy", "top3_hit_rate": "Top-3 hit rate"})
        st.markdown(f"Held-out test: {m['scenarios_test']} unseen scenarios. "
                    f"Regression MAE {m['mae']:.3f}, R² {m['r2']:.3f}.")
        st.dataframe((rk * 100).round(1).astype(str) + "%", width="stretch")
    figs = REPORTS / "figures"
    for name, cap in [("ranking_comparison.png", "Ranking accuracy"),
                      ("openfoodfacts_validation.png", "Real-world check (Open Food Facts)"),
                      ("feature_importance.png", "Feature importance"),
                      ("shelf_life_vs_temperature.png", "Shelf-life model example")]:
        if (figs / name).exists():
            st.image(str(figs / name), caption=cap)
    vpath = REPORTS / "openfoodfacts_validation.md"
    if vpath.exists():
        with st.expander("Open Food Facts validation details"):
            st.markdown(vpath.read_text(encoding="utf-8"))

with tab_data:
    st.dataframe(load_materials(), hide_index=True, width="stretch")
    st.caption("Typical property values from packaging literature and data sheets; "
               "OTR in cc/m²/day (23 °C), WVTR in g/m²/day (38 °C, 90% RH).")
