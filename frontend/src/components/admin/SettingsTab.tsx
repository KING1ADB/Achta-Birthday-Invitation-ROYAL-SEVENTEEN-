import React, { useEffect, useState } from "react";
import { ImagePlus, KeyRound, Save, Trash2 } from "lucide-react";
import { adminApi, ApiError } from "../../services/api";

interface SettingsTabProps {
  onChanged: () => Promise<void>;
  notify: (msg: string, isError?: boolean) => void;
}

const SETTING_FIELDS: Array<{ key: string; label: string; multiline?: boolean }> = [
  { key: "Celebrant_Name", label: "Celebrant Name" },
  { key: "Birthday_Age", label: "Birthday Age" },
  { key: "Event_Title", label: "Event Title" },
  { key: "Event_Subtitle", label: "Theme Subtitle" },
  { key: "Event_Date", label: "Event Date (YYYY-MM-DD)" },
  { key: "Event_Time", label: "Event Time (24h HH:MM)" },
  { key: "Event_Timezone", label: "Event Timezone (IANA)" },
  { key: "Venue", label: "Venue" },
  { key: "Venue_Directions_URL", label: "Venue Directions URL (https://)" },
  { key: "Directions_Verified", label: "Directions Verified (Yes / No)" },
  { key: "Dress_Code", label: "Dress Code Title" },
  { key: "Dress_Code_Description", label: "Dress Code Description", multiline: true },
  { key: "RSVP_Deadline", label: "RSVP Deadline (ISO 8601)" },
  { key: "Invitation_Link_Expiry", label: "Link Expiry (ISO 8601)" },
  { key: "Invitation_Exclusive_Text", label: "Personalised Exclusive Line" },
  { key: "Invitation_Message", label: "Invitation Message", multiline: true },
  { key: "Countdown_Completion_Message", label: "Countdown Zero Message", multiline: true },
  { key: "WhatsApp_Template", label: "WhatsApp Message Template", multiline: true },
  { key: "Guest_Titles", label: "Allowed Guest Titles (comma separated)" },
  { key: "Contact_Information", label: "Footer Contact Information", multiline: true },
  { key: "Website_Title", label: "Browser Page Title" },
];

export const SettingsTab: React.FC<SettingsTabProps> = ({ onChanged, notify }) => {
  const [values, setValues] = useState<Record<string, string>>({});
  const [hasPortrait, setHasPortrait] = useState(false);
  const [portraitBust, setPortraitBust] = useState(Date.now());
  const [saving, setSaving] = useState(false);
  const [pwForm, setPwForm] = useState({ current: "", next: "" });

  const load = async () => {
    try {
      const res = await adminApi.getSettings();
      setValues(res.values);
      setHasPortrait(res.computed.has_portrait);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load settings.", true);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload: Record<string, string> = {};
      for (const f of SETTING_FIELDS) {
        if (values[f.key] !== undefined) payload[f.key] = values[f.key];
      }
      await adminApi.updateSettings(payload);
      await onChanged();
      notify("Event settings saved to Excel.");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not save settings.", true);
    } finally {
      setSaving(false);
    }
  };

  const uploadPortrait = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await adminApi.uploadPortrait(file);
      setHasPortrait(true);
      setPortraitBust(Date.now());
      notify("Celebrant portrait uploaded.");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Upload failed.", true);
    } finally {
      e.target.value = "";
    }
  };

  const removePortrait = async () => {
    try {
      await adminApi.deletePortrait();
      setHasPortrait(false);
      notify("Celebrant portrait removed.");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Remove failed.", true);
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await adminApi.changePassword(pwForm.current, pwForm.next);
      setPwForm({ current: "", next: "" });
      notify("Administrator password updated.");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not change password.", true);
    }
  };

  return (
    <div className="space-y-6">
      {/* Celebrant Portrait */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <h3 className="font-display text-2xl font-semibold text-[#002366]">Optional Celebrant Portrait</h3>
        <p className="mt-1 text-xs text-[#07162F]/65">
          Upload an approved portrait (JPEG, PNG or WebP, max 2 MB). It is automatically compressed to WebP and stripped of EXIF metadata.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-4">
          {hasPortrait && (
            <img
              src={`/api/v1/admin/settings/portrait?t=${portraitBust}`}
              alt="Celebrant portrait preview"
              className="h-20 w-20 rounded-full border-2 border-[#C0C0C0] object-cover"
            />
          )}
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-[#002366] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0F52BA]">
            <ImagePlus className="h-4 w-4" />
            <span>{hasPortrait ? "Replace Portrait" : "Upload Portrait"}</span>
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={uploadPortrait} className="hidden" />
          </label>
          {hasPortrait && (
            <button
              type="button"
              onClick={removePortrait}
              className="inline-flex items-center gap-1.5 rounded-xl border border-red-200 px-3.5 py-2 text-xs font-semibold text-red-600 hover:bg-red-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              <span>Remove</span>
            </button>
          )}
        </div>
      </div>

      {/* Editable Settings Form */}
      <form onSubmit={saveSettings} className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-display text-2xl font-semibold text-[#002366]">Event Settings (Excel)</h3>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#002366] px-5 py-2 text-xs font-semibold text-white hover:bg-[#0F52BA] disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            <span>{saving ? "Saving..." : "Save Settings"}</span>
          </button>
        </div>

        <div className="mt-5 grid gap-4 text-xs sm:grid-cols-2">
          {SETTING_FIELDS.map((field) => (
            <div key={field.key} className={field.multiline ? "sm:col-span-2" : ""}>
              <label className="block font-semibold text-[#002366]">{field.label}</label>
              {field.multiline ? (
                <textarea
                  rows={3}
                  value={values[field.key] ?? ""}
                  onChange={(e) => setValues({ ...values, [field.key]: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
                />
              ) : (
                <input
                  type="text"
                  value={values[field.key] ?? ""}
                  onChange={(e) => setValues({ ...values, [field.key]: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
                />
              )}
            </div>
          ))}
        </div>
      </form>

      {/* Change Admin Password */}
      <form onSubmit={changePassword} className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-6 shadow-sm">
        <h3 className="font-display text-2xl font-semibold text-[#002366]">Administrator Password</h3>
        <p className="mt-1 text-xs text-[#07162F]/65">
          Use at least 12 characters mixing uppercase, lowercase, digits and symbols.
        </p>
        <div className="mt-4 grid gap-3 text-xs sm:grid-cols-3">
          <input
            required
            type="password"
            placeholder="Current password"
            value={pwForm.current}
            onChange={(e) => setPwForm({ ...pwForm, current: e.target.value })}
            className="rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
          <input
            required
            type="password"
            minLength={12}
            placeholder="New password (12+ chars)"
            value={pwForm.next}
            onChange={(e) => setPwForm({ ...pwForm, next: e.target.value })}
            className="rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#07162F] px-4 py-2 font-semibold text-white hover:bg-[#002366]"
          >
            <KeyRound className="h-4 w-4" />
            <span>Update Password</span>
          </button>
        </div>
      </form>
    </div>
  );
};
