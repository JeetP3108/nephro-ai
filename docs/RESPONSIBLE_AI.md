# Responsible AI

NephroAI is a research workbench for inspecting model adapters, review thresholds, latency, and stored evaluation records. It is not a diagnostic device.

## Non-clinical boundaries

- Every prediction is labeled `research_only: true`.
- Demo Mode outputs are deterministic functions of the image SHA-256 digest. They are not model accuracy.
- A loaded TensorFlow checkpoint is a research artifact. `mode: "model"` is not clinical validation.
- Grad-CAM overlays, when available, are visual research aids. Demo Mode returns `gradcam: null` and never fabricates a heatmap.
- Evaluation tables stay empty until a verified held-out run is stored. Metrics are never fabricated.
- MLflow registry presence is not clinical approval.
- The product does not claim HIPAA compliance, FDA approval, GxP certification, or clinical validation.

## Intended use

Researchers and reviewers may:

- Upload non-identifiable JPEG, PNG, or WebP research images
- Compare adapter mode, threshold flags, and stored history
- Record categorized feedback without patient identifiers
- Inspect held-out evaluation runs that were actually computed and stored

Do not upload identifiable patient images. Do not treat `Normal` / `Tumor` labels as a diagnosis. Do not use this workbench for clinical decision-making.

## Human review

Predictions below the configured confidence threshold are marked `requires_research_review`. That flag is an exploration aid for researchers. It is not a clinical triage decision.

## Transparency

- `/health`, `/ready`, and `/api/v1/system/stats` report adapter mode and read-only security posture flags.
- `/metrics` exposes operational counters without image bytes or PII.
- Documentation, the model card, and limitations describe the legacy 54.7% audit finding separately from NephroAI results.
- Clients display Demo Mode and research-only labels from the API.

## Data minimization

The workbench keeps the minimum metadata needed to reproduce a research prediction record: digest, format, dimensions, byte size, scores, threshold, and latency. Raw images are discarded after the request.

## Failure and misuse

- Invalid or hostile uploads are rejected and audited.
- Optional rate limits and API keys reduce accidental write abuse on a shared demo host.
- If no verified checkpoint is loaded, the API fails closed to the labeled demo adapter rather than inventing model scores.

## Residual responsible-AI risks

Binary CT labels can be misread as diagnosis. Confidence values can be over-trusted. The legacy classifier under audit was trained for one epoch and is not a clinical model. Operators must keep research-only framing on every surface.
