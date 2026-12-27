import type { OverSummary } from "../../types";
import { getBallPillClass } from "../../utils/format";

export function RecentOvers({ overs }: { overs: OverSummary[] }) {
  const ordered = [...overs].reverse().slice(0, 6);

  return (
    <div className="broadcast-card rounded-2xl p-4 sm:p-5">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#52525B]">Recent Overs</h3>
        <span className="text-[11px] font-medium text-zinc-400">Latest first</span>
      </div>

      {ordered.length === 0 ? (
        <p className="text-xs text-zinc-400 py-1">No deliveries bowled yet.</p>
      ) : (
        <div className="flex gap-3 overflow-x-auto pb-1">
          {ordered.map((ov) => (
            <div
              key={`${ov.innings_number}-${ov.over_number}`}
              className={`flex shrink-0 flex-col gap-2 rounded-xl border px-3.5 py-2.5 ${
                !ov.is_completed
                  ? "border-[#FF5722]/40 bg-orange-50/50"
                  : "border-zinc-200 bg-zinc-50"
              }`}
            >
              <div className="flex items-center justify-between gap-4">
                <span className="text-[11px] font-bold text-[#0A0A0A] flex items-center gap-1.5">
                  Ov {ov.over_number}
                  {!ov.is_completed && (
                    <span className="h-1.5 w-1.5 rounded-full bg-[#FF5722] animate-pulse" />
                  )}
                </span>
                <div className="flex items-center gap-1.5 tabular-score text-[11px]">
                  {ov.wickets > 0 && (
                    <span className="rounded bg-red-100 px-1.5 py-0.5 text-[10px] font-bold text-[#DC2626]">
                      {ov.wickets}W
                    </span>
                  )}
                  <span className="font-bold text-[#FF5722]">{ov.runs}r</span>
                </div>
              </div>
              <div className="flex items-center gap-1.5">
                {ov.balls.map((label, idx) => (
                  <span
                    key={`${ov.over_number}-${idx}`}
                    className={`flex h-7 min-w-[28px] items-center justify-center rounded-full border px-1 tabular-score text-[11px] ${getBallPillClass(
                      label,
                    )}`}
                  >
                    {label}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
