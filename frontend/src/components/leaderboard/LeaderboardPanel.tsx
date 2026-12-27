import { Award, Trophy } from "lucide-react";
import { useLeaderboard } from "../../hooks/useMatch";
import { EmptyState } from "../common/EmptyState";
import { SkeletonBlock } from "../common/LoadingSkeleton";

export function LeaderboardPanel({ matchId }: { matchId: string }) {
  const { data, isLoading, isError } = useLeaderboard(matchId);

  if (isLoading) {
    return (
      <div className="broadcast-card rounded-2xl p-6 space-y-2.5">
        <SkeletonBlock className="h-12" />
        <SkeletonBlock className="h-12" />
        <SkeletonBlock className="h-12" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="broadcast-card rounded-2xl p-6 text-center text-xs text-[#DC2626]">
        Failed to load leaderboard. Retrying automatically...
      </div>
    );
  }

  const entries = data?.entries ?? [];

  return (
    <div className="broadcast-card rounded-2xl p-6">
      <h3 className="mb-4 flex items-center gap-2 text-sm font-bold text-[#0A0A0A]">
        <Award className="h-4 w-4 text-[#FF5722]" />
        Live Match Leaderboard
      </h3>

      {entries.length === 0 ? (
        <EmptyState
          icon={<Trophy className="h-5 w-5" />}
          title="Leaderboard is wide open"
          description="Submit an over prediction to claim #1 on the live leaderboard."
        />
      ) : (
        <div className="space-y-2.5 max-h-[380px] overflow-y-auto pr-1">
          {entries.map((entry) => (
            <div
              key={entry.user_id}
              className="flex items-center justify-between rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-3"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span
                  className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full tabular-score text-xs font-bold ${
                    entry.rank === 1
                      ? "bg-[#FF5722] text-white"
                      : entry.rank === 2
                        ? "bg-[#0A0A0A] text-white"
                        : "bg-zinc-200 text-[#0A0A0A]"
                  }`}
                >
                  {entry.rank}
                </span>
                <div className="min-w-0">
                  <span className="block truncate text-sm font-bold text-[#0A0A0A]">
                    {entry.username}
                  </span>
                  <span className="text-[10px] text-[#52525B]">
                    {entry.exact_hits} exact • {entry.adjacent_hits} adj • {entry.total_predictions} picks
                  </span>
                </div>
              </div>
              <span className="tabular-score shrink-0 text-sm font-bold text-[#FF5722]">
                {entry.points} pts
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
