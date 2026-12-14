# SmartPack AI: evaluation summary

Held-out scenarios: 300 (5,400 scenario-material rows)

Regression: MAE 0.049, R² 0.919

| Method | Top-1 accuracy | Top-3 hit rate |
|---|---|---|
| ML model | 56.0% | 90.0% |
| AHP + TOPSIS | 59.3% | 87.0% |
| Popularity baseline | 26.0% | 57.7% |
| Best achievable | 67.3% | 92.0% |

## Top-3 hit rate by food

| Food | Hit rate | Scenarios |
|---|---|---|
| tomatoes | 100% | 5 |
| potato_chips | 100% | 5 |
| fresh_meat | 100% | 10 |
| processed_meat | 100% | 10 |
| butter | 100% | 6 |
| tea_leaves | 100% | 11 |
| soft_drink | 100% | 9 |
| roasted_coffee | 100% | 14 |
| milk_powder | 100% | 8 |
| spices_ground | 100% | 9 |
| chocolate | 100% | 7 |
| biscuits | 100% | 7 |
| fruit_juice | 100% | 7 |
| ready_meal_chilled | 100% | 9 |
| hard_cheese | 100% | 16 |
| fish_fillet | 94% | 17 |
| peanut_butter | 93% | 15 |
| tomato_ketchup | 90% | 10 |
| frozen_meat | 89% | 9 |
| breakfast_cereal | 89% | 9 |
| mineral_water | 88% | 8 |
| edible_oil | 88% | 8 |
| cut_fruits | 88% | 8 |
| ready_meal_retort | 86% | 7 |
| roasted_nuts | 86% | 7 |
| frozen_vegetables | 83% | 6 |
| fresh_milk | 83% | 6 |
| jam | 80% | 5 |
| ice_cream | 77% | 13 |
| leafy_greens | 75% | 8 |
| rice | 67% | 6 |
| yogurt | 62% | 8 |
| beer | 60% | 10 |
| bread | 57% | 7 |

## Material cost and sustainability (per 0.06 m² pack)

| Material | Cost (USD) | CO2 (g) | Sustainability |
|---|---|---|---|
| Paperboard (uncoated) | 0.034 | 21.1 | 0.79 |
| HDPE (film/bottle) | 0.012 | 5.1 | 0.65 |
| PET (bottle/tray) | 0.018 | 9.1 | 0.65 |
| PLA film | 0.021 | 4.9 | 0.62 |
| BOPP film | 0.010 | 2.8 | 0.58 |
| PP film | 0.012 | 4.3 | 0.54 |
| LDPE film | 0.012 | 5.2 | 0.53 |
| PE-coated paperboard | 0.048 | 27.8 | 0.45 |
| Tinplate steel can | 0.154 | 187.2 | 0.43 |
| Glass jar/bottle (clear) | 0.350 | 405.0 | 0.40 |
| Glass bottle (amber) | 0.372 | 405.0 | 0.40 |
| PE/EVOH/PE multilayer | 0.032 | 12.0 | 0.39 |
| Metallized PET/PE laminate | 0.027 | 9.0 | 0.37 |
| PVC cling film | 0.013 | 8.1 | 0.34 |
| Nylon (PA6) film | 0.022 | 30.8 | 0.28 |
| Aluminium foil/PE laminate | 0.050 | 32.4 | 0.24 |
| PS tray | 0.045 | 64.3 | 0.23 |
| PET/Al/PP retort laminate | 0.069 | 43.2 | 0.20 |

Figures: see `reports/figures/`.