import axios from "axios";

const API_BASE_URL = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || "").replace(/\/+$/, "");

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 12000,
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
        // Token expired or invalid -> keep UI stable, store clears on explicit check
        localStorage.removeItem("krikbuzz_token");
        localStorage.removeItem("krikbuzz_user");
      }
    }
    return Promise.reject(error);
  },
);
