"""Real-world check: do our recommendations match packaging used on the market?

Open Food Facts tags each product's packaging materials. We collapse
both their tags and our 18 materials into 5 coarse classes (plastic,
paper/board, carton, glass, metal) and, per food, check whether the
most common real-world class appears among the classes of our top-3
recommendations for a typical scenario.

Caveats: OFF data is crowd-sourced and mostly European; a product's tags
include secondary parts (caps, lids, outer boxes), and "what the market
uses" is not always "what is technically best".
"""
import json
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from recommend import recommend  # noqa: E402
from smartpack.data import REPORTS, ROOT, load_foods  # noqa: E402

OFF_DIR = ROOT / "data" / "external" / "openfoodfacts"
CLASSES = ["plastic", "paper/board", "carton", "glass", "metal"]
MATERIAL_CLASS = {
    "Paperboard (uncoated)": {"paper/board"},
    "PE-coated paperboard": {"carton", "paper/board"},
    "Glass jar/bottle (clear)": {"glass"}, "Glass bottle (amber)": {"glass"},
    "Tinplate steel can": {"metal"},
    "Aluminium foil/PE laminate": {"plastic", "metal"},
    "PET/Al/PP retort laminate": {"plastic", "metal"},
}
DEFAULT_TEMP = {"ambient": 25.0, "chilled": 4.0, "frozen": -18.0}
MIN_PRODUCTS = 10


def tag_class(tag: str) -> str | None:
    t = tag.lower()
    plastic_words = ("plastic", "plástico", "plastique", "pet", "hdpe", "ldpe", "pp-5",
                     "pe-7", "ps-6", "o-7", "polyeth", "polyprop", "polystyr")
    if "plastic" in t and ("alumin" in t or "metal" in t):
        return "plastic"  # flexible laminate
    if "glass" in t or "verre" in t or "vidrio" in t:
        return "glass"
    if any(w in t for w in ("tetra", "brik", "composite", "en:carton", "paper-and-plastic")):
        return "carton"
    if any(w in t for w in ("alumin", "metal", "steel", "tin")):
        return "metal"
    if any(w in t for w in ("cardboard", "paper", "carton", "pap", "cartón")):
        return "paper/board"
    if any(w in t for w in plastic_words):
        return "plastic"
    return None


def product_classes(p: dict) -> set[str]:
    classes = {c for t in p.get("packaging_materials_tags") or [] if (c := tag_class(t))}
    shapes = set(p.get("packaging_shapes_tags") or [])
    if "en:can" in shapes:
        classes.add("metal")
    if "en:brick" in shapes:
        classes.add("carton")
    return classes


def primary_layer(cs: set[str]) -> set[str]:
    """Keep the food-contact container, drop secondary parts.

    carton present  -> the carton (its plastic cap is secondary)
    glass present   -> the glass (metal/plastic caps and lids are secondary)
    paper/board + another class -> drop the board (outer box around a liner)
    """
    if "carton" in cs:
        return {"carton"}
    if "glass" in cs:
        return {"glass"}
    if "paper/board" in cs and len(cs) > 1:
        return cs - {"paper/board"}
    return cs


def stats(per_product: list[set[str]], rec_classes: set[str]) -> dict:
    n = len(per_product)
    counts = Counter(c for cs in per_product for c in cs)
    shares = {c: counts[c] / n for c in CLASSES}
    dominant = max(shares, key=shares.get)
    return {"dominant": dominant, "dominant_share": shares[dominant], "shares": shares,
            "hit": dominant in rec_classes,
            "coverage": sum(bool(cs & rec_classes) for cs in per_product) / n,
            "base_hit": dominant == "plastic", "base_coverage": shares["plastic"]}


def summary_rows(df: pd.DataFrame, prefix: str) -> tuple[float, float, float, float]:
    w = df["products"]
    return (df[f"{prefix}_hit"].mean(), (df[f"{prefix}_coverage"] * w).sum() / w.sum(),
            df[f"{prefix}_base_hit"].mean(), (df[f"{prefix}_base_coverage"] * w).sum() / w.sum())


