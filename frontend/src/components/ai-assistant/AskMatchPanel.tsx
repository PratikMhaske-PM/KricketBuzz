import { useState } from "react";
import { Bot, Sparkles } from "lucide-react";
import { api } from "../../services/api";
import { extractErrorMessage } from "../../utils/format";

const QUICK_QUESTIONS = [
  "Who is the top scorer?",
  "Who is the highest wicket taker?",
  "What is the current run rate?",
  "Who is batting right now?",
];

export function AskMatchPanel({ matchId }: { matchId: string }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const ask = async (q: string) => {
    const cleaned = q.trim();
    if (!cleaned || loading) return;

    setQuestion(cleaned);
    setLoading(true);
    try {
      const { data } = await api.post<{ answer: string }>(`/api/matches/${matchId}/ask`, {
        question: cleaned,
      });
      setAnswer(data.answer);
    } catch (err) {
      setAnswer(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="broadcast-card rounded-2xl p-5 flex flex-col justify-between h-[430px]">
      <div className="space-y-4">
        <div className="flex items-center gap-2 border-b border-zinc-200 pb-3">
          <Bot className="h-5 w-5 text-[#FF5722]" />
          <h3 className="text-sm font-bold text-[#0A0A0A]">Ask the Match AI</h3>
        </div>

        <div className="flex flex-wrap gap-2">
          {QUICK_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => ask(q)}
              disabled={loading}
              className="rounded-full border border-zinc-300 bg-zinc-100 px-3 py-1.5 text-[11px] font-medium text-[#0A0A0A] hover:border-[#FF5722] hover:text-[#FF5722] transition-colors"
            >
              {q}
            </button>
          ))}
        </div>

        <div className="min-h-[160px] rounded-2xl border border-zinc-200 bg-zinc-50 p-4">
          {loading ? (
            <div className="flex items-center gap-2 text-xs font-semibold text-[#FF5722]">
              <Sparkles className="h-4 w-4 animate-spin" />
              Querying verified PostgreSQL stats...
            </div>
          ) : answer ? (
            <p className="text-sm leading-relaxed text-[#0A0A0A]">{answer}</p>
          ) : (
            <p className="text-xs text-[#52525B]">
              Ask about top scorer, highest wicket taker, total runs, wickets, run rate, current batters, bowler, or partnerships.
            </p>
          )}
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
        className="flex gap-2 border-t border-zinc-200 pt-3"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask the Match AI..."
          className="flex-1 rounded-xl border border-zinc-300 bg-white px-3.5 py-2 text-xs text-[#0A0A0A] outline-none focus:border-[#FF5722]"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="rounded-xl bg-[#0A0A0A] px-4 py-2 text-xs font-bold text-white hover:bg-zinc-800 disabled:opacity-40 transition"
        >
          Ask
        </button>
      </form>
    </div>
  );
}
