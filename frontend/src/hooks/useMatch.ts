import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import type {
  BallsResponse,
  ChatMessage,
  LeaderboardResponse,
  MatchDetail,
  MatchSummary,
} from "../types";

export function useMatches() {
  return useQuery({
    queryKey: ["matches"],
    queryFn: async () => {
      const { data } = await api.get<MatchSummary[]>("/api/matches");
      return Array.isArray(data) ? data : [];
    },
    placeholderData: keepPreviousData,
    staleTime: 5000,
    refetchInterval: 20000,
  });
}

export function useMatchDetail(matchId: string) {
  return useQuery({
    queryKey: ["match", matchId],
    queryFn: async () => {
      const { data } = await api.get<MatchDetail>(`/api/matches/${matchId}`);
      return data;
    },
    placeholderData: keepPreviousData,
    staleTime: 4000,
    refetchInterval: 30000,
  });
}

export function useInitialBalls(matchId: string) {
  return useQuery({
    queryKey: ["balls", matchId],
    queryFn: async () => {
      const { data } = await api.get<BallsResponse>(`/api/matches/${matchId}/balls?since=0&limit=150`);
      return data;
    },
    staleTime: 30000,
  });
}

export function useLeaderboard(matchId: string) {
  return useQuery({
    queryKey: ["leaderboard", matchId],
    queryFn: async () => {
      const { data } = await api.get<LeaderboardResponse>(`/api/matches/${matchId}/leaderboard`);
      return data;
    },
    placeholderData: keepPreviousData,
    staleTime: 5000,
    refetchInterval: 20000,
  });
}

export function useInitialChat(matchId: string) {
  return useQuery({
    queryKey: ["chat", matchId],
    queryFn: async () => {
      const { data } = await api.get<ChatMessage[]>(`/api/matches/${matchId}/chat?limit=60`);
      return Array.isArray(data) ? data : [];
    },
    staleTime: 20000,
  });
}
