import { getStoredToken, setStoredToken } from "../auth/storage";
import type { PatientIntake, PredictResponse } from "./predict";

export { getStoredToken, setStoredToken };

export type ApiError = { detail: string | string[] };

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as ApiError;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      return data.detail.map((d) => (typeof d === "object" ? JSON.stringify(d) : d)).join(", ");
    }
  } catch {
    /* ignore */
  }
  return res.statusText || "Request failed";
}

const API_BASE = import.meta.env.VITE_API_URL ?? "/api";

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { auth?: boolean } = {}
): Promise<T> {
  const { auth = true, headers: initHeaders, ...rest } = options;
  const headers = new Headers(initHeaders);
  if (auth) {
    const t = getStoredToken();
    if (t) headers.set("Authorization", `Bearer ${t}`);
  }
  const res = await fetch(`${API_BASE}${path}`, { ...rest, headers });
  if (!res.ok) throw new Error(await parseError(res));
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type");
  if (!ct?.includes("application/json")) return undefined as T;
  return res.json() as Promise<T>;
}

export async function apiUploadPredict(
  file: File,
  patient: PatientIntake
): Promise<PredictResponse> {
  const fd = new FormData();
  fd.append("patient_name", patient.patient_name);
  fd.append("patient_mrn", patient.patient_mrn);
  fd.append("patient_dob", patient.patient_dob);
  fd.append("file", file);
  const headers = new Headers();
  const t = getStoredToken();
  if (t) headers.set("Authorization", `Bearer ${t}`);

  const res = await fetch(`${API_BASE}/predict`, { method: "POST", body: fd, headers });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json() as Promise<PredictResponse>;
}
