import { useMemo, useState } from "react";
import { Sparkles, CircleDot } from "lucide-react";
import type { BallEvent } from "../../types";
import { getBallPillClass } from "../../utils/format";
import { EmptyState } from "../common/EmptyState";

export function BallFeed({ balls }: { balls: BallEvent[] }) {
  const [filter, setFilter] = useState<"ALL" | "BOUNDARIES" | "WICKETS">("ALL");

  const filtered = useMemo(() => {
    if (filter === "BOUNDARIES") return balls.filter((b) => b.is_four || b.is_six);
    if (filter === "WICKETS") return balls.filter((b) => b.is_wicket);
    return balls;
  }, [balls, filter]);

  if (balls.length === 0) {
    return (
      <EmptyState
        icon={<CircleDot className="h-6 w-6" />}
        title="Waiting for the first ball"
        description="As soon as the simulator bowls a delivery, ball-by-ball updates and AI commentary stream here automatically."
      />
    );
  }

  return (
    <div className="space-y-4">
      {/* Filter Pills */}
      <div className="flex items-center gap-2">
        {(["ALL", "BOUNDARIES", "WICKETS"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`rounded-full px-3.5 py-1 text-[11px] font-bold transition-colors ${
              filter === f
                ? "bg-[#0A0A0A] text-white"
                : "border border-zinc-300 bg-white text-[#52525B] hover:border-[#0A0A0A] hover:text-[#0A0A0A]"
            }`}
          >
            {f}
          </button>
        ))}
        <span className="ml-auto tabular-score text-[11px] font-semibold text-zinc-400">
          {filtered.length} deliveries
        </span>
      </div>

      {filtered.length === 0 ? (
        <div className="broadcast-card rounded-2xl p-6 text-center text-xs text-[#52525B]">
          No {filter.toLowerCase()} yet in the current stream.
        </div>
      ) : (
        <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
          {filtered.map((ball) => (
            <div
              key={ball.seq}
              className="broadcast-card rounded-2xl p-4 flex items-start gap-4 animate-slide-in"
            >
              <div className="flex flex-col items-center gap-1 shrink-0">
                <span className="tabular-score text-xs font-bold text-[#52525B]">
                  {ball.over_label}
                </span>
                <span
                  className={`flex h-8 w-8 items-center justify-center rounded-full border tabular-score text-xs ${getBallPillClass(
                    ball.short_label,
                  )}`}
                >
                  {ball.short_label}
                </span>
              </div>

              <div className="min-w-0 flex-1">
                <div className="mb-1 flex flex-wrap items-center gap-2">
                  <span className="text-xs font-bold text-[#0A0A0A]">
                    {ball.bowler_name} <span className="font-normal text-zinc-400">to</span>{" "}
                    {ball.batter_name}
                  </span>
                  <span className="tabular-score text-[10px] text-zinc-400">
                    Inn {ball.innings_number} • {ball.team_runs_after}/{ball.team_wickets_after} • SEQ #{ball.seq}
                  </span>
                  {ball.commentary && (
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold border ${
                        ball.commentary_source === "gemini"
                          ? "shimmer-orange border-orange-300 text-[#FF5722]"
                          : "border-zinc-200 bg-zinc-100 text-[#52525B]"
                      }`}
                    >
                      <Sparkles className="h-2.5 w-2.5" />
                      {ball.commentary_source === "gemini" ? "Gemini AI" : "Live"}
                    </span>
                  )}
                </div>
                <p className="text-sm leading-relaxed text-[#0A0A0A]">
                  {ball.commentary || ball.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
