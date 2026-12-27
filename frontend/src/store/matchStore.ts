import { create } from "zustand";
import type { BallEvent, ChatMessage, ConnectionState } from "../types";

interface MatchLiveState {
  matchId: string | null;
  connectionState: ConnectionState;
  lastSeq: number;
  seenSeqs: Set<number>;
  balls: BallEvent[];
  chatMessages: ChatMessage[];
  lastFlash: "four" | "six" | "wicket" | null;
  replayedCount: number;
  resetForMatch: (matchId: string) => void;
  setConnectionState: (state: ConnectionState) => void;
  setInitialBalls: (balls: BallEvent[], lastSeq: number) => void;
  upsertBall: (ball: BallEvent) => boolean;
  attachCommentary: (seq: number, text: string, source: string) => void;
  setInitialChat: (messages: ChatMessage[]) => void;
  appendChat: (msg: ChatMessage) => void;
  setReplayedCount: (count: number) => void;
  clearFlash: () => void;
}

export const useMatchStore = create<MatchLiveState>((set, get) => ({
  matchId: null,
  connectionState: "connecting",
  lastSeq: 0,
  seenSeqs: new Set<number>(),
  balls: [],
  chatMessages: [],
  lastFlash: null,
  replayedCount: 0,

  resetForMatch: (matchId) =>
    set({
      matchId,
      connectionState: "connecting",
      lastSeq: 0,
      seenSeqs: new Set<number>(),
      balls: [],
      chatMessages: [],
      lastFlash: null,
      replayedCount: 0,
    }),

  setConnectionState: (connectionState) => set({ connectionState }),

  setInitialBalls: (balls, lastSeq) => {
    const seen = new Set<number>();
    const sorted = [...balls].sort((a, b) => a.seq - b.seq);
    sorted.forEach((b) => seen.add(b.seq));
    const maxSeq = sorted.length > 0 ? Math.max(lastSeq, sorted[sorted.length - 1].seq) : lastSeq;
    set({
      balls: sorted.reverse(), // newest first for feed
      seenSeqs: seen,
      lastSeq: maxSeq,
    });
  },

  upsertBall: (ball) => {
    const state = get();
    if (state.seenSeqs.has(ball.seq)) {
      return false; // strictly deduplicate
    }
    const nextSeen = new Set(state.seenSeqs);
    nextSeen.add(ball.seq);

    const flash = ball.is_wicket
      ? "wicket"
      : ball.is_six
        ? "six"
        : ball.is_four
          ? "four"
          : null;

    // Insert maintaining descending seq order (newest first in UI)
    const nextBalls = [ball, ...state.balls].sort((a, b) => b.seq - a.seq).slice(0, 180);
    set({
      balls: nextBalls,
      seenSeqs: nextSeen,
      lastSeq: Math.max(state.lastSeq, ball.seq),
      lastFlash: flash,
    });
    return true;
  },

  attachCommentary: (seq, text, source) =>
    set((state) => ({
      balls: state.balls.map((b) =>
        b.seq === seq ? { ...b, commentary: text, commentary_source: source } : b,
      ),
    })),

  setInitialChat: (messages) => set({ chatMessages: messages }),

  appendChat: (msg) =>
    set((state) => {
      if (state.chatMessages.some((m) => m.id === msg.id)) return state;
      return { chatMessages: [...state.chatMessages, msg].slice(-120) };
    }),

  setReplayedCount: (replayedCount) => set({ replayedCount }),
  clearFlash: () => set({ lastFlash: null }),
}));
