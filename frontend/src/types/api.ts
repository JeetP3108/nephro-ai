/** TypeScript contracts matching FastAPI Pydantic schemas 1-to-1. */

export type ReviewStatus = "above_threshold" | "requires_research_review";

export type FeedbackCategory =
  | "output_reasonable"
  | "requires_investigation"
  | "image_quality_issue"
  | "unexpected_behavior"
  | "potential_limitation"
  | "usability_issue"
  | "other_observation";

export interface HealthResponse {
  status: string;
  service: string;
}

export interface ReadyResponse {
  status: string;
  database: boolean;
  model_adapter: boolean;
  adapter_mode: string;
  research_only: boolean;
}

export interface ErrorResponse {
  detail: string;
  code: string | null;
}

export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface ModelVersionResponse {
  id: string;
  name: string;
  version: string;
  adapter_type: string;
  mode: string;
  research_only: boolean;
  description: string;
  input_width: number;
  input_height: number;
  input_channels: number;
  classes: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface GradCAMResponse {
  overlay_png_base64: string;
  heatmap_png_base64: string;
  target_layer: string;
  target_class: string;
  target_class_index: number;
  colormap: string;
}

export interface PredictionResponse {
  id: string;
  model_id: string;
  image_sha256: string;
  image_format: string;
  image_width: number;
  image_height: number;
  image_size_bytes: number;
  predicted_label: string;
  probabilities: Record<string, number>;
  confidence: number;
  threshold: number;
  review_status: ReviewStatus;
  mode: string;
  research_only: boolean;
  disclaimer: string;
  latency_ms: number;
  request_id: string;
  created_at: string;
  showcase?: boolean;
  include_gradcam?: boolean;
  gradcam?: GradCAMResponse | null;
  gradcam_notice?: string | null;
}

export interface PredictionListItem {
  id: string;
  model_id: string;
  image_sha256: string;
  image_format: string;
  predicted_label: string;
  confidence: number;
  threshold: number;
  review_status: ReviewStatus;
  mode: string;
  research_only: boolean;
  latency_ms: number;
  created_at: string;
  showcase?: boolean;
}

export interface PredictFormFields {
  model_id?: string | null;
  threshold?: number;
  include_gradcam?: boolean;
}

export interface EvaluationRunResponse {
  id: string;
  model_id: string;
  dataset_name: string;
  split: string;
  metrics: Record<string, unknown> | null;
  confusion_matrix: number[][] | null;
  labels: string[] | null;
  sample_count: number | null;
  notes: string | null;
  dataset_sha256?: string | null;
  provenance?: Record<string, unknown> | null;
  created_at: string;
}

export interface EvaluationListResponse {
  runs: EvaluationRunResponse[];
  has_metrics: boolean;
  message: string;
}

export interface ConfusionMatrixResponse {
  evaluation_run_id: string | null;
  labels: string[];
  confusion_matrix: number[][] | null;
  has_matrix: boolean;
  message: string;
}

export interface FeedbackCreate {
  prediction_id: string;
  category: FeedbackCategory;
  comment: string;
}

export interface FeedbackResponse {
  id: string;
  prediction_id: string;
  category: FeedbackCategory;
  comment: string;
  created_at: string;
  showcase?: boolean;
  pii_warning: string;
}

export interface LatencyStats {
  count: number;
  min_ms: number;
  max_ms: number;
  mean_ms: number;
  p50_ms: number;
  p95_ms: number;
}

export interface SecurityPosture {
  metrics_enabled: boolean;
  rate_limit_enabled: boolean;
  api_key_guard_enabled: boolean;
}

export interface SystemStatsResponse {
  prediction_count: number;
  feedback_count: number;
  evaluation_run_count: number;
  model_count: number;
  review_status_counts: Record<string, number>;
  latency_ms: LatencyStats | null;
  message: string;
  posture?: SecurityPosture;
}

export interface MLflowStatusResponse {
  configured: boolean;
  tracking_uri: string | null;
  reachable: boolean;
  experiment_name: string | null;
  registered_model_name: string | null;
  message: string;
}

export interface PredictionListParams {
  page?: number;
  page_size?: number;
  model_id?: string;
  review_status?: ReviewStatus;
}

export interface FeedbackListParams {
  page?: number;
  page_size?: number;
  prediction_id?: string;
}

export const FEEDBACK_CATEGORIES: readonly FeedbackCategory[] = [
  "output_reasonable",
  "requires_investigation",
  "image_quality_issue",
  "unexpected_behavior",
  "potential_limitation",
  "usability_issue",
  "other_observation",
] as const;

export const FEEDBACK_CATEGORY_LABELS: Record<FeedbackCategory, string> = {
  output_reasonable: "Output reasonable",
  requires_investigation: "Requires investigation",
  image_quality_issue: "Image quality issue",
  unexpected_behavior: "Unexpected behavior",
  potential_limitation: "Potential limitation",
  usability_issue: "Usability issue",
  other_observation: "Other observation",
};

export const PII_WARNING =
  "Do not include patient names, medical record numbers, dates of birth, contact details, or other personally identifiable information.";

export const RESEARCH_DISCLAIMER =
  "Research use only. Not intended for clinical diagnosis.";
