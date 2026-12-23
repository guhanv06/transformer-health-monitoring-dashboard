import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  BrainCircuit,
  Cpu,
  Database,
  FileText,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  Radio,
  Settings,
  ShieldCheck,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTelemetry } from "../context/TelemetryContext";

const NAV_ITEMS = [
  { to: "/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/live", label: "Live Monitoring", icon: Activity },
  { to: "/analytics", label: "Sensor Analytics", icon: BarChart3 },
  { to: "/alerts", label: "Alerts & Notifications", icon: AlertTriangle },
  { to: "/devices", label: "Device Management", icon: Cpu },
  { to: "/settings", label: "Settings", icon: Settings },
];
const ADVANCED_ITEMS = [
  { to: "/health", label: "Transformer Health", icon: HeartPulse },
  { to: "/history", label: "Historical Data", icon: Database },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/predictions", label: "AI Predictions", icon: BrainCircuit },
];
export const DashboardLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const { activeMode, wsConnected, alertsData, dataSourceFilter, setDataSourceFilter, error } =
    useTelemetry();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [nowStr, setNowStr] = useState("");

  useEffect(() => {
    const updateClock = () => {
      const formatted = new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata",
        weekday: "short",
        year: "numeric",
        month: "short",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      }).format(new Date());
      setNowStr(`${formatted} IST`);
    };
    updateClock();
    const t = window.setInterval(updateClock, 1000);
    return () => window.clearInterval(t);
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const activeAlerts = alertsData?.active_count ?? 0;

  const modeStyles =
    activeMode === "LIVE HARDWARE"
      ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-700"
      : activeMode === "SIMULATION MODE"
      ? "border-amber-500/40 bg-amber-500/15 text-amber-700"
      : "border-slate-300 bg-slate-100 text-slate-700";

  return (
    <div className="flex min-h-screen bg-[#f5f7fa] text-slate-900">
      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r border-slate-200 bg-[#ffffff] transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-blue-500/30 bg-blue-500/10 text-blue-700">
              <Radio className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-slate-900">TransGuard AI</div>
              <div className="text-[10px] font-medium uppercase tracking-wider text-blue-700/90">
                Transformer monitoring
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded p-1 text-slate-600 hover:bg-slate-100 lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main navigation">
          <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">Workspace</p>
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "border border-blue-500/30 bg-blue-500/10 text-blue-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-800"
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="h-4 w-4 shrink-0" />
                {label}
              </span>
              {to === "/alerts" && activeAlerts > 0 && (
                <span className="rounded-full bg-red-500/20 px-2 py-0.5 font-mono text-[11px] font-semibold text-red-700">
                  {activeAlerts}
                </span>
              )}
            </NavLink>
          ))}
          <details className="mt-5 border-t border-slate-200 pt-3">
            <summary className="cursor-pointer rounded-lg px-3 py-2 text-xs font-semibold uppercase tracking-wide text-slate-600">Advanced tools</summary>
            {ADVANCED_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} onClick={() => setSidebarOpen(false)}
                className={({ isActive }) => "mt-1 flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm " + (isActive ? "bg-blue-50 font-semibold text-blue-700" : "text-slate-600 hover:bg-slate-100")}>
                <Icon className="h-4 w-4" />{label}
              </NavLink>
            ))}
          </details>
        </nav>

        <div className="border-t border-slate-200 p-3">
          <div className="rounded-lg border border-slate-200 bg-[#ffffff] p-2.5 text-xs">
            <div className="flex items-center justify-between text-slate-600">
              <span>Unit Monitored</span>
              <span className="font-mono font-semibold text-blue-700">TR-001</span>
            </div>
            <div className="mt-1 text-[11px] text-slate-500">
              230V AC Primary → 6V AC Secondary
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-200 bg-[#ffffff]/95 px-4 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>

            <span
              data-testid="operating-mode-badge"
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold tracking-wide ${modeStyles}`}
            >
              <span className="h-2 w-2 rounded-full bg-current" />
              {activeMode}
            </span>

            <div className="hidden items-center gap-1.5 text-xs text-slate-600 md:flex">
              {wsConnected ? (
                <>
                  <Wifi className="h-3.5 w-3.5 text-emerald-700" />
                  <span className="text-emerald-700">API stream connected</span>
                </>
              ) : (
                <>
                  <WifiOff className="h-3.5 w-3.5 text-amber-700" />
                  <span className="text-amber-700">API stream reconnecting</span>
                </>
              )}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <select
              aria-label="Data source filter"
              value={dataSourceFilter}
              onChange={(e) => setDataSourceFilter(e.target.value as "ALL" | "HARDWARE" | "SIMULATION")}
              className="scada-input hidden py-1 text-xs sm:block"
            >
              <option value="ALL">Source: All</option>
              <option value="HARDWARE">Source: Hardware Only</option>
              <option value="SIMULATION">Source: Simulation Only</option>
            </select>

            <span className="hidden font-mono text-xs text-slate-600 xl:inline">{nowStr}</span>

            <button
              type="button"
              onClick={() => navigate("/alerts")}
              className="relative rounded-lg border border-slate-200 bg-[#ffffff] p-2 text-slate-700 hover:border-slate-300 hover:text-slate-900"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {activeAlerts > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-500 px-1 font-mono text-[10px] font-bold text-white">
                  {activeAlerts}
                </span>
              )}
            </button>

            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-[#ffffff] px-2.5 py-1.5">
              <ShieldCheck className="h-4 w-4 text-blue-700" />
              <div className="hidden text-left sm:block">
                <div className="text-xs font-medium leading-none text-slate-800">{user?.username}</div>
                <div className="mt-0.5 text-[10px] font-semibold uppercase text-blue-700">{user?.role}</div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign out"
                aria-label="Logout"
                className="ml-1 rounded p-1 text-slate-600 hover:bg-slate-100 hover:text-red-700"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1600px] flex-1 space-y-5 p-4 lg:p-8">
          {error && (
            <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-700">
              Connection / API Notice: {error}
            </div>
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
};
