import { useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { KrikbuzzWebSocketClient } from "../services/websocket";
import { useMatchStore } from "../store/matchStore";
import type { BallEvent, ChatMessage, MatchDetail, MatchSummary } from "../types";

function computeOvers(legalBalls: number): string {
  return `${Math.floor(legalBalls / 6)}.${legalBalls % 6}`;
}

function computeRunRate(runs: number, legalBalls: number): number {
  if (legalBalls <= 0) return 0;
  return Number(((runs * 6) / legalBalls).toFixed(2));
}

function applyBallToMatchSummary<T extends MatchSummary>(prev: T | undefined, ball: BallEvent): T | undefined {
  if (!prev || ball.seq <= prev.last_seq) return prev;

  const updatedInnings = prev.innings.map((inn) => {
    if (inn.innings_number !== ball.innings_number) return inn;
    const nextLegal = ball.is_legal ? inn.legal_balls + 1 : inn.legal_balls;
    const nextRuns = ball.team_runs_after;
    const nextWickets = ball.team_wickets_after;
    return {
      ...inn,
      total_runs: nextRuns,
      wickets: nextWickets,
      legal_balls: nextLegal,
      overs: ball.overs_after || computeOvers(nextLegal),
      run_rate: computeRunRate(nextRuns, nextLegal),
      fours: inn.fours + (ball.is_four ? 1 : 0),
      sixes: inn.sixes + (ball.is_six ? 1 : 0),
      extras_total: inn.extras_total + ball.runs_extras,
    };
  });

  const activeInn = updatedInnings.find((i) => i.innings_number === prev.current_innings);
  const nextActiveOver = activeInn
    ? Math.min(Math.floor(activeInn.legal_balls / 6) + 1, prev.overs_per_innings)
    : prev.active_over;

  return {
    ...prev,
    last_seq: ball.seq,
    current_innings: Math.max(prev.current_innings, ball.innings_number),
    active_over: nextActiveOver,
    innings: updatedInnings,
  };
}

export function useMatchWebSocket(matchId: string) {
  const queryClient = useQueryClient();
  const clientRef = useRef<KrikbuzzWebSocketClient | null>(null);
  const flashTimerRef = useRef<number | null>(null);
  const syncTimerRef = useRef<number | null>(null);

  const resetForMatch = useMatchStore((s) => s.resetForMatch);
  const setConnectionState = useMatchStore((s) => s.setConnectionState);
  const upsertBall = useMatchStore((s) => s.upsertBall);
  const attachCommentary = useMatchStore((s) => s.attachCommentary);
  const appendChat = useMatchStore((s) => s.appendChat);
  const setReplayedCount = useMatchStore((s) => s.setReplayedCount);
  const clearFlash = useMatchStore((s) => s.clearFlash);

  useEffect(() => {
    resetForMatch(matchId);

    const scheduleDetailSync = (delayMs = 600) => {
      if (syncTimerRef.current !== null) return;
      syncTimerRef.current = window.setTimeout(() => {
        syncTimerRef.current = null;
        queryClient.invalidateQueries({ queryKey: ["match", matchId] });
      }, delayMs);
    };

    const wsClient = new KrikbuzzWebSocketClient(
      matchId,
      () => useMatchStore.getState().lastSeq,
      (event) => {
        const type = event.type;
        if (type === "ball") {
          const ball = event as unknown as BallEvent;
          const isNew = upsertBall(ball);
          if (isNew) {
            // 1. Instant 60fps in-place cache update (zero flicker or wait for HTTP!)
            queryClient.setQueryData<MatchDetail>(["match", matchId], (prev) =>
              applyBallToMatchSummary(prev, ball),
            );
            queryClient.setQueryData<MatchSummary[]>(["matches"], (prev) =>
              prev ? prev.map((m) => (m.id === matchId ? applyBallToMatchSummary(m, ball) ?? m : m)) : prev,
            );

            // 2. Coalesced background sync for full cards, partnerships, and charts
            const urgent = ball.is_wicket || ball.ball_in_over === 6;
            scheduleDetailSync(urgent ? 120 : 650);

            // 3. Safely reset flash celebration timer
            if (flashTimerRef.current !== null) {
              window.clearTimeout(flashTimerRef.current);
            }
            flashTimerRef.current = window.setTimeout(() => {
              flashTimerRef.current = null;
              clearFlash();
            }, 1400);
          }
        } else if (type === "commentary") {
          attachCommentary(
            Number(event.seq),
            String(event.text || ""),
            String(event.source || "fallback"),
          );
        } else if (type === "chat") {
          appendChat(event as unknown as ChatMessage);
        } else if (type === "leaderboard_update") {
          queryClient.invalidateQueries({ queryKey: ["leaderboard", matchId] });
          queryClient.invalidateQueries({ queryKey: ["predictions", matchId] });
        } else if (type === "match_reset") {
          useMatchStore.setState({ balls: [], lastFlash: null });
          queryClient.invalidateQueries({ queryKey: ["match", matchId] });
          queryClient.invalidateQueries({ queryKey: ["matches"] });
          queryClient.invalidateQueries({ queryKey: ["predictions", matchId] });
        } else if (type === "replay_complete") {
          setReplayedCount(Number(event.replayed_count || 0));
          // Single sync after replay completes instead of N redundant requests
          scheduleDetailSync(50);
        }
      },
      (status) => setConnectionState(status),
    );

    clientRef.current = wsClient;
    wsClient.connect();

    const handleOnline = () => {
      setConnectionState("reconnecting");
    };
    const handleOffline = () => {
      setConnectionState("offline");
    };
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
      if (flashTimerRef.current !== null) {
        window.clearTimeout(flashTimerRef.current);
        flashTimerRef.current = null;
      }
      if (syncTimerRef.current !== null) {
        window.clearTimeout(syncTimerRef.current);
        syncTimerRef.current = null;
      }
      wsClient.disconnect();
      clientRef.current = null;
    };
  }, [
    matchId,
    queryClient,
    resetForMatch,
    setConnectionState,
    upsertBall,
    attachCommentary,
    appendChat,
    setReplayedCount,
    clearFlash,
  ]);
}
