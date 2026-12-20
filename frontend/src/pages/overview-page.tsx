import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { ReviewStatusBadge } from "@/components/review-status-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getReady, getSystemStats, listModels, listPredictions } from "@/lib/api";
import { formatCount, formatDateTime, formatLatency, formatPercent, shortId } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";

export function OverviewPage() {
  const statsQuery = useQuery({ queryKey: queryKeys.stats, queryFn: getSystemStats });
  const readyQuery = useQuery({ queryKey: queryKeys.ready, queryFn: getReady });
  const modelsQuery = useQuery({ queryKey: queryKeys.models, queryFn: listModels });
  const predictionsQuery = useQuery({
    queryKey: queryKeys.predictions({ page: 1, page_size: 8 }),
    queryFn: () => listPredictions({ page: 1, page_size: 8 }),
  });

  const activeModel = modelsQuery.data?.find((model) => model.is_active) ?? modelsQuery.data?.[0];
  const stats = statsQuery.data;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Overview</h1>
          <p className="text-sm text-[var(--muted-foreground)]">
            Live operational counts from FastAPI. Metrics are never invented in the client.
          </p>
        </div>
        <Link to="/explorer">
          <Button>Open Model Explorer</Button>
        </Link>
      </div>

      <ResearchDisclaimer extra="This workbench is for research exploration of model outputs, latency, and review flags." />

      {statsQuery.isError ? (
        <ErrorState message={statsQuery.error.message} />
      ) : null}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total predictions"
          value={stats ? formatCount(stats.prediction_count) : "—"}
          hint="From GET /api/v1/system/stats"
        />
        <KpiCard
          label="Average latency"
          value={stats?.latency_ms ? formatLatency(stats.latency_ms.mean_ms) : "—"}
          hint={stats?.latency_ms ? "Mean of stored prediction measurements" : "No stored predictions yet"}
        />
        <KpiCard
          label="Active model"
          value={activeModel ? `${activeModel.name} ${activeModel.version}` : "—"}
          hint={
            readyQuery.data
              ? `Mode ${readyQuery.data.adapter_mode} · ${readyQuery.data.status}`
              : "Waiting for /ready"
          }
        />
        <KpiCard
          label="Feedback count"
          value={stats ? formatCount(stats.feedback_count) : "—"}
          hint="Researcher notes linked to predictions"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent predictions</CardTitle>
          <CardDescription>Latest stored inference metadata. Raw images are not retained.</CardDescription>
        </CardHeader>
        <CardContent>
          {predictionsQuery.isLoading ? <LoadingState label="Loading recent predictions…" /> : null}
          {predictionsQuery.isError ? <ErrorState message={predictionsQuery.error.message} /> : null}
          {predictionsQuery.data && predictionsQuery.data.items.length === 0 ? (
            <EmptyState
              title="No predictions recorded"
              description="Run a research inference from Model Explorer to populate this table."
            />
          ) : null}
          {predictionsQuery.data && predictionsQuery.data.items.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Label</TableHead>
                  <TableHead>Confidence</TableHead>
                  <TableHead>Review</TableHead>
                  <TableHead>Latency</TableHead>
                  <TableHead>Created (UTC)</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {predictionsQuery.data.items.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell className="font-mono text-xs">{shortId(item.id)}</TableCell>
                    <TableCell>
                      {item.predicted_label}
                      {item.showcase ? (
                        <span className="ml-2 text-xs text-[var(--muted-foreground)]">Showcase</span>
                      ) : null}
                    </TableCell>
                    <TableCell className="font-mono text-xs">{formatPercent(item.confidence)}</TableCell>
                    <TableCell>
                      <ReviewStatusBadge status={item.review_status} />
                    </TableCell>
                    <TableCell className="font-mono text-xs">{formatLatency(item.latency_ms)}</TableCell>
                    <TableCell className="text-xs">{formatDateTime(item.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}

function KpiCard({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <Card>
      <CardHeader>
        <CardDescription>{label}</CardDescription>
        <CardTitle className="font-mono text-lg">{value}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-xs text-[var(--muted-foreground)]">{hint}</p>
      </CardContent>
    </Card>
  );
}
