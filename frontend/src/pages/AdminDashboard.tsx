import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { PasswordField } from "../components/PasswordField";
import type { User } from "../context/AuthContext";

type AdminStats = {
  users: number;
  predictions_recorded: number;
  scans_positive: number;
  scans_normal: number;
  subtype_adenocarcinoma: number;
  subtype_squamous: number;
};

type ScanRow = {
  id: number;
  filename: string;
  label: string;
  probability_cancer: number;
  created_at: string;
  patient_name: string;
  patient_mrn: string;
  patient_dob: string;
  cancer_subtype: string | null;
  clinician_email: string;
  clinician_name: string;
};

function StatCard({
  label,
  value,
  hint,
  tone = "default",
}: {
  label: string;
  value: string | number;
  hint?: string;
  tone?: "default" | "amber" | "emerald" | "slate";
}) {
  const ring =
    tone === "amber"
      ? "border-amber-900/40 bg-amber-950/20"
      : tone === "emerald"
        ? "border-emerald-900/40 bg-emerald-950/20"
        : tone === "slate"
          ? "border-slate-700/80 bg-surface-muted/40"
          : "border-slate-800 bg-surface-card";
  return (
    <div className={`rounded-2xl border p-5 ${ring}`}>
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-2 text-3xl font-semibold tabular-nums text-white">{value}</p>
      {hint && <p className="mt-2 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

export function AdminDashboard() {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [scans, setScans] = useState<ScanRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pwdUser, setPwdUser] = useState<User | null>(null);
  const [pwdNew, setPwdNew] = useState("");
  const [pwdConfirm, setPwdConfirm] = useState("");
  const [pwdErr, setPwdErr] = useState<string | null>(null);
  const [pwdOk, setPwdOk] = useState<string | null>(null);
  const [pwdPending, setPwdPending] = useState(false);

  function closePwdModal() {
    setPwdUser(null);
    setPwdNew("");
    setPwdConfirm("");
    setPwdErr(null);
    setPwdOk(null);
    setPwdPending(false);
  }

  async function submitAdminPassword(e: React.FormEvent) {
    e.preventDefault();
    if (!pwdUser) return;
    setPwdErr(null);
    setPwdOk(null);
    if (pwdNew !== pwdConfirm) {
      setPwdErr("Passwords do not match.");
      return;
    }
    if (pwdNew.length < 8) {
      setPwdErr("Password must be at least 8 characters.");
      return;
    }
    setPwdPending(true);
    try {
      await apiFetch<{ ok: boolean }>(`/admin/users/${pwdUser.id}/password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ new_password: pwdNew }),
      });
      setPwdOk(`Password updated for ${pwdUser.email}. They must sign in with the new password on other devices; existing sessions stay valid until tokens expire.`);
      setPwdNew("");
      setPwdConfirm("");
    } catch (e) {
      setPwdErr(e instanceof Error ? e.message : "Could not set password");
    } finally {
      setPwdPending(false);
    }
  }

  const load = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const [s, u, p] = await Promise.all([
        apiFetch<AdminStats>("/admin/stats"),
        apiFetch<User[]>("/admin/users"),
        apiFetch<ScanRow[]>("/admin/predictions?limit=80"),
      ]);
      setStats(s);
      setUsers(u);
      setScans(p);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load admin data");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const cancerRate =
    stats && stats.predictions_recorded > 0
      ? ((stats.scans_positive / stats.predictions_recorded) * 100).toFixed(1)
      : "—";

  return (
    <div className="space-y-10">
      {pwdUser && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="pwd-modal-title"
        >
          <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-surface-card p-6 shadow-xl">
            <h2 id="pwd-modal-title" className="text-lg font-semibold text-white">
              Set password
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              New login password for <span className="text-slate-300">{pwdUser.email}</span>
            </p>
            <form className="mt-5 space-y-4" onSubmit={(ev) => void submitAdminPassword(ev)}>
              <PasswordField
                id="adm-pw1"
                label="New password"
                autoComplete="new-password"
                required
                minLength={8}
                value={pwdNew}
                onChange={setPwdNew}
                ringStyle="soft"
                disabled={!!pwdOk}
              />
              <PasswordField
                id="adm-pw2"
                label="Confirm"
                autoComplete="new-password"
                required
                minLength={8}
                value={pwdConfirm}
                onChange={setPwdConfirm}
                ringStyle="soft"
                disabled={!!pwdOk}
              />
              {pwdErr && (
                <p className="rounded-lg bg-red-950/40 px-3 py-2 text-sm text-red-300">{pwdErr}</p>
              )}
              {pwdOk && (
                <p className="rounded-lg border border-teal-900/50 bg-teal-950/25 px-3 py-2 text-sm text-teal-200">
                  {pwdOk}
                </p>
              )}
              <div className="flex gap-3 pt-2">
                <button
                  type="button"
                  onClick={closePwdModal}
                  className="flex-1 rounded-xl border border-slate-600 py-2.5 text-sm font-medium text-slate-200 hover:bg-surface-muted"
                >
                  {pwdOk ? "Close" : "Cancel"}
                </button>
                {!pwdOk && (
                  <button
                    type="submit"
                    disabled={pwdPending}
                    className="flex-1 rounded-xl bg-accent py-2.5 text-sm font-semibold text-surface disabled:opacity-50"
                  >
                    {pwdPending ? "Saving…" : "Save"}
                  </button>
                )}
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-white">Admin dashboard</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Workspace overview, team accounts, and recent scans with patient context. Use refresh
            after new uploads.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          disabled={loading}
          className="shrink-0 rounded-xl border border-slate-600 px-4 py-2 text-sm font-medium text-slate-200 transition hover:bg-surface-muted disabled:opacity-50"
        >
          {loading ? "Refreshing…" : "Refresh data"}
        </button>
      </div>

      {error && (
        <p className="rounded-xl bg-red-950/40 px-4 py-3 text-sm text-red-300">{error}</p>
      )}

      {stats && (
        <section className="space-y-4">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Overview
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <StatCard label="Registered users" value={stats.users} hint="Clinicians + admins" />
            <StatCard
              label="Scans logged"
              value={stats.predictions_recorded}
              hint="All time"
              tone="slate"
            />
            <StatCard
              label="Positive rate"
              value={`${cancerRate}%`}
              hint="Share of scans flagged Cancer"
              tone="amber"
            />
            <StatCard
              label="Normal reads"
              value={stats.scans_normal}
              tone="emerald"
            />
            <StatCard
              label="Cancer reads"
              value={stats.scans_positive}
              tone="amber"
            />
            <StatCard
              label="Subtype split (adenocarcinoma / squamous)"
              value={`${stats.subtype_adenocarcinoma} / ${stats.subtype_squamous}`}
              hint="Educational placeholders on positive cases"
              tone="slate"
            />
          </div>
        </section>
      )}

      <section className="space-y-4">
        <div className="flex items-baseline justify-between gap-4">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Team accounts
          </h2>
          <span className="text-xs text-slate-600">{users.length} total</span>
        </div>
        {users.length === 0 && !loading ? (
          <p className="text-sm text-slate-500">No users returned.</p>
        ) : (
          <div className="overflow-x-auto rounded-2xl border border-slate-800 shadow-lg shadow-black/20">
            <table className="min-w-[640px] w-full text-left text-sm">
              <thead className="bg-surface-muted/90 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Email</th>
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Joined</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 bg-surface-card">
                {users.map((u) => (
                  <tr key={u.id} className="text-slate-300 transition hover:bg-surface-muted/30">
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-400">
                      {u.email}
                    </td>
                    <td className="px-4 py-3">{u.full_name || "—"}</td>
                    <td className="px-4 py-3">
                      <span
                        className={
                          u.role === "admin"
                            ? "rounded-md bg-violet-950/50 px-2 py-0.5 text-xs text-violet-200"
                            : "rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-300"
                        }
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-500">{u.created_at}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => {
                          setPwdUser(u);
                          setPwdNew("");
                          setPwdConfirm("");
                          setPwdErr(null);
                          setPwdOk(null);
                        }}
                        className="rounded-lg border border-slate-600 px-2.5 py-1 text-xs font-medium text-slate-300 transition hover:bg-surface-muted"
                      >
                        Set password
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="space-y-4">
        <div className="flex items-baseline justify-between gap-4">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Recent scans
          </h2>
          <span className="text-xs text-slate-600">Latest {scans.length} rows</span>
        </div>
        {scans.length === 0 && !loading ? (
          <p className="rounded-xl border border-dashed border-slate-700 px-6 py-10 text-center text-sm text-slate-500">
            No scans recorded yet.
          </p>
        ) : (
          <div className="overflow-x-auto rounded-2xl border border-slate-800 shadow-lg shadow-black/20">
            <table className="min-w-[960px] w-full text-left text-sm">
              <thead className="bg-surface-muted/90 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">When</th>
                  <th className="px-4 py-3 font-medium">Patient</th>
                  <th className="px-4 py-3 font-medium">MRN</th>
                  <th className="px-4 py-3 font-medium">DOB</th>
                  <th className="px-4 py-3 font-medium">File</th>
                  <th className="px-4 py-3 font-medium">Label</th>
                  <th className="px-4 py-3 font-medium">Subtype</th>
                  <th className="px-4 py-3 font-medium">Clinician</th>
                  <th className="px-4 py-3 font-medium text-right">P(cancer)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 bg-surface-card">
                {scans.map((r) => (
                  <tr key={r.id} className="text-slate-300 transition hover:bg-surface-muted/30">
                    <td className="whitespace-nowrap px-4 py-3 text-slate-500">{r.created_at}</td>
                    <td className="max-w-[140px] truncate px-4 py-3" title={r.patient_name}>
                      {r.patient_name}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-400">
                      {r.patient_mrn}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-500">{r.patient_dob}</td>
                    <td className="max-w-[120px] truncate px-4 py-3" title={r.filename}>
                      {r.filename}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={
                          r.label.toLowerCase().includes("cancer")
                            ? "font-medium text-amber-400"
                            : "text-emerald-400"
                        }
                      >
                        {r.label}
                      </span>
                    </td>
                    <td className="max-w-[160px] truncate px-4 py-3 text-slate-400" title={r.cancer_subtype ?? ""}>
                      {r.cancer_subtype ?? "—"}
                    </td>
                    <td className="max-w-[160px] truncate px-4 py-3 text-xs text-slate-500" title={r.clinician_email}>
                      {r.clinician_name || r.clinician_email}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-400">
                      {(r.probability_cancer * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
