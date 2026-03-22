import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { apiFetch } from "../api/client";
import { PasswordField } from "../components/PasswordField";

export function ResetPassword() {
  const navigate = useNavigate();
  const loc = useLocation();
  const preset = (loc.state as { token?: string } | null)?.token ?? "";

  const [token, setToken] = useState(preset);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setPending(true);
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        auth: false,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });
      setDone(true);
      setTimeout(() => navigate("/login"), 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-surface-card p-8 shadow-xl shadow-black/20">
        <h1 className="text-2xl font-semibold text-white">Choose a new password</h1>
        <p className="mt-1 text-sm text-slate-400">Paste the reset token you received.</p>
        {done ? (
          <p className="mt-8 text-sm text-accent">Password updated. Redirecting to sign in…</p>
        ) : (
          <form className="mt-8 space-y-4" onSubmit={onSubmit}>
            <div>
              <label htmlFor="token" className="block text-xs font-medium text-slate-400">
                Reset token
              </label>
              <textarea
                id="token"
                required
                rows={3}
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-surface-muted px-3 py-2 font-mono text-sm text-slate-100 outline-none ring-accent/40 focus:border-accent focus:ring-2"
              />
            </div>
            <PasswordField
              id="password"
              label="New password"
              autoComplete="new-password"
              required
              minLength={8}
              value={password}
              onChange={setPassword}
            />
            {error && (
              <p className="rounded-lg bg-red-950/50 px-3 py-2 text-sm text-red-300">{error}</p>
            )}
            <button
              type="submit"
              disabled={pending}
              className="w-full rounded-xl bg-accent py-2.5 text-sm font-semibold text-surface disabled:opacity-50"
            >
              {pending ? "Saving…" : "Update password"}
            </button>
          </form>
        )}
        <Link
          to="/login"
          className="mt-6 block text-center text-sm text-slate-500 hover:text-slate-300"
        >
          ← Sign in
        </Link>
      </div>
    </div>
  );
}
