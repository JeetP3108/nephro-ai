import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { feedbackFormSchema, type FeedbackFormValues } from "@/lib/feedback-schema";
import {
  FEEDBACK_CATEGORIES,
  FEEDBACK_CATEGORY_LABELS,
  PII_WARNING,
  type FeedbackCreate,
} from "@/types/api";

interface FeedbackFormProps {
  defaultPredictionId?: string;
  lockPredictionId?: boolean;
  submitting?: boolean;
  errorMessage?: string | null;
  onSubmit: (values: FeedbackCreate) => Promise<void> | void;
}

export function FeedbackForm({
  defaultPredictionId = "",
  lockPredictionId = false,
  submitting = false,
  errorMessage,
  onSubmit,
}: FeedbackFormProps) {
  const form = useForm<FeedbackFormValues>({
    resolver: zodResolver(feedbackFormSchema),
    defaultValues: {
      prediction_id: defaultPredictionId,
      category: "requires_investigation",
      comment: "",
    },
  });

  return (
    <form
      className="space-y-3"
      onSubmit={form.handleSubmit(async (values) => {
        await onSubmit(values);
        form.reset({
          prediction_id: lockPredictionId ? defaultPredictionId : "",
          category: "requires_investigation",
          comment: "",
        });
      })}
    >
      <Alert tone="warning">{PII_WARNING}</Alert>
      <div className="space-y-1">
        <Label htmlFor="prediction_id">Prediction ID</Label>
        <Input
          id="prediction_id"
          readOnly={lockPredictionId}
          {...form.register("prediction_id")}
        />
        {form.formState.errors.prediction_id ? (
          <p className="text-xs text-[var(--destructive)]">
            {form.formState.errors.prediction_id.message}
          </p>
        ) : null}
      </div>
      <div className="space-y-1">
        <Label htmlFor="category">Category</Label>
        <Select id="category" {...form.register("category")}>
          {FEEDBACK_CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {FEEDBACK_CATEGORY_LABELS[category]}
            </option>
          ))}
        </Select>
        {form.formState.errors.category ? (
          <p className="text-xs text-[var(--destructive)]">{form.formState.errors.category.message}</p>
        ) : null}
      </div>
      <div className="space-y-1">
        <Label htmlFor="comment">Comment</Label>
        <Textarea id="comment" {...form.register("comment")} />
        {form.formState.errors.comment ? (
          <p className="text-xs text-[var(--destructive)]">{form.formState.errors.comment.message}</p>
        ) : null}
      </div>
      {errorMessage ? <Alert tone="danger">{errorMessage}</Alert> : null}
      <Button disabled={submitting} type="submit">
        {submitting ? "Submitting…" : "Submit feedback"}
      </Button>
    </form>
  );
}
