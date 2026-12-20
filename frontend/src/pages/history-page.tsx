import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { ProbabilityChart } from "@/components/probability-chart";
import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { ReviewStatusBadge } from "@/components/review-status-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Sheet } from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getPrediction, listModels, listPredictions } from "@/lib/api";
import { formatDateTime, formatLatency, formatPercent, shortId } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";
import type { ReviewStatus } from "@/types/api";

const PAGE_SIZE = 20;

export function HistoryPage() {
  const [page, setPage] = useState(1);
  const [modelId, setModelId] = useState("");
  const [reviewStatus, setReviewStatus] = useState<ReviewStatus | "">("");
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const modelsQuery = useQuery({ queryKey: queryKeys.models, queryFn: listModels });
  const predictionsQuery = useQuery({
    queryKey: queryKeys.predictions({
      page,
      page_size: PAGE_SIZE,
      model_id: modelId || undefined,
      review_status: reviewStatus || undefined,
    }),
    queryFn: () =>
      listPredictions({
        page,
        page_size: PAGE_SIZE,
        model_id: modelId || undefined,
        review_status: reviewStatus || undefined,
      }),
  });
  const detailQuery = useQuery({
    queryKey: queryKeys.prediction(selectedId ?? ""),
    queryFn: () => getPrediction(selectedId ?? ""),
    enabled: Boolean(selectedId),
  });

  const filteredItems = useMemo(() => {
    const items = predictionsQuery.data?.items ?? [];
    const needle = search.trim().toLowerCase();
    if (!needle) {
      return items;
    }
    return items.filter((item) =>
      [item.id, item.predicted_label, item.image_sha256, item.image_format, item.mode, item.showcase ? "showcase" : ""]
        .join(" ")
        .toLowerCase()
        .includes(needle),
    );
  }, [predictionsQuery.data?.items, search]);

  const total = predictionsQuery.data?.total ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Prediction History</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Paginated metadata from GET /api/v1/predictions. Filter by model and review status.
        </p>
      </div>
      <ResearchDisclaimer />

      <Card>
        <CardContent className="grid gap-3 pt-4 md:grid-cols-3">
          <div className="space-y-1">
            <Label htmlFor="history-search">Search current page</Label>
            <Input
              id="history-search"
              onChange={(event) => setSearch(event.target.value)}
              placeholder="ID, label, SHA-256…"
              value={search}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="history-model">Model</Label>
            <Select
              id="history-model"
              onChange={(event) => {
                setModelId(event.target.value);
                setPage(1);
              }}
              value={modelId}
            >
              <option value="">All models</option>
              {(modelsQuery.data ?? []).map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name} {model.version}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="history-review">Review status</Label>
            <Select
              id="history-review"
              onChange={(event) => {
                setReviewStatus(event.target.value as ReviewStatus | "");
                setPage(1);
              }}
              value={reviewStatus}
            >
              <option value="">All statuses</option>
              <option value="above_threshold">Above threshold</option>
              <option value="requires_research_review">Requires research review</option>
            </Select>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Stored predictions</CardTitle>
          <CardDescription>
            {total} record{total === 1 ? "" : "s"} · page {page} of {pageCount}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {predictionsQuery.isLoading ? <LoadingState label="Loading prediction history…" /> : null}
          {predictionsQuery.isError ? <ErrorState message={predictionsQuery.error.message} /> : null}
          {predictionsQuery.data && filteredItems.length === 0 ? (
            <EmptyState
              title="No matching predictions"
              description="Adjust filters or run a new research inference."
            />
          ) : null}
          {filteredItems.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Label</TableHead>
                  <TableHead>Confidence</TableHead>
                  <TableHead>Review</TableHead>
                  <TableHead>Mode</TableHead>
                  <TableHead>Latency</TableHead>
                  <TableHead>Created (UTC)</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredItems.map((item) => (
                  <TableRow
                    className="cursor-pointer"
                    key={item.id}
                    onClick={() => setSelectedId(item.id)}
                  >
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
                    <TableCell className="font-mono text-xs">{item.mode}</TableCell>
                    <TableCell className="font-mono text-xs">{formatLatency(item.latency_ms)}</TableCell>
                    <TableCell className="text-xs">{formatDateTime(item.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : null}
          <div className="flex items-center justify-end gap-2">
            <Button disabled={page <= 1} onClick={() => setPage((value) => value - 1)} variant="secondary">
              Previous
            </Button>
            <Button
              disabled={page >= pageCount}
              onClick={() => setPage((value) => value + 1)}
              variant="secondary"
            >
              Next
            </Button>
          </div>
        </CardContent>
      </Card>

      <Sheet onClose={() => setSelectedId(null)} open={Boolean(selectedId)} title="Prediction detail">
        {detailQuery.isLoading ? <LoadingState label="Loading prediction…" /> : null}
        {detailQuery.isError ? <ErrorState message={detailQuery.error.message} /> : null}
        {detailQuery.data ? (
          <div className="space-y-3 text-sm">
            <p className="font-mono text-xs">{detailQuery.data.id}</p>
            <div className="flex flex-wrap gap-2">
              <ReviewStatusBadge status={detailQuery.data.review_status} />
              {detailQuery.data.showcase ? (
                <span className="text-xs text-[var(--muted-foreground)]">Synthetic showcase run</span>
              ) : null}
            </div>
            <p>
              Predicted label: <strong>{detailQuery.data.predicted_label}</strong>
            </p>
            <p>Confidence: {formatPercent(detailQuery.data.confidence, 2)}</p>
            <p>Threshold: {detailQuery.data.threshold.toFixed(2)}</p>
            <p>Latency: {formatLatency(detailQuery.data.latency_ms)}</p>
            <p className="font-mono text-xs">SHA-256 {detailQuery.data.image_sha256}</p>
            <p>
              Image {detailQuery.data.image_format} · {detailQuery.data.image_width}×
              {detailQuery.data.image_height} · {detailQuery.data.image_size_bytes} bytes
            </p>
            <ProbabilityChart probabilities={detailQuery.data.probabilities} />
            <p>{detailQuery.data.disclaimer}</p>
            <ResearchDisclaimer />
          </div>
        ) : null}
      </Sheet>
    </div>
  );
}
