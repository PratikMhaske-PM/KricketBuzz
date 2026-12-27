import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Search, Tv } from "lucide-react";
import { useMatches } from "../hooks/useMatch";
import { LiveBadge } from "../components/common/StatusBadge";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { SkeletonBlock } from "../components/common/LoadingSkeleton";
import { EmptyState } from "../components/common/EmptyState";

const FILTERS = ["ALL", "LIVE", "UPCOMING", "COMPLETED"] as const;

export function LiveMatches() {
  const { data: matches = [], isLoading, isError, refetch } = useMatches();
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("ALL");
  const [searchQuery, setSearchQuery] = useState("");

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return matches.filter((m) => {
      const matchTab = filter === "ALL" || m.status === filter;
      const matchQuery =
        !q ||
        m.team_a_name.toLowerCase().includes(q) ||
        m.team_b_name.toLowerCase().includes(q) ||
        m.venue.toLowerCase().includes(q) ||
        m.series.toLowerCase().includes(q);
      return matchTab && matchQuery;
    });
  }, [matches, filter, searchQuery]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-[#0A0A0A]">
            Live & Fixtures
          </h1>
          <p className="mt-1 text-sm text-[#52525B]">
            Real-time telemetry across live series and upcoming tournaments.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search team or venue..."
            className="w-full rounded-xl border border-zinc-300 bg-white py-2 pl-10 pr-4 text-sm text-[#0A0A0A] placeholder-zinc-400 outline-none focus:border-[#FF5722]"
          />
        </div>
      </div>

      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`rounded-full px-4 py-1.5 text-xs font-bold transition-all whitespace-nowrap ${
              filter === f
                ? "bg-[#FF5722] text-white"
                : "border border-zinc-300 bg-white text-[#52525B] hover:border-[#0A0A0A] hover:text-[#0A0A0A]"
            }`}
          >
            {f === "ALL" ? "All Matches" : f.charAt(0) + f.slice(1).toLowerCase()}
          </button>
        ))}
      </div>

      {isError && (
        <ErrorBanner message="Unable to load matches right now." onRetry={() => refetch()} />
      )}

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <SkeletonBlock className="h-48 rounded-2xl" />
          <SkeletonBlock className="h-48 rounded-2xl" />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<Tv className="h-6 w-6" />}
          title="No matches found"
          description="Try another filter tab or clear your search query."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {filtered.map((m) => {
            const inn1 = m.innings.find((i) => i.innings_number === 1);
            const inn2 = m.innings.find((i) => i.innings_number === 2);
            return (
              <Link
                key={m.id}
                to={`/matches/${m.id}`}
                className="broadcast-card flex flex-col justify-between gap-4 rounded-2xl p-5 transition-all duration-300 hover:-translate-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-semibold text-[#52525B]">
                    {m.series} • {m.format}
                  </span>
                  <LiveBadge status={m.status} />
                </div>

                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0A0A0A] text-xs font-bold text-white">
                        {m.team_a_code}
                      </div>
                      <span className="font-bold text-[#0A0A0A]">{m.team_a_name}</span>
                    </div>
                    <span className="tabular-score text-lg font-bold text-[#0A0A0A]">
                      {inn1 && (m.status !== "UPCOMING" || inn1.legal_balls > 0)
                        ? `${inn1.total_runs}/${inn1.wickets} (${inn1.overs})`
                        : "--"}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-zinc-300 bg-zinc-100 text-xs font-bold text-[#0A0A0A]">
                        {m.team_b_code}
                      </div>
                      <span className="font-bold text-[#0A0A0A]">{m.team_b_name}</span>
                    </div>
                    <span className="tabular-score text-base font-semibold text-[#52525B]">
                      {inn2 && (m.current_innings === 2 || inn2.legal_balls > 0)
                        ? `${inn2.total_runs}/${inn2.wickets} (${inn2.overs})`
                        : "—"}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between border-t border-zinc-200 pt-3 text-xs">
                  <span className="truncate pr-2 font-bold text-[#FF5722]">
                    {m.result_text || m.toss_text || m.venue}
                  </span>
                  <span className="tabular-score shrink-0 text-zinc-400">SEQ #{m.last_seq}</span>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
