# NephroAI observability

Prometheus and Grafana configs for the research-only FastAPI API. These files do not claim clinical monitoring, HIPAA compliance, or production certification.

## What is scraped

FastAPI exposes `GET /metrics` in Prometheus text format. Series use normalized route templates such as `/api/v1/predictions/{prediction_id}`. Labels never include raw UUIDs, image bytes, or PII.

| Metric | Type | Purpose |
| --- | --- | --- |
| `nephroai_http_requests_total` | counter | Request count by method, route, and status |
| `nephroai_http_request_duration_seconds` | histogram | HTTP latency |
| `nephroai_inference_duration_seconds` | histogram | Adapter inference latency |
| `nephroai_predictions_total` | counter | Predictions by label, adapter mode, and review flag |
| `nephroai_upload_rejections_total` | counter | Upload validation rejections by reason |
| `nephroai_feedback_total` | counter | Researcher feedback submissions |
| `nephroai_adapter_ready` | gauge | Adapter readiness (`1` or `0`) |

## Local Prometheus

Start the backend on port 8000, then:

```bash
prometheus --config.file=observability/prometheus/prometheus.yml
```

Prometheus listens on `http://localhost:9090`. Confirm the `nephroai-api` target is up and that `/metrics` contains `nephroai_http_requests_total`.

## Grafana

Provision the datasource and dashboard from this directory:

- Datasource: `observability/grafana/provisioning/datasources/prometheus.yml`
- Dashboard provider: `observability/grafana/provisioning/dashboards/dashboards.yml`
- Dashboard JSON: `observability/grafana/provisioning/dashboards/json/nephroai-overview.json`

The dashboard visualizes request rate, error rate, p50/p95/p99 inference latency, predictions by label and mode, review-flag rate, and upload validation rejections.

If Grafana runs in a container, point the Prometheus datasource at the host Prometheus URL for that environment. Keep the FastAPI scrape target aligned with wherever the API is listening.

## Docker Compose profile

```bash
docker compose --profile observability up --build
```

Compose mounts `observability/prometheus/prometheus.compose.yml` so Prometheus scrapes `backend:8000`. Grafana uses `observability/grafana/provisioning-compose/` and reaches Prometheus at `http://prometheus:9090`. Host-local Prometheus and Grafana keep the original files in this directory.
