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
  { to: "/health", label: "Transformer Health", icon: HeartPulse },
  { to: "/predictions", label: "AI Predictions", icon: BrainCircuit },
  { to: "/analytics", label: "Sensor Analytics", icon: BarChart3 },
  { to: "/alerts", label: "Alerts & Notifications", icon: AlertTriangle },
  { to: "/history", label: "Historical Data", icon: Database },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/devices", label: "Device Management", icon: Cpu },
  { to: "/settings", label: "Settings", icon: Settings },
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
      ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
      : activeMode === "SIMULATION MODE"
      ? "border-amber-500/40 bg-amber-500/15 text-amber-300"
      : "border-slate-600/50 bg-slate-800/80 text-slate-300";

  return (
    <div className="flex min-h-screen bg-[#080d17] text-slate-100">
      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-800/90 bg-[#0b1220] transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/90 px-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
              <Radio className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-white">TransGuard AI</div>
              <div className="text-[10px] font-medium uppercase tracking-wider text-cyan-400/90">
                Edge AI • LoRa SCADA
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded p-1 text-slate-400 hover:bg-slate-800 lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "border border-cyan-500/30 bg-cyan-500/10 text-cyan-300"
                    : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-200"
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="h-4 w-4 shrink-0" />
                {label}
              </span>
              {to === "/alerts" && activeAlerts > 0 && (
                <span className="rounded-full bg-red-500/20 px-2 py-0.5 font-mono text-[11px] font-semibold text-red-400">
                  {activeAlerts}
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800/90 p-3">
          <div className="rounded-lg border border-slate-800 bg-[#0f1726] p-2.5 text-xs">
            <div className="flex items-center justify-between text-slate-400">
              <span>Unit Monitored</span>
              <span className="font-mono font-semibold text-cyan-400">TR-001</span>
            </div>
            <div className="mt-1 text-[11px] text-slate-500">
              230V AC Primary → 6V AC Secondary
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-800/90 bg-[#0b1220]/95 px-4 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-800 p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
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

            <div className="hidden items-center gap-1.5 text-xs text-slate-400 md:flex">
              {wsConnected ? (
                <>
                  <Wifi className="h-3.5 w-3.5 text-emerald-400" />
                  <span className="text-emerald-400">Stream Live</span>
                </>
              ) : (
                <>
                  <WifiOff className="h-3.5 w-3.5 text-amber-400" />
                  <span className="text-amber-400">Reconnecting Stream</span>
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

            <span className="hidden font-mono text-xs text-slate-400 xl:inline">{nowStr}</span>

            <button
              type="button"
              onClick={() => navigate("/alerts")}
              className="relative rounded-lg border border-slate-800 bg-[#0f1726] p-2 text-slate-300 hover:border-slate-700 hover:text-white"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {activeAlerts > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-500 px-1 font-mono text-[10px] font-bold text-white">
                  {activeAlerts}
                </span>
              )}
            </button>

            <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#0f1726] px-2.5 py-1.5">
              <ShieldCheck className="h-4 w-4 text-cyan-400" />
              <div className="hidden text-left sm:block">
                <div className="text-xs font-medium leading-none text-slate-200">{user?.username}</div>
                <div className="mt-0.5 text-[10px] font-semibold uppercase text-cyan-400">{user?.role}</div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign out"
                aria-label="Logout"
                className="ml-1 rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-red-400"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 space-y-5 p-4 lg:p-6">
          {error && (
            <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
              Connection / API Notice: {error}
            </div>
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
};
