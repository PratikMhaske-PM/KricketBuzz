export function getBallPillClass(label: string): string {
  const upper = label.toUpperCase();
  if (upper === "6") {
    return "bg-[#FF5722] text-white border-[#FF5722] font-bold shadow-[0_2px_10px_rgba(255,87,34,0.45)]";
  }
  if (upper === "4") {
    return "bg-[#0A0A0A] text-white border-[#0A0A0A] font-bold shadow-sm";
  }
  if (upper === "W") {
    return "bg-[#DC2626] text-white border-[#DC2626] font-bold shadow-[0_2px_10px_rgba(220,38,38,0.45)]";
  }
  if (upper.includes("WD") || upper.includes("NB") || upper.includes("LB") || upper.endsWith("B")) {
    return "bg-[#F59E0B] text-[#0A0A0A] border-[#F59E0B] font-bold";
  }
  return "bg-zinc-100 text-zinc-800 border-zinc-300 font-semibold";
}

export function formatTimeAgo(iso: string): string {
  const diffSec = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (diffSec < 10) return "just now";
  if (diffSec < 60) return `${diffSec}s ago`;
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ago`;
}

export function formatClockTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

export function extractErrorMessage(err: unknown, fallback = "Something went wrong."): string {
  if (typeof err === "object" && err !== null && "response" in err) {
    const resp = (err as { response?: { data?: { detail?: unknown } } }).response;
    const detail = resp?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0 && typeof detail[0]?.msg === "string") {
      return detail[0].msg;
    }
  }
  if (err instanceof Error) return err.message;
  return fallback;
}
