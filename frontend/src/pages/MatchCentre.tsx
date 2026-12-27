import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ChevronRight,
  Radio,
  TrendingUp,
  Trophy,
  MessageSquare,
  BarChart3,
} from "lucide-react";
import { useInitialBalls, useInitialChat, useMatchDetail } from "../hooks/useMatch";
import { useMatchWebSocket } from "../hooks/useWebSocket";
import { useMatchStore } from "../store/matchStore";
import { LiveScoreboard } from "../components/scoreboard/LiveScoreboard";
import { CreasePanel } from "../components/scoreboard/CreasePanel";
import { RecentOvers } from "../components/scoreboard/RecentOvers";
import { RunRateChart } from "../components/scoreboard/RunRateChart";
import { BallFeed } from "../components/commentary/BallFeed";
import { PredictionPanel } from "../components/predictions/PredictionPanel";
import { LeaderboardPanel } from "../components/leaderboard/LeaderboardPanel";
import { FanChatPanel } from "../components/chat/FanChatPanel";
import { AskMatchPanel } from "../components/ai-assistant/AskMatchPanel";
import { ConnectionStatusBadge } from "../components/common/StatusBadge";
import { MatchCentreSkeleton } from "../components/common/LoadingSkeleton";
import { ErrorBanner } from "../components/common/ErrorBanner";

type CentreTab = "commentary" | "analytics" | "scorecard" | "predictions" | "social";

