import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  CheckCircle2,
  Download,
  ExternalLink,
  FileSpreadsheet,
  Gift,
  Globe,
  Lock,
  LogOut,
  RefreshCw,
  Settings,
  Sparkles,
  Users,
} from "lucide-react";
import { AdminCharts } from "../components/admin/AdminCharts";
import { GuestsTab } from "../components/admin/GuestsTab";
import { ReportsBackupsTab } from "../components/admin/ReportsBackupsTab";
import { SettingsTab } from "../components/admin/SettingsTab";
import { WishlistTab } from "../components/admin/WishlistTab";
import { adminApi, ApiError, setCsrfToken } from "../services/api";
import type { AdminGuest, AdminUser, DashboardResponse } from "../types/api";

type Tab = "overview" | "guests" | "wishlist" | "settings" | "reports";

export const AdminPage: React.FC = () => {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [loginForm, setLoginForm] = useState({ username: "admin", password: "" });
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [tab, setTab] = useState<Tab>("overview");
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [guests, setGuests] = useState<AdminGuest[]>([]);
  const [titles, setTitles] = useState<string[]>([]);
  const [sampleApproved, setSampleApproved] = useState(false);
  const [toast, setToast] = useState<{ msg: string; error?: boolean } | null>(null);

  const notify = useCallback((msg: string, isError = false) => {
    setToast({ msg, error: isError });
    window.setTimeout(() => setToast(null), 4000);
  }, []);

  const refreshAll = useCallback(async () => {
    const [d, g] = await Promise.all([adminApi.dashboard(), adminApi.listGuests()]);
    setDashboard(d);
    setGuests(g.guests);
    setTitles(g.titles);
    setSampleApproved(g.sample_approved);
  }, []);

  useEffect(() => {
    document.title = "Host Dashboard — Royal Seventeen";
    adminApi
      .me()
      .then((u) => {
        setCsrfToken(u.csrf_token);
        setUser(u);
      })
      .catch(() => {})
      .finally(() => setAuthChecked(true));
  }, []);

  useEffect(() => {
    if (!user) return;
    refreshAll().catch(() => {});
    const timer = window.setInterval(() => {
      refreshAll().catch(() => {});
    }, 15000);
    return () => window.clearInterval(timer);
  }, [user, refreshAll]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError(null);
    try {
      const u = await adminApi.login(loginForm.username, loginForm.password);
      setUser(u);
      setLoginForm({ username: "admin", password: "" });
    } catch (err) {
      setLoginError(err instanceof ApiError ? err.message : "Sign in failed.");
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = async () => {
    await adminApi.logout().catch(() => {});
    setUser(null);
    setDashboard(null);
  };

  if (!authChecked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#07162F] text-white">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-white/20 border-t-white" />
      </div>
    );
  }

  if (!user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-gradient-to-br from-[#07162F] via-[#002366] to-[#0F52BA] px-4 py-12">
        <div className="w-full max-w-md rounded-3xl border border-[#C0C0C0]/50 bg-white p-8 shadow-2xl sm:p-10">
          <div className="text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#002366] text-white shadow">
              <Lock className="h-5 w-5" aria-hidden="true" />
            </div>
            <p className="mt-4 text-[10px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
              Royal Seventeen
            </p>
            <h1 className="font-display mt-1 text-3xl font-semibold text-[#002366]">
              Host Dashboard
            </h1>
          </div>

          <form onSubmit={handleLogin} className="mt-7 space-y-4">
            <div>
              <label htmlFor="admin-user" className="block text-xs font-semibold text-[#002366]">
                Username
              </label>
              <input
                id="admin-user"
                type="text"
                required
                autoComplete="username"
                value={loginForm.username}
                onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#C0C0C0] px-3.5 py-2.5 text-sm focus:border-[#0F52BA] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="admin-pass" className="block text-xs font-semibold text-[#002366]">
                Password
              </label>
              <input
                id="admin-pass"
                type="password"
                required
                autoComplete="current-password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#C0C0C0] px-3.5 py-2.5 text-sm focus:border-[#0F52BA] focus:outline-none"
              />
            </div>

            {loginError && (
              <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                {loginError}
              </p>
            )}

            <button
              type="submit"
              disabled={loggingIn}
              data-testid="admin-login-btn"
              className="w-full rounded-xl bg-[#002366] py-3 text-xs font-semibold tracking-[0.2em] text-white uppercase shadow transition hover:bg-[#0F52BA] disabled:opacity-50"
            >
              {loggingIn ? "Signing in..." : "Sign In"}
            </button>
          </form>
        </div>
      </main>
    );
  }

  const stats = dashboard?.stats;
  const sampleGuest = guests.find((g) => g.is_test && g.is_active);

  const summaryCards = stats
    ? [
        { label: "Registered Guests", value: stats.total_registered },
        { label: "Invitations Sent", value: stats.invitations_sent },
        { label: "Not Yet Sent", value: stats.invitations_not_sent },
        { label: "Confirmed Primary", value: stats.confirmed },
        { label: "Declined", value: stats.declined },
        { label: "Pending Responses", value: stats.pending },
        { label: "Confirmed Plus-Ones", value: stats.plus_ones_confirmed },
        { label: "Total Confirmed Attendees", value: stats.total_attendees, highlight: true },
        { label: "RSVP Response Rate", value: `${Math.round(stats.response_rate * 100)}%` },
      ]
    : [];

  return (
    <div className="min-h-screen bg-[#E7EBF2]/75 pb-16">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-[#C0C0C0]/40 bg-[#07162F] text-white shadow-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#C0C0C0]/60 bg-[#002366] font-display text-lg font-semibold text-[#E7EBF2]">
              17
            </div>
            <div>
              <h1 className="font-display text-xl font-semibold tracking-wider text-white">
                Royal Seventeen
              </h1>
              <p className="text-[10px] tracking-[0.22em] text-[#C0C0C0] uppercase">
                Signed in as {user.display_name}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href="/api/v1/admin/export/excel"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#C0C0C0]/50 bg-white/10 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-white/20"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Excel Workbook</span>
            </a>
            <button
              type="button"
              onClick={() => refreshAll().then(() => notify("Dashboard refreshed."))}
              className="rounded-xl border border-white/20 p-2 text-white/80 hover:bg-white/10"
              title="Refresh data"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 px-3 py-1.5 text-xs font-medium text-white/85 hover:bg-white/10"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav aria-label="Dashboard sections" className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 sm:px-6">
          {[
            { id: "overview" as Tab, label: "Overview", icon: BarChart3 },
            { id: "guests" as Tab, label: `Guests (${guests.filter((g) => g.is_active && !g.is_test).length})`, icon: Users },
            { id: "wishlist" as Tab, label: "Wishlist", icon: Gift },
            { id: "settings" as Tab, label: "Event Settings", icon: Settings },
            { id: "reports" as Tab, label: "Reports & Backups", icon: FileSpreadsheet },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`inline-flex shrink-0 items-center gap-2 border-b-2 px-4 py-2.5 text-xs font-semibold tracking-wide transition ${
                  active
                    ? "border-[#E7EBF2] text-white"
                    : "border-transparent text-[#E7EBF2]/65 hover:text-white"
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </header>

      {/* Toast */}
      {toast && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 rounded-xl px-4 py-3 text-xs font-semibold text-white shadow-xl ${
            toast.error ? "bg-red-700" : "bg-[#002366]"
          }`}
        >
          {toast.msg}
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
        {tab === "overview" && dashboard && (
          <div className="space-y-6">
            {/* Launch / Sample Workflow Banner */}
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#0F52BA]/30 bg-white p-5 shadow-sm">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-[#0F52BA]" />
                  <h2 className="text-xs font-bold tracking-[0.2em] text-[#002366] uppercase">
                    Publication &amp; Sample Review
                  </h2>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                      dashboard.launch.published
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {dashboard.launch.published ? "Published (Live)" : "Draft Mode"}
                  </span>
                </div>
                <p className="text-xs text-[#07162F]/70">
                  Preview the sample invitation (Miss Sophia Example), approve it to unlock production link generation, then publish when ready.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {sampleGuest?.invitation_link ? (
                  <a
                    href={sampleGuest.invitation_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    data-testid="preview-sample-link"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#002366]/30 bg-[#F7F9FC] px-3.5 py-2 text-xs font-semibold text-[#002366] hover:bg-[#E7EBF2]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    <span>Preview Sample</span>
                  </a>
                ) : (
                  <button
                    type="button"
                    onClick={async () => {
                      await adminApi.createSample();
                      await refreshAll();
                      notify("Sample invitation created for Miss Sophia Example.");
                    }}
                    className="rounded-xl border border-[#002366]/30 px-3.5 py-2 text-xs font-semibold text-[#002366]"
                  >
                    Create Sample Invitation
                  </button>
                )}

                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await adminApi.setSampleApproved(!dashboard.launch.sample_approved);
                      await refreshAll();
                      notify(
                        dashboard.launch.sample_approved
                          ? "Sample approval revoked."
                          : "Sample approved! You can now generate real guest links.",
                      );
                    } catch (err) {
                      notify(err instanceof ApiError ? err.message : "Failed.", true);
                    }
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold ${
                    dashboard.launch.sample_approved
                      ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                      : "bg-[#002366] text-white hover:bg-[#0F52BA]"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  <span>{dashboard.launch.sample_approved ? "Sample Approved" : "Approve Sample"}</span>
                </button>

                <button
                  type="button"
                  disabled={!dashboard.launch.sample_approved}
                  onClick={async () => {
                    try {
                      await adminApi.setPublished(!dashboard.launch.published);
                      await refreshAll();
                      notify(dashboard.launch.published ? "Returned to Draft mode." : "Invitations are now live!");
                    } catch (err) {
                      notify(err instanceof ApiError ? err.message : "Failed.", true);
                    }
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F52BA] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#002366] disabled:opacity-40"
                >
                  <Globe className="h-3.5 w-3.5" />
                  <span>{dashboard.launch.published ? "Unpublish" : "Publish Live"}</span>
                </button>
              </div>
            </div>

            {/* 9 Summary Cards */}
            <div className="grid grid-cols-2 gap-3.5 sm:grid-cols-3 lg:grid-cols-5">
              {summaryCards.map((c) => (
                <div
                  key={c.label}
                  className={`rounded-2xl border p-4 shadow-sm ${
                    c.highlight
                      ? "border-[#002366] bg-gradient-to-br from-[#07162F] to-[#002366] text-white"
                      : "border-[#C0C0C0]/55 bg-white text-[#002366]"
                  }`}
                >
                  <p className={`text-[10px] font-semibold tracking-[0.16em] uppercase ${c.highlight ? "text-[#E7EBF2]/80" : "text-[#07162F]/55"}`}>
                    {c.label}
                  </p>
                  <p className="font-display mt-2 text-4xl font-semibold leading-none">{c.value}</p>
                </div>
              ))}
            </div>

            {/* 4 Charts */}
            <AdminCharts dashboard={dashboard} />
          </div>
        )}

        {tab === "guests" && (
          <GuestsTab
            guests={guests}
            titles={titles}
            sampleApproved={sampleApproved}
            onChanged={refreshAll}
            notify={notify}
          />
        )}

        {tab === "wishlist" && <WishlistTab notify={notify} />}
        {tab === "settings" && <SettingsTab onChanged={refreshAll} notify={notify} />}
        {tab === "reports" && <ReportsBackupsTab onChanged={refreshAll} notify={notify} />}
      </main>
    </div>
  );
};
