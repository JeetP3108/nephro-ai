# Security

NephroAI is a research-only workbench. This document describes the threat model, data handling, and residual risks. It is not a HIPAA, FDA, GxP, or clinical-security certification.

## Threat model

The API is designed as a local or privately hosted research service. The main threats considered here are:

- Oversized, corrupted, or decompression-bomb uploads that try to exhaust memory
- Accidental retention or logging of raw image bytes
- Cross-origin browser abuse and clickjacking
- Unauthenticated write traffic against `/api/v1/predict` and other write endpoints
- High-cardinality or PII-bearing telemetry
- Secret leakage through logs, metrics, or committed configuration

The API is not a multi-tenant clinical system. Optional `X-API-Key` protection is a lightweight shared-secret guard, not user identity, authorization, or audit of individual researchers.

## Data handling and zero retention

- Uploads are validated in memory with Pillow.
- Persistence stores SHA-256, format, dimensions, and byte size only.
- Raw image bytes and Grad-CAM overlays are not written to disk or the database.
- Logs and audit details never include image bytes, API keys, or patient identifiers.
- Prometheus labels use normalized route templates. They never include raw UUIDs, filenames, or PII.
- Feedback comments have a length limit and a PII warning. Do not submit patient identifiers.

## Controls

| Control | Default | Notes |
| --- | --- | --- |
| CORS allow-list | Local React, Streamlit, and Dash origins | Wildcard origins are dropped when `APP_ENV=production` |
| Security headers | Enabled | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` |
| Upload size and dimension limits | `MAX_UPLOAD_BYTES`, min/max dimensions | Checked from actual bytes |
| Magic-byte and format checks | JPEG, PNG, WebP only | Filename and Content-Type are not trusted |
| Decompression-bomb limit | `MAX_IMAGE_PIXELS` | Pillow `MAX_IMAGE_PIXELS` plus a pre-decode dimension check |
| Rate limiting | Enabled, 60 writes/minute | In-memory sliding window; HTTP 429 with `Retry-After` |
| API key guard | Disabled when `NEPHROAI_API_KEY` is unset | Constant-time `X-API-Key` check on predict and write endpoints |
| Metrics | Enabled at `GET /metrics` | Disable with `NEPHROAI_METRICS_ENABLED=false` |

Rate limiting and the API key guard apply to:

- `POST /api/v1/predict`
- `POST /api/v1/feedback`
- `POST /api/v1/evaluations`

Read endpoints stay open so local and recruiter demos remain usable. The in-memory limiter is per process and is not a distributed quota.

## Audit trail

`AuditEvent` rows record operational events without image bytes or PII:

- `prediction.created`
- `feedback.created`
- `evaluation.created`
- `upload.rejected`
- `auth.rejected`

Each event stores a request ID, resource type, and a small details object such as a validation reason or image SHA-256.

## Failure modes

- Invalid uploads return HTTP 400 with a structured `code` and write `upload.rejected`.
- Rate-limited writes return HTTP 429, `Retry-After`, and `code: rate_limited`.
- A configured API key with a missing or wrong header returns HTTP 401 and writes `auth.rejected`.
- Metrics exposition returns HTTP 404 when metrics are disabled.
- If the process restarts, in-memory rate-limit counters reset.

## Residual risks

- Anyone who can reach an unguarded local API can submit research predictions.
- A shared API key can be copied; rotate it through the environment, never through source control.
- SQLite and in-memory limits are appropriate for local research, not for a public clinical deployment.
- This workbench does not claim HIPAA compliance, FDA approval, GxP certification, or clinical validation.
