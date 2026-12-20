import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const ENDPOINTS = [
  ["GET", "/health", "Liveness probe"],
  ["GET", "/ready", "Database and adapter readiness"],
  ["GET", "/api/v1/health", "Same-origin liveness alias for the React client"],
  ["GET", "/api/v1/ready", "Same-origin readiness alias for the React client"],
  ["GET", "/metrics", "Prometheus metrics without image bytes, PII, or raw UUIDs"],
  ["GET", "/api/v1/models", "List registered model versions"],
  ["GET", "/api/v1/models/{id}", "Fetch one model version"],
  ["POST", "/api/v1/predict", "Run labeled research inference; optional Grad-CAM"],
  ["GET", "/api/v1/predictions", "Paginated prediction history"],
  ["GET", "/api/v1/predictions/{id}", "Prediction detail"],
  ["GET", "/api/v1/evaluation", "Stored evaluation runs or an honest empty state"],
  ["GET", "/api/v1/evaluation/confusion-matrix", "Latest stored confusion matrix"],
  ["POST", "/api/v1/evaluations", "Persist a verified held-out evaluation run"],
  ["GET", "/api/v1/feedback", "Researcher feedback list"],
  ["POST", "/api/v1/feedback", "Submit categorized feedback"],
  ["GET", "/api/v1/system/stats", "Counts and latency from stored rows"],
  ["GET", "/api/v1/system/mlflow", "Read-only MLflow tracking status"],
] as const;

export function DocsPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Documentation</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          In-app reference grounded in the architecture notes, model card, and limitations.
        </p>
      </div>
      <ResearchDisclaimer extra="NephroAI does not claim HIPAA compliance, FDA approval, GxP certification, or clinical validation." />

      <Card>
        <CardHeader>
          <CardTitle>Architecture</CardTitle>
          <CardDescription>FastAPI is the single source of truth.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>
            The React workbench consumes FastAPI. It does not run models, write the database, or
            compute evaluation metrics.
          </p>
          <p>
            If no verified trained artifact is loaded, the API serves DemoModelAdapter with
            mode=&quot;demo&quot; and research_only=true. Demo scores are deterministic functions of the
            image SHA-256 digest.
          </p>
          <p>
            Uploaded images are validated in memory. Persistence stores SHA-256, format, dimensions,
            and byte size. Raw bytes are not retained.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>API endpoints</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] text-left text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                  <th className="py-2 pr-3">Method</th>
                  <th className="py-2 pr-3">Path</th>
                  <th className="py-2">Purpose</th>
                </tr>
              </thead>
              <tbody>
                {ENDPOINTS.map(([method, path, purpose]) => (
                  <tr key={`${method}-${path}`} className="border-b border-[var(--border)]">
                    <td className="py-2 pr-3 font-mono text-xs">{method}</td>
                    <td className="py-2 pr-3 font-mono text-xs">{path}</td>
                    <td className="py-2">{purpose}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Intended use</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>
            NephroAI is a research workbench for inspecting model adapters, review thresholds,
            latency, and stored evaluation records. The legacy kidney CT classifier under audit is a
            teaching / portfolio artifact, not a diagnostic system.
          </p>
          <p>Do not upload identifiable patient images. Do not treat Tumor / Normal labels as a diagnosis.</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Documented limitations</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>
            If no verified trained artifact is loaded, predictions come from DemoModelAdapter and
            must not be reported as accuracy. Grad-CAM is never fabricated in Demo Mode.
          </p>
          <p>
            The legacy repository reported 54.7% validation accuracy and loss 16.92 after one epoch.
            Those figures are audit findings, not NephroAI evaluation results.
          </p>
          <p>
            Legacy serving skipped the training-time 1/255 rescale. NephroAI uses one shared
            preprocessing path for training, evaluation, and inference.
          </p>
          <p>
            Evaluation tables stay empty until a verified held-out run is stored. Metrics are never
            fabricated.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
