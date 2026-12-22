import React, { Component, ErrorInfo, ReactNode, Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { TelemetryProvider } from "./context/TelemetryContext";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";

const LiveMonitoringPage = lazy(() =>
  import("./pages/LiveMonitoringPage").then((m) => ({ default: m.LiveMonitoringPage }))
);
const TransformerHealthPage = lazy(() =>
  import("./pages/TransformerHealthPage").then((m) => ({ default: m.TransformerHealthPage }))
);
const AiPredictionsPage = lazy(() =>
  import("./pages/AiPredictionsPage").then((m) => ({ default: m.AiPredictionsPage }))
);
const SensorAnalyticsPage = lazy(() =>
  import("./pages/SensorAnalyticsPage").then((m) => ({ default: m.SensorAnalyticsPage }))
);
const AlertsPage = lazy(() =>
  import("./pages/AlertsPage").then((m) => ({ default: m.AlertsPage }))
);
const HistoricalDataPage = lazy(() =>
  import("./pages/HistoricalDataPage").then((m) => ({ default: m.HistoricalDataPage }))
);
const ReportsPage = lazy(() =>
  import("./pages/ReportsPage").then((m) => ({ default: m.ReportsPage }))
);
const DevicesPage = lazy(() =>
  import("./pages/DevicesPage").then((m) => ({ default: m.DevicesPage }))
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);

class ErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean; message: string }> {
  state = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Dashboard ErrorBoundary:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-[#080d17] p-6 text-slate-200">
          <div className="scada-card max-w-md p-6">
            <h1 className="text-lg font-semibold text-red-400">Dashboard Render Error</h1>
            <p className="mt-2 text-xs text-slate-400">{this.state.message}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-4 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white"
            >
              Reload Console
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

const ProtectedRoute: React.FC<{ children: ReactNode }> = ({ children }) => {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#080d17] text-xs text-slate-400">
        Initializing SCADA Console...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

const PageLoader = () => (
  <div className="scada-card p-8 text-center text-xs text-slate-400">Loading module...</div>
);

export const AppRoutes: React.FC = () => {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <TelemetryProvider>
                <DashboardLayout />
              </TelemetryProvider>
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="/overview" replace />} />
          <Route path="overview" element={<OverviewPage />} />
          <Route path="live" element={<LiveMonitoringPage />} />
          <Route path="health" element={<TransformerHealthPage />} />
          <Route path="predictions" element={<AiPredictionsPage />} />
          <Route path="analytics" element={<SensorAnalyticsPage />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="history" element={<HistoricalDataPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="devices" element={<DevicesPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/overview" replace />} />
      </Routes>
    </Suspense>
  );
};

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}