export function MatchCentre() {
  const { id = "demo" } = useParams<{ id: string }>();
  const [centreTab, setCentreTab] = useState<CentreTab>("commentary");

  useMatchWebSocket(id);

  const { data: match, isLoading, isError, refetch } = useMatchDetail(id);
  const { data: initialBalls } = useInitialBalls(id);
  const { data: initialChat } = useInitialChat(id);

  const connectionState = useMatchStore((s) => s.connectionState);
  const lastSeq = useMatchStore((s) => s.lastSeq);
  const balls = useMatchStore((s) => s.balls);
  const lastFlash = useMatchStore((s) => s.lastFlash);
  const upsertBall = useMatchStore((s) => s.upsertBall);
  const setInitialChat = useMatchStore((s) => s.setInitialChat);

  useEffect(() => {
    if (initialBalls?.balls) {
      initialBalls.balls.forEach((b) => upsertBall(b));
    }
  }, [initialBalls, upsertBall]);

  useEffect(() => {
    if (initialChat) {
      setInitialChat(initialChat);
    }
  }, [initialChat, setInitialChat]);

  if (isLoading) return <MatchCentreSkeleton />;

  if (isError || !match) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10">
        <ErrorBanner
          message={`Could not load match '${id}'. Please check backend connectivity.`}
          onRetry={() => refetch()}
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      {/* Breadcrumb & Stream Control Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-[#52525B]">
          <Link to="/matches" className="font-medium hover:text-[#0A0A0A] transition-colors">
            Matches
          </Link>
          <ChevronRight className="h-3.5 w-3.5" />
          <span className="font-bold text-[#0A0A0A]">
            {match.series} • {match.title}
          </span>
        </div>

        <ConnectionStatusBadge state={connectionState} lastSeq={lastSeq} />
      </div>

      {/* Jet Black Scoreboard Header + Flash Banner */}
      <LiveScoreboard match={match} lastFlash={lastFlash} />

      {/* Batters & Bowler Cards */}
      <CreasePanel batters={match.current_batters} bowler={match.current_bowler} />

      {/* Recent Overs Strip */}
      <RecentOvers overs={match.recent_overs} />

      {/* Sub-Tabs matching high-contrast white/orange underline design */}
      <div className="flex items-center gap-2 overflow-x-auto border-b border-zinc-200 pb-1">
        {[
          { id: "commentary", label: "Live Commentary", icon: Radio },
          { id: "analytics", label: "Run Worm & Manhattan", icon: TrendingUp },
          { id: "scorecard", label: "Scorecard & Partnerships", icon: BarChart3 },
          { id: "predictions", label: "Over Predictions", icon: Trophy },
          { id: "social", label: "Fan Chat & Ask AI", icon: MessageSquare },
        ].map(({ id: tabId, label, icon: Icon }) => (
          <button
            key={tabId}
            onClick={() => setCentreTab(tabId as CentreTab)}
            className={`flex items-center gap-2 whitespace-nowrap border-b-2 px-4 py-2.5 text-xs font-bold transition-colors ${
              centreTab === tabId
                ? "border-[#FF5722] text-[#FF5722]"
                : "border-transparent text-[#52525B] hover:text-[#0A0A0A]"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {centreTab === "commentary" && <BallFeed balls={balls} />}

      {centreTab === "analytics" && (
        <RunRateChart
          data={match.run_rate_progression}
          recentOvers={match.recent_overs}
          teamACode={match.team_a_code}
          teamBCode={match.team_b_code}
        />
      )}

      {centreTab === "scorecard" && (
        <div className="space-y-6">
          <div className="broadcast-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-[#52525B]">
              Batting Card (Innings {match.current_innings})
            </h3>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-zinc-200 text-[#52525B]">
                  <th className="pb-2 pr-3 font-bold">BATTER</th>
                  <th className="pb-2 px-2 font-bold">DISMISSAL</th>
                  <th className="pb-2 px-2 text-right font-bold">R</th>
                  <th className="pb-2 px-2 text-right font-bold">B</th>
                  <th className="pb-2 px-2 text-right font-bold">4s</th>
                  <th className="pb-2 px-2 text-right font-bold">6s</th>
                  <th className="pb-2 pl-2 text-right font-bold">SR</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 tabular-score">
                {match.batting_card.map((b) => (
                  <tr key={b.name}>
                    <td className="py-2.5 pr-3 font-sans font-bold text-[#0A0A0A]">
                      {b.name}
                      {b.is_striker && <span className="ml-1 text-[#FF5722]">*</span>}
                    </td>
                    <td className="py-2.5 px-2 font-sans text-[#52525B]">
                      {b.dismissal_text || "not out"}
                    </td>
                    <td className="py-2.5 px-2 text-right font-bold text-[#FF5722]">{b.runs}</td>
                    <td className="py-2.5 px-2 text-right text-[#52525B]">{b.balls}</td>
                    <td className="py-2.5 px-2 text-right text-[#0A0A0A]">{b.fours}</td>
                    <td className="py-2.5 px-2 text-right text-[#FF5722]">{b.sixes}</td>
                    <td className="py-2.5 pl-2 text-right text-[#52525B]">
                      {b.strike_rate.toFixed(1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="broadcast-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-[#52525B]">
              Bowling Figures
            </h3>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-zinc-200 text-[#52525B]">
                  <th className="pb-2 pr-3 font-bold">BOWLER</th>
                  <th className="pb-2 px-2 text-right font-bold">O</th>
                  <th className="pb-2 px-2 text-right font-bold">M</th>
                  <th className="pb-2 px-2 text-right font-bold">R</th>
                  <th className="pb-2 px-2 text-right font-bold">W</th>
                  <th className="pb-2 pl-2 text-right font-bold">ECON</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 tabular-score">
                {match.bowling_card.map((bw) => (
                  <tr key={bw.name}>
                    <td className="py-2.5 pr-3 font-sans font-bold text-[#0A0A0A]">
                      {bw.name}
                      {bw.is_current && <span className="ml-1 text-[#FF5722]">*</span>}
                    </td>
                    <td className="py-2.5 px-2 text-right text-[#52525B]">{bw.overs}</td>
                    <td className="py-2.5 px-2 text-right text-[#52525B]">{bw.maidens}</td>
                    <td className="py-2.5 px-2 text-right text-[#0A0A0A]">{bw.runs}</td>
                    <td className="py-2.5 px-2 text-right font-bold text-[#FF5722]">{bw.wickets}</td>
                    <td className="py-2.5 pl-2 text-right text-[#52525B]">
                      {bw.economy.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {match.partnerships.length > 0 && (
            <div className="broadcast-card rounded-2xl p-5">
              <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-[#52525B]">
                Partnerships
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {match.partnerships.map((p) => (
                  <div
                    key={`${p.wicket_number}-${p.batter_one}`}
                    className="flex items-center justify-between rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-3 text-xs"
                  >
                    <div>
                      <div className="font-bold text-[#0A0A0A]">
                        {p.batter_one} &amp; {p.batter_two}
                      </div>
                      <div className="text-[10px] text-[#52525B]">
                        Wicket #{p.wicket_number} {p.is_current ? "• Active" : ""}
                      </div>
                    </div>
                    <div className="tabular-score text-right">
                      <span className="font-bold text-[#FF5722]">{p.runs}</span>
                      <span className="ml-1 text-[#52525B]">({p.balls})</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {centreTab === "predictions" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <PredictionPanel match={match} />
          <LeaderboardPanel matchId={match.id} />
        </div>
      )}

      {centreTab === "social" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <FanChatPanel matchId={match.id} />
          <AskMatchPanel matchId={match.id} />
        </div>
      )}
    </div>
  );
}
