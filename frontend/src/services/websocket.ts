const RENDER_WS_URL = "wss://kricketbuzz-5.onrender.com";

export function buildWebSocketUrl(matchId: string, since: number): string {
  const envWs = (import.meta.env.VITE_WS_BASE_URL as string | undefined)?.trim();
  const envApi = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
  const onVercel =
    typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app");

  let base: string;
  if (envWs && !(onVercel && envWs.includes(".vercel.app"))) {
    base = envWs
      .replace(/\/+$/, "")
      .replace(/^https:\/\//i, "wss://")
      .replace(/^http:\/\//i, "ws://");
  } else if (envApi && !(onVercel && envApi.includes(".vercel.app"))) {
    base = envApi
      .replace(/\/+$/, "")
      .replace(/^https:\/\//i, "wss://")
      .replace(/^http:\/\//i, "ws://");
  } else if (onVercel) {
    // Always route deployed Vercel frontend WebSockets straight to Render backend
    base = RENDER_WS_URL;
  } else {
    base = `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;
  }
  return `${base}/ws?matchId=${encodeURIComponent(matchId)}&since=${Math.max(0, since)}`;
}

export class KrikbuzzWebSocketClient {
  private socket: WebSocket | null = null;
  private reconnectTimer: number | null = null;
  private pingTimer: number | null = null;
  private attempts = 0;
  private closedByUser = false;

  constructor(
    private matchId: string,
    private getSince: () => number,
    private onMessage: (event: Record<string, unknown>) => void,
    private onStatusChange: (status: "connecting" | "live" | "reconnecting" | "offline") => void,
  ) {}

  connect(): void {
    this.closedByUser = false;
    this.openSocket();
  }

  private openSocket(): void {
    if (this.closedByUser) return;
    if (!navigator.onLine) {
      this.onStatusChange("offline");
      this.scheduleReconnect();
      return;
    }

    this.onStatusChange(this.attempts > 0 ? "reconnecting" : "connecting");
    const url = buildWebSocketUrl(this.matchId, this.getSince());
    const ws = new WebSocket(url);
    this.socket = ws;

    ws.onopen = () => {
      this.attempts = 0;
      this.onStatusChange("live");
      this.startPingLoop();
    };

    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data) as Record<string, unknown>;
        if (data.type === "ping") {
          ws.send("pong");
          return;
        }
        this.onMessage(data);
      } catch {
        // Ignore malformed payloads
      }
    };

    ws.onerror = () => {
      ws.close();
    };

    ws.onclose = () => {
      this.stopPingLoop();
      if (this.closedByUser) return;
      this.onStatusChange(navigator.onLine ? "reconnecting" : "offline");
      this.scheduleReconnect();
    };
  }

  private startPingLoop(): void {
    this.stopPingLoop();
    this.pingTimer = window.setInterval(() => {
      if (this.socket && this.socket.readyState === WebSocket.OPEN) {
        this.socket.send("ping");
      }
    }, 20000);
  }

  private stopPingLoop(): void {
    if (this.pingTimer !== null) {
      window.clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer !== null) return;
    const delay = Math.min(1000 * Math.pow(1.6, this.attempts), 10000);
    this.attempts += 1;
    this.reconnectTimer = window.setTimeout(() => {
      this.reconnectTimer = null;
      this.openSocket();
    }, delay);
  }

  disconnect(): void {
    this.closedByUser = true;
    this.stopPingLoop();
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
  }
}
