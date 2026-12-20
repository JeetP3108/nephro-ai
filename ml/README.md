# NephroAI ML helpers

Shared preprocessing, Grad-CAM, held-out evaluation, and MLflow tracking.

Training, evaluation, and inference must call `ml.preprocessing`. Every path
resizes to `224×224×3` RGB and scales pixels by `1/255.0`.

```bash
cd ml
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

Evaluate a verified checkpoint:

```bash
python -m ml.evaluate \
  --checkpoint /path/to/model.keras \
  --dataset /path/to/held-out \
  --split held-out \
  --mlflow \
  --submit-url http://localhost:8000
```

The held-out folder must contain `Normal/` and `Tumor/` image directories.
Metrics are computed from those labels. They are not fabricated.

MLflow credentials are never hardcoded. Set `MLFLOW_TRACKING_URI` in the
environment. Local `file://` stores and SQLite stores are supported.

This package is research-only. It does not claim clinical validation, HIPAA
compliance, FDA approval, or GxP certification.
