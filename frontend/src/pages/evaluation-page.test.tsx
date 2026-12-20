import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { EvaluationPage } from "@/pages/evaluation-page";
import { renderWithProviders } from "@/test/render";

vi.mock("@/lib/api", () => ({
  listEvaluationRuns: vi.fn().mockResolvedValue({
    runs: [],
    has_metrics: false,
    message: "No evaluation runs are stored. Metrics are not fabricated.",
  }),
  getConfusionMatrix: vi.fn().mockResolvedValue({
    evaluation_run_id: null,
    labels: [],
    confusion_matrix: null,
    has_matrix: false,
    message: "No stored confusion matrix is available. Metrics are not fabricated.",
  }),
}));

describe("Evaluation page", () => {
  it("shows an honest empty state without fabricated accuracy or F1 numbers", async () => {
    renderWithProviders(<EvaluationPage />);

    expect(
      await screen.findByText("No verified held-out evaluation runs are recorded yet"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("No evaluation runs are stored. Metrics are not fabricated."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/54\.7%/)).not.toBeInTheDocument();
    expect(screen.queryByText("0.5468")).not.toBeInTheDocument();
    expect(screen.queryByText("Accuracy")).not.toBeInTheDocument();
    expect(screen.queryByText("F1")).not.toBeInTheDocument();
  });
});
