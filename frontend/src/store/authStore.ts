import { create } from "zustand";
import type { User } from "../types";

interface AuthState {
  token: string | null;
  user: User | null;
  setAuth: (token: string, user: User) => void;
  updateUser: (user: User) => void;
  logout: () => void;
}

function loadInitialUser(): User | null {
  try {
    const raw = localStorage.getItem("krikbuzz_user");
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  token: localStorage.getItem("krikbuzz_token"),
  user: loadInitialUser(),

  setAuth: (token, user) => {
    localStorage.setItem("krikbuzz_token", token);
    localStorage.setItem("krikbuzz_user", JSON.stringify(user));
    set({ token, user });
  },

  updateUser: (user) => {
    localStorage.setItem("krikbuzz_user", JSON.stringify(user));
    set({ user });
  },

  logout: () => {
    localStorage.removeItem("krikbuzz_token");
    localStorage.removeItem("krikbuzz_user");
    set({ token: null, user: null });
  },
}));
