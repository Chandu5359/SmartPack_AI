# SmartPack AI: An Intelligent System for Food Packaging Material Recommendation and Optimization

## Abstract

Choosing a food packaging material is usually done by hand: from supplier
advice, experience, and trial-and-error testing. This is slow and costly, and
a wrong choice wastes food. SmartPack AI recommends packaging materials from
five inputs: the food, its storage conditions, the barrier properties it
needs, the budget, and the importance of sustainability. It combines a
central materials and foods database, a physics-based shelf-life model,
classical multi-criteria decision making (AHP + TOPSIS) and a
machine-learning ranking model. For each candidate material it reports
estimated shelf life, cost per pack, CO₂ per pack and a sustainability
score, and it explains each recommendation in plain language. On 300 unseen
test scenarios, the ML model puts the best material in its top 3 in
**90%** of cases, against 58% for a popularity baseline and a theoretical
maximum of 92%. Against 2,361 real products from Open Food Facts, the
packaging class actually most used for a food appears in SmartPack's top 3
for 85% of the 34 foods. A naive "always plastic" baseline reaches 74%.

---

## 1. Introduction

### 1.1 Problem
The packaging must protect the food from oxygen, moisture, light, grease
migration and temperature. It must also fit the process (for example hot-fill
or retort sterilisation) and the pack format, stay within budget, and meet
growing sustainability expectations. These goals conflict. Aluminium foil is
an excellent barrier but is costly and hard to recycle; paperboard is
sustainable but a poor barrier.

### 1.2 Objectives
1. Build a central database of food and packaging-material properties.
2. Estimate shelf life for any food, material and storage combination.
3. Rank materials on technical fit, cost and sustainability together.
4. Learn the ranking with an AI model and compare it with classical methods.
5. Explain every recommendation.
6. Provide an easy-to-use application.

### 1.3 Scope
34 foods in 17 categories (snacks, dairy, meat, produce, beverages, frozen
and others) and 18 materials: LDPE, HDPE, PP, BOPP, PET, PVC, PS, PA6, PLA,
PE/EVOH/PE, metallized PET, aluminium-foil laminates, a retort laminate,
paperboard, PE-coated board, clear and amber glass, and a tinplate can.

---

## 2. System architecture

```mermaid
flowchart LR
    subgraph Data
        A[materials.csv<br/>18 materials] --> DB[(SQLite<br/>smartpack.db)]
        B[foods.csv<br/>34 foods] --> DB
        OFF[Open Food Facts<br/>real products] -.validation.-> V
    end
    subgraph Engine
        DB --> R[Rule engine<br/>shelf life · cost · CO₂ · constraints]
        R --> G[Synthetic data generator<br/>1,500 scenarios × 18 materials]
        G --> M[ML model<br/>Gradient boosting]
        R --> T[AHP + TOPSIS]
    end
    subgraph Output
        M --> REC[Ranked recommendations]
        T --> REC
        R --> X[Explanations<br/>rules + model attribution]
        M --> X
        REC --> UI[Streamlit app / CLI]
        X --> UI
        REC --> V[Evaluation]
    end
```

| Module | File |
|---|---|
| Database | `src/build_db.py`, `src/smartpack/data.py` |
| Rule engine (shelf life, cost, sustainability, constraints) | `src/smartpack/domain.py` |
| AHP + TOPSIS | `src/smartpack/mcdm.py` |
| Feature engineering | `src/smartpack/features.py` |
| Synthetic data | `src/generate_synthetic.py` |
| ML training and evaluation | `src/train.py`, `src/evaluate.py` |
| Model explanations | `src/smartpack/explain_model.py` |
| Real-world validation | `src/fetch_openfoodfacts.py`, `src/validate_openfoodfacts.py` |
| Application | `src/recommend.py` (CLI), `app/streamlit_app.py` (web) |
| Tests | `tests/` (22 tests) |

---

## 3. Data

