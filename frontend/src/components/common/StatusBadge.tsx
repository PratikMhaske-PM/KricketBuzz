import { WifiOff, RefreshCw, Radio } from "lucide-react";
import type { ConnectionState } from "../../types";

export function LiveBadge({ status }: { status: string }) {
  if (status === "LIVE") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-2.5 py-0.5 text-[10px] font-bold tracking-wider text-[#DC2626]">
        <span className="h-1.5 w-1.5 rounded-full bg-[#DC2626] animate-pulse" />
        LIVE
      </span>
    );
  }
  if (status === "COMPLETED") {
    return (
      <span className="inline-flex items-center rounded-full border border-zinc-300 bg-zinc-100 px-2.5 py-0.5 text-[10px] font-bold tracking-wider text-zinc-700">
        COMPLETED
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-orange-200 bg-orange-50 px-2.5 py-0.5 text-[10px] font-bold tracking-wider text-[#FF5722]">
      {status.replace("_", " ")}
    </span>
  );
}

export function LiveBadgeDark({ status }: { status: string }) {
  if (status === "LIVE") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#DC2626]/40 bg-[#DC2626]/20 px-2.5 py-0.5 text-[11px] font-bold text-red-400">
        <span className="h-1.5 w-1.5 rounded-full bg-[#DC2626] animate-pulse" />
        LIVE
      </span>
    );
  }
  if (status === "COMPLETED") {
    return (
      <span className="inline-flex items-center rounded-full border border-zinc-700 bg-zinc-800 px-2.5 py-0.5 text-[11px] font-bold text-zinc-300">
        FINAL
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-[#FF5722]/40 bg-[#FF5722]/20 px-2.5 py-0.5 text-[11px] font-bold text-[#FF5722]">
      {status.replace("_", " ")}
    </span>
  );
}

export function ConnectionStatusBadge({
  state,
  lastSeq,
}: {
  state: ConnectionState;
  lastSeq: number;
}) {
  if (state === "live") {
    return (
      <div className="inline-flex items-center gap-2 rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-xs font-semibold text-[#0A0A0A]">
        <Radio className="h-3.5 w-3.5 text-[#FF5722] animate-pulse" />
        <span>Live</span>
        <span className="tabular-score border-l border-zinc-300 pl-2 text-[#52525B]">
          SEQ #{lastSeq}
        </span>
      </div>
    );
  }
  if (state === "reconnecting" || state === "connecting") {
    return (
      <div className="inline-flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-[#0A0A0A]">
        <RefreshCw className="h-3.5 w-3.5 text-[#F59E0B] animate-spin" />
        <span>{state === "connecting" ? "Connecting..." : "Reconnecting..."}</span>
      </div>
    );
  }
  return (
    <div className="inline-flex items-center gap-2 rounded-lg border border-red-300 bg-red-50 px-3 py-1.5 text-xs font-semibold text-[#DC2626]">
      <WifiOff className="h-3.5 w-3.5" />
      <span>Offline</span>
    </div>
  );
}
