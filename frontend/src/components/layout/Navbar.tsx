import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Menu,
  X,
  Shield,
  LogOut,
  Zap,
  ChevronRight,
} from "lucide-react";
import { useAuthStore } from "../../store/authStore";
import { useMatches } from "../../hooks/useMatch";

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuthStore();
  const { data: matches = [] } = useMatches();
  const navigate = useNavigate();

  const demo = matches.find((m) => m.id === "demo") || matches[0];
  const activeInn =
    demo?.innings.find((i) => i.innings_number === demo.current_innings) || demo?.innings[0];

  const handleLogout = () => {
    logout();
    setMobileOpen(false);
    navigate("/");
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `px-4 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-all ${
      isActive
        ? "bg-white text-[#0A0A0A] shadow-sm"
        : "text-zinc-400 hover:text-white"
    }`;

  return (
    <header className="sticky top-0 z-40 h-16 bg-[#0A0A0A]/95 backdrop-blur-xl border-b border-zinc-800 text-white">
      <div className="mx-auto flex h-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        {/* Brand */}
        <Link to="/" className="flex items-center gap-3 text-left group shrink-0">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#FF5722] to-[#F97316] shadow-[0_0_18px_rgba(255,87,34,0.4)] transition-transform group-hover:scale-105">
            <Zap className="h-5 w-5 text-white fill-white" />
          </div>
          <div className="leading-none">
            <div className="flex items-center gap-1.5">
              <span className="text-base font-extrabold tracking-tight text-white">KRIKBUZZ</span>
              <span className="rounded bg-[#FF5722] px-1.5 py-0.5 text-[9px] font-bold tracking-wider text-white">
                LIVE
              </span>
            </div>
            <p className="mt-0.5 text-[10px] font-medium tracking-wide text-zinc-400">
              Real-Time Cricket
            </p>
          </div>
        </Link>

        {/* Center Pill Nav */}
        <nav className="hidden md:flex items-center gap-1 rounded-full border border-zinc-800 bg-zinc-900 p-1">
          <NavLink to="/" end className={navLinkClass}>
            Home
          </NavLink>
          <NavLink to="/matches" end className={navLinkClass}>
            Matches
          </NavLink>
          <NavLink to="/matches/demo" className={navLinkClass}>
            <Activity className="h-3.5 w-3.5 text-[#FF5722]" />
            Match Centre
          </NavLink>
          {user?.role === "ADMIN" && (
            <NavLink to="/admin" className={navLinkClass}>
              <Shield className="h-3.5 w-3.5 text-[#F59E0B]" />
              Admin
            </NavLink>
          )}
        </nav>

        {/* Right: Mini Ticker + Auth */}
        <div className="flex items-center gap-3 shrink-0">
          {demo && activeInn && demo.status === "LIVE" && (
            <Link
              to={`/matches/${demo.id}`}
              className="hidden lg:flex items-center gap-2 rounded-full border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs hover:border-[#FF5722] transition-colors"
            >
              <span className="h-2 w-2 rounded-full bg-[#DC2626] animate-pulse" />
              <span className="tabular-score font-semibold text-white">
                {activeInn.batting_team_code} {activeInn.total_runs}/{activeInn.wickets} ({activeInn.overs})
              </span>
              <ChevronRight className="h-3.5 w-3.5 text-zinc-400" />
            </Link>
          )}

          {user ? (
            <div className="hidden sm:flex items-center gap-2 rounded-full border border-zinc-800 bg-zinc-900 py-1 pl-1.5 pr-1">
              <Link to="/profile" className="flex items-center gap-2 hover:opacity-90 transition">
                <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#FF5722] text-xs font-bold text-white uppercase">
                  {user.username.charAt(0)}
                </div>
                <span className="max-w-[100px] truncate text-xs font-semibold text-zinc-100">
                  {user.username}
                </span>
                {user.role === "ADMIN" && (
                  <span className="rounded border border-[#F59E0B]/30 bg-[#F59E0B]/20 px-1.5 py-0.5 text-[9px] font-bold text-[#F59E0B]">
                    ADMIN
                  </span>
                )}
              </Link>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="rounded-full p-1.5 text-zinc-400 hover:bg-zinc-800 hover:text-[#FF5722] transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link
                to="/login"
                className="px-3 py-1.5 text-xs font-semibold text-zinc-300 hover:text-white transition"
              >
                Sign in
              </Link>
              <Link
                to="/signup"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#FF5722] px-4 py-2 text-xs font-bold text-white hover:bg-[#F97316] transition-all"
              >
                Join Live
              </Link>
            </div>
          )}

          <button
            onClick={() => setMobileOpen((v) => !v)}
            className="md:hidden rounded-lg p-2 text-zinc-300 hover:bg-zinc-800"
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="md:hidden border-b border-zinc-800 bg-[#0A0A0A] px-4 py-4 space-y-2">
          <NavLink
            to="/"
            end
            onClick={() => setMobileOpen(false)}
            className="block rounded-xl px-4 py-2.5 text-sm font-semibold text-zinc-200 hover:bg-zinc-900"
          >
            Home
          </NavLink>
          <NavLink
            to="/matches"
            onClick={() => setMobileOpen(false)}
            className="block rounded-xl px-4 py-2.5 text-sm font-semibold text-zinc-200 hover:bg-zinc-900"
          >
            Matches
          </NavLink>
          <NavLink
            to="/matches/demo"
            onClick={() => setMobileOpen(false)}
            className="flex items-center justify-between rounded-xl border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-sm font-semibold text-white"
          >
            <span className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-[#FF5722]" />
              Match Centre
            </span>
            {activeInn && demo?.status === "LIVE" && (
              <span className="tabular-score text-xs text-[#FF5722]">
                {activeInn.batting_team_code} {activeInn.total_runs}/{activeInn.wickets} ({activeInn.overs})
              </span>
            )}
          </NavLink>
          {user?.role === "ADMIN" && (
            <NavLink
              to="/admin"
              onClick={() => setMobileOpen(false)}
              className="flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-[#F59E0B] hover:bg-zinc-900"
            >
              <Shield className="h-4 w-4" />
              Admin Console
            </NavLink>
          )}
          <div className="border-t border-zinc-800 pt-2">
            {user ? (
              <div className="flex flex-col gap-1">
                <Link
                  to="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-xl px-4 py-2 text-sm font-semibold text-zinc-200 hover:bg-zinc-900"
                >
                  Profile ({user.username})
                </Link>
                <button
                  onClick={handleLogout}
                  className="w-full px-4 py-2 text-left text-xs font-semibold text-[#FF5722]"
                >
                  Sign out
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <Link
                  to="/login"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-xl border border-zinc-700 py-2.5 text-center text-sm font-semibold text-zinc-200"
                >
                  Sign in
                </Link>
                <Link
                  to="/signup"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-xl bg-[#FF5722] py-2.5 text-center text-sm font-bold text-white"
                >
                  Join Live
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
