"""Phase 4: train the ML ranking model on the synthetic data.

The model predicts a suitability score for each (scenario, material)
pair; materials are ranked by that score. Evaluation holds out whole
scenarios, so the model is tested on situations it has never seen.

Rankings compared on the held-out scenarios:
- model            : the trained gradient-boosting model
- ahp_topsis       : classical MCDM (AHP weights + TOPSIS), no ML
- popularity       : always rank by how often a material won in training
- noise_ceiling    : the noise-free rule engine itself (best achievable)
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupShuffleSplit

from smartpack.data import MODEL_PATH, REPORTS, TRAINING_CSV, load_foods, load_materials
from smartpack.domain import score_rows
from smartpack.features import build_features
from smartpack.mcdm import rank_topsis


def load_dataset():
    data = (pd.read_csv(TRAINING_CSV)
              .merge(load_foods(False), on="food")
              .merge(load_materials(False), on="material")
              .sort_values(["scenario_id", "material"]).reset_index(drop=True))
    return data, build_features(data), data["suitability"]


def split(X, y, groups):
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=0)
    return next(gss.split(X, y, groups=groups))


def ranking_metrics(df: pd.DataFrame, pred_col: str) -> dict:
    top1, top3 = [], []
    for _, g in df.groupby("scenario_id"):
        true_best = g.loc[g["suitability"].idxmax(), "material"]
        ranked = g.sort_values(pred_col, ascending=False)["material"].tolist()
        top1.append(ranked[0] == true_best)
        top3.append(true_best in ranked[:3])
    return {"top1_accuracy": round(float(np.mean(top1)), 4),
            "top3_hit_rate": round(float(np.mean(top3)), 4)}


def add_topsis(test: pd.DataFrame) -> pd.Series:
    out = pd.Series(0.0, index=test.index)
    for _, g in test.groupby("scenario_id"):
        s, _, _ = rank_topsis(g, g["sustainability_priority"].iloc[0])
        out.loc[g.index] = s
    return out


def main():
    data, X, y = load_dataset()
    tr, te = split(X, y, data["scenario_id"])

    model = HistGradientBoostingRegressor(max_iter=500, learning_rate=0.05,
                                          max_leaf_nodes=31, random_state=0)
    model.fit(X.iloc[tr], y.iloc[tr])
    pred = model.predict(X.iloc[te])

    test = score_rows(data.iloc[te])
    test["pred"] = pred
    test["topsis"] = add_topsis(test)
    train = data.iloc[tr]
    wins = (train.loc[train.groupby("scenario_id")["suitability"].idxmax(), "material"]
                 .value_counts())
    test["popularity"] = test["material"].map(wins).fillna(0)

    metrics = {
        "rows_train": int(len(tr)), "rows_test": int(len(te)),
        "scenarios_test": int(test["scenario_id"].nunique()),
        "mae": round(float(mean_absolute_error(test["suitability"], pred)), 4),
        "r2": round(float(r2_score(test["suitability"], pred)), 4),
        "ranking": {
            "model": ranking_metrics(test, "pred"),
            "ahp_topsis": ranking_metrics(test, "topsis"),
            "popularity_baseline": ranking_metrics(test, "popularity"),
            "noise_ceiling": ranking_metrics(test, "rule_score"),
        },
    }

    rng = np.random.default_rng(0)
    sample = rng.choice(len(te), size=min(3000, len(te)), replace=False)
    imp = permutation_importance(model, X.iloc[te].iloc[sample], y.iloc[te].iloc[sample],
                                 n_repeats=3, random_state=0)
    importance = pd.Series(imp.importances_mean, index=X.columns).sort_values(ascending=False)
    metrics["top_features"] = importance.head(12).round(4).to_dict()

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": list(X.columns),
                 "baseline": X.iloc[tr].median()}, MODEL_PATH)
    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    importance.to_csv(REPORTS / "feature_importance.csv", header=["importance"])
    test[["scenario_id", "food", "material", "suitability", "rule_score", "pred",
          "topsis", "popularity"]].to_csv(REPORTS / "test_predictions.csv", index=False)

    print(json.dumps(metrics, indent=2))
    print(f"\nSaved model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
