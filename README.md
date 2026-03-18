
# Residuals File Runner

Streamlit UI for your 2-phase residuals workflow.

## Included
- `app.py` — Streamlit UI
- `controllers/` — thin request orchestration
- `services/notebook_bridge.py` — wrapper around your notebook logic
- `services/notebook_export.py` — full raw export of the notebook
- `services/notebook_step_runner.py` — curated execution flow for Step 1 / Step 2
- `notebooks/Final_sandbox2.ipynb` — original notebook kept intact

## Important
Your notebook has duplicate/revised cells in a few late sections, so the generated bridge should be validated once with real files before production use.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this folder to GitHub
2. Open Streamlit Community Cloud
3. Connect your GitHub repo
4. Set main file path to `app.py`
5. Deploy
