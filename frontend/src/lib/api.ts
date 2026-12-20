import { ApiError, parseApiErrorDetail } from "@/lib/api-error";
import type {
  ConfusionMatrixResponse,
  EvaluationListResponse,
  FeedbackCreate,
  FeedbackListParams,
  FeedbackResponse,
  HealthResponse,
  MLflowStatusResponse,
  ModelVersionResponse,
  Page,
  PredictionListItem,
  PredictionListParams,
  PredictionResponse,
  ReadyResponse,
  SystemStatsResponse,
} from "@/types/api";

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim();
  return configured ? configured.replace(/\/$/, "") : "";
}

function buildUrl(path: string, query?: Record<string, string | number | undefined>): string {
  const base = getApiBaseUrl();
  const url = new URL(`${base}${path}`, base || window.location.origin);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return base ? url.toString() : `${url.pathname}${url.search}`;
}

function createRequestId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}`;
}

async function parseJson(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text) as unknown;
  } catch {
    throw new ApiError("The API returned a non-JSON response.", {
      status: response.status,
      requestId: response.headers.get("X-Request-ID"),
    });
  }
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  query?: Record<string, string | number | undefined>,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("X-Request-ID")) {
    headers.set("X-Request-ID", createRequestId());
  }
  const apiKey = import.meta.env.VITE_NEPHROAI_API_KEY?.trim();
  if (apiKey && !headers.has("X-API-Key")) {
    headers.set("X-API-Key", apiKey);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), { ...init, headers });
  } catch {
    throw new ApiError("Unable to reach the NephroAI API.", { status: 0 });
  }

  const payload = await parseJson(response);
  if (!response.ok) {
    const parsed = parseApiErrorDetail(payload);
    throw new ApiError(parsed.message, {
      status: response.status,
      code: parsed.code,
      requestId: response.headers.get("X-Request-ID"),
    });
  }
  return payload as T;
}

export async function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/v1/health");
}

export async function getReady(): Promise<ReadyResponse> {
  const headers = new Headers({ "X-Request-ID": createRequestId() });
  let response: Response;
  try {
    response = await fetch(buildUrl("/api/v1/ready"), { headers });
  } catch {
    throw new ApiError("Unable to reach the NephroAI API.", { status: 0 });
  }

  const payload = await parseJson(response);
  if (response.ok || response.status === 503) {
    if (
      payload &&
      typeof payload === "object" &&
      "status" in payload &&
      "database" in payload &&
      "model_adapter" in payload
    ) {
      return payload as ReadyResponse;
    }
  }

  const parsed = parseApiErrorDetail(payload);
  throw new ApiError(parsed.message, {
    status: response.status,
    code: parsed.code,
    requestId: response.headers.get("X-Request-ID"),
  });
}

export async function listModels(): Promise<ModelVersionResponse[]> {
  return request<ModelVersionResponse[]>("/api/v1/models");
}

export async function getModel(modelId: string): Promise<ModelVersionResponse> {
  return request<ModelVersionResponse>(`/api/v1/models/${modelId}`);
}

export async function predictImage(input: {
  file: File;
  modelId?: string;
  threshold: number;
  includeGradcam?: boolean;
}): Promise<PredictionResponse> {
  const body = new FormData();
  body.append("file", input.file);
  if (input.modelId) {
    body.append("model_id", input.modelId);
  }
  body.append("threshold", String(input.threshold));
  body.append("include_gradcam", input.includeGradcam ? "true" : "false");
  return request<PredictionResponse>("/api/v1/predict", { method: "POST", body });
}

export async function listPredictions(
  params: PredictionListParams = {},
): Promise<Page<PredictionListItem>> {
  return request<Page<PredictionListItem>>("/api/v1/predictions", {}, {
    page: params.page,
    page_size: params.page_size,
    model_id: params.model_id,
    review_status: params.review_status,
  });
}

export async function getPrediction(predictionId: string): Promise<PredictionResponse> {
  return request<PredictionResponse>(`/api/v1/predictions/${predictionId}`);
}

export async function listEvaluationRuns(): Promise<EvaluationListResponse> {
  return request<EvaluationListResponse>("/api/v1/evaluation");
}

export async function getConfusionMatrix(): Promise<ConfusionMatrixResponse> {
  return request<ConfusionMatrixResponse>("/api/v1/evaluation/confusion-matrix");
}

export async function listFeedback(
  params: FeedbackListParams = {},
): Promise<Page<FeedbackResponse>> {
  return request<Page<FeedbackResponse>>("/api/v1/feedback", {}, {
    page: params.page,
    page_size: params.page_size,
    prediction_id: params.prediction_id,
  });
}

export async function createFeedback(payload: FeedbackCreate): Promise<FeedbackResponse> {
  return request<FeedbackResponse>("/api/v1/feedback", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getSystemStats(): Promise<SystemStatsResponse> {
  return request<SystemStatsResponse>("/api/v1/system/stats");
}

export async function getMlflowStatus(): Promise<MLflowStatusResponse> {
  return request<MLflowStatusResponse>("/api/v1/system/mlflow");
}
