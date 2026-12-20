import { Alert } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <Card>
      <CardContent className="py-8 text-sm text-[var(--muted-foreground)]">{label}</CardContent>
    </Card>
  );
}

export function ErrorState({ message }: { message: string }) {
  return <Alert tone="danger">{message}</Alert>;
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Card>
      <CardContent className="space-y-1 py-8">
        <p className="text-sm font-medium">{title}</p>
        <p className="text-sm text-[var(--muted-foreground)]">{description}</p>
      </CardContent>
    </Card>
  );
}
