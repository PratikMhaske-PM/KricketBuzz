import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { BarChart3, TrendingUp } from "lucide-react";
import type { OverSummary } from "../../types";

interface Props {
  data: { over: number; innings1: number | null; innings2: number | null }[];
  recentOvers: OverSummary[];
  teamACode: string;
  teamBCode: string;
}

export function RunRateChart({ data, recentOvers, teamACode, teamBCode }: Props) {
  const manhattan = recentOvers.map((ov) => ({
    over: String(ov.over_number),
    runs: ov.runs,
    hasWicket: ov.wickets > 0,
  }));

  if ((!data || data.length === 0) && manhattan.length === 0) {
    return (
      <div className="broadcast-card rounded-2xl p-8 text-center text-xs text-[#52525B]">
        Charts will populate automatically after the first over progresses.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Run Worm Comparison */}
      <div className="broadcast-card rounded-2xl p-5">
        <div className="mb-4 flex items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#0A0A0A]">
            <TrendingUp className="h-4 w-4 text-[#FF5722]" />
            Run Worm Comparison
          </h3>
          <span className="text-[11px] font-semibold text-[#52525B]">
            {teamACode} (Orange) vs {teamBCode} (Black)
          </span>
        </div>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="over" stroke="#52525B" fontSize={11} />
              <YAxis stroke="#52525B" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0A0A0A",
                  color: "#FFFFFF",
                  borderColor: "#27272A",
                  borderRadius: "12px",
                  fontSize: "12px",
                }}
                labelFormatter={(l) => `Over ${l}`}
              />
              <Line
                type="monotone"
                dataKey="innings1"
                name={teamACode}
                stroke="#FF5722"
                strokeWidth={3}
                dot={{ r: 4, fill: "#FF5722" }}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="innings2"
                name={teamBCode}
                stroke="#0A0A0A"
                strokeWidth={2.5}
                strokeDasharray="5 5"
                dot={{ r: 3, fill: "#0A0A0A" }}
                connectNulls
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Manhattan Bar Chart */}
      <div className="broadcast-card rounded-2xl p-5">
        <div className="mb-4 flex items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#0A0A0A]">
            <BarChart3 className="h-4 w-4 text-[#0A0A0A]" />
            Manhattan (Runs per Over)
          </h3>
          <span className="text-[11px] font-semibold text-[#52525B]">Red = Wicket Over</span>
        </div>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={manhattan}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="over" stroke="#52525B" fontSize={11} />
              <YAxis stroke="#52525B" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0A0A0A",
                  color: "#FFFFFF",
                  borderColor: "#27272A",
                  borderRadius: "12px",
                  fontSize: "12px",
                }}
                labelFormatter={(l) => `Over ${l}`}
              />
              <Bar dataKey="runs" radius={[6, 6, 0, 0]}>
                {manhattan.map((entry, idx) => (
                  <Cell key={`cell-${idx}`} fill={entry.hasWicket ? "#DC2626" : "#0A0A0A"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
