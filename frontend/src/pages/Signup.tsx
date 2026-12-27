import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { UserPlus, Zap } from "lucide-react";
import { authService } from "../services/auth";
import { useAuthStore } from "../store/authStore";
import { extractErrorMessage } from "../utils/format";

export function Signup() {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await authService.signup(username, email, password);
      setAuth(data.access_token, data.user);
      navigate("/matches/demo");
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to create account."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <div className="broadcast-card w-full max-w-md rounded-3xl p-8 space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[#FF5722] to-[#F97316] text-white shadow-[0_8px_20px_-6px_rgba(255,87,34,0.55)]">
            <Zap className="h-6 w-6 fill-white" />
          </div>
          <h1 className="text-2xl font-extrabold text-[#0A0A0A]">Join Krikbuzz Live</h1>
          <p className="text-xs text-[#52525B]">
            Create your free fan account to compete on live over predictions.
          </p>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-medium text-[#DC2626]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-bold text-[#0A0A0A]">Username</label>
            <input
              type="text"
              required
              minLength={3}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="cricket_pro"
              className="w-full rounded-xl border border-zinc-300 bg-white px-4 py-2.5 text-sm text-[#0A0A0A] outline-none focus:border-[#FF5722]"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold text-[#0A0A0A]">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="fan@example.com"
              className="w-full rounded-xl border border-zinc-300 bg-white px-4 py-2.5 text-sm text-[#0A0A0A] outline-none focus:border-[#FF5722]"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold text-[#0A0A0A]">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 6 characters"
              className="w-full rounded-xl border border-zinc-300 bg-white px-4 py-2.5 text-sm text-[#0A0A0A] outline-none focus:border-[#FF5722]"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-[#0A0A0A] py-3 text-sm font-bold text-white hover:bg-zinc-800 disabled:opacity-50 transition"
          >
            <UserPlus className="h-4 w-4" />
            {loading ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="text-center text-xs text-[#52525B]">
          Already have an account?{" "}
          <Link to="/login" className="font-bold text-[#FF5722] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
