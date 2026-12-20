import type { HTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export function Alert({
  className,
  tone = "info",
  ...props
}: HTMLAttributes<HTMLDivElement> & { tone?: "info" | "warning" | "danger" }) {
  const tones = {
    info: "border-[var(--border)] bg-[var(--muted)] text-[var(--foreground)]",
    warning: "border-[#e0b15a] bg-[#fbf3e4] text-[#6b450c] dark:bg-[#3d2e12] dark:text-[#f3e2bf]",
    danger: "border-[#d98989] bg-[#fbeaea] text-[#9b2c2c] dark:bg-[#3b1212] dark:text-[#f0a8a8]",
  } as const;

  return (
    <div
      role="status"
      className={cn("rounded-md border px-3 py-2 text-sm", tones[tone], className)}
      {...props}
    />
  );
}
