import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "@/lib/api-error";
import { getHealth, getReady, listModels, predictImage } from "@/lib/api";
import type { HealthResponse, ModelVersionResponse, PredictionResponse } from "@/types/api";

function jsonResponse(body: unknown, status = 200, requestId = "req-test"): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      "X-Request-ID": requestId,
    },
  });
}

describe("API service", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns typed health payloads", async () => {
    const payload: HealthResponse = { status: "ok", service: "NephroAI" };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(payload)));

    await expect(getHealth()).resolves.toEqual(payload);
  });

  it("parses FastAPI string and object error details", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Model not found." }, 404)),
    );
    await expect(listModels()).rejects.toMatchObject({
      name: "ApiError",
      status: 404,
      message: "Model not found.",
    });

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({ detail: { message: "Only JPEG, PNG, and WebP images are accepted.", code: "unsupported_format" } }, 400),
      ),
    );

    const file = new File(["abc"], "scan.gif", { type: "image/gif" });
    await expect(predictImage({ file, threshold: 0.7 })).rejects.toEqual(
      expect.objectContaining({
        name: "ApiError",
        status: 400,
        code: "unsupported_format",
      }),
    );
  });

  it("treats /ready 503 payloads as readiness data", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            status: "not_ready",
            database: false,
            model_adapter: true,
            adapter_mode: "demo",
            research_only: true,
          },
          503,
        ),
      ),
    );

    await expect(getReady()).resolves.toMatchObject({
      status: "not_ready",
      database: false,
      adapter_mode: "demo",
    });
  });

  it("surfaces network failures as ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(getHealth()).rejects.toBeInstanceOf(ApiError);
  });

  it("keeps prediction response fields aligned with the backend schema", async () => {
    const payload: PredictionResponse = {
      id: "11111111-1111-4111-8111-111111111111",
      model_id: "00000000-0000-4000-8000-000000000001",
      image_sha256: "abc",
      image_format: "PNG",
      image_width: 224,
      image_height: 224,
      image_size_bytes: 1200,
      predicted_label: "Normal",
      probabilities: { Normal: 0.61, Tumor: 0.39 },
      confidence: 0.61,
      threshold: 0.7,
      review_status: "requires_research_review",
      mode: "demo",
      research_only: true,
      disclaimer: "Demo output derived from the image SHA-256 digest.",
      latency_ms: 12.5,
      request_id: "req-1",
      created_at: "2026-12-20T00:00:00Z",
      include_gradcam: false,
      gradcam: null,
      gradcam_notice: null,
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(payload, 201)));
    const file = new File(["png"], "sample.png", { type: "image/png" });
    await expect(predictImage({ file, threshold: 0.7 })).resolves.toEqual(payload);
  });

  it("types model registry rows from GET /api/v1/models", async () => {
    const payload: ModelVersionResponse[] = [
      {
        id: "00000000-0000-4000-8000-000000000001",
        name: "DemoModelAdapter",
        version: "0.1.0",
        adapter_type: "demo",
        mode: "demo",
        research_only: true,
        description: "Labeled demo adapter.",
        input_width: 224,
        input_height: 224,
        input_channels: 3,
        classes: ["Normal", "Tumor"],
        is_active: true,
        created_at: "2026-12-20T00:00:00Z",
        updated_at: "2026-12-20T00:00:00Z",
      },
    ];
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(payload)));
    await expect(listModels()).resolves.toEqual(payload);
  });

  it("never attaches a bundled API key to browser requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse([]));
    vi.stubGlobal("fetch", fetchMock);

    await listModels();

    const headers = new Headers(fetchMock.mock.calls[0]?.[1]?.headers);
    expect(headers.has("X-API-Key")).toBe(false);
  });
});
