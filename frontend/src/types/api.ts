export type RsvpStatus = "Pending" | "Confirmed" | "Declined";
export type PlusOneStatus = "Not Applicable" | "Pending" | "Confirmed" | "Declined";
export type InvitationStatus = "Not Sent" | "Sent";
export type WishPriority = "High" | "Medium" | "Low";
export type WishAvailability = "Available" | "Reserved" | "Received";

export interface PublicGuest {
  title: string;
  full_name: string;
  display_name: string;
  plus_one_allowed: boolean;
  rsvp_status: RsvpStatus;
  plus_one_status: PlusOneStatus;
  plus_one_name: string;
  is_test: boolean;
}

export interface PublicInvitationResponse {
  guest: PublicGuest;
  event: {
    celebrant_name: string;
    age: number;
    age_ordinal: string;
    title: string;
    subtitle: string;
    start_iso: string;
    timezone: string;
    date_display: string;
    time_display: string;
    venue: string;
    venue_name: string;
    venue_detail: string;
    dress_code: string;
    dress_code_description: string;
    directions_url: string | null;
    contact_information: string;
    has_portrait: boolean;
    website_title: string;
  };
  texts: {
    exclusive: string;
    exclusive_template: string;
    message: string;
    rsvp_question: string;
    rsvp_yes: string;
    rsvp_no: string;
    plus_one_question: string;
    countdown_complete: string;
  };
  rsvp: {
    open: boolean;
    deadline_iso: string | null;
  };
  server_time: string;
}

export interface RsvpSubmitResponse {
  guest: PublicGuest;
  message: string;
  replayed: boolean;
  changed: boolean;
  saved: boolean;
}

export interface WishlistItemPublic {
  id: string;
  name: string;
  category: string;
  description: string;
  estimated_price: number | null;
  currency: string;
  image_url: string | null;
  purchase_url: string | null;
  priority: WishPriority;
  availability: WishAvailability;
}

export interface PublicWishlistResponse {
  guest: { display_name: string };
  celebrant_name: string;
  items: WishlistItemPublic[];
}

export interface AdminUser {
  username: string;
  display_name: string;
  csrf_token: string;
}

export interface DashboardStats {
  total_registered: number;
  invitations_sent: number;
  invitations_not_sent: number;
  confirmed: number;
  declined: number;
  pending: number;
  sent_awaiting: number;
  plus_ones_permitted: number;
  plus_ones_confirmed: number;
  plus_ones_declined: number;
  plus_ones_pending: number;
  total_attendees: number;
  response_rate: number;
  confirmation_rate: number;
  links_generated: number;
  invitations_opened: number;
}

export interface DashboardResponse {
  stats: DashboardStats;
  breakdown: Record<RsvpStatus, number>;
  timeline: Array<{ date: string; Confirmed: number; Declined: number; Pending: number }>;
  recent: Array<{
    response_id: string;
    guest_name: string;
    new_rsvp: RsvpStatus;
    new_plus_one: PlusOneStatus;
    timestamp: string;
    source: string;
    is_test: boolean;
  }>;
  launch: {
    sample_created: boolean;
    sample_approved: boolean;
    published: boolean;
    links_generated: number;
    registered: number;
  };
  event: {
    start_iso: string;
    rsvp_deadline_iso: string | null;
    rsvp_open: boolean;
    celebrant_name: string;
    title: string;
  };
  workbook: {
    exists: boolean;
    size: number;
    last_saved_at: string | null;
  };
  change_counter: number;
  server_time: string;
}

export interface AdminGuest {
  guest_id: string;
  title: string;
  full_name: string;
  display_name: string;
  phone_number: string;
  plus_one_allowed: boolean;
  invitation_status: InvitationStatus;
  invitation_sent_at: string | null;
  rsvp_status: RsvpStatus;
  plus_one_status: PlusOneStatus;
  plus_one_name: string;
  confirmed_attendees: number;
  first_opened_at: string | null;
  last_opened_at: string | null;
  open_count: number;
  rsvp_submitted_at: string | null;
  last_updated_at: string | null;
  admin_notes: string;
  is_active: boolean;
  is_test: boolean;
  has_link: boolean;
  invitation_link: string | null;
  whatsapp_message: string | null;
  whatsapp_url: string | null;
}

export interface AdminWishlistItem extends WishlistItemPublic {
  display_order: number;
  is_visible: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface ImportPreviewRow {
  row_number: number;
  title: string;
  full_name: string;
  phone_number: string;
  plus_one_allowed: boolean;
  marker_detected: boolean;
  errors: string[];
  warnings: string[];
  include: boolean;
}

export interface ImportPreviewResponse {
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  warning_rows: number;
  sample_approved: boolean;
  rows: ImportPreviewRow[];
}

export interface BackupEntry {
  name: string;
  created_at: string;
  size: number;
  reason: string;
}

export interface RsvpHistoryEntry {
  response_id: string;
  guest_id: string;
  guest_name: string;
  previous_rsvp: string;
  new_rsvp: string;
  previous_plus_one: string;
  new_plus_one: string;
  timestamp: string;
  source: string;
  is_test: boolean;
}

export interface ActivityLogEntry {
  log_id: string;
  timestamp: string;
  action: string;
  guest_id: string;
  description: string;
  performed_by: string;
  result: string;
}
