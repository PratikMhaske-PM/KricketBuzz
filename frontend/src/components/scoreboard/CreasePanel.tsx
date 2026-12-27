import type { BatterStat, BowlerStat } from "../../types";

export function CreasePanel({
  batters,
  bowler,
}: {
  batters: BatterStat[];
  bowler: BowlerStat | null;
}) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      {/* Batters Table */}
      <div className="broadcast-card rounded-2xl p-5 overflow-x-auto lg:col-span-2">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-zinc-200 text-[#52525B]">
              <th className="pb-2 font-bold">BATTER</th>
              <th className="pb-2 text-right font-bold">R</th>
              <th className="pb-2 text-right font-bold">B</th>
              <th className="pb-2 text-right font-bold">4s</th>
              <th className="pb-2 text-right font-bold">6s</th>
              <th className="pb-2 text-right font-bold">SR</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100 tabular-score">
            {batters.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-4 font-sans text-xs text-zinc-400">
                  Waiting for first delivery...
                </td>
              </tr>
            ) : (
              batters.map((b) => (
                <tr key={b.name}>
                  <td className="py-3 font-sans font-bold text-[#0A0A0A]">
                    <span className="inline-flex items-center gap-1.5">
                      {b.name}
                      {b.is_striker && (
                        <span className="h-2 w-2 rounded-full bg-[#FF5722] animate-pulse" />
                      )}
                    </span>
                  </td>
                  <td className="py-3 text-right font-bold text-[#FF5722]">{b.runs}</td>
                  <td className="py-3 text-right text-[#52525B]">{b.balls}</td>
                  <td className="py-3 text-right font-semibold text-[#0A0A0A]">{b.fours}</td>
                  <td className="py-3 text-right font-semibold text-[#FF5722]">{b.sixes}</td>
                  <td className="py-3 text-right text-[#52525B]">{b.strike_rate.toFixed(1)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Current Bowler Card */}
      <div className="broadcast-card rounded-2xl p-5 flex flex-col justify-center">
        <div className="mb-3 text-xs font-bold tracking-wide text-[#52525B]">CURRENT BOWLER</div>
        {bowler ? (
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="truncate text-base font-bold text-[#0A0A0A]">{bowler.name}</div>
              <div className="mt-0.5 text-xs text-[#52525B]">Maidens: {bowler.maidens}</div>
            </div>
            <div className="text-right tabular-score shrink-0">
              <div className="text-xl font-bold text-[#0A0A0A]">
                {bowler.wickets}-{bowler.runs}
              </div>
              <div className="text-xs text-[#52525B]">
                {bowler.overs} ov • ECON {bowler.economy.toFixed(2)}
              </div>
            </div>
          </div>
        ) : (
          <p className="text-xs text-zinc-400">No active bowler</p>
        )}
      </div>
    </div>
  );
}
