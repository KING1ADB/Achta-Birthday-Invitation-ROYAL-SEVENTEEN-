import type {
  ActivityLogEntry,
  AdminGuest,
  AdminUser,
  AdminWishlistItem,
  BackupEntry,
  DashboardResponse,
  ImportPreviewResponse,
  PublicInvitationResponse,
  PublicWishlistResponse,
  RsvpHistoryEntry,
  RsvpSubmitResponse,
} from "../types/api";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

let csrfToken = "";

export function setCsrfToken(token: string) {
  csrfToken = token;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const method = (init.method || "GET").toUpperCase();
  if (!(init.body instanceof FormData) && method !== "GET" && method !== "HEAD" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (csrfToken && method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRF-Token", csrfToken);
  }
  const res = await fetch(path, {
    ...init,
    headers,
    credentials: "same-origin",
  });
  if (!res.ok) {
    let code = "request_failed";
    let message = "Something went wrong. Please try again.";
    try {
      const data = await res.json();
      if (data?.error) {
        code = data.error.code || code;
        message = data.error.message || message;
      }
    } catch {
      // keep fallback
    }
    throw new ApiError(res.status, code, message);
  }
  return res.json() as Promise<T>;
}

// ------------------------------------------------------------------ Public
export const publicApi = {
  getInvitation: (token: string) =>
    request<PublicInvitationResponse>(`/api/v1/invitations/${encodeURIComponent(token)}`),

  recordOpen: (token: string) =>
    request<{ recorded: boolean }>(`/api/v1/invitations/${encodeURIComponent(token)}/open`, {
      method: "POST",
    }),

  submitRsvp: (
    token: string,
    payload: {
      response?: "yes" | "no";
      plus_one?: "yes" | "no";
      plus_one_name?: string;
      request_id: string;
    },
  ) =>
    request<RsvpSubmitResponse>(`/api/v1/invitations/${encodeURIComponent(token)}/rsvp`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getWishlist: (token: string) =>
    request<PublicWishlistResponse>(`/api/v1/invitations/${encodeURIComponent(token)}/wishlist`),
};

// ------------------------------------------------------------------ Admin
export const adminApi = {
  me: () => request<AdminUser>("/api/v1/admin/me"),

  login: async (username: string, password: string) => {
    const user = await request<AdminUser>("/api/v1/admin/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    setCsrfToken(user.csrf_token);
    return user;
  },

  logout: async () => {
    await request("/api/v1/admin/logout", { method: "POST" });
    setCsrfToken("");
  },

  changePassword: (current_password: string, new_password: string) =>
    request<{ updated: boolean }>("/api/v1/admin/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password, new_password }),
    }),

  dashboard: () => request<DashboardResponse>("/api/v1/admin/dashboard"),

  listGuests: () =>
    request<{ guests: AdminGuest[]; titles: string[]; sample_approved: boolean }>("/api/v1/admin/guests"),

  createGuest: (payload: {
    title: string;
    full_name: string;
    phone_number?: string;
    plus_one_allowed?: boolean;
    admin_notes?: string;
    is_test?: boolean;
  }) =>
    request<AdminGuest>("/api/v1/admin/guests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateGuest: (guestId: string, payload: Record<string, unknown>) =>
    request<AdminGuest>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteGuest: (guestId: string) =>
    request<{ deleted: boolean }>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}`, {
      method: "DELETE",
    }),

  regenerateLink: (guestId: string) =>
    request<AdminGuest>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}/regenerate-link`, {
      method: "POST",
    }),

  revokeLink: (guestId: string) =>
    request<AdminGuest>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}/revoke-link`, {
      method: "POST",
    }),

  markSent: (guestId: string, sent = true) =>
    request<AdminGuest>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}/mark-sent`, {
      method: "POST",
      body: JSON.stringify({ sent }),
    }),

  resetTestGuest: (guestId: string) =>
    request<AdminGuest>(`/api/v1/admin/guests/${encodeURIComponent(guestId)}/reset-test`, {
      method: "POST",
    }),

  bulkGenerateLinks: (guest_ids?: string[]) =>
    request<{ generated: number }>("/api/v1/admin/guests/bulk-links", {
      method: "POST",
      body: JSON.stringify({ guest_ids: guest_ids ?? null }),
    }),

  previewImport: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ImportPreviewResponse>("/api/v1/admin/guests/import/preview", {
      method: "POST",
      body: fd,
    });
  },

  commitImport: (payload: {
    rows: Array<{
      title: string;
      full_name: string;
      phone_number: string;
      plus_one_allowed: boolean;
      include: boolean;
    }>;
    generate_links: boolean;
  }) =>
    request<{ imported: number; guest_ids: string[] }>("/api/v1/admin/guests/import", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createSample: () => request<AdminGuest>("/api/v1/admin/sample", { method: "POST" }),

  setSampleApproved: (approved: boolean) =>
    request<{ sample_approved: boolean; published: boolean }>(
      `/api/v1/admin/flags/sample-approved?approved=${approved}`,
      { method: "POST" },
    ),

  setPublished: (published: boolean) =>
    request<{ sample_approved: boolean; published: boolean }>(
      `/api/v1/admin/flags/published?published=${published}`,
      { method: "POST" },
    ),

  rsvpHistory: () => request<{ history: RsvpHistoryEntry[] }>("/api/v1/admin/rsvp-history"),

  activityLogs: () => request<{ logs: ActivityLogEntry[] }>("/api/v1/admin/activity-logs"),

  wishlist: () =>
    request<{ items: AdminWishlistItem[]; categories: string[] }>("/api/v1/admin/wishlist"),

  createWishlistItem: (payload: Record<string, unknown>) =>
    request<{ id: string }>("/api/v1/admin/wishlist", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateWishlistItem: (id: string, payload: Record<string, unknown>) =>
    request<{ id: string }>(`/api/v1/admin/wishlist/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteWishlistItem: (id: string) =>
    request<{ deleted: boolean }>(`/api/v1/admin/wishlist/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),

  reorderWishlist: (item_ids: string[]) =>
    request<{ reordered: boolean }>("/api/v1/admin/wishlist/reorder", {
      method: "POST",
      body: JSON.stringify({ item_ids }),
    }),

  getSettings: () =>
    request<{
      values: Record<string, string>;
      descriptions: Record<string, string>;
      computed: { start_iso: string; date_display: string; time_display: string; has_portrait: boolean };
    }>("/api/v1/admin/settings"),

  updateSettings: (values: Record<string, string>) =>
    request("/api/v1/admin/settings", {
      method: "PATCH",
      body: JSON.stringify({ values }),
    }),

  uploadPortrait: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ filename: string; has_portrait: boolean }>("/api/v1/admin/settings/portrait", {
      method: "POST",
      body: fd,
    });
  },

  deletePortrait: () =>
    request<{ has_portrait: boolean }>("/api/v1/admin/settings/portrait", { method: "DELETE" }),

  createBackup: (reason: "manual" | "before-edit" | "before-publish" = "manual") =>
    request<BackupEntry>(`/api/v1/admin/backup?reason=${reason}`, { method: "POST" }),

  listBackups: () => request<{ backups: BackupEntry[] }>("/api/v1/admin/backups"),

  restoreBackup: (name: string) =>
    request<{ restored: string }>(`/api/v1/admin/backups/${encodeURIComponent(name)}/restore`, {
      method: "POST",
    }),
};
