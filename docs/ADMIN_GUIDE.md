# Royal Seventeen — Administrator User Guide

This guide explains how to manage invitations, guests, RSVPs, the wishlist, and Excel reports from `/admin` without any technical knowledge.

---

## 1. Signing In

1. Open `https://your-domain/admin` in your browser (phone or computer).
2. Enter your administrator username and password.
3. For security, sessions expire automatically after inactivity. Use **Sign Out** when finished on a shared device.

---

## 2. Reviewing the Sample Invitation First

Before generating real guest links:

1. On the **Overview** tab, click **Preview Sample** to open the test invitation for **Miss Sophia Example** (`+1` enabled).
2. Test the envelope animation, wording, date/time/venue, Chic en Blanc section, countdown, RSVP buttons, plus-one prompt, and wishlist page.
3. Note: Responses on test invitations **never** affect your real attendance totals.
4. Once you are happy with the design and wording, click **Approve Sample** on the Overview tab. This unlocks production link generation.
5. When you are ready for guests to open their links, click **Publish Live**.

---

## 3. Adding & Importing Guests

Go to the **Guests** tab:

- **Add a single guest**: Click **Add Guest**, pick a title (`Miss`, `Mr`, `Mrs`, `Mme`, `M.`, `Dr`, etc.), enter the full name, optional WhatsApp phone number, and tick **Plus-One Allowed (+1)** if applicable.
- **Bulk import from Excel or CSV**:
  1. Click **Import Excel / CSV** and download the **Guest List Import Template** (`.xlsx`).
  2. Fill in `Title`, `Full Name`, `Phone Number`, and `Plus One Allowed` (`Yes`/`No`).
  3. Names ending in `(+1)` automatically enable Plus-One Allowed and strip `(+1)` from the displayed guest name.
  4. Upload the file, inspect the validation preview (duplicate names are flagged as warnings and never auto-merged), and click **Import Selected Guests**.

---

## 4. Generating & Sharing Invitations via WhatsApp

1. Click **Generate Missing Links** (or the link icon on a single guest) to create unique, unguessable invitation links.
2. Click the green **WhatsApp** icon next to a guest to open WhatsApp with their personalised invitation message pre-filled.
3. After sending the message in WhatsApp, click the **Mark as Sent** (paper plane) button so your dashboard accurately tracks *Invitations Sent* vs *Not Yet Sent*.
4. You can also click **Links Excel** to download a spreadsheet of every guest's name, link, and pre-formatted WhatsApp message.
5. If a link is forwarded by mistake, click **Regenerate Link** (which immediately revokes the old link and issues a new one) or **Revoke Link**.

---

## 5. Monitoring Attendance & Excel Workbook

- The **Overview** tab updates automatically every 15 seconds with live counts and 4 charts.
- Every change is immediately saved to **`Birthday_Management.xlsx`** on the server.
- Go to **Reports & Backups** (or click **Excel Workbook** in the top bar) to download:
  - `Birthday_Management.xlsx` (all 7 worksheets, live Excel formulas, tables, filters, and charts)
  - Confirmed Attendees Report (`.xlsx`)
  - Pending Invitations Report (`.xlsx`)
  - Declined Invitations Report (`.xlsx`)
  - Personalised Invitation Links (`.xlsx`)

---

## 6. Managing the Wishlist & Event Settings

- **Wishlist tab**: Add gift ideas with category, priority, description, optional estimated price, image URL (`https://`), and purchase link (`https://`). Use the up/down arrows to reorder items, the eye icon to hide/show items, or the trash icon to delete sample items before launch.
- **Event Settings tab**: Update the celebrant's name, date/time/timezone, venue, verified Google Maps directions URL, dress code text, RSVP deadline, WhatsApp message template, and optional celebrant portrait photo.
