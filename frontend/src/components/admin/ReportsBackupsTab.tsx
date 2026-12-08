import React, { useEffect, useState } from "react";
import { ArchiveRestore, Download, FileSpreadsheet, HardDriveDownload, History } from "lucide-react";
import { adminApi, ApiError } from "../../services/api";
import type { ActivityLogEntry, BackupEntry, RsvpHistoryEntry } from "../../types/api";

interface ReportsBackupsTabProps {
  onChanged: () => Promise<void>;
  notify: (msg: string, isError?: boolean) => void;
}

export const ReportsBackupsTab: React.FC<ReportsBackupsTabProps> = ({ onChanged, notify }) => {
  const [backups, setBackups] = useState<BackupEntry[]>([]);
  const [history, setHistory] = useState<RsvpHistoryEntry[]>([]);
  const [logs, setLogs] = useState<ActivityLogEntry[]>([]);

  const load = async () => {
    try {
      const [b, h, l] = await Promise.all([
        adminApi.listBackups(),
        adminApi.rsvpHistory(),
        adminApi.activityLogs(),
      ]);
      setBackups(b.backups);
      setHistory(h.history);
      setLogs(l.logs);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load reports.", true);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createBackup = async () => {
    try {
      const res = await adminApi.createBackup("manual");
      notify(`Backup created: ${res.name}`);
      await load();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Backup failed.", true);
    }
  };

  const restore = async (name: string) => {
    if (!window.confirm(`Restore Birthday_Management.xlsx from "${name}"? A safety backup of the current file will be saved first.`)) {
      return;
    }
    try {
      await adminApi.restoreBackup(name);
      notify(`Workbook restored from ${name}.`);
      await Promise.all([load(), onChanged()]);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Restore failed.", true);
    }
  };

  const exports = [
    { label: "Central Excel Workbook (Birthday_Management.xlsx)", href: "/api/v1/admin/export/excel", primary: true },
    { label: "Confirmed Attendees Report (.xlsx)", href: "/api/v1/admin/export/attendees" },
    { label: "Pending Invitations Report (.xlsx)", href: "/api/v1/admin/export/pending" },
    { label: "Declined Invitations Report (.xlsx)", href: "/api/v1/admin/export/declined" },
    { label: "Personalised Invitation Links (.xlsx)", href: "/api/v1/admin/export/links" },
    { label: "Guest List Import Template (.xlsx)", href: "/api/v1/admin/export/import-template" },
  ];

  return (
    <div className="space-y-6">
      {/* Excel Downloads */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <h3 className="font-display text-2xl font-semibold text-[#002366]">Excel Reports &amp; Exports</h3>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {exports.map((ex) => (
            <a
              key={ex.href}
              href={ex.href}
              className={`flex items-center gap-2.5 rounded-xl border px-4 py-3 text-xs font-semibold transition ${
                ex.primary
                  ? "border-[#002366] bg-[#002366] text-white hover:bg-[#0F52BA]"
                  : "border-[#C0C0C0]/80 bg-[#F7F9FC] text-[#002366] hover:bg-[#E7EBF2]"
              }`}
            >
              <FileSpreadsheet className="h-4 w-4 shrink-0" />
              <span>{ex.label}</span>
            </a>
          ))}
        </div>
      </div>

      {/* Backups */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-display text-2xl font-semibold text-[#002366]">Workbook Backups</h3>
            <p className="text-xs text-[#07162F]/65">Timestamped copies of Birthday_Management.xlsx stored safely on the server.</p>
          </div>
          <button
            type="button"
            onClick={createBackup}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#002366] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0F52BA]"
          >
            <HardDriveDownload className="h-4 w-4" />
            <span>Create Backup Now</span>
          </button>
        </div>

        <div className="mt-4 max-h-60 overflow-y-auto rounded-xl border border-[#E7EBF2]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[#F7F9FC] text-[10px] uppercase text-[#002366]">
              <tr>
                <th className="p-2.5">File</th>
                <th className="p-2.5">Reason</th>
                <th className="p-2.5">Size</th>
                <th className="p-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7EBF2]">
              {backups.map((b) => (
                <tr key={b.name}>
                  <td className="p-2.5 font-mono text-[11px] text-[#002366]">{b.name}</td>
                  <td className="p-2.5">{b.reason || "auto"}</td>
                  <td className="p-2.5">{Math.round(b.size / 1024)} KB</td>
                  <td className="p-2.5 text-right">
                    <div className="inline-flex gap-2">
                      <a
                        href={`/api/v1/admin/backups/${encodeURIComponent(b.name)}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-[#C0C0C0] px-2.5 py-1 text-[11px] font-semibold text-[#002366] hover:bg-[#E7EBF2]"
                      >
                        <Download className="h-3 w-3" />
                        Download
                      </a>
                      <button
                        type="button"
                        onClick={() => restore(b.name)}
                        className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-900 hover:bg-amber-100"
                      >
                        <ArchiveRestore className="h-3 w-3" />
                        Restore
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* RSVP History */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-[#002366]" />
          <h3 className="font-display text-2xl font-semibold text-[#002366]">RSVP History</h3>
        </div>
        <div className="mt-4 max-h-72 overflow-y-auto rounded-xl border border-[#E7EBF2]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[#F7F9FC] text-[10px] uppercase text-[#002366]">
              <tr>
                <th className="p-2.5">Guest</th>
                <th className="p-2.5">RSVP Change</th>
                <th className="p-2.5">Plus-One</th>
                <th className="p-2.5">Source</th>
                <th className="p-2.5">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7EBF2]">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-6 text-center text-[#07162F]/55">
                    No RSVP submissions recorded yet.
                  </td>
                </tr>
              ) : (
                history.map((h) => (
                  <tr key={h.response_id}>
                    <td className="p-2.5 font-semibold text-[#002366]">
                      {h.guest_name} {h.is_test && <span className="text-[10px] text-[#0F52BA]">(test)</span>}
                    </td>
                    <td className="p-2.5">
                      {h.previous_rsvp} &rarr; <strong>{h.new_rsvp}</strong>
                    </td>
                    <td className="p-2.5">
                      {h.previous_plus_one} &rarr; <strong>{h.new_plus_one}</strong>
                    </td>
                    <td className="p-2.5">{h.source}</td>
                    <td className="p-2.5 text-[#07162F]/60">
                      {new Date(h.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Activity Logs */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <h3 className="font-display text-2xl font-semibold text-[#002366]">System &amp; Admin Activity Logs</h3>
        <div className="mt-4 max-h-60 overflow-y-auto rounded-xl border border-[#E7EBF2]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[#F7F9FC] text-[10px] uppercase text-[#002366]">
              <tr>
                <th className="p-2.5">Time</th>
                <th className="p-2.5">Action</th>
                <th className="p-2.5">Details</th>
                <th className="p-2.5">By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7EBF2]">
              {logs.map((l) => (
                <tr key={l.log_id}>
                  <td className="p-2.5 whitespace-nowrap text-[#07162F]/60">
                    {new Date(l.timestamp).toLocaleString()}
                  </td>
                  <td className="p-2.5 font-semibold text-[#002366]">{l.action}</td>
                  <td className="p-2.5 text-[#07162F]/80">{l.description}</td>
                  <td className="p-2.5">{l.performed_by}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
