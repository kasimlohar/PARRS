"use client";

import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ModeCount } from "@/types";

const MODE_COLORS: Record<string, string> = {
  normal: "hsl(var(--primary))",
  "2-mark": "hsl(217, 91%, 60%)",
  "5-mark": "hsl(142, 71%, 45%)",
  "long-answer": "hsl(38, 92%, 50%)",
  mcq: "hsl(280, 68%, 60%)",
  summary: "hsl(350, 78%, 55%)",
};

const FALLBACK_COLORS = [
  "hsl(var(--primary))",
  "hsl(217, 91%, 60%)",
  "hsl(142, 71%, 45%)",
  "hsl(38, 92%, 50%)",
  "hsl(280, 68%, 60%)",
  "hsl(350, 78%, 55%)",
];

interface ModeDistributionChartProps {
  data: ModeCount[];
}

export function ModeDistributionChart({ data }: ModeDistributionChartProps) {
  const chartData = data.map((d) => ({
    name: d.mode,
    value: d.count,
  }));

  return (
    <Card className="rounded-2xl border border-border/60 shadow-sm">
      <CardHeader className="pb-2">
        <CardTitle className="text-base font-semibold">
          Answer Mode Usage
        </CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <div className="flex h-[200px] items-center justify-center">
            <p className="text-sm text-muted-foreground">
              No mode data yet. Try different answer modes!
            </p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={75}
                paddingAngle={3}
                dataKey="value"
                label={({ name, percent }) =>
                  `${name} (${((percent ?? 0) * 100).toFixed(0)}%)`
                }
                labelLine={{ strokeWidth: 1 }}
              >
                {chartData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={
                      MODE_COLORS[entry.name] ||
                      FALLBACK_COLORS[index % FALLBACK_COLORS.length]
                    }
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  borderRadius: "0.75rem",
                  border: "1px solid hsl(var(--border))",
                  backgroundColor: "hsl(var(--popover))",
                  color: "hsl(var(--popover-foreground))",
                  fontSize: "0.8125rem",
                }}
                formatter={(value) => [value, "Queries"]}
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
