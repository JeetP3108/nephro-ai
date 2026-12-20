import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ImagePlus, Upload } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { FeedbackForm } from "@/components/feedback-form";
import { ProbabilityChart } from "@/components/probability-chart";
import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { ReviewStatusBadge } from "@/components/review-status-badge";
import { ErrorState } from "@/components/states";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Sheet } from "@/components/ui/sheet";
import { ApiError } from "@/lib/api-error";
import { createFeedback, listModels, predictImage } from "@/lib/api";
import { formatLatency, formatPercent } from "@/lib/format";
import {
  readImageDimensions,
  validateImageDimensions,
  validateImageFile,
} from "@/lib/image-validation";
import { queryKeys } from "@/lib/query-keys";
import { createSyntheticPngFile, SYNTHETIC_SAMPLES } from "@/lib/synthetic-samples";
import type { FeedbackCreate, PredictionResponse } from "@/types/api";

const DEFAULT_THRESHOLD = 0.7;

export function ExplorerPage() {
  const queryClient = useQueryClient();
  const modelsQuery = useQuery({ queryKey: queryKeys.models, queryFn: listModels });
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [modelId, setModelId] = useState("");
  const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
  const [includeGradcam, setIncludeGradcam] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [syntheticNote, setSyntheticNote] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const selectedModel = useMemo(
    () => modelsQuery.data?.find((model) => model.id === modelId) ?? modelsQuery.data?.[0],
    [modelId, modelsQuery.data],
  );
  const selectedModelId = modelId || selectedModel?.id || "";

  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  async function acceptFile(nextFile: File, synthetic = false) {
    setLocalError(null);
    setResult(null);
    const typeCheck = validateImageFile(nextFile);
    if (!typeCheck.ok) {
      setLocalError(typeCheck.message ?? "Invalid image.");
      return;
    }
    try {
      const dimensions = await readImageDimensions(nextFile);
      const dimensionCheck = validateImageDimensions(dimensions.width, dimensions.height);
      if (!dimensionCheck.ok) {
        setLocalError(dimensionCheck.message ?? "Invalid image dimensions.");
        return;
      }
    } catch (error) {
      setLocalError(error instanceof Error ? error.message : "Unable to read the image.");
      return;
    }
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setFile(nextFile);
    setPreviewUrl(URL.createObjectURL(nextFile));
    setSyntheticNote(
      synthetic
        ? "Synthetic research sample loaded. This is a generated test pattern, not a CT scan."
        : null,
    );
  }

  const predictMutation = useMutation({
    mutationFn: () => {
      if (!file) {
        throw new Error("Select an image before running inference.");
      }
      return predictImage({
        file,
        modelId: selectedModelId || undefined,
        threshold,
        includeGradcam,
      });
    },
    onSuccess: (payload) => {
      setResult(payload);
      void queryClient.invalidateQueries({ queryKey: queryKeys.stats });
      void queryClient.invalidateQueries({ queryKey: ["predictions"] });
    },
  });

  const feedbackMutation = useMutation({
    mutationFn: (payload: FeedbackCreate) => createFeedback(payload),
    onSuccess: () => {
      setFeedbackError(null);
      setFeedbackOpen(false);
      void queryClient.invalidateQueries({ queryKey: ["feedback"] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.stats });
    },
    onError: (error) => {
      setFeedbackError(error instanceof ApiError ? error.message : "Unable to submit feedback.");
    },
  });

  const demoMode = result?.mode === "demo" || selectedModel?.mode === "demo";

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Model Explorer</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Upload a JPEG, PNG, or WebP image, or load a labeled synthetic research sample.
        </p>
      </div>

      <ResearchDisclaimer extra="Predictions are exploration outputs. They are not clinical findings." />
      {demoMode ? (
        <Alert tone="warning" data-testid="demo-mode-banner">
          Demo Mode is active. Outputs are labeled <span className="font-mono">mode: demo</span> and
          must not be treated as trained-model accuracy.
        </Alert>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Inference request</CardTitle>
            <CardDescription>
              Images stay in the browser for this request only. The API stores metadata, not pixels.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <label
              className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-md border border-dashed px-4 py-8 text-center ${
                dragActive ? "border-[var(--accent)] bg-[var(--muted)]" : "border-[var(--border)]"
              }`}
              onDragEnter={(event) => {
                event.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => {
                event.preventDefault();
                setDragActive(false);
                const dropped = event.dataTransfer.files[0];
                if (dropped) {
                  void acceptFile(dropped);
                }
              }}
            >
              <Upload className="h-5 w-5 text-[var(--accent)]" />
              <span className="text-sm font-medium">Drop an image or choose a file</span>
              <span className="text-xs text-[var(--muted-foreground)]">JPEG, PNG, or WebP · max 10 MB</span>
              <input
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                onChange={(event) => {
                  const selected = event.target.files?.[0];
                  if (selected) {
                    void acceptFile(selected);
                  }
                }}
                type="file"
              />
            </label>

            <div className="space-y-2">
              <Label htmlFor="synthetic-sample">Load synthetic research sample</Label>
              <div className="flex flex-col gap-2 sm:flex-row">
                <Select
                  defaultValue={SYNTHETIC_SAMPLES[0]?.id}
                  id="synthetic-sample"
                >
                  {SYNTHETIC_SAMPLES.map((sample) => (
                    <option key={sample.id} value={sample.id}>
                      {sample.label}
                    </option>
                  ))}
                </Select>
                <Button
                  onClick={() => {
                    const select = document.getElementById("synthetic-sample") as HTMLSelectElement | null;
                    const sampleId = select?.value ?? SYNTHETIC_SAMPLES[0]?.id;
                    if (!sampleId) {
                      return;
                    }
                    void createSyntheticPngFile(sampleId).then((generated) => acceptFile(generated, true));
                  }}
                  className="whitespace-nowrap"
                  variant="secondary"
                >
                  <ImagePlus className="h-4 w-4" />
                  Load sample
                </Button>
              </div>
              <p className="text-xs text-[var(--muted-foreground)]">
                Synthetic test patterns are generated in the browser so reviewers can exercise the API
                without a CT scan.
              </p>
            </div>

            {previewUrl ? (
              <div className="space-y-2">
                <img
                  alt="Local preview of the selected research image"
                  className="max-h-56 rounded-md border border-[var(--border)] object-contain"
                  src={previewUrl}
                />
                {syntheticNote ? <Alert>{syntheticNote}</Alert> : null}
              </div>
            ) : null}

            <div className="space-y-1">
              <Label htmlFor="model-id">Model version</Label>
              <Select
                id="model-id"
                onChange={(event) => setModelId(event.target.value)}
                value={selectedModelId}
              >
                {(modelsQuery.data ?? []).map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name} {model.version} · {model.mode}
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="threshold">Research review confidence threshold</Label>
                <span className="font-mono text-xs">{threshold.toFixed(2)}</span>
              </div>
              <input
                className="w-full accent-[#426C94]"
                id="threshold"
                max={0.99}
                min={0.1}
                onChange={(event) => setThreshold(Number(event.target.value))}
                step={0.01}
                type="range"
                value={threshold}
              />
              <p className="text-xs text-[var(--muted-foreground)]">
                Predictions below this threshold are flagged for research review.
              </p>
            </div>

            <div className="space-y-1">
              <label className="flex items-center gap-2 text-sm" htmlFor="include-gradcam">
                <input
                  checked={includeGradcam}
                  className="accent-[#426C94]"
                  id="include-gradcam"
                  onChange={(event) => setIncludeGradcam(event.target.checked)}
                  type="checkbox"
                />
                Request Grad-CAM heatmap
              </label>
              <p className="text-xs text-[var(--muted-foreground)]">
                Overlays are computed in memory by FastAPI when a convolutional checkpoint is loaded.
                Demo Mode never fabricates a heatmap.
              </p>
            </div>

            {localError ? <ErrorState message={localError} /> : null}
            {predictMutation.isError ? (
              <ErrorState
                message={
                  predictMutation.error instanceof Error
                    ? predictMutation.error.message
                    : "Prediction failed."
                }
              />
            ) : null}

            <Button
              disabled={!file || predictMutation.isPending}
              onClick={() => predictMutation.mutate()}
            >
              {predictMutation.isPending ? "Running inference…" : "Run prediction"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Prediction result</CardTitle>
            <CardDescription>Values come from POST /api/v1/predict.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!result ? (
              <p className="text-sm text-[var(--muted-foreground)]">
                Run a prediction to inspect class probabilities, review status, and latency.
              </p>
            ) : (
              <>
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-lg font-semibold">{result.predicted_label}</p>
                  <ReviewStatusBadge status={result.review_status} />
                  {result.mode === "demo" ? <Badge variant="warning">Demo Mode</Badge> : null}
                  {result.research_only ? <Badge variant="secondary">Research only</Badge> : null}
                </div>
                <dl className="grid gap-2 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                      Confidence
                    </dt>
                    <dd className="font-mono">{formatPercent(result.confidence, 2)}</dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                      Inference time
                    </dt>
                    <dd className="font-mono">{formatLatency(result.latency_ms)}</dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                      Model version
                    </dt>
                    <dd className="font-mono text-xs">{selectedModel?.version ?? result.model_id}</dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-[var(--muted-foreground)]">
                      Prediction ID
                    </dt>
                    <dd className="break-all font-mono text-xs">{result.id}</dd>
                  </div>
                </dl>
                <ProbabilityChart probabilities={result.probabilities} />
                {result.include_gradcam ? (
                  <div className="space-y-2" data-testid="gradcam-panel">
                    <p className="text-sm font-medium">Grad-CAM</p>
                    {result.gradcam ? (
                      <div className="grid gap-3 sm:grid-cols-2">
                        <figure className="space-y-1">
                          <img
                            alt="Grad-CAM overlay returned by the loaded convolutional model"
                            className="max-h-56 rounded-md border border-[var(--border)] object-contain"
                            src={`data:image/png;base64,${result.gradcam.overlay_png_base64}`}
                          />
                          <figcaption className="text-xs text-[var(--muted-foreground)]">
                            Overlay · {result.gradcam.target_layer} · {result.gradcam.target_class}
                          </figcaption>
                        </figure>
                        <figure className="space-y-1">
                          <img
                            alt="Grad-CAM heatmap returned by the loaded convolutional model"
                            className="max-h-56 rounded-md border border-[var(--border)] object-contain"
                            src={`data:image/png;base64,${result.gradcam.heatmap_png_base64}`}
                          />
                          <figcaption className="text-xs text-[var(--muted-foreground)]">
                            Heatmap
                          </figcaption>
                        </figure>
                      </div>
                    ) : (
                      <Alert tone="warning" data-testid="gradcam-notice">
                        {result.gradcam_notice ??
                          "Grad-CAM requires a loaded convolutional checkpoint and is never fabricated in Demo Mode."}
                      </Alert>
                    )}
                  </div>
                ) : null}
                <Alert>{result.disclaimer}</Alert>
                <ResearchDisclaimer />
                <Button onClick={() => setFeedbackOpen(true)} variant="secondary">
                  Submit feedback
                </Button>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      <Sheet onClose={() => setFeedbackOpen(false)} open={feedbackOpen} title="Submit feedback">
        {result ? (
          <FeedbackForm
            defaultPredictionId={result.id}
            errorMessage={feedbackError}
            lockPredictionId
            onSubmit={async (values) => {
              await feedbackMutation.mutateAsync(values);
            }}
            submitting={feedbackMutation.isPending}
          />
        ) : null}
      </Sheet>
    </div>
  );
}