### 3.1 Materials database
For each material the database stores:
- **Barrier:** oxygen transmission rate (OTR, cc/m²/day at 23 °C) and water
  vapour transmission rate (WVTR, g/m²/day at 38 °C/90% RH), both at typical
  pack thickness, plus a humidity-sensitivity factor for EVOH and nylon.
- **Physical:** density, thickness, maximum and minimum service temperature.
- **Functional:** light barrier, transparency, grease resistance, wet
  strength, pack format, liquid-tightness and pressure rating.
- **Economic:** resin or material price (USD/kg) and conversion cost per
  pack.
- **Environmental:** CO₂ (kg CO₂e/kg material), recyclability and
  biodegradability.

The values are typical figures from packaging literature, supplier data
sheets and life-cycle databases (e.g., Plastics Europe eco-profiles).
They are approximations meant to show the method, not certified data.

### 3.2 Foods database
Each food has its moisture and fat content, water activity (aw), pH, and
sensitivity scores (0–1) for oxygen, moisture, light and grease. It also
records whether the food respires (fresh produce), its physical state
(solid, liquid or carbonated), its storage class (ambient, chilled or
frozen), its process (none, hot-fill or retort) and a base shelf life
under good packaging. Composition follows USDA FoodData Central, and shelf
lives follow USDA FoodKeeper guidance.

### 3.3 Why synthetic training data
No public dataset records the best packaging material for a given food and
set of conditions. We therefore generated a labelled dataset:

1. Sample 1,500 scenarios: a random food, a storage temperature within its
   class, 30–95% RH, a target shelf life of 30–120% of the base, a budget
   (low/medium/high), a sustainability priority (0–1) and a transparency
   requirement (30% of cases).
2. Pair every scenario with all 18 materials, giving 27,000 rows (1.9 MB).
3. Label each row with the rule-engine suitability score plus Gaussian noise
   (σ = 0.03), which simulates disagreement between human experts.

---

## 4. Methodology

### 4.1 Shelf-life model
Shelf life is estimated as

  *SL = SL_base × f_temp × min(f_O₂, f_H₂O) × f_resp × f_light × f_grease*

- **Effective barrier:** OTR and WVTR roughly double for every +10 °C. OTR
  rises up to 10× at high RH for humidity-sensitive polymers, and WVTR
  scales with the gap between the food's water activity and the storage
  humidity.
- **Barrier factors:** f = min(1.3, (required / effective)^0.3). The
  required OTR is 10^(4.5 − 4.5·s_O₂) and the required WVTR is
  10^(3 − 3·s_H₂O), where s is the food's sensitivity.
- **Temperature:** a Q10 model with Q10 = 2 for dry foods (aw < 0.6) and 3
  for moist foods, relative to the reference temperature of the storage
  class.
- **Respiration:** fresh produce needs OTR ≥ 1,500 cc/m²/day, otherwise it
  risks anaerobic spoilage.
- **Light and grease:** penalties scale with the food's sensitivity times
  the material's shortfall.

### 4.2 Constraints
A material is effectively excluded (feasibility ≤ 0.05) if:
- the process or storage temperature exceeds its maximum service
  temperature (e.g., retort at 121 °C);
- storage is below its minimum service temperature;
- a liquid is put in a format that isn't liquid-tight, or a carbonated
  drink in one that isn't pressure-rated.

Softer penalties apply for opaque packs when transparency is required
(×0.3) and for poor wet strength in humid conditions.

### 4.3 Cost and sustainability
For a standard 0.06 m² pack:
- **Pack mass** = area × thickness × density.
- **Cost** = mass × price + conversion cost.
- **CO₂** = mass × emission factor.
- **Sustainability** = 0.4·recyclability + 0.2·biodegradability +
  0.4·(1 − normalised log CO₂).

