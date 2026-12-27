import { Link } from "react-router-dom";
import {
  ArrowRight,
  MapPin,
  Radio,
  Trophy,
  MessageSquare,
  Sparkles,
} from "lucide-react";
import { useMatches } from "../hooks/useMatch";
import { LiveBadgeDark } from "../components/common/StatusBadge";

export function Home() {
  const { data: matches = [] } = useMatches();
  const demo = matches.find((m) => m.id === "demo") || matches[0];
  const inn1 = demo?.innings.find((i) => i.innings_number === 1);
  const inn2 = demo?.innings.find((i) => i.innings_number === 2);
  const activeInn = demo?.current_innings === 2 ? inn2 || inn1 : inn1;
  const pct =
    demo && activeInn
      ? Math.min(100, Math.round((activeInn.legal_balls / (demo.overs_per_innings * 6)) * 100))
      : 0;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 sm:py-12 space-y-12">
      {/* Two-Column Hero */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center pt-2">
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-bold text-[#FF5722]">
            <span className="h-2 w-2 rounded-full bg-[#FF5722] animate-pulse" />
            Live Broadcast Engine • Sub-3s Cadence
          </div>

          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-[#0A0A0A] leading-[1.05]">
            Every Ball. <br />
            Every Stat. <br />
            <span className="text-[#FF5722]">Zero Delay.</span>
          </h1>

          <p className="max-w-xl text-base sm:text-lg leading-relaxed text-[#52525B]">
            A high-contrast broadcast-grade cricket console engineered for live timing, race-free replay streams, predictive analytics, and AI-powered commentary.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/matches/demo"
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-[#FF5722] to-[#F97316] px-6 py-3.5 text-sm font-bold text-white shadow-[0_10px_25px_-8px_rgba(255,87,34,0.55)] hover:scale-[1.02] transition-transform"
            >
              Enter Live Match Centre
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/matches"
              className="inline-flex items-center gap-2 rounded-2xl bg-[#0A0A0A] px-6 py-3.5 text-sm font-semibold text-white hover:bg-zinc-800 transition-colors"
            >
              Explore Fixtures
            </Link>
          </div>
        </div>

        {/* High-Contrast Black Featured Match Card */}
        <div className="lg:col-span-5">
          <Link
            to="/matches/demo"
            className="broadcast-card-dark group block rounded-3xl p-6 text-white transition-all duration-300 hover:-translate-y-1"
          >
            <div className="mb-5 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <LiveBadgeDark status={demo?.status || "LIVE"} />
                <span className="text-[11px] font-bold text-zinc-400">
                  {demo?.format || "T10"} • Featured
                </span>
              </div>
              <span className="tabular-score text-[11px] text-zinc-400">
                SEQ #{demo?.last_seq ?? 0}
              </span>
            </div>

            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#FF5722] text-sm font-extrabold text-white">
                    {demo?.team_a_code || "IND"}
                  </div>
                  <div>
                    <div className="text-base font-bold text-white">
                      {demo?.team_a_name || "India"}
                    </div>
                    <div className="text-[11px] font-semibold text-[#FF5722]">
                      {demo?.current_innings === 1 ? "Batting" : "Innings 1"}
                    </div>
                  </div>
                </div>
                <div className="text-right tabular-score">
                  <div className="text-2xl font-bold text-white">
                    {inn1 ? `${inn1.total_runs}/${inn1.wickets}` : "0/0"}
                  </div>
                  <div className="text-xs text-zinc-400">({inn1?.overs || "0.0"} ov)</div>
                </div>
              </div>

              <div className="flex items-center justify-between opacity-90">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-zinc-700 bg-zinc-800 text-sm font-extrabold text-zinc-200">
                    {demo?.team_b_code || "AUS"}
                  </div>
                  <div>
                    <div className="text-base font-bold text-white">
                      {demo?.team_b_name || "Australia"}
                    </div>
                    <div className="text-[11px] text-zinc-400">
                      {demo?.current_innings === 2 ? "Chasing" : "Bowling"}
                    </div>
                  </div>
                </div>
                <div className="text-right tabular-score">
                  {inn2 && (demo?.current_innings === 2 || inn2.legal_balls > 0) ? (
                    <>
                      <div className="text-xl font-semibold text-zinc-200">
                        {inn2.total_runs}/{inn2.wickets}
                      </div>
                      <div className="text-xs text-zinc-500">({inn2.overs} ov)</div>
                    </>
                  ) : (
                    <span className="text-xs font-semibold text-zinc-500">Yet to bat</span>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-5 space-y-2.5 border-t border-zinc-800 pt-4">
              <div className="flex justify-between text-xs">
                <span className="text-zinc-400">Innings Progress</span>
                <span className="tabular-score font-bold text-[#FF5722]">{pct}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-zinc-800">
                <div
                  className="h-full bg-gradient-to-r from-[#FF5722] to-[#F97316] transition-all duration-500"
                  style={{ width: `${pct}%` }}
                />
              </div>
              <div className="flex items-center justify-between pt-1 text-xs text-zinc-400">
                <span className="flex items-center gap-1 truncate pr-2">
                  <MapPin className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">{demo?.venue || "Wankhede Stadium, Mumbai"}</span>
                </span>
                <span className="flex shrink-0 items-center gap-1 font-bold text-[#FF5722] transition-transform group-hover:translate-x-1">
                  Watch Live <ArrowRight className="h-3.5 w-3.5" />
                </span>
              </div>
            </div>
          </Link>
        </div>
      </section>

      {/* 4-Card Metrics Strip */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Live Cadence", value: "<3s", sub: "Real-time event push", color: "text-[#FF5722]" },
          { label: "Dropped Sequences", value: "0", sub: "Monotonic SEQ replay", color: "text-[#0A0A0A]" },
          { label: "Prediction Payout", value: "10 / 3", sub: "Exact / Adjacent pts", color: "text-[#F59E0B]" },
          { label: "Chat Rate Limit", value: "5 / 10s", sub: "AI-moderated stream", color: "text-[#DC2626]" },
        ].map((stat) => (
          <div key={stat.label} className="broadcast-card rounded-2xl p-5">
            <div className={`tabular-score text-2xl sm:text-3xl font-bold ${stat.color}`}>
              {stat.value}
            </div>
            <div className="mt-1 text-sm font-bold text-[#0A0A0A]">{stat.label}</div>
            <div className="mt-0.5 text-xs text-[#52525B]">{stat.sub}</div>
          </div>
        ))}
      </section>

      {/* 4-Column Feature Showcase */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {[
          {
            title: "Race-Free Replay Streams",
            desc: "Subscription-buffered WebSockets + Redis Pub/Sub guarantee zero dropped or duplicate balls.",
            icon: <Radio className="h-5 w-5 text-white" />,
            bg: "bg-[#FF5722]",
          },
          {
            title: "Over Run Predictions",
            desc: "Lock in 0-5, 6-10, or 11+ before each over starts to climb the live fan leaderboard.",
            icon: <Trophy className="h-5 w-5 text-white" />,
            bg: "bg-[#0A0A0A]",
          },
          {
            title: "AI-Moderated Fan Chat",
            desc: "Low-latency crowd reactions protected by Redis rate limits and Gemini moderation.",
            icon: <MessageSquare className="h-5 w-5 text-white" />,
            bg: "bg-[#F97316]",
          },
          {
            title: "Ask the Match AI",
            desc: "Every statistic is calculated through live PostgreSQL SQL—never LLM guesswork.",
            icon: <Sparkles className="h-5 w-5 text-white" />,
            bg: "bg-[#0A0A0A]",
          },
        ].map((feat) => (
          <div
            key={feat.title}
            className="broadcast-card rounded-2xl p-6 transition-transform duration-300 hover:-translate-y-1"
          >
            <div className={`mb-4 flex h-11 w-11 items-center justify-center rounded-xl ${feat.bg} shadow-sm`}>
              {feat.icon}
            </div>
            <h3 className="mb-1.5 text-base font-bold text-[#0A0A0A]">{feat.title}</h3>
            <p className="text-xs leading-relaxed text-[#52525B]">{feat.desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
