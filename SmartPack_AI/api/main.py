"""SmartPack AI HTTP API for the Next.js web app.

Run from the project root:
    uvicorn api.main:app --reload --port 8000
"""
import math
import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from recommend import recommend  # noqa: E402
from smartpack.data import (add_custom, delete_custom, load_custom,  # noqa: E402
                            load_foods, load_materials)
from smartpack.domain import BUDGET_USD, simple_reasons  # noqa: E402

app = FastAPI(title="SmartPack AI")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])

# Allowed values for user-added items: (min, max) or a set of choices.
FOOD_LIMITS = {
    "state": {"solid", "liquid", "carbonated"},
    "storage": {"ambient", "chilled", "frozen"},
    "process": {"none", "hot_fill", "retort"},
    "base_shelf_days": (1, 3650), "fat_pct": (0, 100), "moisture_pct": (0, 100),
    "aw": (0, 1), "ph": (2, 9), "o2_sens": (0, 1), "moisture_sens": (0, 1),
    "light_sens": (0, 1), "grease_sens": (0, 1), "respiring": (0, 1),
}
MATERIAL_LIMITS = {
    "otr": (0, 100000), "wvtr": (0, 1000), "price_usd_kg": (0.01, 100),
    "recyclability": (0, 1), "biodegradable": (0, 1), "transparency": (0, 1),
    "light_barrier": (0, 1), "grease_resistance": (0, 1), "wet_strength": (0, 1),
    "liquid_ok": (0, 1), "pressure_ok": (0, 1), "max_temp_c": (-50, 400),
    "min_temp_c": (-200, 100),
}


def _records(df):
    return [{k: (None if isinstance(v, float) and math.isnan(v) else v)
             for k, v in r.items()} for r in df.to_dict("records")]


@app.get("/api/options")
def options():
    """Everything the UI needs to build its pickers and forms."""
    custom_f = set(load_custom("foods")["food"])
    custom_m = set(load_custom("materials")["material"])
    foods = _records(load_foods())
    mats = _records(load_materials())
    for f in foods:
        f["custom"] = f["food"] in custom_f
    for m in mats:
        m["custom"] = m["material"] in custom_m
    return {"foods": foods, "materials": mats, "budgets": BUDGET_USD}


class RecommendIn(BaseModel):
    food: str
    temp: float = Field(ge=-40, le=60)
    rh: float = Field(ge=0, le=100)
    target_days: float = Field(gt=0, le=5000)
    budget: Literal["low", "medium", "high"] = "medium"
    sustainability: float = Field(0.5, ge=0, le=1)
    transparent: bool = False


@app.post("/api/recommend")
def do_recommend(q: RecommendIn):
    try:
        res, info = recommend(q.food, q.temp, q.rh, q.target_days, q.budget,
                              q.sustainability, q.transparent, explain_top=5)
    except ValueError as e:
        raise HTTPException(404, str(e))
    topsis_rank = res["topsis_score"].rank(ascending=False, method="first").astype(int)
    out = []
    for i, row in res.iterrows():
        pros, cons = simple_reasons(row)
        out.append({
            "rank": i + 1,
            "material": row["material"],
            "format": row["pack_format"],
            "score": round(float(row["ai_score"]), 3),
            "topsis_score": round(float(row["topsis_score"]), 3),
            "topsis_rank": int(topsis_rank[i]),
            "usable": bool(row["feasibility"] >= 0.5),
            "shelf_days": round(float(row["shelf_life_days"]), 1),
            "cost": round(float(row["cost_per_pack"]), 4),
            "co2_g": round(float(row["co2_per_pack"]) * 1000, 1),
            "eco": round(float(row["sustainability_score"]) * 10, 1),
            "pros": pros,
            "cons": cons,
            "details": list(row["reasons"]) + [f"AI: {r}" for r in row["model_reasons"]],
        })
    return {
        "results": out,
        "target_days": q.target_days,
        "budget_usd": BUDGET_USD[q.budget],
        "ahp_weights": {k: float(v) for k, v in info["ahp_weights"].items()},
        "consistency_ratio": float(info["consistency_ratio"]),
        "model_used": info["model_used"],
    }


class CustomIn(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    like: str  # existing item used as the starting point
    values: dict = {}


def _check(values: dict, limits: dict):
    clean = {}
    for k, v in values.items():
        if k not in limits:
            raise HTTPException(422, f"'{k}' can't be changed")
        lim = limits[k]
        if isinstance(lim, set):
            if v not in lim:
                raise HTTPException(422, f"'{k}' must be one of {sorted(lim)}")
        else:
            try:
                v = float(v)
            except (TypeError, ValueError):
                raise HTTPException(422, f"'{k}' must be a number")
            if not lim[0] <= v <= lim[1]:
                raise HTTPException(422, f"'{k}' must be between {lim[0]} and {lim[1]}")
        clean[k] = v
    return clean


def _add(table: str, key: str, body: CustomIn, limits: dict, extra: dict):
    base = load_foods() if table == "foods" else load_materials()
    tpl = base[base[key] == body.like]
    if tpl.empty:
        raise HTTPException(404, f"Unknown starting item '{body.like}'")
    record = {**tpl.iloc[0].to_dict(), **extra, **_check(body.values, limits),
              key: body.name.strip()}
    if table == "materials" and record["max_temp_c"] <= record["min_temp_c"]:
        raise HTTPException(422, "Max temperature must be above min temperature")
    try:
        add_custom(table, record)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return {"ok": True, "name": record[key]}


@app.post("/api/foods")
def add_food(body: CustomIn):
    return _add("foods", "food", body, FOOD_LIMITS, {"category": "custom"})


@app.post("/api/materials")
def add_material(body: CustomIn):
    return _add("materials", "material", body, MATERIAL_LIMITS, {})


@app.delete("/api/foods/{name}")
def remove_food(name: str):
    if not delete_custom("foods", name):
        raise HTTPException(404, "Only foods you added can be removed")
    return {"ok": True}


@app.delete("/api/materials/{name:path}")
def remove_material(name: str):
    if not delete_custom("materials", name):
        raise HTTPException(404, "Only packaging you added can be removed")
    return {"ok": True}
