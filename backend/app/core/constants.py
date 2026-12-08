"""Domain constants shared by the storage layer, API and workbook builder."""

from __future__ import annotations

YES = "Yes"
NO = "No"

RSVP_PENDING = "Pending"
RSVP_CONFIRMED = "Confirmed"
RSVP_DECLINED = "Declined"
RSVP_VALUES = (RSVP_PENDING, RSVP_CONFIRMED, RSVP_DECLINED)

PLUS_NA = "Not Applicable"
PLUS_PENDING = "Pending"
PLUS_CONFIRMED = "Confirmed"
PLUS_DECLINED = "Declined"
PLUS_VALUES = (PLUS_NA, PLUS_PENDING, PLUS_CONFIRMED, PLUS_DECLINED)

INV_NOT_SENT = "Not Sent"
INV_SENT = "Sent"
INVITATION_VALUES = (INV_NOT_SENT, INV_SENT)

DEFAULT_TITLES = ("Miss", "Mr", "Mrs", "Ms", "Mme", "Mlle", "M.", "Dr", "Pr")

WISH_PRIORITIES = ("High", "Medium", "Low")
WISH_AVAILABILITY = ("Available", "Reserved", "Received")
WISH_CATEGORIES = ("Fashion", "Beauty", "Accessories", "Electronics", "Experiences", "Books", "Other")

ADMIN_ROLES = ("Owner", "Administrator", "Viewer")
ADMIN_STATUSES = ("Active", "Disabled")

SOURCE_INVITATION = "Invitation"
SOURCE_ADMIN = "Admin Correction"
SOURCE_SYSTEM = "System"

# ---- Worksheet names (ordered) -------------------------------------------------
SHEET_DASHBOARD = "Attendance_Dashboard"
SHEET_GUESTS = "Guests"
SHEET_HISTORY = "RSVP_History"
SHEET_WISHLIST = "Wishlist"
SHEET_SETTINGS = "Event_Settings"
SHEET_LOGS = "Activity_Logs"
SHEET_ADMINS = "Administrators"

GUEST_COLUMNS = (
    "Guest_ID",
    "Title",
    "Full_Name",
    "Display_Name",
    "Phone_Number",
    "Plus_One_Allowed",
    "Invitation_Token_Hash",
    "Invitation_Link_Encrypted",
    "Invitation_Status",
    "Invitation_Sent_At",
    "RSVP_Status",
    "Plus_One_Status",
    "Plus_One_Name",
    "Confirmed_Attendees",
    "First_Opened_At",
    "Last_Opened_At",
    "Open_Count",
    "RSVP_Submitted_At",
    "Last_Updated_At",
    "Admin_Notes",
    "Is_Active",
    "Is_Test",
)

HISTORY_COLUMNS = (
    "Response_ID",
    "Guest_ID",
    "Guest_Name",
    "Previous_RSVP",
    "New_RSVP",
    "Previous_Plus_One_Status",
    "New_Plus_One_Status",
    "Response_Date",
    "Response_Time",
    "Submission_Source",
    "Request_ID",
)

WISHLIST_COLUMNS = (
    "Item_ID",
    "Item_Name",
    "Category",
    "Description",
    "Estimated_Price",
    "Currency",
    "Image_URL",
    "Purchase_URL",
    "Priority",
    "Display_Order",
    "Availability",
    "Is_Visible",
    "Created_At",
    "Updated_At",
)

SETTINGS_COLUMNS = ("Setting_Key", "Setting_Value", "Description")

LOG_COLUMNS = ("Log_ID", "Timestamp", "Action", "Guest_ID", "Description", "Performed_By", "Result")

ADMIN_COLUMNS = ("Admin_ID", "Display_Name", "Username", "Role", "Account_Status", "Created_At", "Last_Login_At")

MAX_ACTIVITY_LOGS = 5000

DEFAULT_WHATSAPP_TEMPLATE = (
    "Hello {guest_name},\n\n"
    "You are specially invited to celebrate my {age_ordinal} birthday on {event_date}, at {event_time}.\n\n"
    "Please open your personalised invitation using the link below and kindly confirm your attendance.\n\n"
    "{invitation_link}\n\n"
    "I look forward to celebrating this special day with you!"
)

