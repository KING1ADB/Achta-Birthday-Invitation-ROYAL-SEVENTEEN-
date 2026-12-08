import React, { useMemo, useState } from "react";
import {
  Check,
  Copy,
  Download,
  Edit3,
  ExternalLink,
  Link2,
  MessageCircle,
  Plus,
  RefreshCw,
  Search,
  Send,
  ShieldOff,
  Upload,
  UserPlus,
  X,
} from "lucide-react";
import { adminApi, ApiError } from "../../services/api";
import type { AdminGuest, ImportPreviewResponse } from "../../types/api";

interface GuestsTabProps {
  guests: AdminGuest[];
  titles: string[];
  sampleApproved: boolean;
  onChanged: () => Promise<void>;
  notify: (msg: string, isError?: boolean) => void;
}

const PAGE_SIZE = 15;

export const GuestsTab: React.FC<GuestsTabProps> = ({
  guests,
  titles,
  sampleApproved,
  onChanged,
  notify,
}) => {
  const [search, setSearch] = useState("");
  const [rsvpFilter, setRsvpFilter] = useState("ALL");
  const [invFilter, setInvFilter] = useState("ALL");
  const [showTest, setShowTest] = useState(true);
  const [showInactive, setShowInactive] = useState(false);
  const [sortBy, setSortBy] = useState<"name" | "rsvp" | "updated">("name");
  const [page, setPage] = useState(1);

  // Add / Edit modal
  const [editing, setEditing] = useState<AdminGuest | "new" | null>(null);
  const [form, setForm] = useState({
    title: "Miss",
    full_name: "",
    phone_number: "",
    plus_one_allowed: false,
    admin_notes: "",
    is_test: false,
    is_active: true,
    rsvp_status: "Pending",
    plus_one_status: "Not Applicable",
    plus_one_name: "",
  });
  const [saving, setSaving] = useState(false);

  // Import modal
  const [importOpen, setImportOpen] = useState(false);
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null);
  const [importGenLinks, setImportGenLinks] = useState(false);
  const [importing, setImporting] = useState(false);

  const [copiedId, setCopiedId] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return guests
      .filter((g) => {
        if (!showTest && g.is_test) return false;
        if (!showInactive && !g.is_active) return false;
        if (rsvpFilter !== "ALL" && g.rsvp_status !== rsvpFilter) return false;
        if (invFilter !== "ALL" && g.invitation_status !== invFilter) return false;
        if (q) {
          const hay = `${g.guest_id} ${g.display_name} ${g.phone_number} ${g.plus_one_name} ${g.admin_notes}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === "rsvp") return a.rsvp_status.localeCompare(b.rsvp_status);
        if (sortBy === "updated") return (b.last_updated_at || "").localeCompare(a.last_updated_at || "");
        return a.full_name.localeCompare(b.full_name);
      });
  }, [guests, search, rsvpFilter, invFilter, showTest, showInactive, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paged = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const openNew = () => {
    setForm({
      title: titles[0] || "Miss",
      full_name: "",
      phone_number: "",
      plus_one_allowed: false,
      admin_notes: "",
      is_test: false,
      is_active: true,
      rsvp_status: "Pending",
      plus_one_status: "Not Applicable",
      plus_one_name: "",
    });
    setEditing("new");
  };

  const openEdit = (g: AdminGuest) => {
    setForm({
      title: g.title,
      full_name: g.full_name,
      phone_number: g.phone_number,
      plus_one_allowed: g.plus_one_allowed,
      admin_notes: g.admin_notes,
      is_test: g.is_test,
      is_active: g.is_active,
      rsvp_status: g.rsvp_status,
      plus_one_status: g.plus_one_status,
      plus_one_name: g.plus_one_name,
    });
    setEditing(g);
  };

  const saveGuest = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editing === "new") {
        await adminApi.createGuest({
          title: form.title,
          full_name: form.full_name,
          phone_number: form.phone_number,
          plus_one_allowed: form.plus_one_allowed,
          admin_notes: form.admin_notes,
          is_test: form.is_test,
        });
        notify("Guest added and saved to Excel.");
      } else if (editing) {
        await adminApi.updateGuest(editing.guest_id, {
          title: form.title,
          full_name: form.full_name,
          phone_number: form.phone_number,
          plus_one_allowed: form.plus_one_allowed,
          admin_notes: form.admin_notes,
          is_active: form.is_active,
          rsvp_status: form.rsvp_status,
          ...(form.plus_one_allowed && form.rsvp_status === "Confirmed"
            ? { plus_one_status: form.plus_one_status, plus_one_name: form.plus_one_name }
            : {}),
        });
        notify("Guest updated in Excel.");
      }
      setEditing(null);
      await onChanged();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not save guest.", true);
    } finally {
      setSaving(false);
    }
  };

  const copyText = async (text: string, key: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(key);
      notify(`${label} copied to clipboard.`);
      window.setTimeout(() => setCopiedId(null), 1800);
    } catch {
      notify("Could not copy automatically. Please copy manually.", true);
    }
  };

  const runAction = async (fn: () => Promise<unknown>, successMsg: string) => {
    try {
      await fn();
      await onChanged();
      notify(successMsg);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Action failed.", true);
    }
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true);
    try {
      const res = await adminApi.previewImport(file);
      setPreview(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not read file.", true);
    } finally {
      setImporting(false);
      e.target.value = "";
    }
  };

  const handleCommitImport = async () => {
    if (!preview) return;
    setImporting(true);
    try {
      const res = await adminApi.commitImport({
        rows: preview.rows.map((r) => ({
          title: r.title,
          full_name: r.full_name,
          phone_number: r.phone_number,
          plus_one_allowed: r.plus_one_allowed,
          include: r.include,
        })),
        generate_links: importGenLinks,
      });
      notify(`Imported ${res.imported} guest(s) into Excel.`);
      setPreview(null);
      setImportOpen(false);
      await onChanged();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Import failed.", true);
    } finally {
      setImporting(false);
    }
  };

  const statusBadge = (status: string) => {
    if (status === "Confirmed") return "bg-[#002366]/10 text-[#002366] border-[#002366]/20";
    if (status === "Declined") return "bg-slate-100 text-slate-600 border-slate-300";
    return "bg-amber-50 text-amber-800 border-amber-200";
  };

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#C0C0C0]/55 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={openNew}
            data-testid="add-guest-btn"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#002366] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#0F52BA]"
          >
            <UserPlus className="h-4 w-4" aria-hidden="true" />
            <span>Add Guest</span>
          </button>

          <button
            type="button"
            onClick={() => setImportOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#002366]/25 bg-[#F7F9FC] px-4 py-2 text-xs font-semibold text-[#002366] transition hover:bg-[#E7EBF2]"
          >
            <Upload className="h-4 w-4" aria-hidden="true" />
            <span>Import Excel / CSV</span>
          </button>

          <button
            type="button"
            disabled={!sampleApproved}
            title={!sampleApproved ? "Approve the sample invitation first" : "Generate secure links for all active guests missing one"}
            onClick={() =>
              runAction(
                () => adminApi.bulkGenerateLinks(),
                "Generated secure links for all eligible guests.",
              )
            }
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#0F52BA]/30 bg-white px-4 py-2 text-xs font-semibold text-[#0F52BA] transition hover:bg-[#0F52BA]/5 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Link2 className="h-4 w-4" aria-hidden="true" />
            <span>Generate Missing Links</span>
          </button>

          <a
            href="/api/v1/admin/export/links"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C0C0C0] bg-white px-3.5 py-2 text-xs font-semibold text-[#07162F]/80 transition hover:bg-[#F7F9FC]"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            <span>Links Excel</span>
          </a>
        </div>

        {/* Search & filters */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#07162F]/40" />
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search guests..."
              className="w-48 rounded-xl border border-[#C0C0C0]/80 bg-[#F7F9FC] py-1.5 pl-8 pr-3 text-xs focus:border-[#0F52BA] focus:bg-white focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by RSVP status"
            value={rsvpFilter}
            onChange={(e) => {
              setRsvpFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-xl border border-[#C0C0C0]/80 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="ALL">All RSVPs</option>
            <option value="Confirmed">Confirmed</option>
            <option value="Pending">Pending</option>
            <option value="Declined">Declined</option>
          </select>

          <select
            aria-label="Filter by invitation status"
            value={invFilter}
            onChange={(e) => {
              setInvFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-xl border border-[#C0C0C0]/80 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="ALL">All Invitations</option>
            <option value="Sent">Sent</option>
            <option value="Not Sent">Not Sent</option>
          </select>

          <select
            aria-label="Sort guests"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "name" | "rsvp" | "updated")}
            className="rounded-xl border border-[#C0C0C0]/80 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="name">Sort: Name</option>
            <option value="rsvp">Sort: RSVP</option>
            <option value="updated">Sort: Last Updated</option>
          </select>

          <label className="flex items-center gap-1.5 text-xs text-[#07162F]/70">
            <input type="checkbox" checked={showTest} onChange={(e) => setShowTest(e.target.checked)} />
            Test
          </label>
          <label className="flex items-center gap-1.5 text-xs text-[#07162F]/70">
            <input type="checkbox" checked={showInactive} onChange={(e) => setShowInactive(e.target.checked)} />
            Inactive
          </label>
        </div>
      </div>

      {/* Desktop Table */}
      <div className="overflow-x-auto rounded-2xl border border-[#C0C0C0]/55 bg-white shadow-sm">
        <table className="w-full min-w-[920px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-[#E7EBF2] bg-[#002366] text-[11px] font-semibold tracking-wider text-white uppercase">
              <th className="px-4 py-3">Guest</th>
              <th className="px-3 py-3">Phone</th>
              <th className="px-3 py-3">Invitation</th>
              <th className="px-3 py-3">RSVP</th>
              <th className="px-3 py-3">Plus-One</th>
              <th className="px-3 py-3 text-center">Seats</th>
              <th className="px-3 py-3 text-center">Opens</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E7EBF2]">
            {paged.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-4 py-10 text-center text-sm text-[#07162F]/55">
                  No guests match your filters.
                </td>
              </tr>
            ) : (
              paged.map((g) => (
                <tr key={g.guest_id} className={`transition hover:bg-[#F7F9FC] ${!g.is_active ? "opacity-55" : ""}`}>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-[#002366]">{g.display_name}</span>
                      {g.is_test && (
                        <span className="rounded bg-[#0F52BA]/15 px-1.5 py-0.5 text-[10px] font-semibold text-[#0F52BA]">
                          TEST
                        </span>
                      )}
                      {!g.is_active && (
                        <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                          INACTIVE
                        </span>
                      )}
                    </div>
                    <span className="text-[10px] text-[#07162F]/45">{g.guest_id}</span>
                  </td>
                  <td className="px-3 py-3 text-[#07162F]/75">{g.phone_number || "—"}</td>
                  <td className="px-3 py-3">
                    <span
                      className={`inline-block rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${
                        g.invitation_status === "Sent"
                          ? "border-[#0F52BA]/30 bg-[#0F52BA]/10 text-[#0F52BA]"
                          : "border-[#C0C0C0] bg-white text-[#07162F]/65"
                      }`}
                    >
                      {g.invitation_status}
                    </span>
                  </td>
                  <td className="px-3 py-3">
                    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${statusBadge(g.rsvp_status)}`}>
                      {g.rsvp_status}
                    </span>
                  </td>
                  <td className="px-3 py-3">
                    {g.plus_one_allowed ? (
                      <div>
                        <span className="font-medium text-[#002366]">{g.plus_one_status}</span>
                        {g.plus_one_name && (
                          <p className="text-[10px] text-[#07162F]/60">{g.plus_one_name}</p>
                        )}
                      </div>
                    ) : (
                      <span className="text-[#07162F]/40">Not allowed</span>
                    )}
                  </td>
                  <td className="px-3 py-3 text-center font-semibold text-[#002366]">
                    {g.confirmed_attendees}
                  </td>
                  <td className="px-3 py-3 text-center text-[#07162F]/70">{g.open_count}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap items-center justify-end gap-1.5">
                      {g.invitation_link ? (
                        <>
                          <button
                            type="button"
                            title="Copy invitation link"
                            onClick={() => copyText(g.invitation_link!, `link-${g.guest_id}`, "Invitation link")}
                            className="rounded-lg border border-[#C0C0C0]/80 p-1.5 text-[#002366] hover:bg-[#E7EBF2]"
                          >
                            {copiedId === `link-${g.guest_id}` ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                          </button>
                          {g.whatsapp_url && (
                            <a
                              href={g.whatsapp_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              title="Share via WhatsApp"
                              className="rounded-lg border border-emerald-200 bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                            >
                              <MessageCircle className="h-3.5 w-3.5" />
                            </a>
                          )}
                          <button
                            type="button"
                            title={g.invitation_status === "Sent" ? "Mark as Not Sent" : "Mark as Sent"}
                            onClick={() =>
                              runAction(
                                () => adminApi.markSent(g.guest_id, g.invitation_status !== "Sent"),
                                g.invitation_status === "Sent" ? "Marked as Not Sent." : "Marked as Sent.",
                              )
                            }
                            className={`rounded-lg border p-1.5 ${
                              g.invitation_status === "Sent"
                                ? "border-[#0F52BA]/40 bg-[#0F52BA] text-white"
                                : "border-[#C0C0C0]/80 text-[#002366] hover:bg-[#E7EBF2]"
                            }`}
                          >
                            <Send className="h-3.5 w-3.5" />
                          </button>
                          <a
                            href={g.invitation_link}
                            target="_blank"
                            rel="noopener noreferrer"
                            title="Preview invitation"
                            className="rounded-lg border border-[#C0C0C0]/80 p-1.5 text-[#07162F]/70 hover:bg-[#E7EBF2]"
                          >
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                          <button
                            type="button"
                            title="Revoke link"
                            onClick={() => runAction(() => adminApi.revokeLink(g.guest_id), "Invitation link revoked.")}
                            className="rounded-lg border border-red-200 p-1.5 text-red-600 hover:bg-red-50"
                          >
                            <ShieldOff className="h-3.5 w-3.5" />
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          title="Generate secure link"
                          onClick={() =>
                            runAction(() => adminApi.regenerateLink(g.guest_id), "Invitation link generated.")
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-[#0F52BA]/40 bg-[#0F52BA]/5 px-2 py-1 text-[11px] font-semibold text-[#0F52BA] hover:bg-[#0F52BA]/15"
                        >
                          <Link2 className="h-3 w-3" />
                          <span>Generate</span>
                        </button>
                      )}
                      {g.has_link && (
                        <button
                          type="button"
                          title="Regenerate link (revokes old link)"
                          onClick={() =>
                            runAction(() => adminApi.regenerateLink(g.guest_id), "New link generated; old link revoked.")
                          }
                          className="rounded-lg border border-[#C0C0C0]/80 p-1.5 text-[#07162F]/70 hover:bg-[#E7EBF2]"
                        >
                          <RefreshCw className="h-3.5 w-3.5" />
                        </button>
                      )}
                      <button
                        type="button"
                        title="Edit guest"
                        onClick={() => openEdit(g)}
                        className="rounded-lg border border-[#C0C0C0]/80 p-1.5 text-[#002366] hover:bg-[#E7EBF2]"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between text-xs text-[#07162F]/70">
          <span>
            Showing {(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, filtered.length)} of {filtered.length}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded-lg border border-[#C0C0C0] bg-white px-3 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded-lg border border-[#C0C0C0] bg-white px-3 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {/* Add / Edit Guest Modal */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#07162F]/60 p-4 backdrop-blur-xs">
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[#C0C0C0] bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-display text-2xl font-semibold text-[#002366]">
                {editing === "new" ? "Add Invited Guest" : `Edit ${editing.display_name}`}
              </h3>
              <button type="button" onClick={() => setEditing(null)} className="rounded-lg p-1 text-[#07162F]/60 hover:bg-[#E7EBF2]">
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={saveGuest} className="mt-5 space-y-4 text-xs">
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block font-semibold text-[#002366]">Title</label>
                  <select
                    value={form.title}
                    onChange={(e) => setForm({ ...form, title: e.target.value })}
                    className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-2.5 py-2"
                  >
                    <option value="">None</option>
                    {titles.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="col-span-2">
                  <label className="block font-semibold text-[#002366]">Full Name *</label>
                  <input
                    required
                    type="text"
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    placeholder="e.g. Amina Ndiaye (+1)"
                    className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-[#002366]">Phone Number (WhatsApp)</label>
                <input
                  type="text"
                  value={form.phone_number}
                  onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                  placeholder="+237 6 90 00 00 00"
                  className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
                />
              </div>

              <div className="flex flex-wrap gap-5 pt-1">
                <label className="flex items-center gap-2 font-medium text-[#002366]">
                  <input
                    type="checkbox"
                    checked={form.plus_one_allowed}
                    onChange={(e) => setForm({ ...form, plus_one_allowed: e.target.checked })}
                  />
                  Plus-One Allowed (+1)
                </label>
                {editing === "new" ? (
                  <label className="flex items-center gap-2 font-medium text-[#07162F]/75">
                    <input
                      type="checkbox"
                      checked={form.is_test}
                      onChange={(e) => setForm({ ...form, is_test: e.target.checked })}
                    />
                    Test Invitation (excluded from stats)
                  </label>
                ) : (
                  <label className="flex items-center gap-2 font-medium text-[#07162F]/75">
                    <input
                      type="checkbox"
                      checked={form.is_active}
                      onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
                    />
                    Active Guest
                  </label>
                )}
              </div>

              {editing !== "new" && (
                <div className="grid grid-cols-2 gap-3 rounded-xl border border-[#E7EBF2] bg-[#F7F9FC] p-3">
                  <div>
                    <label className="block font-semibold text-[#002366]">Manual RSVP Correction</label>
                    <select
                      value={form.rsvp_status}
                      onChange={(e) => setForm({ ...form, rsvp_status: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-[#C0C0C0] bg-white px-2.5 py-2"
                    >
                      <option value="Pending">Pending</option>
                      <option value="Confirmed">Confirmed</option>
                      <option value="Declined">Declined</option>
                    </select>
                  </div>
                  {form.plus_one_allowed && form.rsvp_status === "Confirmed" && (
                    <div>
                      <label className="block font-semibold text-[#002366]">Plus-One Status</label>
                      <select
                        value={form.plus_one_status}
                        onChange={(e) => setForm({ ...form, plus_one_status: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-[#C0C0C0] bg-white px-2.5 py-2"
                      >
                        <option value="Pending">Pending</option>
                        <option value="Confirmed">Confirmed</option>
                        <option value="Declined">Declined</option>
                      </select>
                    </div>
                  )}
                </div>
              )}

              <div>
                <label className="block font-semibold text-[#002366]">Admin Notes</label>
                <textarea
                  rows={2}
                  value={form.admin_notes}
                  onChange={(e) => setForm({ ...form, admin_notes: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditing(null)}
                  className="rounded-xl border border-[#C0C0C0] px-4 py-2 font-semibold text-[#07162F]/70"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#002366] px-5 py-2 font-semibold text-white hover:bg-[#0F52BA] disabled:opacity-50"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>{saving ? "Saving..." : "Save to Excel"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Bulk Import Modal */}
      {importOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#07162F]/60 p-4 backdrop-blur-xs">
          <div className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-[#C0C0C0] bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-display text-2xl font-semibold text-[#002366]">
                Bulk Guest Import (Excel / CSV)
              </h3>
              <button
                type="button"
                onClick={() => {
                  setImportOpen(false);
                  setPreview(null);
                }}
                className="rounded-lg p-1 text-[#07162F]/60 hover:bg-[#E7EBF2]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E7EBF2] bg-[#F7F9FC] p-4 text-xs">
              <p className="text-[#07162F]/75">
                Upload an <strong>.xlsx</strong> or <strong>.csv</strong> with columns: Title, Full Name, Phone Number, Plus One Allowed. Names ending in <code>(+1)</code> automatically enable plus-one permission.
              </p>
              <a
                href="/api/v1/admin/export/import-template"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#002366]/30 bg-white px-3 py-1.5 font-semibold text-[#002366] hover:bg-[#E7EBF2]"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Download Template</span>
              </a>
            </div>

            <div className="mt-4">
              <input
                type="file"
                accept=".xlsx,.csv"
                disabled={importing}
                onChange={handleImportFile}
                className="block w-full text-xs text-[#07162F] file:mr-4 file:rounded-xl file:border-0 file:bg-[#002366] file:px-4 file:py-2 file:text-xs file:font-semibold file:text-white hover:file:bg-[#0F52BA]"
              />
            </div>

            {preview && (
              <div className="mt-5 space-y-4">
                <div className="flex flex-wrap gap-3 text-xs">
                  <span className="rounded-full bg-[#002366]/10 px-3 py-1 font-semibold text-[#002366]">
                    Total: {preview.total_rows}
                  </span>
                  <span className="rounded-full bg-emerald-50 px-3 py-1 font-semibold text-emerald-700">
                    Valid: {preview.valid_rows}
                  </span>
                  <span className="rounded-full bg-red-50 px-3 py-1 font-semibold text-red-700">
                    Errors: {preview.error_rows}
                  </span>
                  <span className="rounded-full bg-amber-50 px-3 py-1 font-semibold text-amber-800">
                    Warnings: {preview.warning_rows}
                  </span>
                </div>

                <div className="max-h-64 overflow-y-auto rounded-xl border border-[#E7EBF2]">
                  <table className="w-full text-left text-xs">
                    <thead className="sticky top-0 bg-[#F7F9FC] text-[10px] uppercase text-[#002366]">
                      <tr>
                        <th className="p-2">Include</th>
                        <th className="p-2">Name</th>
                        <th className="p-2">Phone</th>
                        <th className="p-2">+1</th>
                        <th className="p-2">Validation</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E7EBF2]">
                      {preview.rows.map((r, idx) => (
                        <tr key={r.row_number} className={r.errors.length ? "bg-red-50/50" : ""}>
                          <td className="p-2">
                            <input
                              type="checkbox"
                              disabled={r.errors.length > 0}
                              checked={r.include}
                              onChange={(e) => {
                                const next = [...preview.rows];
                                next[idx] = { ...r, include: e.target.checked };
                                setPreview({ ...preview, rows: next });
                              }}
                            />
                          </td>
                          <td className="p-2 font-medium text-[#002366]">
                            {r.title ? `${r.title} ` : ""}
                            {r.full_name}
                          </td>
                          <td className="p-2">{r.phone_number || "—"}</td>
                          <td className="p-2">{r.plus_one_allowed ? "Yes" : "No"}</td>
                          <td className="p-2">
                            {r.errors.map((err) => (
                              <p key={err} className="text-red-700">
                                {err}
                              </p>
                            ))}
                            {r.warnings.map((w) => (
                              <p key={w} className="text-amber-700">
                                {w}
                              </p>
                            ))}
                            {!r.errors.length && !r.warnings.length && (
                              <span className="text-emerald-700">Ready</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                  <label className="flex items-center gap-2 text-xs text-[#002366]">
                    <input
                      type="checkbox"
                      disabled={!preview.sample_approved}
                      checked={importGenLinks}
                      onChange={(e) => setImportGenLinks(e.target.checked)}
                    />
                    Generate secure invitation links immediately
                    {!preview.sample_approved && (
                      <span className="text-[#07162F]/50">(approve sample first)</span>
                    )}
                  </label>
                  <button
                    type="button"
                    disabled={importing}
                    onClick={handleCommitImport}
                    className="rounded-xl bg-[#002366] px-5 py-2 text-xs font-semibold text-white hover:bg-[#0F52BA] disabled:opacity-50"
                  >
                    {importing ? "Importing..." : "Import Selected Guests"}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
