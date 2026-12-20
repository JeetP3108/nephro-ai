# Model Card — Legacy Kidney CT Classifier and NephroAI Serving Status

## NephroAI serving status (current)

| Field | Value |
| --- | --- |
| Workbench | NephroAI Phases 0–6 |
| Default adapter | `DemoModelAdapter` when no verified checkpoint is configured |
| Optional adapter | `TensorFlowVGG16Adapter` (`mode: "model"`) when a verified `.keras`/`.h5` checkpoint loads |
| Research only | `true` |
| Preprocessing | Shared `224 × 224 × 3` RGB + `1/255.0` rescale |
| Grad-CAM | Real overlays only for a loaded convolutional checkpoint; Demo Mode returns `null` |
| Clinical use | Not intended |
| Regulatory status | No HIPAA compliance, FDA approval, or GxP certification is claimed |

Until a verified TensorFlow/VGG16 artifact is configured through `NEPHROAI_MODEL_PATH` or `NEPHROAI_MLFLOW_MODEL_URI`, `/api/v1/predict` returns deterministic demo outputs derived from the image SHA-256 digest. Those outputs are for API and UI exploration only. They are not model accuracy and not clinical findings.

When a verified checkpoint is loaded, predictions come from that model after the shared preprocessing path. Loading a checkpoint is not clinical validation. Grad-CAM overlays, when requested, are computed in memory and are not stored.

Held-out metrics appear only after `ml/evaluate.py` (or another verified runner) computes them from labeled `Normal/` and `Tumor/` images and stores the run through `POST /api/v1/evaluations`. Empty evaluation tables stay empty. Metrics are never fabricated.

## Legacy model under audit

Source repository: [JeetP3108/Kidney-Disease-Classification-MLflow](https://github.com/JeetP3108/Kidney-Disease-Classification-MLflow)

| Field | Audited value |
| --- | --- |
| Architecture | VGG16, ImageNet weights, `include_top=False`, frozen base, Flatten + Dense(2, softmax) |
| Input | `224 × 224 × 3` |
| Classes | 2 (`Normal`, `Tumor`) |
| Epochs | 1 |
| Optimizer | SGD, learning rate `0.01` |
| Batch size | 16 |
| Loss | Categorical cross-entropy |
| Training rescale | `1/255` via `ImageDataGenerator` |
| Augmentation | Enabled (`AUGMENTATION: True`) |
| Pipeline | 4-stage DVC: data ingestion, prepare base model, training, evaluation |
| Tracking | MLflow `2.2.2` |
| Framework pins | TensorFlow `2.12.0`, Python 3.8 in the legacy README / Dockerfile |
| Committed artifact | `model/model.h5` (~59 MB) |

`params.yaml` records `IMAGE_SIZE: [224, 224, 3]`, `BATCH_SIZE: 16`, `EPOCHS: 1`, `CLASSES: 2`, `WEIGHTS: imagenet`, `LEARNING_RATE: 0.01`.

NephroAI does not load that legacy artifact unless an operator explicitly points `NEPHROAI_MODEL_PATH` at a verified copy. The committed legacy weights remain an audit subject, not a default serving model.

## Reported legacy metrics

Committed `scores.json`:

```json
{
  "loss": 16.923351287841797,
  "accuracy": 0.5467625856399536
}
```

That is **54.7% validation accuracy** and **loss 16.92**. These numbers are copied from the legacy artifact. They are not NephroAI evaluation results. NephroAI reports metrics only from stored held-out runs.

No precision, recall, F1, ROC-AUC, or confusion matrix is stored in the legacy repository.

## Intended use of the legacy model

The legacy project is a teaching / portfolio CT image classifier with a Flask UI. It was not evaluated as a medical device. NephroAI treats it as a research artifact to inspect, not as a diagnostic system.

## Training and evaluation notes from the audit

- Training uses `validation_split=0.20`. Evaluation uses `validation_split=0.30` on the same directory tree. The reported score is therefore not guaranteed to match the training-time validation split.
- Training and evaluation rescale pixels by `1/255`. `src/cnnClassifier/pipeline/prediction.py` resizes to 224×224 and calls `model.predict` with **no** `1/255` rescaling.
- NephroAI closes that gap with `ml/preprocessing.py`, which every training, evaluation, and inference path must use.
- The Flask app decodes a base64 payload and writes `inputImage.jpg` to disk before prediction. NephroAI never retains uploaded images or Grad-CAM overlays on disk.
- `config/config.yaml` in the audited tree has no `evaluation` block, while the evaluation config manager expects one.
- One epoch with a frozen VGG16 base is not a serious training regime for a clinical imaging task.
- Dataset ingestion downloads a zip from a Google Drive URL. Class balance, patient-level splits, scanner metadata, and license terms are not documented in the repository.

## Ethical and safety notes

- CT classification labels such as `Tumor` can be misread as diagnosis. NephroAI labels every prediction as research-only.
- The legacy README contained an exposed DagsHub tracking credential. That secret must be revoked and scrubbed from the legacy repository and its history. This repository does not reproduce the credential. MLflow settings belong in `.env`.
- Do not upload identifiable patient images to this workbench.
- MLflow registry tags such as `research-candidate` record research lifecycle only. They are not clinical approval.

## Contact and ownership

NephroAI is a research workbench built from an audit of the earlier classification repository. Questions about intended use should start from `docs/LIMITATIONS.md`.
