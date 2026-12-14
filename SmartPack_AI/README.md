# SmartPack AI

Recommends food packaging materials based on food type, storage conditions,
barrier needs, budget and sustainability priority. For each material it
estimates shelf life, cost and CO2, ranks the options with both an ML model
and AHP + TOPSIS, and explains its choices.

Full write-up: [docs/REPORT.md](docs/REPORT.md).

## Easiest way: double-click

Double-click **`START_SMARTPACK.cmd`** (Windows 10/11). It:

1. installs Python 3.12 and Node.js LTS with `winget` if the laptop doesn't
   have them (Windows may ask for permission once),
2. installs the Python packages into a private `.venv` folder and the
   website packages into `web/node_modules`,
3. builds the database, AI model and website if they are missing,
4. starts SmartPack and opens **http://localhost:3000** in the browser.

The first run needs internet and takes a few minutes; later runs start in
seconds. Keep the black window open while using the site, and press any key
in it to stop SmartPack. Ports 8000 and 3000 must be free.

When copying the project to another laptop, `.venv`, `web/node_modules` and
`web/.next` can be left out; they are recreated automatically.

## Quick start (manual)

```bash
pip install -r requirements.txt
python src/build_db.py               # CSVs -> data/processed/smartpack.db
python src/generate_synthetic.py     # synthetic training set (~1.9 MB)
python src/train.py                  # model + reports/metrics.json
python src/evaluate.py               # figures in reports/figures/
python src/fetch_openfoodfacts.py    # real products sample (5-15 min, rate-limited)
python src/validate_openfoodfacts.py # real-world check
python -m pytest -q                  # 22 tests
```

## Web app (Next.js)

Two terminals, from the project root:

```bash
uvicorn api.main:app --port 8000     # 1. SmartPack engine (Python API)
cd web && npm install && npm run dev # 2. website on http://localhost:3000
```

- **Find packaging**: pick a food and conditions; results update instantly.
- **Add your own**: add a food or packaging material by starting from a
  similar one and changing what's different. Your items are saved in
  `custom_foods` / `custom_materials` in `smartpack.db` (rebuilding the
  database keeps them) and can be removed again. Training and evaluation
  use only the built-in items.

The older Streamlit app still works: `streamlit run app/streamlit_app.py`.

CLI example:
```bash
python src/recommend.py --food beer --temp 22 --rh 55 --target-days 150 --budget high --sustainability 0.8
```

## Layout

| Path | Contents |
|---|---|
| `data/raw/materials.csv` | 18 materials: OTR, WVTR, temperature limits, format, liquid/pressure rating, light, grease, cost, CO2, recyclability |
| `data/raw/foods.csv` | 34 foods: composition, aw, pH, sensitivities, state, storage, process, base shelf life |
| `data/external/openfoodfacts/` | Downloaded real-product packaging sample (ODbL) |
| `src/smartpack/domain.py` | Rule engine: effective barrier, shelf life (Q10), constraints, cost, sustainability, explanations |
| `src/smartpack/mcdm.py` | AHP weights + consistency ratio, TOPSIS ranking |
| `src/smartpack/features.py` | ML feature engineering |
| `src/smartpack/explain_model.py` | Per-prediction model explanations (occlusion attribution) |
| `src/generate_synthetic.py` | Scenario sampler and labeller |
| `src/train.py` | Gradient-boosting model, evaluation on held-out scenarios vs AHP-TOPSIS and baselines |
| `src/evaluate.py` | Report figures and `reports/evaluation.md` |
| `src/validate_openfoodfacts.py` | Compares recommendations with real-world packaging |
| `src/recommend.py` | CLI and `recommend()` API |
| `api/main.py` | FastAPI backend for the web app (recommend, add/remove your own items) |
| `web/` | Next.js + React web app |
| `app/streamlit_app.py` | Older Streamlit UI (recommendation, AI vs AHP-TOPSIS, evaluation, database) |
| `tests/` | pytest suite |
| `docs/REPORT.md` | Project report |
| `paper/` | IEEE-format paper draft (`smartpack_ieee.pdf`, LaTeX source and figures) |
