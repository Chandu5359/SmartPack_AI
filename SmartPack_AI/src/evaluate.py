"""Phase 9: evaluation figures + summary tables for the report.

Reads the outputs of train.py and writes PNGs to reports/figures/ and a
markdown summary to reports/evaluation.md.
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from smartpack.data import REPORTS, load_foods, load_materials  # noqa: E402
from smartpack.domain import add_pack_metrics, score_rows  # noqa: E402

FIG = REPORTS / "figures"
# Validated categorical palette (fixed order) + text/grid inks
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "figure.dpi": 150, "savefig.bbox": "tight",
})

METHOD_LABELS = {"model": "ML model", "ahp_topsis": "AHP + TOPSIS",
                 "popularity_baseline": "Popularity baseline",
                 "noise_ceiling": "Best achievable"}


def ranking_chart(metrics):
    r = metrics["ranking"]
    keys = list(METHOD_LABELS)
    x = np.arange(len(keys))
    w = 0.38
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for off, metric, color, label in [(-w / 2, "top1_accuracy", BLUE, "Top-1 accuracy"),
                                      (w / 2, "top3_hit_rate", ORANGE, "Top-3 hit rate")]:
        vals = [r[k][metric] * 100 for k in keys]
        bars = ax.bar(x + off, vals, w - 0.03, color=color, label=label)
        ax.bar_label(bars, fmt="%.0f%%", padding=2, color=INK, fontsize=9)
    ax.set_xticks(x, [METHOD_LABELS[k] for k in keys])
    ax.set_ylim(0, 105)
    ax.set_ylabel("Held-out scenarios (%)")
    ax.set_title("Does each method pick the best material?")
    ax.legend(loc="upper left", ncols=2)
    ax.grid(axis="x", visible=False)
    fig.savefig(FIG / "ranking_comparison.png")
    plt.close(fig)


def pred_vs_actual(test):
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(test["suitability"], test["pred"], s=8, color=BLUE, alpha=0.25, linewidths=0)
    ax.plot([0, 1], [0, 1], color=INK2, lw=1, ls="--")
    ax.text(0.97, 0.9, "perfect prediction", color=INK2, ha="right", fontsize=9, rotation=45,
            rotation_mode="anchor", transform_rotates_text=True)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Label suitability (rules + noise)")
    ax.set_ylabel("Predicted suitability")
    ax.set_title("ML predictions on held-out scenarios")
    fig.savefig(FIG / "pred_vs_actual.png")
    plt.close(fig)


def feature_importance(metrics):
    s = pd.Series(metrics["top_features"]).sort_values()
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    bars = ax.barh(s.index, s.values, color=BLUE, height=0.7)
    ax.bar_label(bars, fmt="%.2f", padding=3, color=INK, fontsize=9)
    ax.set_xlabel("Permutation importance (drop in R² when shuffled)")
    ax.set_title("What the model relies on")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, s.max() * 1.15)
    fig.savefig(FIG / "feature_importance.png")
    plt.close(fig)


def per_food(test):
    rows = []
    for (food, _), g in test.groupby(["food", "scenario_id"]):
        best = g.loc[g["suitability"].idxmax(), "material"]
        top3 = g.nlargest(3, "pred")["material"].tolist()
        rows.append((food, best in top3))
    s = (pd.DataFrame(rows, columns=["food", "hit"]).groupby("food")["hit"]
           .agg(["mean", "size"]).sort_values("mean"))
    fig, ax = plt.subplots(figsize=(6.5, 8))
    bars = ax.barh(s.index, s["mean"] * 100, color=BLUE, height=0.7)
    ax.bar_label(bars, labels=[f"{m * 100:.0f}% (n={n})" for m, n in zip(s["mean"], s["size"])],
                 padding=3, color=INK, fontsize=8)
    ax.set_xlim(0, 125)
    ax.set_xlabel("Top-3 hit rate (%)")
    ax.set_title("ML top-3 hit rate by food")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "per_food_top3.png")
    plt.close(fig)
    return s


def shelf_life_curve():
    foods, mats = load_foods(False), load_materials(False)
    pick = ["LDPE film", "BOPP film", "Metallized PET/PE laminate", "Aluminium foil/PE laminate"]
    temps = np.arange(5, 41, 1.0)
    scen = pd.DataFrame({"food": "potato_chips", "storage_temp_c": temps, "rh_pct": 70,
                         "target_days": 120, "budget": "medium",
                         "sustainability_priority": 0.5, "need_transparency": 0})
    rows = scen.merge(foods, on="food").merge(mats[mats["material"].isin(pick)], how="cross")
    s = score_rows(rows)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for name, color in zip(pick, [BLUE, ORANGE, AQUA, YELLOW]):
        g = s[s["material"] == name].sort_values("storage_temp_c")
        ax.plot(g["storage_temp_c"], g["shelf_life_days"], color=color, lw=2, label=name)
        ax.text(40.6, g["shelf_life_days"].iloc[-1], name, color=INK, fontsize=8, va="center")
    ax.axhline(120, color=INK2, lw=1, ls="--")
    ax.text(5.3, 126, "target: 120 days", color=INK2, fontsize=8)
    ax.set_yscale("log")
    ax.set_xlabel("Storage temperature (°C), 70% RH")
    ax.set_ylabel("Estimated shelf life (days, log scale)")
    ax.set_title("Potato chips: shelf life by packaging material")
    ax.legend(loc="lower left", fontsize=8)
    ax.set_xlim(5, 40)
    fig.savefig(FIG / "shelf_life_vs_temperature.png")
    plt.close(fig)


def cost_vs_sustainability():
    m = load_materials(False).copy()
    m = add_pack_metrics(m)
    co2n = np.clip(np.log10(m["co2_per_pack"] / 0.002) / np.log10(250), 0, 1)
    m["sus"] = 0.4 * m["recyclability"] + 0.2 * m["biodegradable"] + 0.4 * (1 - co2n)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.scatter(m["cost_per_pack"], m["sus"], s=60, color=BLUE, edgecolors="white", linewidths=2)
    # (dx, dy, horizontal alignment) for labels that would otherwise collide
    offsets = {"HDPE (film/bottle)": (-6, 6, "right"), "LDPE film": (6, -10, "left"),
               "Glass jar/bottle (clear)": (-8, 1, "right"),
               "Glass bottle (amber)": (-8, -13, "right"),
               "PS tray": (-7, -11, "right"), "Aluminium foil/PE laminate": (6, 4, "left")}
    for _, r in m.iterrows():
        dx, dy, ha = offsets.get(r["material"], (6, 3, "left"))
        ax.annotate(r["material"], (r["cost_per_pack"], r["sus"]), xytext=(dx, dy),
                    textcoords="offset points", fontsize=7.5, color=INK, ha=ha)
    ax.set_xscale("log")
    ax.set_xlabel("Cost per pack (USD, log scale, 0.06 m² pack)")
    ax.set_ylabel("Sustainability score (0–1)")
    ax.set_title("Materials: cost vs sustainability")
    fig.savefig(FIG / "cost_vs_sustainability.png")
    plt.close(fig)
    return m[["material", "cost_per_pack", "co2_per_pack", "sus"]]


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    metrics = json.loads((REPORTS / "metrics.json").read_text())
    test = pd.read_csv(REPORTS / "test_predictions.csv")

    ranking_chart(metrics)
    pred_vs_actual(test)
    feature_importance(metrics)
    pf = per_food(test)
    shelf_life_curve()
    mats = cost_vs_sustainability()

    lines = ["# SmartPack AI: evaluation summary", "",
             f"Held-out scenarios: {metrics['scenarios_test']} "
             f"({metrics['rows_test']:,} scenario-material rows)", "",
             f"Regression: MAE {metrics['mae']:.3f}, R² {metrics['r2']:.3f}", "",
             "| Method | Top-1 accuracy | Top-3 hit rate |", "|---|---|---|"]
    for k, label in METHOD_LABELS.items():
        r = metrics["ranking"][k]
        lines.append(f"| {label} | {r['top1_accuracy']:.1%} | {r['top3_hit_rate']:.1%} |")
    lines += ["", "## Top-3 hit rate by food", "", "| Food | Hit rate | Scenarios |", "|---|---|---|"]
    lines += [f"| {f} | {r['mean']:.0%} | {int(r['size'])} |"
              for f, r in pf.sort_values("mean", ascending=False).iterrows()]
    lines += ["", "## Material cost and sustainability (per 0.06 m² pack)", "",
              "| Material | Cost (USD) | CO2 (g) | Sustainability |", "|---|---|---|---|"]
    lines += [f"| {r.material} | {r.cost_per_pack:.3f} | {r.co2_per_pack * 1000:.1f} | {r.sus:.2f} |"
              for r in mats.sort_values("sus", ascending=False).itertuples()]
    lines += ["", "Figures: see `reports/figures/`."]
    (REPORTS / "evaluation.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote figures to {FIG} and summary to {REPORTS / 'evaluation.md'}")


if __name__ == "__main__":
    main()
