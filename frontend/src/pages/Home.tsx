import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/** File must live in `frontend/public/` — URL is `/filename.jpg`. Change to match your JPG name. */
const HERO_IMAGE_SRC = "/hero.jpg";

export function Home() {
  const { token } = useAuth();

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          background:
            "radial-gradient(ellipse 80% 50% at 50% -20%, rgba(45,212,191,0.25), transparent), radial-gradient(ellipse 60% 40% at 100% 0%, rgba(59,130,246,0.12), transparent)",
        }}
      />
      <div className="relative mx-auto grid min-h-screen max-w-6xl grid-cols-1 items-center gap-10 px-6 py-16 lg:grid-cols-2 lg:gap-12 lg:py-20">
        <div className="min-w-0">
          <p className="text-sm font-medium uppercase tracking-widest text-accent">
            Lung CT · CNN screening aid
          </p>
          <h1 className="mt-4 max-w-2xl text-4xl font-bold leading-tight text-white sm:text-5xl">
            Structured workflows for image review and audit-friendly history.
          </h1>
          <p className="mt-6 max-w-xl text-lg text-slate-400">
            Sign in to run model-assisted predictions on compliant image uploads, track your session
            history, and—if you are an administrator—monitor workspace usage.
          </p>
          <div className="mt-10 flex flex-wrap gap-4">
            {token ? (
              <Link
                to="/app"
                className="inline-flex items-center justify-center rounded-xl bg-accent px-6 py-3 text-sm font-semibold text-surface transition hover:brightness-110"
              >
                Open dashboard
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="inline-flex items-center justify-center rounded-xl bg-accent px-6 py-3 text-sm font-semibold text-surface transition hover:brightness-110"
                >
                  Create account
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center rounded-xl border border-slate-600 px-6 py-3 text-sm font-medium text-slate-200 transition hover:border-slate-500 hover:bg-surface-muted"
                >
                  Sign in
                </Link>
              </>
            )}
          </div>
          <p className="mt-12 text-xs text-slate-600">
            For research and decision support only—not a substitute for clinical judgment or
            pathology.
          </p>
        </div>

        <div className="flex min-w-0 justify-center lg:justify-end">
          <img
            src={HERO_IMAGE_SRC}
            alt="High-resolution axial CT slice of the chest showing lung fields for radiology review"
            className="h-auto w-full max-w-md rounded-2xl object-cover shadow-2xl shadow-black/40 ring-1 ring-slate-700/60 sm:max-w-lg"
            width={960}
            height={720}
            sizes="(min-width: 1024px) 42vw, 100vw"
            loading="eager"
            decoding="async"
          />
        </div>
      </div>
    </div>
  );
}
