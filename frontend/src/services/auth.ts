import { api } from "./api";
import type { AuthResponse, UserProfileResponse } from "../types";

export const authService = {
  async signup(username: string, email: string, password: string): Promise<AuthResponse> {
    const { data } = await api.post<AuthResponse>("/api/auth/signup", {
      username,
      email,
      password,
    });
    return data;
  },

  async login(email: string, password: string): Promise<AuthResponse> {
    const { data } = await api.post<AuthResponse>("/api/auth/login", {
      email,
      password,
    });
    return data;
  },

  async getProfile(): Promise<UserProfileResponse> {
    const { data } = await api.get<UserProfileResponse>("/api/auth/me");
    return data;
  },
};