### 4.4 Rule-based suitability score
Score = feasibility × √tech × (w_t·tech + w_c·cost + w_s·sustainability) × budget_fit.
Here tech = 1 / (1 + (target/SL)³), w_s = 0.1 + 0.4·priority, w_c = 0.25 and
w_t = 1 − w_s − w_c. The √tech gate stops a cheap, green material from
scoring well when it can't protect the food. budget_fit = √min(1, budget/cost)
treats the budget as a soft limit: a pack 2× over budget keeps 71% of its
score, 4× over 50% and 12× over 29%. Without it, an amber glass bottle
12× over a low budget still ranked second for potato chips, because cost
only entered as one additive term.

### 4.5 AHP + TOPSIS
AHP builds a pairwise comparison matrix on Saaty's 1–9 scale from the
user's sustainability priority. Shelf-life fit counts 3× as much as cost;
shelf-life fit versus sustainability runs from 5 down to 1, and
sustainability versus cost from 1/3 up to 3. The weights are the principal
eigenvector. The consistency ratio CR stays below 0.04, well under Saaty's
0.10 limit, for every slider value. TOPSIS then ranks the feasible
materials by their relative closeness to the ideal solution on three
criteria: technical fit (benefit), cost per pack (cost) and sustainability
(benefit). The TOPSIS score is multiplied by the same budget_fit factor.

### 4.6 Machine-learning model
- **Model:** scikit-learn `HistGradientBoostingRegressor` (500 iterations,
  learning rate 0.05, 31 leaves) that predicts the suitability of each
  (scenario, material) pair. Materials are ranked by the prediction.
- **Features (43):** scenario conditions, food properties and material
  properties, plus derived values: log OTR/WVTR, cost and CO₂ per pack,
  cost-to-budget ratio, heat and cold margins, and liquid/carbonated
  flags. Shelf life and scores computed by the rule engine are deliberately
  left out, so the model must learn the relationships itself.
- **Validation:** a grouped 80/20 split by scenario, so the test set
  contains only unseen situations.

### 4.7 Explainability
- **Rule explanations:** plain-language statements of the shelf-life
  verdict, barrier shortfalls, temperature and format problems, cost
  versus budget, and CO₂.
- **Model explanations:** occlusion attribution. Each feature is replaced
  by its training median and the change in predicted score is reported
  (similar in spirit to SHAP, with no extra dependency).
- **Global importance:** permutation importance.

---

## 5. Results

### 5.1 Ranking accuracy on 300 unseen scenarios

| Method | Top-1 accuracy | Top-3 hit rate |
|---|---|---|
| **ML model** | 56.0% | **90.0%** |
| AHP + TOPSIS | 59.3% | 87.0% |
| Popularity baseline | 26.0% | 57.7% |
| Best achievable (noise ceiling) | 67.3% | 92.0% |

Regression quality: MAE 0.049, R² 0.92.

![Ranking comparison](../reports/figures/ranking_comparison.png)

**Interpretation.**
- **Noise ceiling:** the labels carry simulated expert noise, so even the
  exact rule engine ranks the labelled best material first in only 67% of
  scenarios. Top-3 is the fairer measure.
- **ML model:** reaches 98% of the achievable top-3 rate.
- **ML vs AHP-TOPSIS:** the two perform about equally (AHP-TOPSIS is
  slightly better at top-1, the ML model at top-3), which is expected: both
  approximate the same expert knowledge. The two methods are complementary:
  - AHP-TOPSIS is transparent and needs no training.
  - The ML model can be retrained on real expert or market data when it
    becomes available, and can capture interactions that a fixed weighted
    formula can't.

### 5.2 What the model learned
![Feature importance](../reports/figures/feature_importance.png)

The most important inputs are storage temperature, the target shelf life,
the food's base shelf life, its oxygen sensitivity and the pack's cost
relative to the budget. This matches packaging science, where oxygen
ingress and temperature drive most spoilage, and the soft budget limit.

### 5.3 Per-food performance
![Per food](../reports/figures/per_food_top3.png)

