import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatPercent } from "@/lib/format";

export function ProbabilityChart({ probabilities }: { probabilities: Record<string, number> }) {
  const data = Object.entries(probabilities).map(([label, value]) => ({
    label,
    probability: value,
  }));

  return (
    <div className="h-48 w-full" data-testid="probability-chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 16, right: 16, top: 8, bottom: 8 }}>
          <CartesianGrid stroke="var(--border)" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 1]}
            tickFormatter={(value: number) => formatPercent(value, 0)}
            stroke="var(--muted-foreground)"
            fontSize={12}
          />
          <YAxis
            type="category"
            dataKey="label"
            width={72}
            stroke="var(--muted-foreground)"
            fontSize={12}
          />
          <Tooltip
            formatter={(value) => formatPercent(Number(value ?? 0), 2)}
            contentStyle={{
              background: "var(--card)",
              border: "1px solid var(--border)",
              borderRadius: 8,
            }}
          />
          <Bar dataKey="probability" fill="#426C94" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
