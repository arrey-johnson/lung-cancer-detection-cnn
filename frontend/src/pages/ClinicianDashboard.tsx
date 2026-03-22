import { useCallback, useMemo, useState } from "react";
import { apiUploadPredict } from "../api/client";
import type { PatientIntake, PredictResponse } from "../api/predict";

const initialPatient: PatientIntake = {
  patient_name: "",
  patient_mrn: "",
  patient_dob: "",
};

export function ClinicianDashboard() {
  const [patient, setPatient] = useState<PatientIntake>(initialPatient);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const patientReady = useMemo(() => {
    return (
      patient.patient_name.trim().length > 0 &&
      patient.patient_mrn.trim().length > 0 &&
      patient.patient_dob.trim().length > 0
    );
  }, [patient]);

  const onFile = useCallback((f: File | null) => {
    if (!patientReady) return;
    setFile(f);
    setResult(null);
    setError(null);
    setPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return f ? URL.createObjectURL(f) : null;
    });
  }, [patientReady]);

  async function runPredict() {
    if (!file || !patientReady) return;
    setPending(true);
    setError(null);
    setResult(null);
    try {
      const out = await apiUploadPredict(file, {
        patient_name: patient.patient_name.trim(),
        patient_mrn: patient.patient_mrn.trim(),
        patient_dob: patient.patient_dob.trim(),
      });
      setResult(out);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Prediction failed");
    } finally {
      setPending(false);
    }
  }

  const isCancer = result?.label === "Cancer";

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">Analyze scan</h1>
        <p className="mt-1 text-sm text-slate-400">
          Enter patient identifiers first, then upload one slice (PNG or JPEG). Runs are saved to
          History with patient context.
        </p>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-surface-card p-6">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          1 · Patient information
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Required before any upload — aligns with basic audit trails (demo; not HIPAA-complete).
        </p>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="sm:col-span-2 lg:col-span-1">
            <label htmlFor="pt-name" className="text-xs font-medium text-slate-400">
              Full name
            </label>
            <input
              id="pt-name"
              autoComplete="name"
              value={patient.patient_name}
              onChange={(e) => setPatient((p) => ({ ...p, patient_name: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-surface-muted px-3 py-2 text-sm text-slate-100 outline-none ring-accent/30 focus:border-accent focus:ring-2"
              placeholder="e.g. Alex Morgan"
            />
          </div>
          <div>
            <label htmlFor="pt-mrn" className="text-xs font-medium text-slate-400">
              Medical record number (MRN)
            </label>
            <input
              id="pt-mrn"
              value={patient.patient_mrn}
              onChange={(e) => setPatient((p) => ({ ...p, patient_mrn: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-surface-muted px-3 py-2 text-sm text-slate-100 outline-none ring-accent/30 focus:border-accent focus:ring-2"
              placeholder="e.g. MRN-90210"
            />
          </div>
          <div>
            <label htmlFor="pt-dob" className="text-xs font-medium text-slate-400">
              Date of birth
            </label>
            <input
              id="pt-dob"
              type="date"
              value={patient.patient_dob}
              onChange={(e) => setPatient((p) => ({ ...p, patient_dob: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-surface-muted px-3 py-2 text-sm text-slate-100 outline-none ring-accent/30 focus:border-accent focus:ring-2"
            />
          </div>
        </div>
        {!patientReady && (
          <p className="mt-3 text-xs text-amber-200/90">
            Complete all patient fields to enable image upload.
          </p>
        )}
      </section>

      <div className="grid gap-8 lg:grid-cols-2">
        <section
          className={[
            "flex min-h-[220px] flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 transition",
            patientReady
              ? "cursor-pointer border-slate-700 bg-surface-muted/50 hover:border-accent-dim/60"
              : "cursor-not-allowed border-slate-800/80 bg-surface-muted/20 opacity-60",
          ].join(" ")}
          onDragOver={(e) => patientReady && e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (!patientReady) return;
            const f = e.dataTransfer.files[0];
            if (f) onFile(f);
          }}
        >
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
            2 · Image upload
          </h2>
          <input
            type="file"
            accept="image/png,image/jpeg,image/jpg,image/webp,image/bmp,image/tiff"
            className="hidden"
            id="scan"
            disabled={!patientReady}
            onChange={(e) => onFile(e.target.files?.[0] ?? null)}
          />
          <label
            htmlFor="scan"
            className={patientReady ? "cursor-pointer text-center" : "pointer-events-none text-center"}
          >
            <span className="text-lg font-medium text-slate-200">Drop an image here</span>
            <span className="mt-2 block text-sm text-slate-500">or click to browse</span>
          </label>
          {file && (
            <p className="mt-4 truncate text-xs text-slate-500" title={file.name}>
              {file.name}
            </p>
          )}
        </section>

        <div className="space-y-4 rounded-2xl border border-slate-800 bg-surface-card p-6">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            3 · Preview & run
          </h2>
          {preview && (
            <img
              src={preview}
              alt="Selected scan preview"
              className="mx-auto max-h-48 rounded-lg object-contain ring-1 ring-slate-700"
            />
          )}
          <button
            type="button"
            disabled={!file || !patientReady || pending}
            onClick={() => void runPredict()}
            className="w-full rounded-xl bg-accent py-3 text-sm font-semibold text-surface disabled:opacity-40"
          >
            {pending ? "Running model…" : "Run prediction"}
          </button>
          {error && (
            <p className="rounded-lg bg-red-950/40 px-3 py-2 text-sm text-red-300">{error}</p>
          )}
          {result && (
            <div className="space-y-4">
              <div className="rounded-xl border border-slate-700 bg-surface-muted/80 p-4">
                <p className="text-xs uppercase tracking-wide text-slate-500">Model output</p>
                <p className="mt-1 text-xl font-semibold text-white">{result.label}</p>
                <p className="mt-2 text-sm text-slate-400">
                  P(malignancy signal): {(result.probability_cancer * 100).toFixed(1)}%
                </p>
              </div>

              {isCancer && result.cancer_subtype && (
                <div className="rounded-xl border border-amber-900/40 bg-amber-950/25 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wide text-amber-200/90">
                    Suggested subtype (educational)
                  </p>
                  <p className="mt-2 text-lg font-semibold text-amber-100">{result.cancer_subtype}</p>
                  <p className="mt-3 text-sm leading-relaxed text-amber-100/85">
                    {result.subtype_causes ??
                      "Risk factors are multifactorial; confirm with pathology and clinical correlation."}
                  </p>
                  <p className="mt-3 text-xs text-amber-200/60">
                    The CNN is binary; subtype here is a deterministic placeholder for learning—not a
                    histologic diagnosis.
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