The model is weakest for bread, beer, yogurt, rice and leafy greens. For
these foods several materials score almost equally (several films for
low-barrier foods, can versus glass for beer), so the "best" material is
decided by small cost or sustainability differences and by noise.

### 5.4 Example: shelf life vs temperature (potato chips)
![Shelf life](../reports/figures/shelf_life_vs_temperature.png)

Only the metallized and aluminium-foil laminates reach a 120-day target, and
only below about 31–34 °C. Plain LDPE and BOPP reach at most 55–80 days, and only when kept cold. This
matches industry practice, where chips are sold in metallized film.

### 5.5 Cost vs sustainability trade-off
![Cost vs sustainability](../reports/figures/cost_vs_sustainability.png)

### 5.6 Example recommendations

| Situation | Top-3 recommendation | Matches practice? |
|---|---|---|
| Retort ready meal, 25 °C, 1 year | PET/Al/PP retort pouch, tinplate can, amber glass | Yes |
| Leafy greens, 5 °C, 90% RH, 6 days | BOPP, PP, LDPE (breathable films) | Yes |
| Beer, 22 °C, 150 days, high sustainability | Tinplate can, amber glass, clear glass | Yes (PET and pouches rejected: O₂ ingress or no pressure rating) |
| Potato chips, 30 °C, low budget | Metallized PET/PE laminate | Yes |

---

## 6. Application
- **CLI:** `python src/recommend.py --food potato_chips --temp 30 --rh 75 --target-days 150 --budget low`
- **Website** (Next.js + React in `web/`, served by the FastAPI backend in
  `api/main.py`; double-click `START_SMARTPACK.cmd` to install and open it):
  1. **Find packaging:** pick a food and conditions with simple buttons; a
     "best pick", a shelf-life chart against the goal, plain ✓/✕ reasons,
     other options, and an expert view with the AHP-TOPSIS comparison.
  2. **Add your own:** add a food or packaging material by starting from a
     similar one and changing what differs; saved in the database and
     removable.
- **Older Streamlit app** (`streamlit run app/streamlit_app.py`), with four tabs:
  1. **Recommendation:** top pick, shelf life, cost and CO₂, a ranked table,
     and rule-based and AI explanations side by side.
  2. **AI vs AHP-TOPSIS:** AHP weights, consistency ratio and the two
     rankings side by side.
  3. **Model evaluation:** metrics and figures.
  4. **Materials database:** the full materials table.

---

## 7. Real-world validation (Open Food Facts)

To test the recommendations outside the synthetic data, we downloaded up to
200 popular products for each of our 34 foods from Open Food Facts, a
crowd-sourced product database (ODbL licence). 2,361 products had packaging
tags. Their material tags, and our 18 materials, were collapsed into 5
classes: plastic, paper/board, carton, glass and metal. Foil laminates
count as plastic and metal.

We compared the *primary layer*, the container that touches the food. Outer
boxes around a liner, and caps or lids on jars and cartons, were ignored.
Each food was run through SmartPack under typical conditions: the reference
temperature of its storage class, 60% RH, a target of 80% of its base shelf
life, a medium budget and sustainability priority 0.5.

| Measure | SmartPack AI | Always "plastic" |
|---|---|---|
| Most-used real class is in our top 3 (34 foods) | **85%** | 74% |
| Real products whose class we recommend | **77%** | 62% |

![Open Food Facts validation](../reports/figures/openfoodfacts_validation.png)

**Where SmartPack matches the market.**
- **Beer:** glass, then can.
- **Retort ready meals:** metal cans, retort pouches.
- **Chocolate:** aluminium foil.
- **Plastic-packed foods:** every food whose market packaging is mostly
  plastic, including breathable films for fresh produce.

**Where it misses (5 foods).**
- **Jam and peanut butter (glass in reality).** The fixed 0.06 m² pack area
  gives a glass jar a mass of about 450 g, roughly twice the ~200 g of glass in a typical 370 g jam
  jar. That inflates glass's cost and CO₂ and pushes it out of the top 3.
