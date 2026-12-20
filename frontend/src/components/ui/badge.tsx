import { cva, type VariantProps } from "class-variance-authority";
import type { HTMLAttributes } from "react";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide",
  {
    variants: {
      variant: {
        default: "border-transparent bg-[var(--primary)] text-[var(--primary-foreground)]",
        secondary: "border-[var(--border)] bg-[var(--muted)] text-[var(--foreground)]",
        accent: "border-transparent bg-[var(--accent)] text-[var(--accent-foreground)]",
        warning: "border-transparent bg-[#f3e2bf] text-[#6b450c] dark:bg-[#5a4318] dark:text-[#f3e2bf]",
        success: "border-transparent bg-[#d7eee3] text-[#1f6b4a] dark:bg-[#1b4332] dark:text-[#b7e4c7]",
        danger: "border-transparent bg-[#f4d6d6] text-[#9b2c2c] dark:bg-[#5c2424] dark:text-[#f0a8a8]",
      },
    },
    defaultVariants: {
      variant: "secondary",
    },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
