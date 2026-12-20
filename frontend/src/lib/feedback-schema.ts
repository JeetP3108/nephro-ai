import { z } from "zod";

import { FEEDBACK_CATEGORIES } from "@/types/api";

export const feedbackFormSchema = z.object({
  prediction_id: z.string().uuid("Enter a valid prediction UUID."),
  category: z.enum(FEEDBACK_CATEGORIES, {
    error: "Select a feedback category.",
  }),
  comment: z
    .string()
    .trim()
    .min(1, "Comment is required.")
    .max(2000, "Comment must be 2000 characters or fewer."),
});

export type FeedbackFormValues = z.infer<typeof feedbackFormSchema>;
