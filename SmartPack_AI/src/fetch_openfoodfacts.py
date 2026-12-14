"""Download a small real-world sample from Open Food Facts (ODbL licence).

For each of our foods, fetches up to 200 products from the matching OFF
category and keeps only the packaging fields. Output is one small JSON
per food in data/external/openfoodfacts/ (a few hundred KB in total).

The OFF search API allows ~10 requests/minute, so requests are spaced
out and retried; a full run takes ~5-8 minutes.
"""
import json
import time

import requests

from smartpack.data import ROOT

OUT = ROOT / "data" / "external" / "openfoodfacts"
API = "https://world.openfoodfacts.org/api/v2/search"
HEADERS = {"User-Agent": "SmartPackAI-academic-project/0.1"}
FIELDS = "code,product_name,packaging_materials_tags,packaging_shapes_tags,packaging_tags"

# Our food -> candidate OFF category tags (first one with products wins)
CATEGORY_MAP = {
    "potato_chips": ["potato-crisps"],
    "roasted_nuts": ["roasted-nuts", "nuts"],
    "biscuits": ["biscuits"],
    "bread": ["sliced-breads", "breads"],
    "breakfast_cereal": ["breakfast-cereals"],
    "rice": ["rices"],
    "roasted_coffee": ["ground-coffees", "coffees"],
    "tea_leaves": ["black-teas", "teas"],
    "spices_ground": ["spices"],
    "milk_powder": ["milk-powders", "powdered-milks"],
    "fresh_milk": ["milks"],
    "yogurt": ["yogurts"],
    "hard_cheese": ["hard-cheeses", "cheeses"],
    "butter": ["butters"],
    "fresh_meat": ["fresh-meats", "meats"],
    "processed_meat": ["hams", "sausages"],
    "fish_fillet": ["fish-fillets", "fishes"],
    "ready_meal_chilled": ["meals"],
    "ready_meal_retort": ["canned-meals"],
    "frozen_vegetables": ["frozen-vegetables"],
    "frozen_meat": ["frozen-meats"],
    "ice_cream": ["ice-creams"],
    "leafy_greens": ["salads", "lettuces"],
    "cut_fruits": ["fresh-fruits"],
    "tomatoes": ["tomatoes"],
    "fruit_juice": ["fruit-juices"],
    "soft_drink": ["sodas", "carbonated-drinks"],
    "mineral_water": ["mineral-waters"],
    "beer": ["beers"],
    "edible_oil": ["sunflower-oils", "vegetable-oils"],
    "peanut_butter": ["peanut-butters"],
    "jam": ["jams"],
    "tomato_ketchup": ["ketchup", "tomato-ketchup"],
    "chocolate": ["dark-chocolates", "chocolates"],
}


def fetch(tag: str, retries: int = 5) -> dict | None:
    params = {"categories_tags": f"en:{tag}", "fields": FIELDS,
              "page_size": 200, "sort_by": "unique_scans_n"}
    for attempt in range(retries):
        try:
            r = requests.get(API, params=params, headers=HEADERS, timeout=60)
            if r.status_code == 200:
                return r.json()
            print(f"    HTTP {r.status_code}, waiting...")
        except (requests.RequestException, ValueError) as e:
            print(f"    error {type(e).__name__}, waiting...")
        time.sleep(20 * (attempt + 1))
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for food, tags in CATEGORY_MAP.items():
        path = OUT / f"{food}.json"
        if path.exists():
            print(f"{food}: cached")
            continue
        for tag in tags:
            data = fetch(tag)
            time.sleep(7)  # stay under the rate limit
            if not data:
                continue
            products = [p for p in data.get("products", [])
                        if p.get("packaging_materials_tags") or p.get("packaging_tags")]
            if products:
                path.write_text(json.dumps({"food": food, "category": tag,
                                            "products": products}))
                print(f"{food}: {len(products)} products with packaging info (en:{tag})")
                break
        else:
            print(f"{food}: no usable products found")


if __name__ == "__main__":
    main()
