import { useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../api/client";

type ForgotResponse = {
  ok: boolean;
  message?: string;
  debug_reset_token?: string;
};

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const [debugToken, setDebugToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      const res = await apiFetch<ForgotResponse>("/auth/forgot-password", {
        method: "POST",
        auth: false,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      setDone(true);
      setDebugToken(res.debug_reset_token ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-surface-card p-8 shadow-xl shadow-black/20">
        <h1 className="text-2xl font-semibold text-white">Reset password</h1>
        <p className="mt-1 text-sm text-slate-400">
          Enter your email. We never confirm whether an account exists.
        </p>
        {!done ? (
          <form className="mt-8 space-y-4" onSubmit={onSubmit}>
            <div>
              <label htmlFor="email" className="block text-xs font-medium text-slate-400">
                Email
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-surface-muted px-3 py-2 text-slate-100 outline-none ring-accent/40 focus:border-accent focus:ring-2"
              />
            </div>
            {error && (
              <p className="rounded-lg bg-red-950/50 px-3 py-2 text-sm text-red-300">{error}</p>
            )}
            <button
              type="submit"
              disabled={pending}
              className="w-full rounded-xl bg-accent py-2.5 text-sm font-semibold text-surface disabled:opacity-50"
            >
              {pending ? "Sending…" : "Request reset"}
            </button>
          </form>
        ) : (
          <div className="mt-8 space-y-4">
            <p className="rounded-lg border border-slate-700 bg-surface-muted px-4 py-3 text-sm text-slate-300">
              If an account exists for that address, you would receive reset instructions. This demo
              does not send email.
            </p>
            {debugToken && (
              <div className="rounded-lg border border-amber-900/50 bg-amber-950/20 px-4 py-3 text-sm text-amber-200">
                <p className="font-medium">Dev token (set LUNG_CT_DEBUG_RESET=1 on API)</p>
                <code className="mt-2 block break-all text-xs text-amber-100/90">{debugToken}</code>
                <Link
                  to="/reset-password"
                  state={{ token: debugToken }}
                  className="mt-3 inline-block text-accent hover:underline"
                >
                  Continue to new password →
                </Link>
              </div>
            )}
          </div>
        )}
        <div className="mt-6 text-center text-sm">
          <Link to="/login" className="text-accent hover:underline">
            Back to sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
