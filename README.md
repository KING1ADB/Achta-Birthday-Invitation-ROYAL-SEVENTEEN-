# Royal Seventeen — A Celebration in Blue & Silver

A luxury, personalised 17th birthday invitation and automated Excel-backed attendance management system.

## Key Features

- **Luxury Blue & Silver Visual Identity**: Royal Blue (`#002366`), Deep Navy (`#07162F`), Sapphire (`#0F52BA`), Metallic Silver (`#C0C0C0`), Platinum (`#E7EBF2`), and Pure White (`#FFFFFF`) with custom blue-agate SVG mineral textures, silver foil accents, and Cormorant Garamond / Montserrat / Pinyon Script typography.
- **Coordinated 3D Envelope Opening**: Full-screen royal-blue envelope with metallic silver wax seal, 3D flap animation, rising personalised card, keyboard support, skip button, and `prefers-reduced-motion` support.
- **Personalised Bearer-Token Invitations**: 256-bit cryptographically secure tokens (`/invite/{token}` and `/invite/{token}/wishlist`), HMAC-SHA256 hashed lookup, Fernet-encrypted link recovery for host sharing, and instant revocation/regeneration.
- **Live Server-Synced Countdown**: Real-time countdown to `2026-12-21T14:30:00+01:00` (`Africa/Douala`) with celebratory zero-state transition.
- **Real RSVP & Conditional Plus-One Engine**: Idempotent RSVP submission, independent primary & plus-one tracking, strict backend validation, automatic plus-one reset when changing YES → NO or revoking permission.
- **Central Microsoft Excel Workbook (`Birthday_Management.xlsx`)**:
  - 7 styled worksheets: `Attendance_Dashboard`, `Guests`, `RSVP_History`, `Wishlist`, `Event_Settings`, `Activity_Logs`, `Administrators`.
  - Genuine Excel formulas (`COUNTIFS`, `SUM`, `IF`, `IFERROR`, structured table references), data validation, conditional formatting, and native Excel charts.
  - Serialised read-modify-write locking, atomic file replacement, integrity verification before swap, automatic crash recovery, and timestamped backups.
- **Secure Host Dashboard (`/admin`)**: Argon2id password hashing stored outside Excel, HttpOnly session cookies, CSRF tokens, rate limiting, formula-injection protection, 9 live KPI cards, 4 charts, bulk Excel/CSV guest import with `(+1)` detection, WhatsApp sharing, wishlist manager, event settings editor, and one-click Excel report exports.

---

## Project Structure

```text
royal-seventeen/
├── backend/
│   ├── app/
│   │   ├── api/         # Public & Admin REST routers + dependencies
│   │   ├── core/        # Configuration, constants, error definitions
│   │   ├── schemas/     # Pydantic request validation schemas
│   │   ├── security/    # Tokens, Argon2id passwords, sessions, CSRF, rate limiter, headers
│   │   ├── services/    # ExcelStore, WorkbookBuilder, WorkbookLoader, Domain, Importer, Exporter, Uploads
│   │   ├── utils/       # Text cleaning, phone normalisation, date/time helpers
│   │   ├── cli.py       # DevOps CLI (secrets, admin, verify, backup, restore, purge)
│   │   └── main.py      # FastAPI app factory & SPA serving
│   ├── tests/           # Pytest suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── animations/  # 3D EnvelopeExperience
│   │   ├── components/  # AgateBackdrop, SilverDivider, LiveCountdown, RsvpSection, admin tabs
│   │   ├── pages/       # HomePage, InvitationPage, WishlistPage, AdminPage
│   │   ├── services/    # Typed API client
│   │   ├── styles/      # Tailwind v4 Blue & Silver theme
│   │   └── types/       # TypeScript API types
│   └── e2e/             # Playwright browser tests
├── storage/             # Runtime Birthday_Management.xlsx, backups/, secrets/, uploads/ (gitignored)
├── scripts/             # Build & local run scripts
├── docs/                # Admin Guide, Deployment & Backup Guide, Production Checklist
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Quick Start (Local Development)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run build   # Builds into frontend/dist (automatically served by FastAPI on :8000)
```

In development mode, the backend automatically seeds:
- Default host login at `http://localhost:8000/admin`: `admin` / `RoyalSeventeen!2026` (change before production!)
- Sample invitation: **Miss Sophia Example** (`+1` allowed, marked `Is_Test=Yes`)
- 3 clearly labelled sample wishlist items

---

## Running Tests

### Backend (Pytest)
```powershell
cd backend
.\.venv\Scripts\pytest -v
```

### End-to-End Browser Tests (Playwright)
```powershell
cd frontend
npx playwright test
```

---

## Documentation

- [Administrator User Guide](docs/ADMIN_GUIDE.md)
- [Deployment, HTTPS, Backups & Data Retention](docs/DEPLOYMENT_AND_BACKUP.md)
- [Production Readiness Checklist](docs/PRODUCTION_CHECKLIST.md)
- Interactive OpenAPI docs (development mode): `http://localhost:8000/api/docs`
