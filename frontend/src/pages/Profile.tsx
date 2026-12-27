import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Trophy, Target, Award, User as UserIcon } from "lucide-react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from "recharts";
import { authService } from "../services/auth";
import { useAuthStore } from "../store/authStore";
import { SkeletonBlock } from "../components/common/LoadingSkeleton";
import { ErrorBanner } from "../components/common/ErrorBanner";

export function Profile() {
  const user = useAuthStore((s) => s.user);
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["profile"],
    queryFn: () => authService.getProfile(),
    enabled: Boolean(user),
  });

  if (!user) {
    return (
      <div className="mx-auto max-w-lg px-4 py-20 text-center space-y-4">
        <h1 className="text-2xl font-extrabold text-[#0A0A0A]">Sign in to view your profile</h1>
        <Link
          to="/login"
          className="inline-flex rounded-xl bg-[#FF5722] px-5 py-2.5 text-sm font-bold text-white"
        >
          Sign In
        </Link>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-8 space-y-5">
        <SkeletonBlock className="h-32 rounded-3xl" />
        <SkeletonBlock className="h-72 rounded-3xl" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10">
        <ErrorBanner message="Failed to load profile data." onRetry={() => refetch()} />
      </div>
    );
  }

  const misses = Math.max(0, data.settled_predictions - data.exact_hits - data.adjacent_hits);
  const chartData = [
    { name: "Exact (+10)", value: data.exact_hits, color: "#FF5722" },
    { name: "Adjacent (+3)", value: data.adjacent_hits, color: "#F59E0B" },
    { name: "Missed (0)", value: misses, color: "#0A0A0A" },
  ].filter((item) => item.value > 0);

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 space-y-6">
      <div className="broadcast-card-dark rounded-3xl p-6 text-white flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#FF5722] text-white">
            <UserIcon className="h-8 w-8" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-extrabold text-white">{data.user.username}</h1>
              <span className="rounded-lg border border-[#F59E0B]/40 bg-[#F59E0B]/20 px-2 py-0.5 text-[10px] font-bold text-[#F59E0B]">
                {data.user.role}
              </span>
            </div>
            <p className="text-xs text-zinc-400">{data.user.email}</p>
          </div>
        </div>
        <div className="text-left sm:text-right">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-zinc-400">
            Total Career Points
          </span>
          <span className="tabular-score text-4xl font-bold text-[#FF5722]">
            {data.user.total_points}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="broadcast-card rounded-2xl p-5 flex items-center gap-3.5">
          <Target className="h-8 w-8 text-[#0A0A0A]" />
          <div>
            <div className="tabular-score text-2xl font-bold text-[#0A0A0A]">
              {data.total_predictions}
            </div>
            <div className="text-xs text-[#52525B]">Total Predictions</div>
          </div>
        </div>
        <div className="broadcast-card rounded-2xl p-5 flex items-center gap-3.5">
          <Trophy className="h-8 w-8 text-[#FF5722]" />
          <div>
            <div className="tabular-score text-2xl font-bold text-[#0A0A0A]">{data.exact_hits}</div>
            <div className="text-xs text-[#52525B]">Exact Hits (+10)</div>
          </div>
        </div>
        <div className="broadcast-card rounded-2xl p-5 flex items-center gap-3.5">
          <Award className="h-8 w-8 text-[#F59E0B]" />
          <div>
            <div className="tabular-score text-2xl font-bold text-[#0A0A0A]">
              {data.accuracy_pct}%
            </div>
            <div className="text-xs text-[#52525B]">Exact Accuracy</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="broadcast-card rounded-3xl p-5 lg:col-span-5">
          <h2 className="mb-3 text-xs font-bold uppercase tracking-wider text-[#52525B]">
            Prediction Breakdown
          </h2>
          {chartData.length === 0 ? (
            <p className="py-14 text-center text-xs text-zinc-400">
              Make your first over prediction in Match Centre to see analytics.
            </p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={chartData}
                    dataKey="value"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={4}
                  >
                    {chartData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0A0A0A",
                      color: "#FFFFFF",
                      borderColor: "#27272A",
                      borderRadius: "12px",
                      fontSize: "12px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="broadcast-card rounded-3xl p-5 space-y-3 lg:col-span-7">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[#52525B]">
            Recent Predictions
          </h2>
          {data.recent_predictions.length === 0 ? (
            <p className="py-8 text-center text-xs text-zinc-400">No predictions submitted yet.</p>
          ) : (
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {data.recent_predictions.map((p) => (
                <div
                  key={p.id}
                  className="flex items-center justify-between rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-xs"
                >
                  <div>
                    <span className="font-bold uppercase text-[#0A0A0A]">{p.match_id}</span>
                    <span className="ml-2 text-[#52525B]">
                      Inn {p.innings_number} • Ov {p.over_number}
                    </span>
                    <span className="ml-2 rounded border border-zinc-200 bg-white px-1.5 py-0.5 font-bold text-[#0A0A0A]">
                      {p.bucket}
                    </span>
                  </div>
                  {p.status === "SETTLED" ? (
                    <span className="tabular-score font-bold text-[#FF5722]">
                      +{p.points_awarded} pts
                    </span>
                  ) : (
                    <span className="text-[10px] font-bold uppercase text-[#F59E0B]">Pending</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
