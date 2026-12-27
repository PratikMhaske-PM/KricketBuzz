import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Shield,
  Play,
  FastForward,
  RotateCcw,
  Pause,
  Database,
  Radio,
  Users,
  Activity,
  CheckCircle2,
} from "lucide-react";
import { api } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useMatches } from "../hooks/useMatch";
import { extractErrorMessage } from "../utils/format";

interface AdminStatus {
  database: string;
  redis: string;
  ws_connections: number;
  counts: {
    users: number;
    matches: number;
    balls: number;
    predictions: number;
    chat_messages: number;
  };
}

export function AdminDashboard() {
  const user = useAuthStore((s) => s.user);
  const queryClient = useQueryClient();
  const { data: matches = [] } = useMatches();
  const [matchId, setMatchId] = useState("demo");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const { data: status } = useQuery({
    queryKey: ["admin-status"],
    queryFn: async () => {
      const { data } = await api.get<AdminStatus>("/api/admin/status");
      return data;
    },
    enabled: user?.role === "ADMIN",
    refetchInterval: 8000,
  });

  const simMutation = useMutation({
    mutationFn: async (payload: {
      action: "ball" | "burst" | "reset" | "toggle_auto";
      count?: number;
      outcome?: string;
      auto_simulated?: boolean;
    }) => {
      const { data } = await api.post(`/api/matches/${matchId}/simulate`, payload);
      return data as { message: string };
    },
    onSuccess: (res) => {
      setErrMsg(null);
      setFeedback(res.message);
      queryClient.invalidateQueries({ queryKey: ["matches"] });
      queryClient.invalidateQueries({ queryKey: ["match", matchId] });
      queryClient.invalidateQueries({ queryKey: ["admin-status"] });
    },
    onError: (err) => {
      setFeedback(null);
      setErrMsg(extractErrorMessage(err));
    },
  });

  if (!user || user.role !== "ADMIN") {
    return (
      <div className="mx-auto max-w-lg px-4 py-20 text-center space-y-3">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 border border-red-200 text-[#DC2626]">
          <Shield className="h-7 w-7" />
        </div>
        <h1 className="text-2xl font-extrabold text-[#0A0A0A]">Administrator Access Required</h1>
        <p className="text-sm text-[#52525B]">
          This control console is protected by strict server-side role verification (HTTP 403 for non-admin users).
        </p>
      </div>
    );
  }

  const selectedMatch = matches.find((m) => m.id === matchId);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold tracking-tight text-[#0A0A0A]">
            <Shield className="h-7 w-7 text-[#FF5722]" />
            Broadcast Admin Console
          </h1>
          <p className="mt-1 text-sm text-[#52525B]">
            Control real-time simulation, trigger manual deliveries, and monitor infrastructure health.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-200 bg-orange-50 px-3 py-1 text-xs font-bold text-[#FF5722]">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Protected RBAC
          </span>
          <select
            value={matchId}
            onChange={(e) => setMatchId(e.target.value)}
            className="rounded-xl border border-zinc-300 bg-white px-4 py-2 text-xs font-bold text-[#0A0A0A] outline-none focus:border-[#FF5722]"
          >
            {matches.map((m) => (
              <option key={m.id} value={m.id}>
                {m.title} ({m.id})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* System Metrics */}
      {status && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="broadcast-card rounded-2xl p-4 flex items-center gap-3">
            <Database className="h-6 w-6 text-[#FF5722]" />
            <div>
              <div className="text-xs text-[#52525B]">PostgreSQL</div>
              <div className="text-sm font-extrabold uppercase text-[#0A0A0A]">
                {status.database}
              </div>
            </div>
          </div>
          <div className="broadcast-card rounded-2xl p-4 flex items-center gap-3">
            <Radio className="h-6 w-6 text-[#0A0A0A]" />
            <div>
              <div className="text-xs text-[#52525B]">Redis / PubSub</div>
              <div className="text-sm font-extrabold uppercase text-[#0A0A0A]">{status.redis}</div>
            </div>
          </div>
          <div className="broadcast-card rounded-2xl p-4 flex items-center gap-3">
            <Activity className="h-6 w-6 text-[#F59E0B]" />
            <div>
              <div className="text-xs text-[#52525B]">Total Balls</div>
              <div className="tabular-score text-sm font-extrabold text-[#0A0A0A]">
                {status.counts.balls}
              </div>
            </div>
          </div>
          <div className="broadcast-card rounded-2xl p-4 flex items-center gap-3">
            <Users className="h-6 w-6 text-[#FF5722]" />
            <div>
              <div className="text-xs text-[#52525B]">Users / WS Live</div>
              <div className="tabular-score text-sm font-extrabold text-[#0A0A0A]">
                {status.counts.users} / {status.ws_connections}
              </div>
            </div>
          </div>
        </div>
      )}

      {feedback && (
        <div className="rounded-xl border border-orange-200 bg-orange-50 px-4 py-2.5 text-xs font-bold text-[#FF5722]">
          {feedback}
        </div>
      )}
      {errMsg && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-bold text-[#DC2626]">
          {errMsg}
        </div>
      )}

      {/* Simulation Controls */}
      <div className="broadcast-card rounded-2xl p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#0A0A0A]">
              Simulation Engine: {selectedMatch?.title || matchId}
            </h2>
            <p className="text-xs text-[#52525B]">
              Status: <span className="font-bold text-[#FF5722]">{selectedMatch?.status}</span> •
              SEQ #{selectedMatch?.last_seq ?? 0} • Auto-sim:{" "}
              <span className="font-bold text-[#0A0A0A]">
                {selectedMatch?.is_auto_simulated ? "ON" : "PAUSED"}
              </span>
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => simMutation.mutate({ action: "ball" })}
              disabled={simMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#FF5722] px-4 py-2.5 text-xs font-bold text-white hover:bg-[#F97316] transition"
            >
              <Play className="h-3.5 w-3.5" /> Bowl 1 Ball
            </button>
            <button
              onClick={() => simMutation.mutate({ action: "burst", count: 6 })}
              disabled={simMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#0A0A0A] px-4 py-2.5 text-xs font-bold text-white hover:bg-zinc-800 transition"
            >
              <FastForward className="h-3.5 w-3.5" /> Simulate 6 Balls
            </button>
            <button
              onClick={() =>
                simMutation.mutate({
                  action: "toggle_auto",
                  auto_simulated: !selectedMatch?.is_auto_simulated,
                })
              }
              disabled={simMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-300 bg-white px-4 py-2.5 text-xs font-bold text-[#0A0A0A] hover:border-[#0A0A0A] transition"
            >
              <Pause className="h-3.5 w-3.5" />
              {selectedMatch?.is_auto_simulated ? "Pause Auto" : "Resume Auto"}
            </button>
            <button
              onClick={() => simMutation.mutate({ action: "reset" })}
              disabled={simMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#DC2626] px-4 py-2.5 text-xs font-bold text-white hover:bg-red-700 transition"
            >
              <RotateCcw className="h-3.5 w-3.5" /> New Cycle
            </button>
          </div>
        </div>

        <div className="border-t border-zinc-200 pt-4">
          <h3 className="mb-3 text-[11px] font-bold uppercase tracking-wider text-[#52525B]">
            Trigger Specific Delivery Outcome
          </h3>
          <div className="flex flex-wrap gap-2">
            {["0", "1", "2", "3", "4", "6", "W", "WD", "NB", "B", "LB"].map((outcome) => (
              <button
                key={outcome}
                onClick={() => simMutation.mutate({ action: "ball", outcome })}
                disabled={simMutation.isPending}
                className={`rounded-xl px-3.5 py-2.5 tabular-score text-xs font-bold transition ${
                  outcome === "6"
                    ? "bg-[#FF5722] text-white hover:bg-[#F97316]"
                    : outcome === "W"
                      ? "bg-[#DC2626] text-white hover:bg-red-700"
                      : outcome === "WD" || outcome === "NB"
                        ? "bg-[#F59E0B] text-[#0A0A0A] hover:bg-amber-400"
                        : "bg-[#0A0A0A] text-white hover:bg-zinc-800"
                }`}
              >
                {outcome === "W" ? "WICKET" : outcome === "WD" ? "WIDE" : outcome}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
