"""System statistics computed from stored rows only."""

from pydantic import BaseModel


class LatencyStats(BaseModel):
    count: int
    min_ms: float
    max_ms: float
    mean_ms: float
    p50_ms: float
    p95_ms: float


class SystemStatsResponse(BaseModel):
    prediction_count: int
    feedback_count: int
    evaluation_run_count: int
    model_count: int
    review_status_counts: dict[str, int]
    latency_ms: LatencyStats | None
    message: str
