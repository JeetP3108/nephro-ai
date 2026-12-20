# Model Card — Legacy Kidney CT Classifier and NephroAI Serving Status

## NephroAI serving status (current)

| Field | Value |
| --- | --- |
| Workbench | NephroAI Phases 0–1 and 3 |
| Loaded adapter | `DemoModelAdapter` |
| Mode | `demo` |
| Research only | `true` |
| Verified trained artifact loaded | No |
| Clinical use | Not intended |
| Regulatory status | No HIPAA compliance, FDA approval, or GxP certification is claimed |

Until Phase 2 loads a verified TensorFlow/VGG16 artifact, `/api/v1/predict` returns deterministic demo outputs derived from the image SHA-256 digest. Those outputs are for API and UI exploration only. They are not model accuracy and not clinical findings.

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

## Reported legacy metrics

Committed `scores.json`:

```json
{
  "loss": 16.923351287841797,
  "accuracy": 0.5467625856399536
}
```

That is **54.7% validation accuracy** and **loss 16.92**. These numbers are copied from the legacy artifact. They are not NephroAI evaluation results. NephroAI Phase 1 does not load this model and does not recompute these scores.

No precision, recall, F1, ROC-AUC, or confusion matrix is stored in the legacy repository.

## Intended use of the legacy model

The legacy project is a teaching / portfolio CT image classifier with a Flask UI. It was not evaluated as a medical device. NephroAI treats it as a research artifact to inspect, not as a diagnostic system.

## Training and evaluation notes from the audit

- Training uses `validation_split=0.20`. Evaluation uses `validation_split=0.30` on the same directory tree. The reported score is therefore not guaranteed to match the training-time validation split.
- Training and evaluation rescale pixels by `1/255`. `src/cnnClassifier/pipeline/prediction.py` resizes to 224×224 and calls `model.predict` with **no** `1/255` rescaling.
- The Flask app decodes a base64 payload and writes `inputImage.jpg` to disk before prediction.
- `config/config.yaml` in the audited tree has no `evaluation` block, while the evaluation config manager expects one.
- One epoch with a frozen VGG16 base is not a serious training regime for a clinical imaging task.
- Dataset ingestion downloads a zip from a Google Drive URL. Class balance, patient-level splits, scanner metadata, and license terms are not documented in the repository.

## Ethical and safety notes

- CT classification labels such as `Tumor` can be misread as diagnosis. NephroAI labels every prediction as research-only.
- The legacy README contained an exposed DagsHub tracking credential. That secret must be revoked and scrubbed from the legacy repository and its history. This repository does not reproduce the credential.
- Do not upload identifiable patient images to this workbench.

## Contact and ownership

NephroAI is a research workbench built from an audit of the earlier classification repository. Questions about intended use should start from `docs/LIMITATIONS.md`.
