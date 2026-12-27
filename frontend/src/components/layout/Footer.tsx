import { Zap } from "lucide-react";

export function Footer() {
  return (
    <footer className="relative z-10 mt-16 border-t border-zinc-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col sm:flex-row items-center justify-between gap-4 px-4 py-7 text-xs text-[#52525B] sm:px-6">
        <div className="flex items-center gap-2">
          <div className="flex h-6 w-6 items-center justify-center rounded-lg bg-[#FF5722] text-white">
            <Zap className="h-3.5 w-3.5 fill-white" />
          </div>
          <span className="font-bold text-[#0A0A0A]">Krikbuzz Live</span>
          <span>• Real-Time Cricket Intelligence</span>
        </div>
        <div className="flex flex-wrap items-center gap-4 font-medium">
          <span>FastAPI WebSockets</span>
          <span>Redis Pub/Sub</span>
          <span>PostgreSQL</span>
          <span>Gemini AI</span>
        </div>
      </div>
    </footer>
  );
}
