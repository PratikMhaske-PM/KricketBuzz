import axios from "axios";

const RENDER_API_URL = "https://kricketbuzz-5.onrender.com";

function resolveApiBaseUrl(): string {
  const envUrl = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || "")
    .trim()
    .replace(/\/+$/, "");

  const onVercel =
    typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app");

  // Guard against missing or self-referencing Vercel URLs in deployed builds
  if (onVercel && (!envUrl || envUrl.includes(".vercel.app"))) {
    return RENDER_API_URL;
  }

  return envUrl;
}

const API_BASE_URL = resolveApiBaseUrl();

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("krikbuzz_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    if (
      typeof response.data === "string" &&
      response.data.trimStart().toLowerCase().startsWith("<!doctype html")
    ) {
      return Promise.reject(
        new Error("API URL returned HTML instead of JSON. Check VITE_API_BASE_URL."),
      );
    }
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/login" && path !== "/signup") {
        localStorage.removeItem("krikbuzz_token");
        localStorage.removeItem("krikbuzz_user");
      }
    }
    return Promise.reject(error);
  },
);
