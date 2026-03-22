import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";

type Row = {
  id: number;
  filename: string;
  label: string;
  probability_cancer: number;
  created_at: string;
  patient_name: string;
  patient_mrn: string;
  patient_dob: string;
  cancer_subtype: string | null;
  subtype_causes: string | null;
};

export function History() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await apiFetch<Row[]>("/me/predictions");
        if (!cancelled) setRows(data);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Failed to load");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Prediction history</h1>
        <p className="mt-1 text-sm text-slate-400">
          Recent uploads with patient identifiers and subtype notes when the model flags cancer.
        </p>
      </div>

      {loading && <p className="text-slate-500">Loading…</p>}
      {error && (
        <p className="rounded-lg bg-red-950/40 px-4 py-3 text-sm text-red-300">{error}</p>
      )}
      {!loading && !error && rows.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-700 bg-surface-muted/30 px-6 py-12 text-center text-slate-500">
          No predictions yet. Run an analysis from the Analyze tab.
        </p>
      )}
      {!loading && rows.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="min-w-[800px] w-full text-left text-sm">
            <thead className="bg-surface-muted/80 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3 font-medium">When</th>
                <th className="px-4 py-3 font-medium">Patient</th>
                <th className="px-4 py-3 font-medium">MRN</th>
                <th className="px-4 py-3 font-medium">File</th>
                <th className="px-4 py-3 font-medium">Label</th>
                <th className="px-4 py-3 font-medium">Subtype</th>
                <th className="px-4 py-3 font-medium text-right">P(cancer)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 bg-surface-card">
              {rows.map((r) => (
                <tr key={r.id} className="text-slate-300">
                  <td className="whitespace-nowrap px-4 py-3 text-slate-400">{r.created_at}</td>
                  <td className="max-w-[140px] truncate px-4 py-3" title={r.patient_name}>
                    {r.patient_name || "—"}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-500">
                    {r.patient_mrn || "—"}
                  </td>
                  <td className="max-w-[160px] truncate px-4 py-3" title={r.filename}>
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
                  <td className="max-w-[200px] px-4 py-3 text-xs text-slate-400" title={r.subtype_causes ?? ""}>
                    {r.cancer_subtype ?? "—"}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums text-slate-400">
                    {(r.probability_cancer * 100).toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
