"""Multi-criteria decision making: AHP criterion weights + TOPSIS ranking.

Criteria: shelf-life fit (benefit), cost per pack (cost),
sustainability (benefit). AHP turns pairwise importance judgements into
weights and checks their consistency; TOPSIS ranks materials by distance
to the ideal and anti-ideal solutions.
"""
import numpy as np
import pandas as pd

CRITERIA = ["Shelf-life fit", "Cost", "Sustainability"]
RANDOM_INDEX = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}


def pairwise_from_priority(sustainability_priority: float) -> np.ndarray:
    """Saaty-scale comparison matrix driven by the user's sustainability slider.

    p = 0  -> shelf life >> sustainability, cost > sustainability
    p = 1  -> shelf life ~ sustainability, sustainability > cost
    Shelf-life fit is always 3x as important as cost (food safety first).
    """
    p = float(np.clip(sustainability_priority, 0, 1))
    tech_vs_cost = 3.0
    tech_vs_sus = 5.0 ** (1 - p)          # 5 .. 1
    sus_vs_cost = 3.0 ** (2 * p - 1)      # 1/3 .. 3
    return np.array([
        [1.0, tech_vs_cost, tech_vs_sus],
        [1 / tech_vs_cost, 1.0, 1 / sus_vs_cost],
        [1 / tech_vs_sus, sus_vs_cost, 1.0],
    ])


def ahp_weights(matrix: np.ndarray) -> tuple[np.ndarray, float]:
    """Principal-eigenvector weights and consistency ratio (CR < 0.1 is acceptable)."""
    vals, vecs = np.linalg.eig(matrix)
    k = int(np.argmax(vals.real))
    w = np.abs(vecs[:, k].real)
    w = w / w.sum()
    n = matrix.shape[0]
    ci = (vals[k].real - n) / (n - 1) if n > 1 else 0.0
    cr = ci / RANDOM_INDEX[n] if RANDOM_INDEX[n] else 0.0
    return w, float(cr)


def topsis(matrix: np.ndarray, weights: np.ndarray, benefit: list[bool]) -> np.ndarray:
    """Closeness coefficient (0..1, higher is better) for each row."""
    m = np.asarray(matrix, dtype=float)
    norm = np.sqrt((m ** 2).sum(axis=0))
    norm[norm == 0] = 1
    v = m / norm * weights
    benefit = np.asarray(benefit)
    ideal = np.where(benefit, v.max(axis=0), v.min(axis=0))
    anti = np.where(benefit, v.min(axis=0), v.max(axis=0))
    d_pos = np.sqrt(((v - ideal) ** 2).sum(axis=1))
    d_neg = np.sqrt(((v - anti) ** 2).sum(axis=1))
    denom = d_pos + d_neg
    return np.where(denom > 0, d_neg / np.where(denom > 0, denom, 1), 0.5)


def rank_topsis(scored: pd.DataFrame, sustainability_priority: float,
                min_feasibility: float = 0.5) -> tuple[pd.Series, np.ndarray, float]:
    """TOPSIS score per row of a scored frame (one scenario).

    Infeasible materials (hard constraint violated) get score 0, and
    over-budget ones are scaled by the same budget_fit factor as the rules.
    Returns (scores, AHP weights, consistency ratio).
    """
    w, cr = ahp_weights(pairwise_from_priority(sustainability_priority))
    crit = scored[["tech_score", "cost_per_pack", "sustainability_score"]].to_numpy()
    feasible = scored["feasibility"].to_numpy() >= min_feasibility
    scores = np.zeros(len(scored))
    if feasible.any():
        scores[feasible] = topsis(crit[feasible], w, [True, False, True])
    if "budget_fit" in scored:
        scores = scores * scored["budget_fit"].to_numpy()
    return pd.Series(scores, index=scored.index), w, cr
