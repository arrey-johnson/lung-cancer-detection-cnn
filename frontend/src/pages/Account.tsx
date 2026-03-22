import { useState } from "react";
import { apiFetch } from "../api/client";
import { PasswordField } from "../components/PasswordField";
import { useAuth } from "../context/AuthContext";

export function Account() {
  const { user } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    if (next !== confirm) {
      setErr("New password and confirmation do not match.");
      return;
    }
    if (next.length < 8) {
      setErr("New password must be at least 8 characters.");
      return;
    }
    setPending(true);
    try {
      await apiFetch<{ ok: boolean }>("/auth/change-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_password: current,
          new_password: next,
        }),
      });
      setMsg("Password updated. Use the new password next time you sign in on another device.");
      setCurrent("");
      setNext("");
      setConfirm("");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Update failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">Account</h1>
        <p className="mt-1 text-sm text-slate-400">
          Signed in as <span className="text-slate-300">{user?.email}</span> ({user?.role})
        </p>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-surface-card p-6">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          Change password
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Your session stays active after a successful change; other sessions keep old tokens until
          they expire.
        </p>
        <form className="mt-6 space-y-4" onSubmit={onSubmit}>
          <PasswordField
            id="cur"
            label="Current password"
            autoComplete="current-password"
            required
            value={current}
            onChange={setCurrent}
            ringStyle="soft"
          />
          <PasswordField
            id="nw"
            label="New password"
            autoComplete="new-password"
            required
            minLength={8}
            value={next}
            onChange={setNext}
            ringStyle="soft"
          />
          <PasswordField
            id="cf"
            label="Confirm new password"
            autoComplete="new-password"
            required
            minLength={8}
            value={confirm}
            onChange={setConfirm}
            ringStyle="soft"
          />
          {err && (
            <p className="rounded-lg bg-red-950/40 px-3 py-2 text-sm text-red-300">{err}</p>
          )}
          {msg && (
            <p className="rounded-lg border border-teal-900/50 bg-teal-950/25 px-3 py-2 text-sm text-teal-200">
              {msg}
            </p>
          )}
          <button
            type="submit"
            disabled={pending}
            className="w-full rounded-xl bg-accent py-2.5 text-sm font-semibold text-surface disabled:opacity-50"
          >
            {pending ? "Saving…" : "Update password"}
          </button>
        </form>
      </section>
    </div>
  );
}
