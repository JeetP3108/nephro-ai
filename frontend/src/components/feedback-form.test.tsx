import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { FeedbackForm } from "@/components/feedback-form";
import { renderWithProviders } from "@/test/render";
import { PII_WARNING } from "@/types/api";

describe("Feedback form", () => {
  it("shows the PII warning and rejects invalid UUID or empty comments", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    renderWithProviders(<FeedbackForm onSubmit={onSubmit} />);

    expect(screen.getByText(PII_WARNING)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Prediction ID"), "not-a-uuid");
    await user.click(screen.getByRole("button", { name: "Submit feedback" }));

    expect(await screen.findByText("Enter a valid prediction UUID.")).toBeInTheDocument();
    expect(screen.getByText("Comment is required.")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("submits a valid categorized note", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    renderWithProviders(
      <FeedbackForm
        defaultPredictionId="11111111-1111-4111-8111-111111111111"
        lockPredictionId
        onSubmit={onSubmit}
      />,
    );

    await user.selectOptions(screen.getByLabelText("Category"), "image_quality_issue");
    await user.type(screen.getByLabelText("Comment"), "Synthetic sample needs a second look.");
    await user.click(screen.getByRole("button", { name: "Submit feedback" }));

    expect(onSubmit).toHaveBeenCalledWith({
      prediction_id: "11111111-1111-4111-8111-111111111111",
      category: "image_quality_issue",
      comment: "Synthetic sample needs a second look.",
    });
  });
});