# (key, default value, description). Order is preserved in the worksheet.
SETTINGS_SPEC: tuple[tuple[str, str, str], ...] = (
    ("Celebrant_Name", "Achta", "Name of the birthday celebrant shown on the invitation (please confirm spelling)."),
    ("Birthday_Age", "17", "Age being celebrated."),
    ("Event_Title", "Royal Seventeen", "Main celebration title."),
    ("Event_Subtitle", "A Celebration in Blue & Silver", "Theme line shown under the title."),
    ("Event_Date", "2026-12-21", "Event date in YYYY-MM-DD format."),
    ("Event_Time", "14:30", "Event start time in 24-hour HH:MM format."),
    ("Event_Timezone", "Africa/Douala", "IANA timezone of the event (Africa/Douala = UTC+1)."),
    ("Venue", "Sky View Lounge, The Canteen\u2019s Corporate", "Venue name. Text after the first comma is shown as a second line."),
    ("Dress_Code", "Chic en Blanc", "Dress code title."),
    (
        "Dress_Code_Description",
        "Dress to impress in elegant white. Think crisp tailoring, flowing fabrics and refined silhouettes "
        "in white, ivory or soft pearl, finished with a touch of silver.",
        "Explanation of the dress code shown in the dress code section.",
    ),
    ("Invitation_Exclusive_Text", "This invitation is exclusively reserved for {guest_name}.", "Personalised line. {guest_name} is replaced automatically."),
    (
        "Invitation_Message",
        "Join me for an afternoon of joy and celebration. Your presence will make my day even more special.",
        "Main invitation message.",
    ),
    ("RSVP_Question", "Will you be joining me for this special celebration?", "RSVP question."),
    ("RSVP_Yes_Message", "Thank you for confirming! I cannot wait to celebrate this special day with you.", "Message after a YES response."),
    ("RSVP_No_Message", "Thank you for letting me know. You will be missed, but I truly appreciate your response.", "Message after a NO response."),
    ("Plus_One_Question", "Your invitation includes one additional guest. Will your plus-one be attending?", "Question shown to plus-one eligible guests."),
    ("RSVP_Deadline", "2026-12-19T23:59:00+01:00", "Last moment guests can submit or change their RSVP (ISO 8601 with offset)."),
    ("Invitation_Link_Expiry", "2027-01-31T23:59:00+01:00", "Invitation links stop working after this moment (ISO 8601 with offset)."),
    ("Venue_Directions_URL", "", "Map/directions link for the venue (https:// only)."),
    ("Directions_Verified", "No", "Set to Yes only after the directions link has been checked. The button stays hidden until then."),
    ("Contact_Information", "", "Optional contact information shown at the bottom of the invitation."),
    (
        "Countdown_Completion_Message",
        "Happy 17th Birthday! The moment we have all been waiting for is finally here. Let the celebration begin!",
        "Message replacing the countdown when the event starts.",
    ),
    ("Website_Title", "Royal Seventeen \u2014 A Celebration in Blue & Silver", "Browser tab title."),
    ("WhatsApp_Template", DEFAULT_WHATSAPP_TEMPLATE, "WhatsApp message. Placeholders: {guest_name} {invitation_link} {event_date} {event_time} {celebrant_name} {venue} {age_ordinal}."),
    ("Celebrant_Photo", "", "Reference to the uploaded celebrant portrait (managed by the admin dashboard)."),
    ("Publication_Status", "Draft", "Draft = only test invitations open. Published = all active invitations open."),
    ("Sample_Approved", "No", "Production invitation links can only be generated after the sample invitation is approved."),
    ("Guest_Titles", ", ".join(DEFAULT_TITLES), "Comma-separated list of allowed guest titles."),
    ("Default_Country_Code", "237", "Country calling code added to local phone numbers (237 = Cameroon)."),
)

SETTINGS_DEFAULTS = {key: value for key, value, _ in SETTINGS_SPEC}
SETTINGS_DESCRIPTIONS = {key: desc for key, _, desc in SETTINGS_SPEC}
