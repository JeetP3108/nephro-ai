import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getModel, listModels } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";

export function RegistryPage() {
  const modelsQuery = useQuery({ queryKey: queryKeys.models, queryFn: listModels });
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const detailQuery = useQuery({
    queryKey: queryKeys.model(selectedId ?? ""),
    queryFn: () => getModel(selectedId ?? ""),
    enabled: Boolean(selectedId),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Model Registry</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Registered adapters from GET /api/v1/models. Registry presence is not clinical validation.
        </p>
      </div>
      <ResearchDisclaimer />

      {modelsQuery.isLoading ? <LoadingState label="Loading registered models…" /> : null}
      {modelsQuery.isError ? <ErrorState message={modelsQuery.error.message} /> : null}
      {modelsQuery.data && modelsQuery.data.length === 0 ? (
        <EmptyState title="No models registered" description="The API returned an empty registry." />
      ) : null}

      <div className="grid gap-3 lg:grid-cols-2">
        {(modelsQuery.data ?? []).map((model) => (
          <Card key={model.id}>
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <CardTitle>
                    {model.name} {model.version}
                  </CardTitle>
                  <CardDescription className="font-mono text-xs">{model.id}</CardDescription>
                </div>
                <div className="flex gap-1">
                  {model.is_active ? <Badge variant="success">Active</Badge> : <Badge>Inactive</Badge>}
                  {model.mode === "demo" ? <Badge variant="warning">Demo</Badge> : null}
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p>{model.description}</p>
              <p>
                Architecture / adapter: <span className="font-mono">{model.adapter_type}</span>
              </p>
              <p>
                Input: {model.input_width}×{model.input_height}×{model.input_channels}
              </p>
              <p>Output classes: {model.classes.join(", ")}</p>
              <p>Status / mode: {model.mode}</p>
              <p>Intended use: research exploration only. Not for clinical diagnosis.</p>
              <p>
                Known limitations: {model.research_only ? "research-only outputs; " : ""}
                {model.mode === "demo"
                  ? "demo scores are digest-derived and are not model accuracy."
                  : "see the model card and limitations docs before interpreting outputs."}
              </p>
              <Button onClick={() => setSelectedId(model.id)} size="sm" variant="secondary">
                View details
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      {selectedId ? (
        <Card>
          <CardHeader>
            <CardTitle>Model detail</CardTitle>
            <CardDescription>GET /api/v1/models/{"{id}"}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {detailQuery.isLoading ? <LoadingState label="Loading model detail…" /> : null}
            {detailQuery.isError ? <ErrorState message={detailQuery.error.message} /> : null}
            {detailQuery.data ? (
              <>
                <p className="font-medium">
                  {detailQuery.data.name} {detailQuery.data.version}
                </p>
                <p>{detailQuery.data.description}</p>
                <p>Created {formatDateTime(detailQuery.data.created_at)}</p>
                <p>Updated {formatDateTime(detailQuery.data.updated_at)}</p>
                <p>Research only: {detailQuery.data.research_only ? "true" : "false"}</p>
              </>
            ) : null}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
