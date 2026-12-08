# Production Readiness Checklist & Remaining User-Supplied Information

## 1. Remaining Information Needed from the Host

Before publishing live invitations, supply and verify these items in **Admin Dashboard → Event Settings** and **Wishlist**:

1. **Celebrant's exact name**: Currently set to `Achta` — please confirm exact spelling / preferred display format.
2. **Optional celebrant portrait**: Upload an approved portrait in **Event Settings → Optional Celebrant Portrait** (no placeholder stock person is used).
3. **Verified venue directions URL**: Provide the verified Google Maps URL for **Sky View Lounge, The Canteen's Corporate** and set `Directions_Verified` to `Yes` to activate the Directions button.
4. **Contact information**: Optional phone/email for guest questions in the invitation footer.
5. **Final guest list**: Prepare an Excel/CSV file (`Title`, `Full Name`, `Phone Number`, `Plus One Allowed` or `(+1)` suffix).
6. **Real wishlist items**: Replace or delete the 3 development `Sample — ...` wishlist items with the celebrant's real gift ideas.
7. **Production domain name**: Set `PUBLIC_BASE_URL=https://your-domain` in `.env`.
8. **Production administrator credentials**: Replace the development password with a strong unique password and set `TOKEN_PEPPER` and `LINK_ENCRYPTION_KEY`.

---

## 2. Pre-Launch Verification Checklist

- [ ] `APP_ENV=production`, `COOKIE_SECURE=true`, `API_DOCS_ENABLED=false` set in `.env`
- [ ] Strong `TOKEN_PEPPER` and `LINK_ENCRYPTION_KEY` generated and stored only in `.env`
- [ ] Development admin password replaced with a strong production password
- [ ] HTTPS active with valid TLS certificate and HTTP → HTTPS redirect
- [ ] Persistent storage volume mounted at `/data` and verified across `docker compose restart`
- [ ] Sample invitation (`Miss Sophia Example`) reviewed on iPhone, Android, and desktop
- [ ] **Approve Sample** clicked in Admin Dashboard
- [ ] Real guest list imported and validated (with `(+1)` permissions verified)
- [ ] Sample wishlist items removed and real wishlist items published
- [ ] Manual backup created before clicking **Publish Live**
- [ ] `GET /api/health` returns `{"status": "ok"}`
