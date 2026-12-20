import { useQuery } from "@tanstack/react-query";

import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getConfusionMatrix, listEvaluationRuns } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";

export function EvaluationPage() {
  const evaluationQuery = useQuery({
    queryKey: queryKeys.evaluation,
    queryFn: listEvaluationRuns,
  });
  const matrixQuery = useQuery({
    queryKey: queryKeys.confusionMatrix,
    queryFn: getConfusionMatrix,
  });

  const runs = evaluationQuery.data?.runs ?? [];
  const hasMetrics = evaluationQuery.data?.has_metrics ?? false;
  const empty = evaluationQuery.isSuccess && (!hasMetrics || runs.length === 0);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Evaluation</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Stored held-out evaluation runs only. The UI never invents evaluation numbers.
        </p>
      </div>
      <ResearchDisclaimer />

      {evaluationQuery.isLoading || matrixQuery.isLoading ? (
        <LoadingState label="Loading evaluation records…" />
      ) : null}
      {evaluationQuery.isError ? <ErrorState message={evaluationQuery.error.message} /> : null}
      {matrixQuery.isError ? <ErrorState message={matrixQuery.error.message} /> : null}

      {empty ? (
        <EmptyState
          title="No verified held-out evaluation runs are recorded yet"
          description={
            evaluationQuery.data?.message ??
            "No evaluation runs are stored. Metrics are not fabricated."
          }
        />
      ) : null}

      {!empty && hasMetrics
        ? runs.map((run) => (
            <Card key={run.id}>
              <CardHeader>
                <CardTitle>
                  {run.dataset_name} · {run.split}
                </CardTitle>
                <CardDescription>
                  {formatDateTime(run.created_at)}
                  {run.sample_count !== null ? ` · ${run.sample_count} samples` : ""}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {run.metrics ? (
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {Object.entries(run.metrics).map(([key, value]) => (
                      <div key={key} className="rounded-md border border-[var(--border)] p-3">
                        <p className="text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                          {key}
                        </p>
                        <p className="font-mono text-sm">{formatMetric(value)}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-[var(--muted-foreground)]">
                    This stored run has no metrics payload.
                  </p>
                )}
                {run.notes ? <p className="text-sm">{run.notes}</p> : null}
              </CardContent>
            </Card>
          ))
        : null}

      {matrixQuery.data?.has_matrix && matrixQuery.data.confusion_matrix ? (
        <Card>
          <CardHeader>
            <CardTitle>Confusion matrix</CardTitle>
            <CardDescription>{matrixQuery.data.message}</CardDescription>
          </CardHeader>
          <CardContent>
            <ConfusionGrid
              labels={matrixQuery.data.labels}
              matrix={matrixQuery.data.confusion_matrix}
            />
          </CardContent>
        </Card>
      ) : matrixQuery.isSuccess && !empty ? (
        <EmptyState
          title="No stored confusion matrix is available"
          description={matrixQuery.data.message}
        />
      ) : null}

      {empty && matrixQuery.data ? (
        <p className="text-sm text-[var(--muted-foreground)]">{matrixQuery.data.message}</p>
      ) : null}
    </div>
  );
}

function formatMetric(value: unknown): string {
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : value.toFixed(4);
  }
  if (typeof value === "string") {
    return value;
  }
  return JSON.stringify(value);
}

function ConfusionGrid({ labels, matrix }: { labels: string[]; matrix: number[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full border-collapse text-sm">
        <thead>
          <tr>
            <th className="border border-[var(--border)] px-3 py-2 text-left">Actual \\ Predicted</th>
            {labels.map((label) => (
              <th key={label} className="border border-[var(--border)] px-3 py-2 text-left">
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, rowIndex) => (
            <tr key={labels[rowIndex] ?? rowIndex}>
              <th className="border border-[var(--border)] px-3 py-2 text-left">
                {labels[rowIndex] ?? `Row ${rowIndex + 1}`}
              </th>
              {row.map((cell, cellIndex) => (
                <td key={`${rowIndex}-${cellIndex}`} className="border border-[var(--border)] px-3 py-2 font-mono">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
