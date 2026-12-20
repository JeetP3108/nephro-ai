import { useQuery } from "@tanstack/react-query";

import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { ErrorState, LoadingState } from "@/components/states";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getHealth, getMlflowStatus, getReady, getSystemStats } from "@/lib/api";
import { formatCount, formatLatency } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";

export function HealthPage() {
  const healthQuery = useQuery({ queryKey: queryKeys.health, queryFn: getHealth, refetchInterval: 15_000 });
  const readyQuery = useQuery({ queryKey: queryKeys.ready, queryFn: getReady, refetchInterval: 15_000 });
  const statsQuery = useQuery({ queryKey: queryKeys.stats, queryFn: getSystemStats, refetchInterval: 15_000 });
  const mlflowQuery = useQuery({
    queryKey: queryKeys.mlflow,
    queryFn: getMlflowStatus,
    refetchInterval: 15_000,
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">System Health</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Live status from GET /health, GET /ready, GET /api/v1/system/stats, and GET
          /api/v1/system/mlflow. The React client reads the same probes through
          /api/v1/health and /api/v1/ready so this page can be opened directly.
        </p>
      </div>
      <ResearchDisclaimer />

      {healthQuery.isLoading || readyQuery.isLoading || statsQuery.isLoading || mlflowQuery.isLoading ? (
        <LoadingState label="Checking system status…" />
      ) : null}
      {healthQuery.isError ? <ErrorState message={healthQuery.error.message} /> : null}
      {readyQuery.isError ? <ErrorState message={readyQuery.error.message} /> : null}
      {statsQuery.isError ? <ErrorState message={statsQuery.error.message} /> : null}
      {mlflowQuery.isError ? <ErrorState message={mlflowQuery.error.message} /> : null}

      <div className="grid gap-3 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Liveness</CardTitle>
            <CardDescription>GET /health</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>Status: {healthQuery.data?.status ?? "—"}</p>
            <p>Service: {healthQuery.data?.service ?? "—"}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Readiness</CardTitle>
            <CardDescription>GET /ready</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>Status: {readyQuery.data?.status ?? "—"}</p>
            <p>Database: {readyQuery.data ? String(readyQuery.data.database) : "—"}</p>
            <p>Model adapter: {readyQuery.data ? String(readyQuery.data.model_adapter) : "—"}</p>
            <p>Adapter mode: {readyQuery.data?.adapter_mode ?? "—"}</p>
            {readyQuery.data?.adapter_mode === "demo" ? <Badge variant="warning">Demo Mode</Badge> : null}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Operational counts</CardTitle>
            <CardDescription>GET /api/v1/system/stats</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>Predictions: {formatCount(statsQuery.data?.prediction_count)}</p>
            <p>Feedback: {formatCount(statsQuery.data?.feedback_count)}</p>
            <p>Evaluation runs: {formatCount(statsQuery.data?.evaluation_run_count)}</p>
            <p>Models: {formatCount(statsQuery.data?.model_count)}</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>MLflow tracking</CardTitle>
          <CardDescription>Read-only status. Registry presence is not clinical validation.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>Configured: {mlflowQuery.data ? String(mlflowQuery.data.configured) : "—"}</p>
          <p>Reachable: {mlflowQuery.data ? String(mlflowQuery.data.reachable) : "—"}</p>
          <p>Tracking URI: {mlflowQuery.data?.tracking_uri ?? "—"}</p>
          <p>{mlflowQuery.data?.message ?? "Waiting for MLflow status."}</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Observability and security posture</CardTitle>
          <CardDescription>
            Read-only flags from GET /api/v1/system/stats. These controls do not imply clinical
            certification.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>Metrics enabled: {statsQuery.data?.posture ? String(statsQuery.data.posture.metrics_enabled) : "—"}</p>
          <p>Rate limit active: {statsQuery.data?.posture ? String(statsQuery.data.posture.rate_limit_enabled) : "—"}</p>
          <p>
            API key guard active:{" "}
            {statsQuery.data?.posture ? String(statsQuery.data.posture.api_key_guard_enabled) : "—"}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Latency summary</CardTitle>
          <CardDescription>{statsQuery.data?.message ?? "Waiting for stored measurements."}</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 text-sm sm:grid-cols-3">
          <p>Mean: {formatLatency(statsQuery.data?.latency_ms?.mean_ms)}</p>
          <p>p50: {formatLatency(statsQuery.data?.latency_ms?.p50_ms)}</p>
          <p>p95: {formatLatency(statsQuery.data?.latency_ms?.p95_ms)}</p>
          <p>Min: {formatLatency(statsQuery.data?.latency_ms?.min_ms)}</p>
          <p>Max: {formatLatency(statsQuery.data?.latency_ms?.max_ms)}</p>
          <p>Count: {formatCount(statsQuery.data?.latency_ms?.count)}</p>
        </CardContent>
      </Card>
    </div>
  );
}
