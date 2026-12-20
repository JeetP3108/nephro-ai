import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { FeedbackForm } from "@/components/feedback-form";
import { ResearchDisclaimer } from "@/components/research-disclaimer";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError } from "@/lib/api-error";
import { createFeedback, listFeedback } from "@/lib/api";
import { formatDateTime, shortId } from "@/lib/format";
import { queryKeys } from "@/lib/query-keys";
import { FEEDBACK_CATEGORY_LABELS } from "@/types/api";

const PAGE_SIZE = 20;

export function FeedbackPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const feedbackQuery = useQuery({
    queryKey: queryKeys.feedback({ page, page_size: PAGE_SIZE }),
    queryFn: () => listFeedback({ page, page_size: PAGE_SIZE }),
  });

  const mutation = useMutation({
    mutationFn: createFeedback,
    onSuccess: () => {
      setErrorMessage(null);
      void queryClient.invalidateQueries({ queryKey: ["feedback"] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.stats });
    },
    onError: (error) => {
      setErrorMessage(error instanceof ApiError ? error.message : "Unable to submit feedback.");
    },
  });

  const total = feedbackQuery.data?.total ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Feedback</h1>
        <p className="text-sm text-[var(--muted-foreground)]">
          Structured researcher notes. Do not enter PII or PHI.
        </p>
      </div>
      <ResearchDisclaimer extra="Feedback is for research review of model behavior, not clinical reporting." />

      <div className="grid gap-4 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Submit feedback</CardTitle>
            <CardDescription>Validated with the same category enum as the FastAPI schema.</CardDescription>
          </CardHeader>
          <CardContent>
            <FeedbackForm
              errorMessage={errorMessage}
              onSubmit={async (values) => {
                await mutation.mutateAsync(values);
              }}
              submitting={mutation.isPending}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recorded feedback</CardTitle>
            <CardDescription>
              {total} item{total === 1 ? "" : "s"} · page {page} of {pageCount}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {feedbackQuery.isLoading ? <LoadingState label="Loading feedback…" /> : null}
            {feedbackQuery.isError ? <ErrorState message={feedbackQuery.error.message} /> : null}
            {feedbackQuery.data && feedbackQuery.data.items.length === 0 ? (
              <EmptyState
                title="No feedback recorded"
                description="Submit a research note after reviewing a stored prediction."
              />
            ) : null}
            {(feedbackQuery.data?.items ?? []).map((item) => (
              <article key={item.id} className="rounded-md border border-[var(--border)] p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium">
                    {FEEDBACK_CATEGORY_LABELS[item.category]}
                    {item.showcase ? " · Showcase" : ""}
                  </p>
                  <p className="font-mono text-xs text-[var(--muted-foreground)]">
                    {shortId(item.prediction_id)}
                  </p>
                </div>
                <p className="mt-2 text-sm">{item.comment}</p>
                <p className="mt-2 text-xs text-[var(--muted-foreground)]">
                  {formatDateTime(item.created_at)}
                </p>
              </article>
            ))}
            <div className="flex justify-end gap-2">
              <Button disabled={page <= 1} onClick={() => setPage((value) => value - 1)} variant="secondary">
                Previous
              </Button>
              <Button
                disabled={page >= pageCount}
                onClick={() => setPage((value) => value + 1)}
                variant="secondary"
              >
                Next
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
