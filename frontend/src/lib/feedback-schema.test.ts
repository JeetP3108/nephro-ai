import { describe, expect, it } from "vitest";

import { feedbackFormSchema } from "@/lib/feedback-schema";

describe("feedbackFormSchema", () => {
  it("accepts backend category enums and rejects unknown categories", () => {
    const valid = feedbackFormSchema.safeParse({
      prediction_id: "11111111-1111-4111-8111-111111111111",
      category: "potential_limitation",
      comment: "Documented limitation observed during review.",
    });
    expect(valid.success).toBe(true);

    const invalid = feedbackFormSchema.safeParse({
      prediction_id: "11111111-1111-4111-8111-111111111111",
      category: "clinical_diagnosis",
      comment: "Should fail.",
    });
    expect(invalid.success).toBe(false);
  });
});
