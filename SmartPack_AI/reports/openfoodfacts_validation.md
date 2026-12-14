# Open Food Facts validation

Foods checked: 34 (2,361 real products with packaging tags, ≥10 per food).

*Primary layer* ignores secondary parts: outer boxes around a liner, and caps/lids on glass jars and cartons.

| Measure | SmartPack AI | Always say 'plastic' |
|---|---|---|
| Dominant class in our top-3 (primary layer) | **85%** | 74% |
| Products whose class we recommend (primary layer) | **77%** | 62% |
| Dominant class in our top-3 (all tags) | 79% | 71% |
| Products whose class we recommend (all tags) | 84% | 65% |

Foods whose primary packaging is mostly not plastic: 9 (beer, chocolate, fish_fillet, jam, milk_powder, peanut_butter, ready_meal_retort, tea_leaves, tomatoes). SmartPack matches 44% of them; the plastic baseline matches none.

| Food | Products | Real primary class (share) | Our top-3 | Match |
|---|---|---|---|---|
| beer | 73 | glass (70%) | Tinplate steel can; Glass bottle (amber); Glass jar/bottle (clear) | yes |
| biscuits | 82 | plastic (80%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| bread | 77 | plastic (92%) | Metallized PET/PE laminate; PE/EVOH/PE multilayer; Aluminium foil/PE laminate | yes |
| breakfast_cereal | 78 | plastic (73%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| butter | 67 | plastic (66%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| chocolate | 83 | metal (81%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| cut_fruits | 74 | plastic (77%) | PP film; BOPP film; LDPE film | yes |
| edible_oil | 55 | plastic (78%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| fish_fillet | 72 | metal (75%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| fresh_meat | 72 | plastic (100%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| fresh_milk | 57 | plastic (47%) | Metallized PET/PE laminate; PET/Al/PP retort laminate; Aluminium foil/PE laminate | yes |
| frozen_meat | 64 | plastic (78%) | PET (bottle/tray); Metallized PET/PE laminate; PE/EVOH/PE multilayer | yes |
| frozen_vegetables | 78 | plastic (87%) | PLA film; HDPE (film/bottle); PET (bottle/tray) | yes |
| fruit_juice | 78 | plastic (63%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| hard_cheese | 84 | plastic (100%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| ice_cream | 64 | plastic (69%) | PLA film; PET (bottle/tray); PP film | yes |
| jam | 68 | glass (100%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET (bottle/tray) | no |
| leafy_greens | 77 | plastic (84%) | LDPE film; BOPP film; PP film | yes |
| milk_powder | 28 | paper/board (61%) | Aluminium foil/PE laminate; Metallized PET/PE laminate; PET/Al/PP retort laminate | no |
| mineral_water | 70 | plastic (96%) | HDPE (film/bottle); PET (bottle/tray); LDPE film | yes |
| peanut_butter | 72 | glass (67%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | no |
| potato_chips | 71 | plastic (94%) | Aluminium foil/PE laminate; Metallized PET/PE laminate; PET/Al/PP retort laminate | yes |
| processed_meat | 54 | plastic (96%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| ready_meal_chilled | 94 | plastic (65%) | PET (bottle/tray); Metallized PET/PE laminate; Aluminium foil/PE laminate | yes |
| ready_meal_retort | 89 | metal (63%) | PET/Al/PP retort laminate; Tinplate steel can; Glass bottle (amber) | yes |
| rice | 51 | plastic (78%) | HDPE (film/bottle); PP film; PET (bottle/tray) | yes |
| roasted_coffee | 72 | plastic (82%) | Aluminium foil/PE laminate; PET/Al/PP retort laminate; Metallized PET/PE laminate | yes |
| roasted_nuts | 70 | plastic (97%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| soft_drink | 71 | plastic (61%) | PET (bottle/tray); Tinplate steel can; Glass bottle (amber) | yes |
| spices_ground | 68 | plastic (53%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| tea_leaves | 63 | paper/board (44%) | Aluminium foil/PE laminate; Metallized PET/PE laminate; PET/Al/PP retort laminate | no |
| tomato_ketchup | 57 | plastic (91%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET/Al/PP retort laminate | yes |
| tomatoes | 80 | metal (60%) | PP film; LDPE film; BOPP film | no |
| yogurt | 48 | plastic (88%) | Metallized PET/PE laminate; Aluminium foil/PE laminate; PET (bottle/tray) | yes |