- **Tea and milk powder (paper/board, e.g. tea bags and composite tins).**
  The model has no paper-based barrier formats such as paper/foil
  composites.
- **Tomatoes.** The Open Food Facts category `en:tomatoes` is mostly
  *canned* tomatoes, which is a category mismatch rather than a model
  error. The `fishes` category used for fish fillets has the same issue:
  it includes canned fish.

**Caveats.**
- **Lenient classes:** the class-level comparison is generous. For fruit
  juice, oil and ketchup, SmartPack proposes laminate pouches. These count
  as "plastic", but the market mostly uses PET bottles and cartons.
- **Market ≠ optimum:** what the market uses isn't necessarily what is
  technically or environmentally best.
- **Sample bias:** the data is crowd-sourced and mostly European.

---

## 8. Limitations
1. **Approximate property data.** Material and food values are typical
   literature values, not measurements. Results for a specific product need
   supplier data and storage testing.
2. **Synthetic labels.** The ML model learns from rule-generated labels, so
   it can't be more correct than the rules. Its value is as a
   retrainable framework.
3. **Simplified physics.** The model uses one pack size and the same
   power-law barrier factors for every food. It leaves out headspace gas,
   modified atmosphere, migration and seal integrity.
4. **Model explanations reflect correlations.** For example, "grease
   resistance" can appear as a reason for beer because grease-resistant
   materials (glass, cans) also have every other property beer needs.
5. **Prices and CO₂ vary** by region and over time.
6. **One pack size for all formats.** This overstates the mass of rigid
   containers (glass, cans) and biases against them. It is the main cause
   of the jam and peanut-butter misses in Section 7.
7. **Over-specification isn't penalised enough.** High-barrier laminates
   (e.g., a retort pouch) sometimes rank top-3 for foods that only need a
   moderate barrier, such as fresh meat, where industry would use
   PE/EVOH/PE or nylon vacuum packs.

## 9. Future work
- Replace the typical values with sourced measurements.
- Collect expert ratings or company packaging records and retrain the
  model on real labels.
- Add modified-atmosphere packaging (MAP) gas composition, format-specific
  pack size and mass (e.g., a 200 g jar vs a 3 g pouch) and headspace to
  the shelf-life model.
- Add paper-based barrier formats (paper/foil composite, composite tins)
  and an "over-specification" cost penalty.
- Use the Open Food Facts packaging data as weak real-world labels for
  training.
- Use full life-cycle assessment data (Agribalyse or ecoinvent) for the
  sustainability score.
- Add learning-to-rank models (e.g., LightGBM LambdaRank) and SHAP
  explanations.

## 10. Conclusion
SmartPack AI replaces trial-and-error packaging selection with a
transparent, data-driven recommendation. It ranks 18 built-in materials for any of
34 built-in foods, plus any the user adds, under user-defined conditions, estimates shelf life, cost and
CO₂, explains its choices, and offers both a classical MCDM ranking and an
ML ranking. On unseen scenarios the best material is in its top 3 9 times
out of 10. The architecture is ready to absorb real data as it
becomes available.

## References (data sources and methods)
- USDA FoodData Central: https://fdc.nal.usda.gov
- USDA FSIS FoodKeeper: https://www.foodsafety.gov/keep-food-safe/foodkeeper-app
- Open Food Facts (ODbL): https://world.openfoodfacts.org
- Plastics Europe Eco-profiles: https://plasticseurope.org
- Saaty, T. L. (1980). *The Analytic Hierarchy Process*. McGraw-Hill.
- Hwang, C. L., & Yoon, K. (1981). *Multiple Attribute Decision Making*. Springer.
- Robertson, G. L. (2013). *Food Packaging: Principles and Practice* (3rd ed.). CRC Press.
- Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR* 12.
