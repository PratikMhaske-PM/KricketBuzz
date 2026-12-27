import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../services/api";
import { useAuthStore } from "../store/authStore";
import type { Prediction, PredictionBucket } from "../types";

export function useMyPredictions(matchId: string) {
  const token = useAuthStore((s) => s.token);
  return useQuery({
    queryKey: ["predictions", matchId],
    queryFn: async () => {
      const { data } = await api.get<Prediction[]>(`/api/matches/${matchId}/predictions/me`);
      return data;
    },
    enabled: Boolean(token),
    refetchInterval: 12000,
  });
}

export function useSubmitPrediction(matchId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      innings_number: number;
      over_number: number;
      bucket: PredictionBucket;
    }) => {
      const { data } = await api.post<Prediction>(`/api/matches/${matchId}/predictions`, payload);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["predictions", matchId] });
      queryClient.invalidateQueries({ queryKey: ["leaderboard", matchId] });
    },
  });
}
