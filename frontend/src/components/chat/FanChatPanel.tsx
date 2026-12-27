import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Send, MessageSquare, AlertCircle } from "lucide-react";
import { api } from "../../services/api";
import { useAuthStore } from "../../store/authStore";
import { useMatchStore } from "../../store/matchStore";
import { extractErrorMessage, formatClockTime } from "../../utils/format";
import type { ChatMessage } from "../../types";

export function FanChatPanel({ matchId }: { matchId: string }) {
  const user = useAuthStore((s) => s.user);
  const messages = useMatchStore((s) => s.chatMessages);
  const appendChat = useMatchStore((s) => s.appendChat);

  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = text.trim();
    if (!cleaned || sending) return;

    setSending(true);
    setError(null);
    try {
      const { data } = await api.post<ChatMessage>(`/api/matches/${matchId}/chat`, {
        message: cleaned,
      });
      appendChat(data);
      setText("");
    } catch (err) {
      setError(extractErrorMessage(err, "Message could not be sent."));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="broadcast-card rounded-2xl p-5 flex flex-col h-[430px]">
      <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
        <h3 className="flex items-center gap-2 text-sm font-bold text-[#0A0A0A]">
          <MessageSquare className="h-4 w-4 text-[#FF5722]" />
          AI-Moderated Fan Chat
        </h3>
        <span className="tabular-score rounded bg-zinc-100 px-2 py-0.5 text-[10px] font-semibold text-[#52525B]">
          Limit: 5/10s
        </span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2.5 py-4 pr-1">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center text-zinc-400">
            <MessageSquare className="mb-2 h-6 w-6 opacity-50" />
            <p className="text-xs">No fan messages yet. Start the stadium buzz!</p>
          </div>
        ) : (
          messages.map((m) => (
            <div key={m.id} className="rounded-xl border border-zinc-200 bg-zinc-50 p-3">
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-[#0A0A0A]">{m.username}</span>
                <span className="text-[10px] text-zinc-400">{formatClockTime(m.created_at)}</span>
              </div>
              <p className="break-words text-xs text-[#52525B]">{m.message}</p>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      {error && (
        <div className="mb-2 flex items-center gap-1.5 rounded-xl border border-red-200 bg-red-50 px-3 py-1.5 text-[11px] font-medium text-[#DC2626]">
          <AlertCircle className="h-3.5 w-3.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {user ? (
        <form onSubmit={handleSend} className="flex gap-2 border-t border-zinc-200 pt-3">
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={400}
            placeholder="React to the match..."
            className="flex-1 rounded-xl border border-zinc-300 bg-white px-3.5 py-2 text-xs text-[#0A0A0A] outline-none focus:border-[#FF5722]"
          />
          <button
            type="submit"
            disabled={sending || !text.trim()}
            className="flex items-center gap-1 rounded-xl bg-[#FF5722] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#F97316] disabled:opacity-40 transition"
            aria-label="Send message"
          >
            <Send className="h-3.5 w-3.5" />
          </button>
        </form>
      ) : (
        <div className="border-t border-zinc-200 pt-3 text-center text-xs text-[#52525B]">
          <Link to="/login" className="font-bold text-[#FF5722] hover:underline">
            Sign in
          </Link>{" "}
          to join the live fan chat.
        </div>
      )}
    </div>
  );
}
