import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const linkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
    isActive
      ? "bg-accent-dim/40 text-accent"
      : "text-slate-400 hover:bg-surface-muted hover:text-slate-200",
  ].join(" ");

export function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-surface">
      <header className="border-b border-slate-800/80 bg-surface-card/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-dim/50 text-lg font-semibold text-accent">
              CT
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-100">Lung CT Console</p>
              <p className="text-xs text-slate-500">CNN-assisted review</p>
            </div>
          </div>
          <nav className="flex flex-wrap items-center gap-1">
            <NavLink to="/app" end className={linkClass}>
              Analyze
            </NavLink>
            <NavLink to="/app/history" className={linkClass}>
              History
            </NavLink>
            {user?.role === "admin" && (
              <NavLink to="/app/admin" className={linkClass}>
                Admin
              </NavLink>
            )}
            <NavLink to="/app/account" className={linkClass}>
              Account
            </NavLink>
          </nav>
          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm text-slate-200">{user?.full_name || user?.email}</p>
              <p className="text-xs capitalize text-slate-500">{user?.role}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                logout();
                navigate("/login");
              }}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 transition hover:border-slate-600 hover:bg-surface-muted"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
