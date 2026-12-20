# Limitations

This document records limitations found while auditing [JeetP3108/Kidney-Disease-Classification-MLflow](https://github.com/JeetP3108/Kidney-Disease-Classification-MLflow) and limitations of NephroAI Phases 0–1. Nothing here is a clinical performance claim.

## Legacy repository findings

### Weak reported metrics

Committed `scores.json` stores validation **accuracy 0.5467625856399536** (54.7%) and **loss 16.923351287841797**. A two-class accuracy near 55% after one epoch is close to chance and is not evidence of a usable classifier. The repository stores no confusion matrix or per-class metrics.

### Train / serve preprocessing mismatch

Training and evaluation generators set `rescale=1./255`. The prediction pipeline loads and resizes the image, converts it to an array, and calls `model.predict` without dividing by 255. Serving-time inputs therefore do not match training-time inputs. Any live Flask prediction from that code path is unreliable even before considering model quality.

### Minimal training

`params.yaml` sets `EPOCHS: 1`, `BATCH_SIZE: 16`, SGD `LEARNING_RATE: 0.01`, VGG16 ImageNet weights, frozen base, Flatten, and Dense(2, softmax). One epoch is a smoke run, not a completed training study.

### Split inconsistency

Training uses `validation_split=0.20`. Evaluation uses `validation_split=0.30`. The score in `scores.json` is not clearly tied to the same holdout used during `model.fit`.

### Incomplete evaluation configuration

The audited `config/config.yaml` defines data ingestion, base-model, and training paths. It does not define the `evaluation` section that `ConfigurationManager.get_evaluation_config` expects.

### Raw image retention

`decodeImage` writes the uploaded payload to `inputImage.jpg` on disk. The Flask `/predict` route reuses that filename. NephroAI rejects this pattern: images are validated in memory and only metadata is stored.

### Secret exposure

The legacy README included DagsHub MLflow tracking username and password values in plaintext. Those credentials must be revoked and scrubbed from the legacy repository, forks, and git history. This document does not repeat the secret.

### Pipeline and operations gaps

- DVC defines four stages, but `main.py` imports the base-model stage through an inconsistent path (`src.cnnClassifier...` vs `cnnClassifier...`).
- GitHub Actions lint and unit-test steps only `echo` placeholder messages.
- The Dockerfile uses `python:3.8-slim-buster` and copies the whole repository, including local artifacts.
- `logs/running_logs.logs` is committed and includes download failures (`File is not a zip file`) plus verbose HTTP response headers from Google Drive.
- The committed `model/model.h5` is a large binary with no accompanying checksum, signature, or independent evaluation report in-repo.
- MLflow is pinned to `2.2.2`. Local `mlruns/0/meta.yaml` shows a default experiment; it does not by itself prove a registered, production-ready model.

### Dataset and task limits

- The task is binary `Normal` vs `Tumor` on CT-style images resized to 224×224.
- Patient identifiers, study dates, scanner vendors, slice thickness, and label provenance are not documented.
- There is no external test set, calibration analysis, or subgroup evaluation in the repository.
- ImageNet-pretrained VGG16 features are a generic vision baseline, not a kidney-specific clinical model.

## NephroAI limitations

- If no verified checkpoint is configured, predictions come from `DemoModelAdapter`.
- Demo outputs are deterministic hashes, labeled `mode: "demo"` and `research_only: true`. They must not be reported as accuracy.
- A loaded TensorFlow checkpoint is a research artifact. Serving `mode: "model"` is not clinical validation.
- Evaluation tables start empty. `/api/v1/evaluation` returns an honest empty state until a verified held-out run is stored through `POST /api/v1/evaluations`.
- Grad-CAM is available only when a convolutional checkpoint is loaded and the client sets `include_gradcam=true`. Demo Mode returns `gradcam: null` and never fabricates a heatmap.
- Grad-CAM overlays are returned for the current request only. They are not written to disk or the database.
- MLflow tracking is optional. An unconfigured or unreachable tracking URI degrades to a read-only status payload. Registry presence is not clinical validation.
- The React/TypeScript workbench, Streamlit playground, and Plotly Dash dashboard are FastAPI clients.
- SQLite is the local and pytest default. PostgreSQL is the production target and is not required to run tests.
- The API does not implement user accounts. An optional `NEPHROAI_API_KEY` guard can protect write endpoints; when unset, local demos stay open.
- Prometheus metrics and Grafana dashboards report operational research telemetry only. They are not clinical monitoring.
- In-memory rate limits are per process and reset on restart.
- No HIPAA compliance, FDA approval, GxP certification, or clinical validation is claimed or implied.

## Required handling

- Keep research-only labels on every prediction and model listing.
- Never paste legacy credentials into NephroAI docs, issues, or commits.
- Do not treat demo confidences or the legacy 54.7% figure as current NephroAI performance.
