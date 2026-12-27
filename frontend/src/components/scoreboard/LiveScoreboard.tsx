import { Flame, Trophy } from "lucide-react";
import type { MatchDetail } from "../../types";
import { getBallPillClass } from "../../utils/format";
import { LiveBadgeDark } from "../common/StatusBadge";

interface Props {
  match: MatchDetail;
  lastFlash: "four" | "six" | "wicket" | null;
}

export function LiveScoreboard({ match, lastFlash }: Props) {
  const inn1 = match.innings.find((i) => i.innings_number === 1);
  const inn2 = match.innings.find((i) => i.innings_number === 2);
  const activeInn = match.current_innings === 2 ? inn2 || inn1 : inn1;

  const totalBallsAllowed = match.overs_per_innings * 6;
  const progressPct = activeInn
    ? Math.min(100, Math.round((activeInn.legal_balls / totalBallsAllowed) * 100))
    : 0;
  const projected =
    activeInn && activeInn.legal_balls > 0
      ? Math.round(activeInn.run_rate * match.overs_per_innings)
      : 0;

  const activePartnership =
    match.partnerships.find((p) => p.is_current) ||
    match.partnerships[match.partnerships.length - 1];

  const currentOverSummary =
    match.recent_overs.length > 0 ? match.recent_overs[match.recent_overs.length - 1] : null;

  const runsNeeded =
    match.current_innings === 2 && match.target_runs && activeInn
      ? Math.max(0, match.target_runs - activeInn.total_runs)
      : null;
  const ballsLeft =
    match.current_innings === 2 && activeInn
      ? Math.max(0, totalBallsAllowed - activeInn.legal_balls)
      : null;

  const statusLine = match.result_text
    ? match.result_text
    : runsNeeded !== null && ballsLeft !== null
      ? `${activeInn?.batting_team_code} need ${runsNeeded} runs in ${ballsLeft} balls${
          match.required_run_rate !== null ? ` • RRR ${match.required_run_rate.toFixed(2)}` : ""
        }`
      : match.toss_text || `Innings ${match.current_innings} in progress`;

  const flashBannerText =
    lastFlash === "six"
      ? "SIX! Launched straight into the stands!"
      : lastFlash === "four"
        ? "FOUR! Crisp timing straight to the boundary!"
        : lastFlash === "wicket"
          ? "WICKET! Massive breakthrough!"
          : null;

  return (
    <div className="space-y-4">
      {/* Event Flash Banner */}
      {lastFlash && flashBannerText && (
        <div
          className={`flex items-center justify-center gap-3 rounded-2xl px-5 py-3 text-sm font-extrabold tracking-wide text-white animate-slide-in ${
            lastFlash === "six"
              ? "bg-[#FF5722] shadow-lg shadow-orange-500/30"
              : lastFlash === "four"
                ? "bg-[#0A0A0A] shadow-lg"
                : "bg-[#DC2626] shadow-lg shadow-red-600/30"
          }`}
        >
          <Flame className="h-5 w-5" />
          {flashBannerText}
        </div>
      )}

      {/* High-Contrast Jet Black Scoreboard Header */}
      <section
        className={`broadcast-card-dark rounded-3xl p-6 text-white transition-all ${
          lastFlash === "wicket"
            ? "animate-shake ring-2 ring-[#DC2626]"
            : lastFlash === "six"
              ? "ring-2 ring-[#FF5722]"
              : lastFlash === "four"
                ? "ring-2 ring-zinc-400"
                : ""
        }`}
      >
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div>
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <LiveBadgeDark status={match.status} />
              <span className="text-xs text-zinc-400">{match.venue}</span>
              <span className="rounded-md bg-zinc-800 px-2 py-0.5 text-[10px] font-bold text-zinc-300">
                {match.format} • {match.overs_per_innings} ov
              </span>
            </div>

            {activeInn ? (
              <div className="flex flex-wrap items-baseline gap-3 sm:gap-4">
                <span className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
                  {activeInn.batting_team_code}
                </span>
                <span
                  key={`${activeInn.innings_number}-${activeInn.total_runs}-${activeInn.wickets}`}
                  className="tabular-score text-4xl sm:text-5xl font-bold text-[#FF5722] animate-score-tick"
                >
                  {activeInn.total_runs}/{activeInn.wickets}
                </span>
                <span className="tabular-score text-lg text-zinc-400">({activeInn.overs} ov)</span>
              </div>
            ) : (
              <div className="text-2xl font-extrabold text-white">{match.title}</div>
            )}

            <div className="mt-2 flex flex-wrap items-center gap-3 text-xs sm:text-sm">
              {match.result_text ? (
                <span className="inline-flex items-center gap-1.5 font-bold text-[#FF5722]">
                  <Trophy className="h-4 w-4" />
                  {statusLine}
                </span>
              ) : (
                <span className="text-zinc-300">{statusLine}</span>
              )}
              {inn1 && match.current_innings === 2 && (
                <span className="tabular-score text-xs text-zinc-500">
                  ({inn1.batting_team_code} 1st inn: {inn1.total_runs}/{inn1.wickets})
                </span>
              )}
            </div>
          </div>

          {/* 4 KPI Tiles */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-center">
              <div className="text-[10px] font-semibold tracking-wider text-zinc-400">CRR</div>
              <div className="tabular-score mt-0.5 text-lg font-bold text-white">
                {activeInn ? activeInn.run_rate.toFixed(2) : "0.00"}
              </div>
            </div>
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-center">
              <div className="text-[10px] font-semibold tracking-wider text-zinc-400">TARGET</div>
              <div className="tabular-score mt-0.5 text-lg font-bold text-[#F59E0B]">
                {match.target_runs ?? "--"}
              </div>
            </div>
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-center">
              <div className="text-[10px] font-semibold tracking-wider text-zinc-400">PROJECTED</div>
              <div className="tabular-score mt-0.5 text-lg font-bold text-zinc-200">
                {projected || "--"}
              </div>
            </div>
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-center">
              <div className="text-[10px] font-semibold tracking-wider text-zinc-400">P&apos;SHIP</div>
              <div className="tabular-score mt-0.5 text-lg font-bold text-[#FF5722]">
                {activePartnership ? `${activePartnership.runs}(${activePartnership.balls})` : "0(0)"}
              </div>
            </div>
          </div>
        </div>

        {/* Smooth Innings Progress Bar */}
        <div className="mt-5 h-1.5 w-full overflow-hidden rounded-full bg-zinc-800">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#FF5722] to-[#F97316] transition-[width] duration-500 ease-out"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        {/* This Over Strip */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-zinc-800 pt-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              {currentOverSummary ? `Over ${currentOverSummary.over_number}` : "This Over"}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              {currentOverSummary && currentOverSummary.balls.length > 0 ? (
                currentOverSummary.balls.map((label, idx) => (
                  <span
                    key={`${currentOverSummary.over_number}-${idx}`}
                    className={`flex h-8 min-w-[32px] items-center justify-center rounded-full border px-1.5 tabular-score text-xs ${getBallPillClass(
                      label,
                    )}`}
                  >
                    {label}
                  </span>
                ))
              ) : (
                <span className="text-xs text-zinc-500">Waiting for first ball...</span>
              )}
            </div>
          </div>
          {activeInn && (
            <div className="flex items-center gap-3 tabular-score text-[11px] text-zinc-400">
              <span>
                4s: <strong className="text-white">{activeInn.fours}</strong>
              </span>
              <span>
                6s: <strong className="text-[#FF5722]">{activeInn.sixes}</strong>
              </span>
              <span>
                Ext: <strong className="text-[#F59E0B]">{activeInn.extras_total}</strong>
              </span>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
