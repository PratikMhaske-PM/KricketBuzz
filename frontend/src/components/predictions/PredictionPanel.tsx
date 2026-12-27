import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trophy, Lock, CheckCircle2, Sparkles } from "lucide-react";
import { useAuthStore } from "../../store/authStore";
import { useMyPredictions, useSubmitPrediction } from "../../hooks/usePredictions";
import type { MatchDetail, PredictionBucket } from "../../types";
import { extractErrorMessage } from "../../utils/format";

const BUCKETS: { value: PredictionBucket; label: string; hint: string }[] = [
  { value: "0-5", label: "0-5", hint: "Tight over" },
  { value: "6-10", label: "6-10", hint: "Balanced over" },
  { value: "11+", label: "11+", hint: "Big over" },
];

export function PredictionPanel({ match }: { match: MatchDetail }) {
  const user = useAuthStore((s) => s.user);
  const { data: myPreds = [] } = useMyPredictions(match.id);
  const submit = useSubmitPrediction(match.id);

  const currentInn = match.innings.find((i) => i.innings_number === match.current_innings);
  const legalBalls = currentInn?.legal_balls ?? 0;
  const startedOver = Math.floor(legalBalls / 6) + 1;

  const defaultInnings =
    startedOver >= match.overs_per_innings && match.current_innings === 1 ? 2 : match.current_innings;
  const defaultOver =
    defaultInnings > match.current_innings
      ? 1
      : Math.min(startedOver + 1, match.overs_per_innings);

  const [inningsNum, setInningsNum] = useState(defaultInnings);
  const [overNum, setOverNum] = useState(defaultOver);
  const [bucket, setBucket] = useState<PredictionBucket>("6-10");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  useEffect(() => {
    const locked =
      match.status === "COMPLETED" ||
      inningsNum < match.current_innings ||
      (inningsNum === match.current_innings && overNum <= startedOver);
    if (locked && match.status !== "COMPLETED") {
      setInningsNum(defaultInnings);
      setOverNum(defaultOver);
    }
  }, [match.current_innings, match.status, startedOver, defaultInnings, defaultOver, inningsNum, overNum]);

  const isTargetLocked =
    match.status === "COMPLETED" ||
    inningsNum < match.current_innings ||
    (inningsNum === match.current_innings && overNum <= startedOver);

  const existingForTarget = myPreds.find(
    (p) => p.innings_number === inningsNum && p.over_number === overNum,
  );

  const handleSubmit = async () => {
    setFeedback(null);
    try {
      await submit.mutateAsync({
        innings_number: inningsNum,
        over_number: overNum,
        bucket,
      });
      setFeedback({
        type: "ok",
        text: `Prediction locked: ${bucket} runs for Innings ${inningsNum}, Over ${overNum}!`,
      });
    } catch (err) {
      setFeedback({ type: "err", text: extractErrorMessage(err) });
    }
  };

  if (!user) {
    return (
      <div className="broadcast-card rounded-2xl p-6 text-center space-y-3">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-50 text-[#FF5722] border border-orange-200">
          <Trophy className="h-5 w-5" />
        </div>
        <h4 className="text-base font-bold text-[#0A0A0A]">Predict Next Over Runs</h4>
        <p className="text-xs text-[#52525B]">
          Earn <span className="font-bold text-[#FF5722]">10 pts</span> for an exact bucket match or{" "}
          <span className="font-bold text-[#0A0A0A]">3 pts</span> for an adjacent bucket.
        </p>
        <Link
          to="/login"
          className="inline-flex rounded-xl bg-[#FF5722] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#F97316] transition"
        >
          Sign in to Predict
        </Link>
      </div>
    );
  }

  return (
    <div className="broadcast-card rounded-2xl p-6 space-y-5">
      <div>
        <h3 className="flex items-center gap-2 text-lg font-bold text-[#0A0A0A]">
          <Trophy className="h-5 w-5 text-[#FF5722]" />
          Predict Next Over Runs
        </h3>
        <p className="mt-1 text-xs text-[#52525B]">
          Earn <span className="font-bold text-[#FF5722]">10 pts</span> exact or{" "}
          <span className="font-bold text-[#0A0A0A]">3 pts</span> adjacent. Locked when the over begins.
        </p>
      </div>

      {/* Innings & Over Selectors */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="mb-1 block text-[10px] font-bold uppercase text-[#52525B]">
            Innings
          </label>
          <select
            value={inningsNum}
            onChange={(e) => setInningsNum(Number(e.target.value))}
            className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-xs font-semibold text-[#0A0A0A] outline-none focus:border-[#FF5722]"
          >
            <option value={1} disabled={match.current_innings > 1}>
              Innings 1 {match.current_innings > 1 ? "(Done)" : ""}
            </option>
            <option value={2}>Innings 2</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-[10px] font-bold uppercase text-[#52525B]">
            Over
          </label>
          <select
            value={overNum}
            onChange={(e) => setOverNum(Number(e.target.value))}
            className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-xs font-semibold text-[#0A0A0A] outline-none focus:border-[#FF5722]"
          >
            {Array.from({ length: match.overs_per_innings }, (_, i) => i + 1).map((ov) => {
              const locked =
                match.status === "COMPLETED" ||
                inningsNum < match.current_innings ||
                (inningsNum === match.current_innings && ov <= startedOver);
              return (
                <option key={ov} value={ov} disabled={locked}>
                  Over {ov} {locked ? "(Locked)" : ""}
                </option>
              );
            })}
          </select>
        </div>
      </div>

      {/* Bucket Selector */}
      <div className="grid grid-cols-3 gap-2.5">
        {BUCKETS.map((b) => {
          const active = bucket === b.value;
          return (
            <button
              key={b.value}
              type="button"
              onClick={() => setBucket(b.value)}
              className={`rounded-2xl border p-3.5 text-center transition-all ${
                active
                  ? "border-[#FF5722] bg-[#FF5722] text-white shadow-[0_6px_18px_-6px_rgba(255,87,34,0.55)]"
                  : "border-zinc-200 bg-zinc-50 text-[#0A0A0A] hover:border-[#0A0A0A]"
              }`}
            >
              <div className="tabular-score text-lg font-extrabold">{b.label}</div>
              <div className={`text-[10px] font-semibold ${active ? "text-orange-100" : "text-[#52525B]"}`}>
                {b.hint}
              </div>
            </button>
          );
        })}
      </div>

      {feedback && (
        <div
          className={`rounded-xl border px-3.5 py-2 text-xs font-semibold ${
            feedback.type === "ok"
              ? "border-orange-200 bg-orange-50 text-[#FF5722]"
              : "border-red-200 bg-red-50 text-[#DC2626]"
          }`}
        >
          {feedback.text}
        </div>
      )}

      <button
        type="button"
        onClick={handleSubmit}
        disabled={isTargetLocked || Boolean(existingForTarget) || submit.isPending}
        className="w-full flex items-center justify-center gap-2 rounded-xl bg-[#0A0A0A] py-3 text-sm font-bold text-white hover:bg-zinc-800 disabled:opacity-45 disabled:cursor-not-allowed transition-colors"
      >
        {existingForTarget ? (
          <>
            <CheckCircle2 className="h-4 w-4 text-[#FF5722]" />
            Prediction Locked: {existingForTarget.bucket} Runs
          </>
        ) : isTargetLocked ? (
          <>
            <Lock className="h-4 w-4" />
            Over Locked
          </>
        ) : submit.isPending ? (
          "Locking prediction..."
        ) : (
          <>
            <Sparkles className="h-4 w-4 text-[#FF5722]" />
            Lock Prediction ({bucket} Runs)
          </>
        )}
      </button>

      {/* Personal History */}
      <div className="border-t border-zinc-200 pt-4 space-y-2 max-h-52 overflow-y-auto">
        <div className="text-[11px] font-bold uppercase tracking-wider text-[#52525B]">
          Your Predictions ({myPreds.length})
        </div>
        {myPreds.length === 0 ? (
          <p className="text-xs text-zinc-400">No predictions yet for this match cycle.</p>
        ) : (
          [...myPreds].reverse().map((p) => (
            <div
              key={p.id}
              className="flex items-center justify-between rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-xs"
            >
              <div>
                <span className="font-bold text-[#0A0A0A]">
                  Inn {p.innings_number} • Ov {p.over_number}
                </span>
                <span className="ml-2 rounded bg-white border border-zinc-200 px-1.5 py-0.5 tabular-score text-[11px] font-bold text-[#0A0A0A]">
                  {p.bucket}
                </span>
              </div>
              {p.status === "SETTLED" ? (
                <div className="tabular-score">
                  <span className="mr-2 text-[11px] text-[#52525B]">
                    Act: {p.actual_runs} ({p.actual_bucket})
                  </span>
                  <span
                    className={`font-bold ${
                      p.points_awarded === 10
                        ? "text-[#FF5722]"
                        : p.points_awarded === 3
                          ? "text-[#F59E0B]"
                          : "text-zinc-400"
                    }`}
                  >
                    +{p.points_awarded}
                  </span>
                </div>
              ) : (
                <span className="text-[10px] font-bold uppercase text-[#F59E0B]">Pending</span>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
