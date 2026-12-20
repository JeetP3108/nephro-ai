import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ExplorerPage } from "@/pages/explorer-page";
import { renderWithProviders } from "@/test/render";
import { RESEARCH_DISCLAIMER } from "@/types/api";

vi.mock("@/lib/api", () => ({
  listModels: vi.fn().mockResolvedValue([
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
  ]),
  predictImage: vi.fn(),
  createFeedback: vi.fn(),
}));

describe("Model Explorer", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the threshold slider, research disclaimer, and demo banner", async () => {
    renderWithProviders(<ExplorerPage />);

    expect(await screen.findByLabelText("Research review confidence threshold")).toHaveValue("0.7");
    expect(screen.getByLabelText("Research review confidence threshold")).toHaveAttribute("min", "0.1");
    expect(screen.getByLabelText("Research review confidence threshold")).toHaveAttribute("max", "0.99");
    expect(screen.getAllByText(RESEARCH_DISCLAIMER).length).toBeGreaterThan(0);
    expect(await screen.findByTestId("demo-mode-banner")).toHaveTextContent("Demo Mode is active");
    expect(screen.getByText("Load synthetic research sample")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run prediction" })).toBeDisabled();
    expect(screen.getByLabelText("Request Grad-CAM heatmap")).not.toBeChecked();
  });
});