def main():
    foods = load_foods(False).set_index("food")
    rows = []
    for path in sorted(OFF_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        food = data["food"]
        if food not in foods.index:
            continue
        per_product = [c for p in data["products"] if (c := product_classes(p))]
        if len(per_product) < MIN_PRODUCTS:
            continue

        info = foods.loc[food]
        res, _ = recommend(food, DEFAULT_TEMP[info["storage"]], 60,
                           max(1, round(info["base_shelf_days"] * 0.8)), "medium", 0.5,
                           explain_top=0)
        top3 = res["material"].head(3).tolist()
        rec_classes = set().union(*(MATERIAL_CLASS.get(m, {"plastic"}) for m in top3))
        row = {"food": food, "off_category": data["category"], "products": len(per_product),
               "our_top3": "; ".join(top3), "our_top3_classes": ", ".join(sorted(rec_classes))}
        for prefix, sets in [("raw", per_product),
                             ("primary", [primary_layer(cs) for cs in per_product])]:
            s = stats(sets, rec_classes)
            row.update({f"{prefix}_dominant": s["dominant"],
                        f"{prefix}_dominant_share": s["dominant_share"],
                        f"{prefix}_hit": s["hit"], f"{prefix}_coverage": s["coverage"],
                        f"{prefix}_base_hit": s["base_hit"],
                        f"{prefix}_base_coverage": s["base_coverage"],
                        **{f"{prefix}_share_{c}": v for c, v in s["shares"].items()}})
        rows.append(row)

    df = pd.DataFrame(rows).sort_values("food")
    if df.empty:
        print("No Open Food Facts data found; run src/fetch_openfoodfacts.py first.")
        return
    df.to_csv(REPORTS / "openfoodfacts_validation.csv", index=False)

    r_hit, r_cov, r_bh, r_bc = summary_rows(df, "raw")
    p_hit, p_cov, p_bh, p_bc = summary_rows(df, "primary")
    non_plastic = df[df["primary_dominant"] != "plastic"]
    lines = ["# Open Food Facts validation", "",
             f"Foods checked: {len(df)} ({df['products'].sum():,} real products with "
             f"packaging tags, ≥{MIN_PRODUCTS} per food).", "",
             "*Primary layer* ignores secondary parts: outer boxes around a liner, "
             "and caps/lids on glass jars and cartons.", "",
             "| Measure | SmartPack AI | Always say 'plastic' |", "|---|---|---|",
             f"| Dominant class in our top-3 (primary layer) | **{p_hit:.0%}** | {p_bh:.0%} |",
             f"| Products whose class we recommend (primary layer) | **{p_cov:.0%}** | {p_bc:.0%} |",
             f"| Dominant class in our top-3 (all tags) | {r_hit:.0%} | {r_bh:.0%} |",
             f"| Products whose class we recommend (all tags) | {r_cov:.0%} | {r_bc:.0%} |", ""]
    if len(non_plastic):
        lines += [f"Foods whose primary packaging is mostly not plastic: {len(non_plastic)} "
                  f"({', '.join(non_plastic['food'])}). SmartPack matches "
                  f"{non_plastic['primary_hit'].mean():.0%} of them; the plastic baseline "
                  "matches none.", ""]
    lines += ["| Food | Products | Real primary class (share) | Our top-3 | Match |",
              "|---|---|---|---|---|"]
    for r in df.itertuples():
        lines.append(f"| {r.food} | {r.products} | {r.primary_dominant} "
                     f"({r.primary_dominant_share:.0%}) | {r.our_top3} | "
                     f"{'yes' if r.primary_hit else 'no'} |")
    (REPORTS / "openfoodfacts_validation.md").write_text("\n".join(lines), encoding="utf-8")

    # Figure: real class mix per food, with match marker
    fig_h = max(4, 0.32 * len(df) + 1.5)
    fig, ax = plt.subplots(figsize=(8, fig_h))
    colors = {"plastic": "#257de0", "paper/board": "#f47230", "carton": "#00b894",
              "glass": "#f2a600", "metal": "#ee7fac"}
    d = df.set_index("food").sort_index(ascending=False)
    left = pd.Series(0.0, index=d.index)
    for c in CLASSES:
        vals = (d[f"primary_share_{c}"]
                / d[[f"primary_share_{k}" for k in CLASSES]].sum(axis=1) * 100)
        ax.barh(d.index, vals, left=left, color=colors[c], label=c, height=0.7,
                edgecolor="white", linewidth=1.5)
        left += vals
    for i, (food, r) in enumerate(d.iterrows()):
        ax.text(101.5, i, "match" if r["primary_hit"] else "miss",
                va="center", fontsize=8, color="#191919" if r["primary_hit"] else "#666666")
    ax.set_xlim(0, 112)
    ax.set_xlabel("Primary packaging class of real products (% of mentions)")
    ax.set_title("Real-world packaging (Open Food Facts) vs SmartPack top-3",
                 fontweight="bold", color="#191919")
    ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.5, -0.06 * 8 / fig_h - 0.04),
              frameon=False, fontsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#e7e7e7", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.savefig(REPORTS / "figures" / "openfoodfacts_validation.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    print("\n".join(lines[:10]))
    print(f"\nDetails: {REPORTS / 'openfoodfacts_validation.md'}")


if __name__ == "__main__":
    main()
