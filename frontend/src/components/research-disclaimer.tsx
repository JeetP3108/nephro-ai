import { Alert } from "@/components/ui/alert";
import { RESEARCH_DISCLAIMER } from "@/types/api";

export function ResearchDisclaimer({ extra }: { extra?: string }) {
  return (
    <Alert tone="warning">
      <p className="font-medium">{RESEARCH_DISCLAIMER}</p>
      {extra ? <p className="mt-1">{extra}</p> : null}
    </Alert>
  );
}
