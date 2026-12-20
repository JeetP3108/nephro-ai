import { Badge } from "@/components/ui/badge";
import { reviewStatusLabel } from "@/lib/format";
import type { ReviewStatus } from "@/types/api";

export function ReviewStatusBadge({ status }: { status: ReviewStatus | string }) {
  const variant = status === "above_threshold" ? "success" : "warning";
  return <Badge variant={variant}>{reviewStatusLabel(status)}</Badge>;
}
